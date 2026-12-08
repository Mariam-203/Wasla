"""Collection, validation and cleaning pipeline for agricultural price data."""
import hashlib
import io
import json
import shutil
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

HDX_API = "https://data.humdata.org/api/3/action/package_show?id={dataset}"
WFP_EGYPT_DATASET = "wfp-food-prices-for-egypt"
FPMA_API = "https://fpma.fao.org/giews/v4/global/price_module/api/v1"
FPMA_MIRROR_URL = "https://raw.githubusercontent.com/tezamo/FPMA/main/all_commodity/domestic_commodity.csv"
METADATA_COLUMNS = ["country", "commodity", "market", "unit", "currency", "pricetype", "source"]
USER_AGENT = {"User-Agent": "wasla-price-pipeline/1.0"}


class DataUnavailableError(RuntimeError):
    """The requested data could not be obtained or does not contain the requested series."""


class SchemaError(ValueError):
    """The file does not match a supported price-table layout."""


def _download(url, timeout):
    request = urllib.request.Request(url, headers=USER_AGENT)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read()
    except urllib.error.HTTPError as error:
        raise DataUnavailableError(f"{url} returned HTTP {error.code}") from error
    except (urllib.error.URLError, TimeoutError) as error:
        raise DataUnavailableError(f"Could not reach {url}: {error}") from error


def write_source(dest_dir, **fields):
    """Record where a raw file came from, next to the file itself."""
    fields.setdefault("retrieved_at", datetime.now(timezone.utc).isoformat(timespec="seconds"))
    path = Path(dest_dir) / "source.json"
    path.write_text(json.dumps(fields, indent=2))
    return path


def read_source(dest_dir):
    path = Path(dest_dir) / "source.json"
    if not path.exists():
        return {"source": "unknown provenance"}
    return json.loads(path.read_text())


def _file_sha256(content):
    return hashlib.sha256(content).hexdigest()


def fetch_fpma_mirror(dest_dir, country="Egypt", commodity="Tomatoes", url=FPMA_MIRROR_URL, timeout=180):
    """Download the public FPMA domestic-price mirror and keep one country/commodity.

    This is a third-party copy of FAO FPMA data, not a download from FAO itself; the source file
    records that. Rows are saved exactly as published.
    """
    content = _download(url, timeout)
    table = pd.read_csv(io.BytesIO(content), dtype=str)
    needed = {"country", "commodity_name", "date", "price_local", "currency", "market", "price_type", "unit"}
    if not needed <= set(table.columns):
        raise SchemaError(f"Mirror columns changed: missing {sorted(needed - set(table.columns))}")

    subset = table[(table["country"] == country) & (table["commodity_name"] == commodity)]
    if subset.empty:
        offered = sorted(table.loc[table["commodity_name"] == commodity, "country"].unique())
        raise DataUnavailableError(
            f"No '{commodity}' rows for {country} in the mirror. Countries with this commodity: {offered}"
        )

    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    path = dest_dir / f"fpma_{country}_{commodity}.csv".lower().replace(" ", "_")
    subset.to_csv(path, index=False)
    write_source(
        dest_dir,
        source=f"FAO FPMA domestic prices ({country}, {commodity}) via third-party mirror tezamo/FPMA",
        access_route="fpma_mirror",
        url=url,
        downloaded_file_sha256=_file_sha256(content),
        rows_kept=int(len(subset)),
        note="Secondary copy of FAO FPMA data (underlying series may come from third-party providers). "
             "Not downloaded from FAO directly.",
    )
    return path


def import_manual_csv(csv_path, dest_dir, source_name, source_url=None, country=None):
    """Validate a manually downloaded price CSV and register it with its provenance."""
    csv_path = Path(csv_path)
    if not csv_path.exists():
        raise DataUnavailableError(f"File not found: {csv_path}")
    load_price_csv(csv_path, country=country)

    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    target = dest_dir / "manual_import.csv"
    shutil.copyfile(csv_path, target)
    write_source(
        dest_dir,
        source=source_name,
        access_route="manual_csv",
        url=source_url,
        original_filename=csv_path.name,
        downloaded_file_sha256=_file_sha256(csv_path.read_bytes()),
    )
    return target


def fetch_wfp_prices(dest_dir, dataset=WFP_EGYPT_DATASET, timeout=60):
    """Download a WFP food-price CSV from HDX. The dataset id must exist; Egypt is not confirmed."""
    content = _download(HDX_API.format(dataset=dataset), timeout)
    package = json.loads(content)
    if not package.get("success"):
        raise DataUnavailableError(f"HDX dataset '{dataset}' was not found")

    resources = [
        r for r in package["result"]["resources"]
        if r.get("format", "").upper() == "CSV" and "qc" not in r.get("name", "").lower()
    ]
    if not resources:
        raise DataUnavailableError(f"HDX dataset '{dataset}' has no CSV resource")

    csv_bytes = _download(resources[0]["url"], timeout)
    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    path = dest_dir / f"{dataset}.csv"
    path.write_bytes(csv_bytes)
    write_source(
        dest_dir,
        source=f"WFP food prices via HDX ({dataset})",
        access_route="wfp_hdx",
        url=resources[0]["url"],
        downloaded_file_sha256=_file_sha256(csv_bytes),
        dataset_last_modified=package["result"].get("metadata_modified"),
        license=package["result"].get("license_title"),
    )
    return path


def _paged(url, timeout):
    rows = []
    while url:
        payload = json.loads(_download(url, timeout))
        rows.extend(payload.get("results", []))
        url = payload.get("next")
    return rows


def list_fpma_series(country_iso3="EGY", commodity_contains="tomato", timeout=60):
    """List FPMA domestic series for a country and commodity.

    The FPMA price-module endpoints are undocumented by FAO. This follows the field names used in the
    team notebook and has not been run against the live API from the build environment.
    """
    records = _paged(f"{FPMA_API}/FpmaSerieDomestic/", timeout)
    series = pd.json_normalize(records)
    for column in ("iso3_country_code", "commodity", "uuid"):
        if column not in series.columns:
            raise SchemaError(f"FPMA series list has no '{column}' field; found {sorted(series.columns)}")
    mask = series["iso3_country_code"].astype(str).str.upper().eq(country_iso3)
    mask &= series["commodity"].astype(str).str.contains(commodity_contains, case=False, na=False)
    if not mask.any():
        raise DataUnavailableError(f"FPMA lists no '{commodity_contains}' series for {country_iso3}")
    return series[mask].reset_index(drop=True)


def fetch_fpma_series(series_row, dest_dir, timeout=60):
    """Download monthly datapoints for one listed FPMA series and store them in the common layout."""
    uuid = series_row["uuid"]
    url = f"{FPMA_API}/FpmaSeriePrice/?uuid__in={uuid}&periodicity=monthly"
    payload = json.loads(_download(url, timeout))
    points = [point for item in payload.get("results", []) for point in item.get("datapoints", [])]
    if not points:
        raise DataUnavailableError(f"FPMA returned no monthly datapoints for series {uuid}")
    prices = pd.DataFrame(points)
    for column in ("date", "price_value"):
        if column not in prices.columns:
            raise SchemaError(f"FPMA datapoints have no '{column}' field; found {sorted(prices.columns)}")

    table = pd.DataFrame({
        "date": prices["date"],
        "country": series_row.get("country", series_row["iso3_country_code"]),
        "commodity": series_row["commodity"],
        "market": series_row.get("market"),
        "pricetype": series_row.get("price_type"),
        "unit": series_row.get("measure_unit_label"),
        "currency": series_row.get("currency"),
        "price": prices["price_value"],
    })
    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    path = dest_dir / f"fpma_api_{uuid}.csv"
    table.to_csv(path, index=False)
    write_source(dest_dir, source="FAO FPMA API", access_route="fpma_api", url=url, series_uuid=uuid)
    return path


def detect_schema(columns):
    columns = set(columns)
    if {"commodity_name", "price_local", "price_type", "country"} <= columns:
        return "fpma_export"
    if {"commodity", "pricetype", "currency", "price"} <= columns:
        return "wfp_or_common"
    raise SchemaError(
        f"Unrecognised price table with columns {sorted(columns)}. Expected either FPMA export columns "
        "(date, price_local, currency, commodity_name, country, market, price_type, unit) or "
        "WFP/common columns (date, commodity, market, pricetype, unit, currency, price)."
    )


def load_price_csv(path, country=None):
    """Read a price CSV in a supported layout and return it in one common layout.

    Output columns: date, country, commodity, market, pricetype, unit, currency, price. Values are
    kept in the source currency and unit.
    """
    raw = pd.read_csv(path, dtype=str)
    if "date" not in raw.columns:
        raise SchemaError(f"No 'date' column in {path}; found {sorted(raw.columns)}")
    raw = raw[~raw["date"].str.startswith("#", na=False)]
    layout = detect_schema(raw.columns)

    if layout == "fpma_export":
        frame = pd.DataFrame({
            "date": raw["date"], "country": raw["country"], "commodity": raw["commodity_name"],
            "market": raw["market"], "pricetype": raw["price_type"], "unit": raw["unit"],
            "currency": raw["currency"], "price": raw["price_local"],
        })
    else:
        frame = pd.DataFrame({
            "date": raw["date"], "country": raw.get("country", country or "Unknown"),
            "commodity": raw["commodity"], "market": raw.get("market"), "pricetype": raw["pricetype"],
            "unit": raw["unit"], "currency": raw["currency"], "price": raw["price"],
        })

    frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
    frame["price"] = pd.to_numeric(frame["price"], errors="coerce")
    unparsed = frame["date"].isna().mean()
    if unparsed > 0.05:
        raise SchemaError(f"{unparsed:.0%} of dates could not be parsed in {path}")
    return frame.reset_index(drop=True)


def coverage_table(raw):
    """Number of records and date range per country, commodity, market and price basis."""
    keys = ["country", "commodity", "market", "pricetype", "unit", "currency"]
    table = raw.groupby(keys, dropna=False).agg(
        records=("price", "size"), observed=("price", "count"),
        first_date=("date", "min"), last_date=("date", "max"),
    )
    return table.reset_index().sort_values("records", ascending=False)


def validate_selection(raw, country, commodity, market, pricetype=None):
    """Check that a selected series exists and is internally consistent; return the checks as a table."""
    rows = []

    def check(name, passed, detail):
        rows.append({"check": name, "passed": bool(passed), "detail": detail})

    in_country = raw[raw["country"] == country]
    check("country present", not in_country.empty, f"{country}: {len(in_country)} rows")
    in_commodity = in_country[in_country["commodity"] == commodity]
    check("commodity present", not in_commodity.empty, f"{commodity}: {len(in_commodity)} rows")
    selected = in_commodity[in_commodity["market"] == market]
    check("market present", not selected.empty, f"{market}: {len(selected)} rows; available "
          f"{sorted(in_commodity['market'].dropna().unique())}")
    if pricetype:
        selected = selected[selected["pricetype"] == pricetype]
        check("price type present", not selected.empty, f"{pricetype}: {len(selected)} rows")
    if selected.empty:
        return pd.DataFrame(rows)

    for column in ("pricetype", "unit", "currency"):
        values = sorted(selected[column].dropna().unique())
        check(f"single {column}", len(values) == 1, str(values))
    observed = selected.dropna(subset=["date", "price"])
    check("observed prices", len(observed) > 0, f"{len(observed)} of {len(selected)} rows have a price")
    check("positive prices", (observed["price"] > 0).all(), f"min {observed['price'].min()}")
    check("date range", True, f"{observed['date'].min().date()} to {observed['date'].max().date()}")
    return pd.DataFrame(rows)


def select_series(raw, commodity, market, pricetype=None, unit=None, country=None):
    """Filter one series and refuse to mix price types, units or currencies."""
    mask = (raw["commodity"] == commodity) & (raw["market"] == market)
    if country:
        mask &= raw["country"] == country
    if pricetype:
        mask &= raw["pricetype"] == pricetype
    if unit:
        mask &= raw["unit"] == unit
    subset = raw[mask].copy()
    if subset.empty:
        raise DataUnavailableError(f"No records for commodity='{commodity}', market='{market}', country='{country}'")

    for column in ("pricetype", "unit", "currency"):
        values = subset[column].dropna().unique()
        if len(values) > 1:
            raise ValueError(f"Mixed {column} values {list(values)}; filter to one before cleaning")
    return subset


def clean_prices(subset, source):
    """Clean a single price series and return it with a log of what was changed."""
    log = {"rows_in": len(subset)}

    cleaned = subset.dropna(subset=["date", "price"])
    log["dropped_missing"] = len(subset) - len(cleaned)

    positive = cleaned[cleaned["price"] > 0]
    log["dropped_non_positive"] = len(cleaned) - len(positive)

    unique = positive.drop_duplicates(subset=["date", "price"])
    log["exact_duplicates_removed"] = len(positive) - len(unique)

    daily = unique.groupby("date", as_index=False)["price"].mean()
    log["conflicting_dates_averaged"] = len(unique) - len(daily)

    first = subset.iloc[0]
    for column in ("country", "commodity", "market", "unit", "currency", "pricetype"):
        daily[column] = first[column]
    daily["source"] = source
    log["rows_out"] = len(daily)
    return daily.sort_values("date").reset_index(drop=True), log


def to_monthly(cleaned, max_gap=2):
    """Aggregate to monthly mean prices; interpolate gaps up to `max_gap` months and flag them."""
    monthly = cleaned.set_index("date")["price"].resample("MS").mean()
    filled = monthly.interpolate(limit_area="inside")
    # Leave gaps longer than max_gap completely empty (pandas' `limit` would half-fill them).
    gap_id = monthly.notna().cumsum()
    gap_length = monthly.isna().groupby(gap_id).transform("sum")
    filled = filled.where(~(monthly.isna() & (gap_length > max_gap)))
    frame = pd.DataFrame({"price": filled})
    frame["interpolated"] = monthly.isna() & filled.notna()
    frame["remaining_gap"] = filled.isna()

    for column in METADATA_COLUMNS:
        frame[column] = cleaned[column].iloc[0]
    return frame.rename_axis("date").reset_index()


def flag_outliers(prices, window=12, threshold=3.5):
    """Flag points far from the rolling median using the modified z-score on log prices."""
    log_prices = np.log(prices)
    median = log_prices.rolling(window, center=True, min_periods=3).median()
    deviation = (log_prices - median).abs()
    mad = deviation.rolling(window, center=True, min_periods=3).median()
    score = 0.6745 * (log_prices - median) / mad.replace(0, np.nan)
    return score.abs() > threshold


def save_selection(path, **selection):
    Path(path).write_text(json.dumps(selection, indent=2))


def load_selection(path):
    return json.loads(Path(path).read_text())


def contiguous_tail(series):
    """Keep only the unbroken monthly stretch after the last unfilled gap.

    Lag features need consecutive months, so older data before a long gap is not used for modelling.
    """
    full = series.reindex(pd.date_range(series.index[0], series.index[-1], freq="MS"))
    missing = full[full.isna()]
    if missing.empty:
        return full
    return full.loc[missing.index[-1] + pd.DateOffset(months=1):]


def load_monthly(path):
    """Load the processed monthly dataset as a contiguous price series plus its metadata."""
    frame = pd.read_csv(path, parse_dates=["date"])
    series = contiguous_tail(frame.set_index("date")["price"].dropna())
    metadata = {column: frame[column].iloc[0] for column in METADATA_COLUMNS}
    return series, metadata


def load_interpolation_flags(path):
    """Boolean series (by month) marking values that were interpolated rather than observed."""
    frame = pd.read_csv(path, parse_dates=["date"]).set_index("date")
    return frame["interpolated"].astype(bool)
