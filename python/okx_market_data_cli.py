#!/usr/bin/env python3
"""Zero-dependency CLI starter for the OKX Market Data Scraper Apify Actor.

Usage:
    export APIFY_TOKEN="apify_api_..."
    python3 python/okx_market_data_cli.py
    python3 python/okx_market_data_cli.py --query BTC --max-results 10
    python3 python/okx_market_data_cli.py --query BTC --max-results 20 --output tickers.json --csv tickers.csv
    python3 python/okx_market_data_cli.py --dry-run
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import sys
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

ACTOR_ID = "benthepythondev~okx-market-data-scraper"
API_BASE = "https://api.apify.com/v2"
PRODUCT_URL = "https://apify.com/benthepythondev/okx-market-data-scraper"
TOKEN_URL = "https://console.apify.com/settings/integrations"
TRADE_SPOT_BASE = "https://www.okx.com/trade-spot"
DEFAULT_QUERY = "BTC-USDT"
DEFAULT_MAX_RESULTS = 3
MAX_RESULTS_LIMIT = 1000
START_EVENT_USD = 0.00005
RESULT_EVENT_USD = 0.002
DEFAULT_MEMORY_MB = 512
MIN_MEMORY_MB = 512
MAX_MEMORY_MB = 1024
MAX_TIMESTAMP_MS = 253402300799999  # 9999-12-31T23:59:59.999Z

ACTOR_FIELDS = [
    "instrument_id",
    "instrument_type",
    "last",
    "last_size",
    "ask",
    "bid",
    "open_24h",
    "high_24h",
    "low_24h",
    "volume_24h",
    "quote_volume_24h",
    "timestamp",
    "source",
    "scraped_at",
]

DERIVED_FIELDS = [
    "base_currency",
    "quote_currency",
    "okx_trade_url",
    "last_price",
    "bid_price",
    "ask_price",
    "spread",
    "change_24h_pct",
    "has_bid_ask",
    "is_usdt_pair",
    "timestamp_iso",
    "records_returned",
    "unique_base_currencies",
    "unique_quote_currencies",
    "usdt_pair_count",
    "bid_ask_count",
    "total_quote_volume_24h",
]

CSV_COLUMNS = ACTOR_FIELDS + DERIVED_FIELDS


def clean_query(value: Any = None) -> str:
    """Collapse whitespace and fall back to the schema default for blank input."""
    if value is None:
        return DEFAULT_QUERY
    text = " ".join(str(value).split())
    return text or DEFAULT_QUERY


def parse_int_strict(value: Any, fallback: int) -> int:
    if isinstance(value, bool):
        return fallback
    if isinstance(value, int):
        return value
    if isinstance(value, float) and math.isfinite(value):
        return int(value)
    if isinstance(value, str) and re.fullmatch(r"[+-]?\d+", value.strip()):
        return int(value.strip())
    return fallback


def build_input(
    query: Any = DEFAULT_QUERY, max_results: Any = DEFAULT_MAX_RESULTS
) -> Dict[str, Any]:
    """Build the Actor input object, keeping only values the input schema accepts."""
    max_int = parse_int_strict(max_results, DEFAULT_MAX_RESULTS)
    return {
        "query": clean_query(query),
        "maxResults": max(1, min(MAX_RESULTS_LIMIT, max_int)),
    }


def max_rows(actor_input: Dict[str, Any]) -> int:
    """The Actor saves at most maxResults rows for the single query."""
    try:
        limit = int(actor_input.get("maxResults") or 0)
    except (TypeError, ValueError):
        limit = 0
    return max(0, limit)


def estimate_cap(actor_input: Dict[str, Any], memory_mb: int = DEFAULT_MEMORY_MB) -> float:
    """Worst-case Free-plan charge: start events plus at most maxResults rows."""
    rows = max_rows(actor_input)
    start_events = max(1, math.ceil(int(memory_mb) / 1024))
    return round(start_events * START_EVENT_USD + rows * RESULT_EVENT_USD, 6)


def build_run_url(
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
    api_base: str = API_BASE,
) -> str:
    params: Dict[str, Any] = {}
    if max_charge_usd is not None:
        params["maxTotalChargeUsd"] = f"{float(max_charge_usd):.5f}"
    if timeout_secs is not None:
        params["timeout"] = int(timeout_secs)
    if memory_mb is not None:
        params["memory"] = int(memory_mb)
    query = f"?{urlencode(params)}" if params else ""
    return f"{api_base}/acts/{ACTOR_ID}/run-sync-get-dataset-items{query}"


def _text(value: Any) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, str):
        text = value.strip()
        return text or None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return str(value)
    return None


def _number(value: Any) -> Optional[float]:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        result = float(value)
        return result if math.isfinite(result) else None
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None
    try:
        result = float(text)
    except ValueError:
        return None
    return result if math.isfinite(result) else None


def _timestamp_ms(value: Any) -> Optional[int]:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            return None
        return int(value)
    if isinstance(value, str) and re.fullmatch(r"[+-]?\d+(?:\.\d+)?", value.strip()):
        try:
            return int(float(value.strip()))
        except (OverflowError, ValueError):
            return None
    return None


def _json_number(value: Optional[float]) -> Any:
    if value is None:
        return None
    if isinstance(value, float) and math.isfinite(value) and value.is_integer():
        return int(value)
    return value


def _round_half_up(value: float) -> int:
    # Same rounding as JavaScript Math.round: half values round toward positive infinity.
    return math.floor(value + 0.5)


def round_sig(value: Optional[float], sig: int = 10) -> Optional[float]:
    """Round to a fixed number of significant digits using the same steps as the Node CLI."""
    if value is None or not math.isfinite(value) or value == 0:
        return value
    exponent = math.floor(math.log10(abs(value)))
    factor = float(f"1e{sig - 1 - exponent}")
    return _round_half_up(value * factor) / factor


def round_money(value: Optional[float]) -> float:
    if value is None or not math.isfinite(value):
        return 0.0
    return _round_half_up(value * 100) / 100


def timestamp_iso(value: Any) -> Optional[str]:
    """OKX tick time in epoch milliseconds to a UTC ISO-8601 string with milliseconds."""
    ms = _timestamp_ms(value)
    if ms is None or ms <= 0 or ms > MAX_TIMESTAMP_MS:
        return None
    seconds, millis = divmod(ms, 1000)
    try:
        moment = datetime.fromtimestamp(seconds, tz=timezone.utc)
    except (OverflowError, OSError, ValueError):
        return None
    return moment.strftime("%Y-%m-%dT%H:%M:%S") + f".{millis:03d}Z"


def base_currency(instrument_id: Optional[str]) -> Optional[str]:
    if not instrument_id or "-" not in instrument_id:
        return None
    base, quote = instrument_id.split("-", 1)[0].strip(), instrument_id.rsplit("-", 1)[1].strip()
    if not base or not quote:
        return None
    return base


def quote_currency(instrument_id: Optional[str]) -> Optional[str]:
    if not instrument_id or "-" not in instrument_id:
        return None
    base, quote = instrument_id.split("-", 1)[0].strip(), instrument_id.rsplit("-", 1)[1].strip()
    if not base or not quote:
        return None
    return quote


def okx_trade_url(instrument_id: Optional[str]) -> Optional[str]:
    if not instrument_id:
        return None
    return f"{TRADE_SPOT_BASE}/{quote(instrument_id.lower(), safe='-')}"


def _row_fields(row: Dict[str, Any]) -> Dict[str, Any]:
    instrument_id = _text(row.get("instrument_id"))
    last = _number(row.get("last"))
    bid = _number(row.get("bid"))
    ask = _number(row.get("ask"))
    open_24h = _number(row.get("open_24h"))
    has_bid_ask = bid is not None and ask is not None and bid > 0 and ask > 0
    spread = round_sig(ask - bid, 10) if has_bid_ask else None
    change = None
    if last is not None and open_24h is not None and open_24h != 0:
        change = round_sig((last - open_24h) / open_24h * 100.0, 6)
    quote = quote_currency(instrument_id)
    return {
        "base_currency": base_currency(instrument_id),
        "quote_currency": quote,
        "okx_trade_url": okx_trade_url(instrument_id),
        "last_price": _json_number(last),
        "bid_price": _json_number(bid),
        "ask_price": _json_number(ask),
        "spread": _json_number(spread),
        "change_24h_pct": _json_number(change),
        "has_bid_ask": has_bid_ask,
        "is_usdt_pair": quote == "USDT",
        "timestamp_iso": timestamp_iso(row.get("timestamp")),
    }


def run_stats(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    bases = {
        value
        for value in (
            row.get("base_currency")
            if isinstance(row.get("base_currency"), str) and row.get("base_currency")
            else base_currency(_text(row.get("instrument_id")))
            for row in rows
        )
        if value
    }
    quotes = {
        value
        for value in (
            row.get("quote_currency")
            if isinstance(row.get("quote_currency"), str) and row.get("quote_currency")
            else quote_currency(_text(row.get("instrument_id")))
            for row in rows
        )
        if value
    }
    volumes = [v for v in (_number(row.get("quote_volume_24h")) for row in rows) if v is not None]
    return {
        "records_returned": len(rows),
        "unique_base_currencies": len(bases),
        "unique_quote_currencies": len(quotes),
        "usdt_pair_count": sum(1 for row in rows if row.get("is_usdt_pair") is True),
        "bid_ask_count": sum(1 for row in rows if row.get("has_bid_ask") is True),
        "total_quote_volume_24h": _json_number(round_money(sum(volumes))) if volumes else 0,
    }


def normalize_rows(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Keep every Actor field and add derived ticker fields plus run totals."""
    normalized: List[Dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        normalized.append({**row, **_row_fields(row)})
    stats = run_stats(normalized)
    return [{**row, **stats} for row in normalized]


def normalize_row(row: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    rows = normalize_rows([row])
    return rows[0] if rows else None


def _csv_cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (list, tuple)):
        if any(isinstance(item, (dict, list, tuple)) for item in value):
            return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        return "; ".join(_csv_cell(item) for item in value if item is not None)
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def write_csv(rows: List[Dict[str, Any]], path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(CSV_COLUMNS)
        for row in rows:
            writer.writerow([_csv_cell(row.get(column)) for column in CSV_COLUMNS])


def fetch(
    actor_input: Dict[str, Any],
    token: str,
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
) -> List[Dict[str, Any]]:
    url = build_run_url(
        max_charge_usd=max_charge_usd,
        timeout_secs=timeout_secs,
        memory_mb=memory_mb,
    )
    body = json.dumps(actor_input).encode("utf-8")
    request = Request(
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "starter-okx-market-data-scraper/1.0",
            "X-IE-Probe": "1",
        },
    )
    try:
        with urlopen(request, timeout=900) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"Apify API returned HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not reach the Apify API: {exc.reason}") from exc
    if not isinstance(payload, list):
        raise RuntimeError(f"Unexpected response from the Apify API: {str(payload)[:500]}")
    return payload


def summarize(rows: List[Dict[str, Any]]) -> str:
    if not rows:
        return "0 OKX ticker records returned"
    stats = run_stats(rows)
    return (
        f"{stats['records_returned']} OKX ticker record(s), "
        f"{stats['unique_base_currencies']} base currency(ies), "
        f"{stats['usdt_pair_count']} USDT pair(s)"
    )


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch OKX spot tickers with the OKX Market Data Scraper Apify Actor.",
        epilog=f"Actor page: {PRODUCT_URL}",
    )
    parser.add_argument(
        "--query",
        default=DEFAULT_QUERY,
        help='Case-insensitive substring of the OKX instrument id such as BTC or BTC-USDT (default "BTC-USDT")',
    )
    parser.add_argument(
        "--max-results",
        type=int,
        default=DEFAULT_MAX_RESULTS,
        help="Maximum ticker rows saved by the Actor, 1-1000 (default 3)",
    )
    parser.add_argument(
        "--max-charge",
        type=float,
        default=None,
        help="Apify maxTotalChargeUsd cap; defaults to the computed worst case",
    )
    parser.add_argument("--timeout", type=int, default=None, help="Apify run timeout in seconds")
    parser.add_argument(
        "--memory",
        type=int,
        default=DEFAULT_MEMORY_MB,
        help=f"Apify run memory in MB, {MIN_MEMORY_MB}-{MAX_MEMORY_MB} (default {DEFAULT_MEMORY_MB})",
    )
    parser.add_argument(
        "--token",
        default=None,
        help="Apify token (default: APIFY_TOKEN environment variable)",
    )
    parser.add_argument("--output", default=None, help="Write the full JSON rows to this file")
    parser.add_argument("--csv", dest="csv_path", default=None, help="Write a flat CSV to this file")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the request without calling Apify",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    if args.memory < MIN_MEMORY_MB or args.memory > MAX_MEMORY_MB:
        print(
            f"Input error: --memory must be between {MIN_MEMORY_MB} and {MAX_MEMORY_MB}",
            file=sys.stderr,
        )
        return 2
    payload = build_input(query=args.query, max_results=args.max_results)
    computed_cap = estimate_cap(payload, args.memory)
    cap = args.max_charge if args.max_charge is not None else computed_cap
    if not (cap > 0):
        print("Input error: --max-charge must be greater than 0", file=sys.stderr)
        return 2
    url = build_run_url(max_charge_usd=cap, timeout_secs=args.timeout, memory_mb=args.memory)
    if args.dry_run:
        print(
            json.dumps(
                {
                    "url": url,
                    "input": payload,
                    "max_total_charge_usd": cap,
                    "estimated_max_charge_usd": computed_cap,
                    "estimated_max_rows": max_rows(payload),
                },
                indent=2,
            )
        )
        return 0
    token = args.token or os.environ.get("APIFY_TOKEN", "")
    if not token:
        print(
            f"Missing APIFY_TOKEN. Get a free token at {TOKEN_URL} and export APIFY_TOKEN.",
            file=sys.stderr,
        )
        return 2
    try:
        rows = fetch(
            payload,
            token,
            max_charge_usd=cap,
            timeout_secs=args.timeout,
            memory_mb=args.memory,
        )
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    normalized = normalize_rows(rows)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            json.dump(normalized, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
    if args.csv_path:
        write_csv(normalized, args.csv_path)
    if args.output or args.csv_path:
        print(summarize(normalized), file=sys.stderr)
        if args.output:
            print(f"JSON: {args.output}", file=sys.stderr)
        if args.csv_path:
            print(f"CSV: {args.csv_path}", file=sys.stderr)
    else:
        print(json.dumps(normalized, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
