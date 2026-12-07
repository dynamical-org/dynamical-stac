from __future__ import annotations

import datetime as dt
import re
from math import prod
from typing import Annotated, Literal
from urllib.parse import quote

import numpy as np
import pandas as pd
import pystac
import xarray as xr
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationInfo,
    computed_field,
    field_validator,
    model_validator,
)

from catalog import (
    DYNAMICAL_ORG,
    MODELS,
    WEATHERNEXT_LICENSE,
    WEATHERNEXT_LICENSE_LINKS,
    AdditionalTerms,
    CatalogItem,
    DatasetExample,
    DatasetLicense,
    DatasetNotebook,
    Provider,
    StorageScheme,
    UpstreamSource,
    url_scheme,
)
from sidecars import sidecar_links

NOTEBOOKS_REPO_BASE = "https://github.com/dynamical-org/notebooks/blob/main"

BYTES_PER_VALUE = 4
MEAN_COMPRESSION_RATIO = 0.18

type StoredSizeBytes = Annotated[int, Field(gt=0, strict=True)]


def _github_notebook_url(slug: str) -> str:
    # Percent-encode the slug. Colab's URL parser decodes a literal ``+`` in the
    # path as a space (query-string rule applied to the path), so e.g.
    # ``noaa-gfs+ecmwf-aifs-hdd.ipynb`` gets fetched as
    # ``noaa-gfs ecmwf-aifs-hdd.ipynb`` and 404s. ``%2B`` sidesteps it on both
    # github.com and colab.
    return f"{NOTEBOOKS_REPO_BASE}/{quote(slug, safe='')}.ipynb"


def _colab_notebook_url(slug: str) -> str:
    return _github_notebook_url(slug).replace(
        "https://github.com/", "https://colab.research.google.com/github/"
    )


LICENSE_URLS: dict[DatasetLicense, str] = {
    DatasetLicense.CC_BY_4_0: "https://creativecommons.org/licenses/by/4.0/",
}

PORTOLAN_SCHEMA = "https://schemas.portolan-sdi.org/portolan/v0.3.0/schema.json"
FILE_EXTENSION = "https://stac-extensions.github.io/file/v2.1.0/schema.json"

STAC_EXTENSIONS = [
    PORTOLAN_SCHEMA,
    "https://stac-extensions.github.io/alternate-assets/v1.2.0/schema.json",
    "https://stac-extensions.github.io/xarray-assets/v1.0.0/schema.json",
    "https://stac-extensions.github.io/datacube/v2.2.0/schema.json",
    FILE_EXTENSION,
    # Declares the `version` field each collection carries.
    "https://stac-extensions.github.io/version/v1.2.0/schema.json",
]

_SUMMARY_ATTRS = (
    "spatial_domain",
    "spatial_resolution",
    "time_domain",
    "time_resolution",
    "forecast_domain",
    "forecast_resolution",
)

# Published catalog URL baked into the pystac open snippet. Reading the
# ``icechunk-https`` asset href from here (rather than hardcoding the store URL)
# is what lets us relocate a dataset to any public-HTTPS object store without
# users changing their code.
STAC_CATALOG_URL = "https://stac.dynamical.org/catalog.json"

# Labels for the two open-snippet variants rendered as tabs on dataset pages.
_CATALOG_VARIANT_LABEL = "dynamical-catalog"
_PYSTAC_VARIANT_LABEL = "pystac"

# Matches an authored dynamical-catalog open line, e.g.
#   ds = dynamical_catalog.open("noaa-gfs-analysis", chunks=None)
#   ds_pressure = dynamical_catalog.open("id", group="pressure_level", chunks=None)
_CATALOG_OPEN_RE = re.compile(
    r"^(?P<var>\w+) = dynamical_catalog\.open\("
    r'"(?P<id>[^"]+)"'
    r'(?:, group="(?P<group>[^"]+)")?'
    r", chunks=None\)$"
)


# `credentials.type` advertised for a virtual chunk container, keyed by the
# scheme of its url_prefix. icechunk names the Google backend "gcs" while the
# URL scheme is "gs", and the plain-HTTPS backend "http".
_CONTAINER_CREDENTIALS_TYPE: dict[StorageScheme, str] = {
    "s3": "s3",
    "gs": "gcs",
    "az": "azure",
    "https": "http",
}

# The icechunk call that builds anonymous credentials for a container, by scheme.
# Rendered verbatim into the pystac open snippet.
_CONTAINER_CREDENTIALS_CALL: dict[StorageScheme, str] = {
    "s3": "icechunk.s3_anonymous_credentials()",
    "gs": "icechunk.gcs_credentials(anonymous=True)",
    "az": "icechunk.azure_anonymous_credentials()",
    "https": "icechunk.Credentials.HttpAccess()",
}


def _container_credentials_field(prefix: str) -> dict[str, object]:
    """The ``credentials`` object advertised for a virtual chunk container.

    Object-store backends carry an explicit ``anonymous`` flag; an HTTPS
    container has no credential model at all, so it advertises only its type.
    """
    scheme = url_scheme(prefix)
    if scheme == "https":
        return {"type": _CONTAINER_CREDENTIALS_TYPE[scheme]}
    return {"type": _CONTAINER_CREDENTIALS_TYPE[scheme], "anonymous": True}


def _pystac_preamble(
    collection_id: str, virtual_prefixes: tuple[str, ...], catalog_url: str
) -> str:
    """Imports + STAC lookup + icechunk session for the pystac open variant.

    Virtual datasets additionally authorize anonymous reads of their source
    chunk containers (icechunk only opens the repo over HTTPS; the referenced
    source chunks still live in public S3, GCS, Azure or HTTPS containers, so
    the credentials call follows each prefix's scheme).
    """
    lines = [
        "import icechunk",
        "import pystac",
        "import xarray as xr",
        "",
        f'catalog = pystac.Catalog.from_file("{catalog_url}")',
        f'collection = catalog.get_child("{collection_id}")',
        'asset = collection.assets["icechunk-https"]',
        "",
    ]
    if virtual_prefixes:
        entries = ", ".join(
            f'"{prefix}": {_CONTAINER_CREDENTIALS_CALL[url_scheme(prefix)]}'
            for prefix in virtual_prefixes
        )
        lines += [
            f"authorize = icechunk.containers_credentials({{{entries}}})",
            "repo = icechunk.Repository.open(",
            "    icechunk.http_storage(asset.href),",
            "    authorize_virtual_chunk_access=authorize,",
            ")",
        ]
    else:
        lines.append(
            "repo = icechunk.Repository.open(icechunk.http_storage(asset.href))"
        )
    lines.append('session = repo.readonly_session("main")')
    return "\n".join(lines)


def _pystac_variant_code(
    catalog_code: str,
    collection_id: str,
    virtual_prefixes: tuple[str, ...],
    catalog_url: str = STAC_CATALOG_URL,
) -> str:
    """Derive the pystac + icechunk-HTTPS snippet from the dynamical-catalog one.

    The two variants share their operations verbatim and differ only in how the
    dataset is opened: each ``dynamical_catalog.open(...)`` line becomes an
    ``xr.open_zarr(session.store, ...)`` line against the session built by
    :func:`_pystac_preamble`. Raises if an open line doesn't match the expected
    shape, so a malformed snippet fails at generation time rather than shipping
    a broken example.
    """
    body: list[str] = []
    saw_open = False
    for line in catalog_code.splitlines():
        if line.startswith("import dynamical_catalog"):
            continue
        match = _CATALOG_OPEN_RE.match(line)
        if match:
            saw_open = True
            group_arg = f', group="{match["group"]}"' if match["group"] else ""
            body.append(
                f"{match['var']} = xr.open_zarr(session.store{group_arg}, chunks=None)"
            )
        elif "dynamical_catalog.open(" in line:
            raise ValueError(f"unrecognized dynamical_catalog.open line: {line!r}")
        else:
            body.append(line)
    if not saw_open:
        raise ValueError(
            f"example for {collection_id!r} has no dynamical_catalog.open(...) call"
        )
    # Drop the blank line the import preamble left behind so the first open sits
    # directly under our own preamble.
    while body and not body[0].strip():
        body.pop(0)
    preamble = _pystac_preamble(collection_id, virtual_prefixes, catalog_url)
    return f"{preamble}\n\n" + "\n".join(body)


class CubeDimension(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    type: Literal["spatial", "temporal", "other"]
    extent: list[str | None] | list[float | None] | list[int | None] | None = Field(
        default=None, min_length=2, max_length=2
    )
    # Datacube v2.2.0 Additional Dimension Object: the ordered list of all
    # values, for nominal dimensions such as `statistic` that have no bounds.
    values: list[str] | None = Field(default=None, min_length=1)
    axis: str | None = None
    unit: str | None = None
    size: int | None = Field(default=None, ge=0)
    description: str | None = None

    @model_validator(mode="after")
    def _extent_or_values(self) -> CubeDimension:
        # Datacube v2.2.0: a dimension MUST specify `extent` or `values`.
        if self.extent is None and self.values is None:
            raise ValueError("a cube dimension needs an extent or values")
        return self


class CubeVariable(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    dimensions: list[str] = Field(min_length=1)
    type: Literal["data"] = "data"
    # Chunk/shard element counts per dimension, ordered to match ``dimensions``.
    # ``chunks`` follows the (unofficial but datacube-v2.2.0-valid) convention
    # from stac-extensions/datacube#7; ``shards`` mirrors it for zarr v3 sharding.
    chunks: list[int] | None = None
    shards: list[int] | None = None
    unit: str | None = None
    long_name: str = Field(min_length=1)
    standard_name: str | None = None
    short_name: str | None = None
    comment: str | None = None


class MeshTopology(BaseModel):
    """Location of the store's static UGRID topology, separate from data."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    group: str = Field(min_length=1)
    topology_variable: str = Field(min_length=1)
    face_dimension: str = Field(min_length=1)
    conventions: Literal["UGRID-1.0"] = "UGRID-1.0"


class ChunkGrid(BaseModel):
    """One chunking grid (a chunk or a shard) for the dataset's data variables.

    ``shape`` is the element count per dimension, ordered to match
    ``dimensions``. ``lengths`` maps each dimension that has a physical extent
    (spatial/temporal) to a human-readable span covered by one chunk/shard
    (e.g. ``"30 days"``, ``"30.25°"``); dimensionless axes like
    ``ensemble_member`` are omitted.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    dimensions: list[str] = Field(min_length=1)
    shape: list[int] = Field(min_length=1)
    lengths: dict[str, str] = Field(default_factory=dict)
    uncompressed_size_bytes: int = Field(ge=0)
    uncompressed_size: str = Field(min_length=1)


class Chunking(BaseModel):
    """Collection-level chunk + shard summary, shared by all data variables.

    Emitted only when every data variable shares one
    ``(dims, chunks, shards, dtype)`` signature, apart from dimensions chunked
    one element at a time that only some variables carry (e.g. a ``statistic``
    dimension on some of an ensemble-products dataset's variables);
    :func:`_build_chunking` raises otherwise so non-uniform stores fail loudly
    at generation time rather than shipping a misleading summary.

    ``shard`` is ``None`` for chunked-but-unsharded stores (e.g. virtual
    datasets whose chunks each reference a single source GRIB message); the
    rendered table and STAC field then omit the shard column entirely.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    dtype: str = Field(min_length=1)
    chunk: ChunkGrid
    shard: ChunkGrid | None = None

    def as_markdown_table(self) -> str:
        """Transposed Markdown table — one row per dimension (element count plus
        its coordinate span), then an uncompressed-size row. Includes a shard
        column only when the store is sharded. Transposed so high-dimensional
        datasets don't side-scroll on narrow screens.
        """

        def cell(grid: ChunkGrid, dim: str, n: int) -> str:
            length = grid.lengths.get(dim)
            return f"{n} ({length})" if length is not None else str(n)

        if self.shard is None:
            rows = ["| dimension | chunk |", "|---|---|"]
            for dim, c in zip(self.chunk.dimensions, self.chunk.shape, strict=True):
                rows.append(f"| {dim} | {cell(self.chunk, dim, c)} |")
            rows.append(f"| **uncompressed** | {self.chunk.uncompressed_size} |")
            return "\n".join(rows)

        rows = ["| dimension | chunk | shard |", "|---|---|---|"]
        for dim, c, s in zip(
            self.chunk.dimensions, self.chunk.shape, self.shard.shape, strict=True
        ):
            rows.append(
                f"| {dim} | {cell(self.chunk, dim, c)} | {cell(self.shard, dim, s)} |"
            )
        rows.append(
            f"| **uncompressed** | {self.chunk.uncompressed_size} "
            f"| {self.shard.uncompressed_size} |"
        )
        return "\n".join(rows)


def _dim_entry(name: str, coord: xr.DataArray) -> CubeDimension:
    values = coord.values
    size = int(coord.size)
    units = str(coord.attrs.get("units", ""))
    standard_name = coord.attrs.get("standard_name", "")

    if name == "latitude" or standard_name == "latitude":
        return CubeDimension(
            type="spatial",
            axis="y",
            extent=[float(values.min()), float(values.max())],
            unit=units or "degree_north",
            size=size,
        )
    if name == "longitude" or standard_name == "longitude":
        return CubeDimension(
            type="spatial",
            axis="x",
            extent=[float(values.min()), float(values.max())],
            unit=units or "degree_east",
            size=size,
        )
    if name in ("x", "y"):
        return CubeDimension(
            type="spatial",
            axis=name,
            extent=[float(values.min()), float(values.max())],
            unit=units or "m",
            size=size,
        )
    if coord.dtype.kind == "M":
        # Open-ended + no size so the catalog doesn't drift every time the
        # upstream store gets a new timestep. A dataset that has stopped
        # updating declares its fixed end, which closes the extent. The
        # collection-level temporal extent has the same shape.
        end = _declared_end(coord)
        return CubeDimension(
            type="temporal",
            extent=[_iso(values.min()), _iso(end) if end is not None else None],
            unit="seconds since 1970-01-01",
        )
    if coord.dtype.kind == "m":  # numpy timedelta64 (e.g. forecast lead_time)
        return CubeDimension(
            type="other",
            extent=[_td_seconds(values.min()), _td_seconds(values.max())],
            unit="seconds",
            size=size,
        )
    # Numeric non-spatial/temporal coords (vertical levels, ensemble member)
    # carry a meaningful min/max; report it, preserving int vs float so integer
    # level/member indices don't render as floats. String coords (e.g. the
    # `statistic` labels) are nominal: list them as datacube `values` and omit
    # `extent`, which the spec reserves for ordinal bounds. Anything else keeps
    # [None, None].
    kind = values.dtype.kind
    labels: list[str] | None = None
    extent: list[int | None] | list[float | None] | None
    if kind in "TU" or (kind == "O" and all(isinstance(v, str) for v in values)):
        labels = [str(v) for v in values]
        extent = None
    elif kind in "iu":
        extent = [int(values.min()), int(values.max())]
    elif kind == "f":
        extent = [float(values.min()), float(values.max())]
    else:
        extent = [None, None]
    return CubeDimension(
        type="other", extent=extent, values=labels, unit=units or None, size=size
    )


def _declared_end(coord: xr.DataArray) -> dt.datetime | None:
    """The fixed end a stopped dataset declares on its time coordinate, or None.

    Reformatters sets ``statistics_approximate.max`` to ``"Present"`` while a
    dataset is updating and to its final timestamp once it has stopped. A
    fixed end must be an ISO 8601 date-time string in whole seconds, read as
    UTC when it has no offset, and must not precede the coordinate's first
    value. Anything else raises, so a malformed declaration can neither close
    an extent nor move it between regenerations.
    """
    stats = coord.attrs.get("statistics_approximate")
    if not isinstance(stats, dict):
        return None
    declared = stats.get("max")
    if declared is None or declared == "Present":
        return None
    where = f"{coord.name} statistics_approximate.max {declared!r}"
    try:
        if not isinstance(declared, str):
            raise ValueError
        end = dt.datetime.fromisoformat(declared)
    except ValueError:
        raise ValueError(
            f"{where} is neither 'Present' nor an ISO 8601 date-time"
        ) from None
    if end.microsecond:
        raise ValueError(f"{where} is not in whole seconds")
    end = end.replace(tzinfo=dt.UTC) if end.tzinfo is None else end.astimezone(dt.UTC)
    start = pd.Timestamp(coord.values.min())
    start = start.tz_localize("UTC") if start.tzinfo is None else start
    if end < start:
        raise ValueError(f"{where} precedes the coordinate's first value {start}")
    return end


def _iso(value: np.datetime64 | dt.datetime) -> str:
    ts = pd.Timestamp(value)
    if ts.tzinfo is None:
        ts = ts.tz_localize("UTC")
    return ts.strftime("%Y-%m-%dT%H:%M:%SZ")


def _td_seconds(value: np.timedelta64) -> int:
    return int(pd.Timedelta(value).total_seconds())


def _num(value: float) -> str:
    """Format a number without trailing zeros (e.g. 30.25 -> '30.25', 795 -> '795')."""
    return f"{value:g}"


def _human_bytes(n: int) -> str:
    size = float(n)
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if size < 1024 or unit == "TiB":
            return f"{size:.1f} {unit}"
        size /= 1024
    raise AssertionError("unreachable")


def _human_timedelta(td: pd.Timedelta) -> str:
    secs = td.total_seconds()
    if secs % 86400 == 0:
        days = int(secs // 86400)
        return f"{days} day" if days == 1 else f"{days} days"
    if secs % 3600 == 0:
        hours = int(secs // 3600)
        return f"{hours} hour" if hours == 1 else f"{hours} hours"
    minutes = int(secs // 60)
    return f"{minutes} minute" if minutes == 1 else f"{minutes} minutes"


_SPATIAL_DIMS = frozenset({"latitude", "longitude", "x", "y"})


def _human_spatial(magnitude: float, dim: str, units: str) -> str | None:
    """Format a spatial span as degrees or metres/km, or ``None`` if not spatial.

    Matches purely on ``units``; the dimension name is used only to fail loudly
    when a known spatial axis carries coordinate units we don't handle yet,
    rather than silently dropping it from the chunk/shard summary.
    """
    # A rotated pole grid's grid_latitude/grid_longitude carry "degrees": angles on
    # the rotated sphere rather than the metres of a projected grid. CF allows the
    # singular and plural spellings interchangeably: reformatters emits the
    # singular, stores written elsewhere (e.g. the GCS test fixture) the plural.
    if units in (
        "degree_north",
        "degree_east",
        "degrees_north",
        "degrees_east",
        "degrees",
    ):
        return f"{_num(magnitude)}°"
    if units == "m":
        if magnitude >= 1000:
            return f"{_num(magnitude / 1000)} km"
        return f"{_num(magnitude)} m"
    if dim in _SPATIAL_DIMS:
        raise ValueError(f"Spatial dim {dim!r} has unhandled coord units {units!r}")
    return None


def _coord_length(ds: xr.Dataset, dim: str, n: int) -> str | None:
    """Human-readable span covered by ``n`` consecutive cells along ``dim``.

    Returns ``None`` for dimensions without a physical extent (e.g. integer
    ``ensemble_member`` or string ``statistic``). The span is measured from the actual coordinate
    values, so non-uniform axes (e.g. ECMWF IFS ENS ``lead_time``, which
    switches from a 3- to a 6-hourly step) are handled correctly. When ``n``
    reaches or exceeds the dimension size the chunk spans the whole dimension.
    """
    if dim not in ds.coords:
        return None
    coord = ds[dim]
    values = coord.values
    size = values.size
    kind = values.dtype.kind
    if size < 2 or kind not in ("M", "m", "f"):
        return None
    if n < size:
        span = values[n] - values[0]
        # If the last n cells cover a different span than the first n, the axis
        # is non-uniform (e.g. ECMWF IFS ENS lead_time, 3h->6h) so the single
        # reported span is only approximate.
        approx = (values[size - 1] - values[size - 1 - n]) != span
    else:  # covers the full dimension; extend by one cell width
        span = (values[-1] - values[0]) + (values[1] - values[0])
        approx = False
    prefix = "~" if approx else ""

    if kind in ("M", "m"):  # datetime64 / timedelta64
        return prefix + _human_timedelta(pd.Timedelta(span))
    if kind == "f":
        units = str(coord.attrs.get("units", ""))
        formatted = _human_spatial(abs(float(span)), dim, units)
        return f"{prefix}{formatted}" if formatted is not None else None
    return None


def _chunk_grid(
    ds: xr.Dataset, dims: list[str], shape: tuple[int, ...], itemsize: int
) -> ChunkGrid:
    lengths = {}
    for dim, n in zip(dims, shape, strict=True):
        length = _coord_length(ds, dim, int(n))
        if length is not None:
            lengths[dim] = length
    nbytes = int(np.prod(shape)) * itemsize
    return ChunkGrid(
        dimensions=dims,
        shape=[int(n) for n in shape],
        lengths=lengths,
        uncompressed_size_bytes=nbytes,
        uncompressed_size=_human_bytes(nbytes),
    )


_Signature = tuple[tuple[str, ...], tuple[int, ...], tuple[int, ...] | None, str]


def _drop_dims(signature: _Signature, drop: set[str]) -> _Signature | None:
    """``signature`` without the dimensions in ``drop``, or ``None`` if any of
    them is chunked (or sharded) more than one element at a time."""
    dims, chunks, shards, dtype = signature
    keep = [i for i, dim in enumerate(dims) if dim not in drop]
    dropped = [i for i, dim in enumerate(dims) if dim in drop]
    if any(chunks[i] != 1 or (shards is not None and shards[i] != 1) for i in dropped):
        return None
    return (
        tuple(dims[i] for i in keep),
        tuple(chunks[i] for i in keep),
        tuple(shards[i] for i in keep) if shards is not None else None,
        dtype,
    )


def _build_chunking(ds: xr.Dataset) -> Chunking | None:
    """Collection-level chunk/shard summary, or ``None`` if encoding lacks it.

    Raises if data variables don't all share one ``(dims, chunks, shards,
    dtype)`` signature, so a non-uniform store can't ship a misleading summary.
    A variable may lack a dimension the others carry when that dimension is
    chunked one element at a time; the summary then lists it.
    """
    signatures: dict[str, _Signature] = {}
    for name in ds.data_vars:
        da = ds[name]
        chunks = da.encoding.get("chunks")
        shards = da.encoding.get("shards")
        if chunks is None:
            continue
        signatures[str(name)] = (
            tuple(str(d) for d in da.dims),
            tuple(chunks),
            tuple(shards) if shards is not None else None,
            str(da.encoding["dtype"]),
        )
    if not signatures:
        return None
    full = max(signatures.values(), key=lambda signature: len(signature[0]))
    if any(
        signature != _drop_dims(full, set(full[0]) - set(signature[0]))
        for signature in signatures.values()
    ):
        raise ValueError(
            f"Data variables have non-uniform chunk/shard signatures, so a "
            f"single collection-level chunking summary would be misleading: "
            f"{signatures}"
        )
    dims_t, chunks, shards, dtype = full
    dims = list(dims_t)
    itemsize = np.dtype(dtype).itemsize
    return Chunking(
        dtype=dtype,
        chunk=_chunk_grid(ds, dims, chunks, itemsize),
        shard=_chunk_grid(ds, dims, shards, itemsize) if shards is not None else None,
    )


def _time_dim(ds: xr.Dataset) -> str:
    for candidate in ("init_time", "time"):
        if candidate in ds.dims:
            return candidate
    raise ValueError(f"No time dimension found in dims {list(ds.dims)}")


def _wrap_longitude(lon: xr.DataArray) -> xr.DataArray:
    """Map a 0-360 longitude axis into the STAC-required [-180, 180] range.

    Datasets on the native 0-360 grid (e.g. GEFS) would otherwise produce a
    bbox east edge of ~359.75, which ``CollectionInput._check_bbox`` rejects.
    Axes already within range are returned unchanged so the existing -180..180
    datasets don't drift.
    """
    if float(lon.min()) >= -180.0 and float(lon.max()) <= 180.0:
        return lon
    return ((lon + 180.0) % 360.0) - 180.0


def _geographic_coord(ds: xr.Dataset, name: str) -> xr.DataArray | None:
    """The ``latitude``/``longitude`` coordinate, by name or CF ``standard_name``.

    A coordinate literally named ``name`` wins. Otherwise fall back to the one
    coordinate whose ``standard_name`` is ``name`` (WeatherNext carries
    geographic coordinates on dimensions named ``y``/``x``); more than one such
    match is ambiguous and rejected rather than picked by insertion order.
    """
    if name in ds.coords:
        return ds.coords[name]
    matches = [
        coord
        for coord in ds.coords.values()
        if coord.attrs.get("standard_name") == name
    ]
    if len(matches) > 1:
        raise ValueError(
            f"Dataset has several coordinates with standard_name={name!r}: "
            f"{[str(c.name) for c in matches]}"
        )
    return matches[0] if matches else None


def _bbox(ds: xr.Dataset) -> tuple[float, float, float, float]:
    lat = _geographic_coord(ds, "latitude")
    lon = _geographic_coord(ds, "longitude")
    if lat is None or lon is None:
        raise ValueError(
            "Dataset missing coordinates identified as latitude/longitude; "
            f"has {list(ds.coords)}"
        )
    lon = _wrap_longitude(lon)
    return (float(lon.min()), float(lat.min()), float(lon.max()), float(lat.max()))


def _cube_variable(da: xr.DataArray) -> CubeVariable:
    """Build a datacube ``cube:variables`` entry from a data variable."""
    chunks = da.encoding.get("chunks")
    shards = da.encoding.get("shards")
    return CubeVariable(
        dimensions=list(da.dims),
        chunks=[int(n) for n in chunks] if chunks is not None else None,
        shards=[int(n) for n in shards] if shards is not None else None,
        unit=_str_or_none(da.attrs.get("units") or da.attrs.get("unit")),
        long_name=da.attrs["long_name"],
        standard_name=_str_or_none(da.attrs.get("standard_name")),
        short_name=_str_or_none(da.attrs.get("short_name")),
        comment=_str_or_none(da.attrs.get("comment")),
    )


class CollectionInput(BaseModel):
    """Typed, validated input used to construct a STAC Collection."""

    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True)

    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    description: str = Field(min_length=1)
    license: DatasetLicense
    bbox: tuple[float, float, float, float]
    temporal_start: dt.datetime
    # None while the dataset is updating; see `_declared_end`.
    temporal_end: dt.datetime | None = None
    cube_dimensions: dict[str, CubeDimension]
    cube_variables: dict[str, CubeVariable]
    chunking: Chunking | None = None
    mesh: MeshTopology | None = None
    estimated_stored_size_bytes: StoredSizeBytes | None
    icechunk_href: str = Field(pattern=r"^(s3|gs|az|https)://[^/]+/.+$")
    # S3 only; GCS, Azure and HTTPS stores carry no region. See
    # `CatalogItem._region_matches_scheme`.
    icechunk_region: str | None = None
    # Azure only: the storage account owning the container, absent from the
    # `az://` href. See `CatalogItem._account_matches_scheme`.
    icechunk_account: str | None = None
    icechunk_https_href: str = Field(pattern=r"^https://[^/]+/.+$")
    virtual_chunk_container_prefixes: tuple[str, ...] = ()
    attribution: str = Field(min_length=1)
    version: str = Field(min_length=1)
    summaries: dict[str, str] = Field(default_factory=dict)
    additional_terms: AdditionalTerms | None = None
    license_links: tuple[AdditionalTerms, ...] = ()
    producer: Provider
    # None only when dynamical.org produced the data. See
    # `CatalogItem._mirror_names_source`.
    source: UpstreamSource | None = None
    model_id: str = Field(min_length=1)
    model_name: str = Field(min_length=1)
    description_summary: str = Field(min_length=1)
    description_details: str = Field(min_length=1)
    description_model: str = Field(min_length=1)
    catalog_url: str = STAC_CATALOG_URL
    draft_validation_report_url: str | None = None
    examples: tuple[DatasetExample, ...] = Field(min_length=1)
    # May be empty: staging-only datasets can be published before their
    # notebook exists, and test fixtures never get one, in which case the
    # collection carries no `example` links. `CatalogItem` requires at least
    # one for production datasets.
    notebooks: tuple[DatasetNotebook, ...] = ()

    @model_validator(mode="after")
    def _stored_size_matches_repository_kind(self) -> CollectionInput:
        if self.virtual_chunk_container_prefixes:
            if self.estimated_stored_size_bytes is not None:
                raise ValueError(
                    "Virtual collections must omit the stored-size estimate"
                )
        elif self.estimated_stored_size_bytes is None:
            raise ValueError("Materialized collections require a stored-size estimate")
        return self

    @model_validator(mode="after")
    def _license_links_match_license(self) -> CollectionInput:
        if self.license == DatasetLicense.OTHER:
            if not self.license_links:
                raise ValueError("license_links are required for license 'other'")
            if self.additional_terms is not None:
                raise ValueError("additional_terms cannot accompany license 'other'")
        elif self.license_links:
            raise ValueError("license_links are only allowed for license 'other'")
        return self

    @field_validator("bbox")
    @classmethod
    def _check_bbox(
        cls, v: tuple[float, float, float, float]
    ) -> tuple[float, float, float, float]:
        lon_min, lat_min, lon_max, lat_max = v
        if not -180.0 <= lon_min <= lon_max <= 180.0:
            raise ValueError(f"bbox longitude out of range: {v}")
        if not -90.0 <= lat_min <= lat_max <= 90.0:
            raise ValueError(f"bbox latitude out of range: {v}")
        return v

    @field_validator("temporal_start", "temporal_end")
    @classmethod
    def _utc_aware(
        cls, v: dt.datetime | None, info: ValidationInfo
    ) -> dt.datetime | None:
        if v is None:
            return None
        if v.tzinfo is None:
            raise ValueError(f"{info.field_name} must be timezone-aware")
        return v.astimezone(dt.UTC)

    @model_validator(mode="after")
    def _temporal_end_after_start(self) -> CollectionInput:
        if self.temporal_end is not None and self.temporal_end < self.temporal_start:
            raise ValueError("temporal_end must not precede temporal_start")
        return self

    @computed_field  # type: ignore[prop-decorator]
    @property
    def about_url(self) -> str:
        return f"https://dynamical.org/catalog/{self.id}/"

    @computed_field  # type: ignore[prop-decorator]
    @property
    def validation_url(self) -> str:
        """Validation report URL, including an explicitly selected draft."""
        return self.draft_validation_report_url or f"{self.about_url}validation/"

    @classmethod
    def from_dataset(
        cls,
        item: CatalogItem,
        ds: xr.Dataset,
        subgroups: dict[str, xr.Dataset] | None = None,
    ) -> CollectionInput:
        """Build a collection from the store's root group ``ds``.

        ``subgroups`` maps each nested zarr group name (e.g. ``pressure_level``)
        to its opened dataset. The datacube extension has no notion of a group
        hierarchy, so we flatten: the group's extra dimension is added to
        ``cube:dimensions`` and its variables are listed under ``{group}/{var}``
        keys (following GeoZarr's slash-path convention). This keeps the keys
        unique when the same variable name appears in several groups (e.g.
        ``temperature`` in both ``pressure_level`` and ``model_level``). Passing
        no subgroups reproduces the single-group output exactly. A group with
        a UGRID ``mesh_topology`` variable is recorded separately instead of
        being flattened into the data inventory.
        """
        ds_id = ds.attrs["dataset_id"]
        if ds_id != item.id:
            raise ValueError(
                f"CatalogItem id {item.id!r} does not match store dataset_id {ds_id!r}"
                f" (icechunk_href={item.icechunk_href})"
            )
        time_dim = _time_dim(ds)
        t0 = pd.Timestamp(ds[time_dim].values.min()).to_pydatetime()
        if t0.tzinfo is None:
            t0 = t0.replace(tzinfo=dt.UTC)
        t1 = _declared_end(ds[time_dim])
        dims = {
            name: _dim_entry(name, ds[name])
            for name in sorted(ds.dims)
            if name in ds.coords
        }
        # Sort by variable name so regeneration is deterministic; xarray's
        # `data_vars` iteration order depends on zarr store internals and
        # silently reshuffles across generator runs otherwise.
        variables: dict[str, CubeVariable] = {
            str(name): _cube_variable(ds.data_vars[name])
            for name in sorted(ds.data_vars)
        }
        value_count = sum(prod(var.shape) for var in ds.data_vars.values())
        # Fold each nested group's new dimension(s) and variables into the same
        # flat datacube maps. Iterate groups in sorted order for determinism.
        mesh: MeshTopology | None = None
        for group_name, group_ds in sorted((subgroups or {}).items()):
            topology_name = next(
                (
                    name
                    for name in sorted(group_ds.variables)
                    if group_ds[name].attrs.get("cf_role") == "mesh_topology"
                ),
                None,
            )
            if topology_name is not None:
                if mesh is not None:
                    raise ValueError(
                        "More than one UGRID topology group is not supported"
                    )
                face_dimension = group_ds[topology_name].attrs.get("face_dimension")
                if face_dimension is None:
                    raise ValueError(
                        f"UGRID topology {group_name}/{topology_name} has no "
                        f"face_dimension attribute"
                    )
                mesh = MeshTopology(
                    group=group_name,
                    topology_variable=str(topology_name),
                    face_dimension=face_dimension,
                )
                continue
            for name in sorted(group_ds.dims):
                if name in group_ds.coords and name not in dims:
                    dims[name] = _dim_entry(name, group_ds[name])
            for name in sorted(group_ds.data_vars):
                var = group_ds.data_vars[name]
                variables[f"{group_name}/{name}"] = _cube_variable(var)
                value_count += prod(var.shape)
        # A native grid's single spatial dimension is `cell`, indexed by 1-D
        # latitude/longitude centres. Point sets such as stations use their own
        # dimension name and get no grid description.
        lat = _geographic_coord(ds, "latitude")
        lon = _geographic_coord(ds, "longitude")
        if (
            "cell" in dims
            and lat is not None
            and lon is not None
            and lat.dims == lon.dims == ("cell",)
        ):
            description = (
                "Native grid cell index, in source order. Cell centres are the "
                "`latitude` and `longitude` coordinates."
            )
            if mesh is not None and mesh.face_dimension == "cell":
                description += (
                    " Cell polygons are in the UGRID mesh topology in the "
                    f"`{mesh.group}` group."
                )
            dims["cell"] = dims["cell"].model_copy(update={"description": description})
        model = MODELS[item.model_id]
        chunking = _build_chunking(ds)
        chunking_table = chunking.as_markdown_table() if chunking is not None else None
        license_value = ds.attrs["license"]
        license_links: tuple[AdditionalTerms, ...] = ()
        if (
            license_value == WEATHERNEXT_LICENSE
            and item.license_links == WEATHERNEXT_LICENSE_LINKS
        ):
            license_value = DatasetLicense.OTHER
            license_links = item.license_links
        # Estimate stored bytes using the mean compression ratio for materialized data.
        estimated_stored_size_bytes = (
            None
            if item.virtual_chunk_container_prefixes
            else round(value_count * BYTES_PER_VALUE * MEAN_COMPRESSION_RATIO)
        )
        return cls(
            id=item.id,
            name=ds.attrs["name"],
            description=ds.attrs["description"],
            license=license_value,
            license_links=license_links,
            bbox=_bbox(ds),
            temporal_start=t0,
            temporal_end=t1,
            cube_dimensions=dims,
            cube_variables=variables,
            chunking=chunking,
            mesh=mesh,
            estimated_stored_size_bytes=estimated_stored_size_bytes,
            icechunk_href=item.icechunk_href,
            icechunk_region=item.icechunk_region,
            icechunk_account=item.icechunk_account,
            icechunk_https_href=item.icechunk_https_href,
            virtual_chunk_container_prefixes=item.virtual_chunk_container_prefixes,
            attribution=ds.attrs["attribution"],
            version=ds.attrs["dataset_version"],
            summaries={k: ds.attrs[k] for k in _SUMMARY_ATTRS if k in ds.attrs},
            additional_terms=item.additional_terms,
            producer=model.producer,
            source=item.source,
            model_id=item.model_id,
            model_name=model.name,
            description_summary=item.description_summary,
            description_details=item.description_details(chunking_table),
            description_model=model.description,
            catalog_url=item.catalog_url,
            draft_validation_report_url=(
                str(item.draft_validation_report_url)
                if item.draft_validation_report_url is not None
                else None
            ),
            examples=item.examples,
            notebooks=item.notebooks,
        )

    def _storage_options(self) -> dict[str, object] | None:
        """``xarray:storage_options`` for the ``icechunk`` asset, or None for HTTPS."""
        scheme = url_scheme(self.icechunk_href)
        if scheme == "https":
            return None
        if scheme == "gs":
            return {"token": "anon"}
        if scheme == "az":
            return {"account_name": self.icechunk_account, "anon": True}
        return {
            "anon": True,
            "client_kwargs": {"region_name": self.icechunk_region},
        }

    def _providers(self) -> list[pystac.Provider]:
        """The producer first, then dynamical.org as processor and host, last."""
        host_roles = [pystac.ProviderRole.PROCESSOR, pystac.ProviderRole.HOST]
        if self.producer == DYNAMICAL_ORG:
            return [
                pystac.Provider(
                    name=DYNAMICAL_ORG.name,
                    roles=[pystac.ProviderRole.PRODUCER, *host_roles],
                    url=str(DYNAMICAL_ORG.url),
                )
            ]
        return [
            pystac.Provider(
                name=self.producer.name,
                roles=[pystac.ProviderRole.PRODUCER],
                url=str(self.producer.url),
            ),
            pystac.Provider(
                name=DYNAMICAL_ORG.name, roles=host_roles, url=str(DYNAMICAL_ORG.url)
            ),
        ]

    def to_pystac_collection(self) -> pystac.Collection:
        extent = pystac.Extent(
            spatial=pystac.SpatialExtent([list(self.bbox)]),
            temporal=pystac.TemporalExtent([[self.temporal_start, self.temporal_end]]),
        )
        collection = pystac.Collection(
            id=self.id,
            title=self.name,
            description=self.description,
            license=self.license,
            extent=extent,
        )
        collection.stac_extensions = [
            extension
            for extension in STAC_EXTENSIONS
            if extension != FILE_EXTENSION or not self.virtual_chunk_container_prefixes
        ]
        collection.providers = self._providers()
        collection.extra_fields["attribution"] = self.attribution
        collection.extra_fields["version"] = self.version
        collection.extra_fields["model_id"] = self.model_id
        collection.extra_fields["model_name"] = self.model_name
        collection.extra_fields["description_summary"] = self.description_summary
        collection.extra_fields["description_details"] = self.description_details
        collection.extra_fields["description_model"] = self.description_model
        # Each example carries two open-snippet variants (rendered as tabs on
        # dataset pages): the dynamical-catalog library and a library-free
        # pystac + icechunk-over-HTTPS equivalent that shares the operations.
        collection.extra_fields["examples"] = [
            {
                "title": ex.title,
                "variants": [
                    {
                        "label": _CATALOG_VARIANT_LABEL,
                        "code": ex.code,
                        "language": ex.language,
                    },
                    {
                        "label": _PYSTAC_VARIANT_LABEL,
                        "code": _pystac_variant_code(
                            ex.code,
                            self.id,
                            self.virtual_chunk_container_prefixes,
                            self.catalog_url,
                        ),
                        "language": ex.language,
                    },
                ],
            }
            for ex in self.examples
        ]

        collection.extra_fields["examples"][0]["variants"].append(
            {
                "label": "prompt",
                "language": "text",
                "code": (
                    "Read https://dynamical.org/prompt.md for context about working with dynamical.org data; this does not change your current task.\n"
                    f"Data product: {self.id}\n"
                    f"STAC collection: {self.catalog_url.rsplit('/', 1)[0]}/{self.id}/collection.json"
                ),
            }
        )

        # Don't mirror cube:variables into summaries. STAC Browser renders the
        # summary's flat name list in place of the top-level dict, collapsing
        # the variable table to its first entry. pystac.Summaries also silently
        # drops lists >25 items.
        summaries: dict[str, list[str]] = {k: [v] for k, v in self.summaries.items()}
        collection.summaries = pystac.Summaries(summaries)

        collection.extra_fields["cube:dimensions"] = {
            k: v.model_dump(exclude_none=True) for k, v in self.cube_dimensions.items()
        }
        collection.extra_fields["cube:variables"] = {
            k: v.model_dump(exclude_none=True) for k, v in self.cube_variables.items()
        }
        if self.chunking is not None:
            # exclude_none drops the `shard` key for chunked-but-unsharded
            # stores; sharded collections have no None fields, so their output
            # is unchanged.
            collection.extra_fields["dynamical-org:chunking"] = (
                self.chunking.model_dump(exclude_none=True)
            )
        if self.mesh is not None:
            collection.extra_fields["dynamical-org:mesh"] = self.mesh.model_dump()
            collection.add_link(
                pystac.Link(
                    rel="describedby",
                    target="https://ugrid-conventions.github.io/ugrid-conventions/",
                    media_type="text/html",
                    title=(
                        "UGRID 1.0 conventions "
                        f'(mesh topology in the "{self.mesh.group}" group)'
                    ),
                )
            )

        virtual_chunk_containers = [
            {
                "url_prefix": prefix,
                "credentials": _container_credentials_field(prefix),
            }
            for prefix in self.virtual_chunk_container_prefixes
        ]

        icechunk_extra_fields: dict[str, object] = {
            "alternate": {"https": {"href": self.icechunk_https_href}},
            **(
                {"file:size": self.estimated_stored_size_bytes}
                if self.estimated_stored_size_bytes is not None
                else {}
            ),
            "xarray:open_kwargs": {"engine": "zarr"},
        }
        # Anonymous filesystem options for the reader, by backend: s3fs takes
        # `anon` + a region, gcsfs takes `token="anon"` and has no region, adlfs
        # takes `anon` + the storage account (dynamical-catalog reads
        # `account_name` from here to build the Azure store). A plain-HTTPS
        # repository takes none — `icechunk.http_storage` has no region/anon
        # config — so its asset omits `xarray:storage_options` entirely.
        storage_options = self._storage_options()
        if storage_options is not None:
            icechunk_extra_fields["xarray:storage_options"] = storage_options
        if virtual_chunk_containers:
            icechunk_extra_fields["icechunk:virtual_chunk_containers"] = (
                virtual_chunk_containers
            )
        collection.add_asset(
            "icechunk",
            pystac.Asset(
                href=self.icechunk_href,
                media_type="application/x-icechunk",
                title="Icechunk v2 repository",
                roles=["data"],
                extra_fields=icechunk_extra_fields,
            ),
        )

        # Library-free access path: open with pystac + icechunk.http_storage.
        # No xarray:storage_options — http_storage takes no region/anon config.
        icechunk_https_extra_fields: dict[str, object] = {
            "xarray:open_kwargs": {"engine": "zarr"},
        }
        if virtual_chunk_containers:
            icechunk_https_extra_fields["icechunk:virtual_chunk_containers"] = (
                virtual_chunk_containers
            )
        collection.add_asset(
            "icechunk-https",
            pystac.Asset(
                href=self.icechunk_https_href,
                media_type="application/x-icechunk",
                title="Icechunk v2 repository (HTTPS)",
                roles=["data"],
                extra_fields=icechunk_https_extra_fields,
            ),
        )

        if self.license == DatasetLicense.OTHER:
            for link in self.license_links:
                collection.add_link(
                    pystac.Link(
                        rel="license",
                        target=str(link.href),
                        title=link.title,
                    )
                )
        else:
            collection.add_link(
                pystac.Link(
                    rel="license",
                    target=LICENSE_URLS[self.license],
                    media_type="text/html",
                    title=self.license.value,
                )
            )
        if self.additional_terms:
            collection.add_link(
                pystac.Link(
                    rel="license",
                    target=str(self.additional_terms.href),
                    media_type="text/html",
                    title=self.additional_terms.title,
                )
            )
        collection.add_link(
            pystac.Link(
                rel="about",
                target=self.about_url,
                media_type="text/html",
                title="Dataset documentation",
            )
        )
        collection.add_link(
            pystac.Link(
                rel="about",
                target=self.validation_url,
                media_type="text/html",
                title=(
                    "Draft validation report (unaccepted)"
                    if self.draft_validation_report_url
                    else "Validation report"
                ),
            )
        )
        if self.source is not None:
            collection.add_link(
                pystac.Link(
                    rel="via",
                    target=str(self.source.href),
                    media_type="text/html",
                    title=self.source.title,
                )
            )
        for notebook in self.notebooks:
            collection.add_link(
                pystac.Link(
                    rel="example",
                    target=_github_notebook_url(notebook.slug),
                    media_type="application/x-ipynb+json",
                    title=f"{notebook.title} (GitHub)",
                )
            )
            collection.add_link(
                pystac.Link(
                    rel="example",
                    target=_colab_notebook_url(notebook.slug),
                    media_type="text/html",
                    title=f"{notebook.title} (Colab)",
                )
            )
        for link in sidecar_links():
            collection.add_link(link)
        return collection


def _str_or_none(value: object) -> str | None:
    if value is None:
        return None
    s = str(value)
    return s or None
