---
name: okx-market-data-scraper-starter
description: Fetch OKX spot tickers with the OKX Market Data Scraper Apify Actor. Returns JSON rows with instrument_id, instrument_type, last, last_size, ask, bid, open_24h, high_24h, low_24h, volume_24h, quote_volume_24h, timestamp, source, scraped_at plus derived base_currency, quote_currency, okx_trade_url, last_price, bid_price, ask_price, spread, change_24h_pct, has_bid_ask, is_usdt_pair, timestamp_iso and run totals. Use for OKX spot price snapshots, spread checks, CSV exports and agent workflows in Python or Node.js. No OKX API key needed.
---

# OKX Market Data Scraper Starter

## What this skill does

This skill runs the public [OKX Market Data Scraper - Spot Tickers Apify Actor](https://apify.com/benthepythondev/okx-market-data-scraper) and returns OKX spot ticker snapshots as structured JSON. Each row carries `instrument_id`, `instrument_type`, `last`, `last_size`, `ask`, `bid`, `open_24h`, `high_24h`, `low_24h`, `volume_24h`, `quote_volume_24h`, `timestamp`, `source` and `scraped_at` plus starter fields `base_currency`, `quote_currency`, `okx_trade_url`, `last_price`, `bid_price`, `ask_price`, `spread`, `change_24h_pct`, `has_bid_ask`, `is_usdt_pair`, `timestamp_iso`, `records_returned`, `unique_base_currencies`, `unique_quote_currencies`, `usdt_pair_count`, `bid_ask_count` and `total_quote_volume_24h`. Only a free Apify token is needed. OKX's public endpoint needs no key.

Use it when a task asks for OKX spot prices, bid and ask quotes, spread checks, 24-hour change across OKX pairs, a spot ticker CSV or a starter workflow around the OKX v5 `/api/v5/market/tickers?instType=SPOT` endpoint. The Actor downloads the public spot ticker snapshot (1,255 instruments on December 17, 2026) and keeps up to `maxResults` rows whose `instrument_id` contains the query as a case-insensitive substring. It does not return order-book depth, candlesticks, funding rates, open interest or futures, perpetual, options or margin instruments.

## Setup

1. Get an Apify API token from [Apify Console](https://console.apify.com/settings/integrations) and export it as `APIFY_TOKEN`.
2. Run the bundled starter from this repository:

```bash
python3 python/okx_market_data_cli.py --query BTC --max-results 3 --output tickers.json --csv tickers.csv
```

3. Or call the Actor directly:

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~okx-market-data-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.00605&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"BTC-USDT","maxResults":3}'
```

4. Or use the Node.js client with the same flags:

```bash
node node/okx_market_data_cli.mjs --query BTC --max-results 3 --output tickers.json --csv tickers.csv
```

## Inputs

| Field | Type | Notes |
| --- | --- | --- |
| `query` | string | Case-insensitive substring of OKX `instId` only. Schema default and prefill is `BTC-USDT`. The CLI collapses whitespace and treats blank input as `BTC-USDT`. A blank query sent straight to the Actor skips filtering. |
| `maxResults` | integer | Maximum rows for the query, 1 to 1000. Schema and CLI default 3. |

The CLI also accepts `--max-charge`, `--timeout`, `--memory` (512 to 1024), `--token`, `--output`, `--csv` and `--dry-run`.

## Output fields

| Field | Meaning |
| --- | --- |
| `instrument_id` | OKX instrument id such as `BTC-USDT`, `BTC-USDC` or `SOL-BTC`. |
| `instrument_type` | `SPOT` for every row from this Actor. |
| `last` | Last traded price string in quote currency. |
| `last_size` | Last trade size string. |
| `ask` | Best ask price string, or empty or null when OKX reports none. |
| `bid` | Best bid price string, or empty or null when OKX reports none. |
| `open_24h` | Open price 24 hours ago string. |
| `high_24h` | Highest price over 24 hours string. |
| `low_24h` | Lowest price over 24 hours string. |
| `volume_24h` | 24-hour volume in base currency string (OKX `vol24h`). |
| `quote_volume_24h` | 24-hour volume in quote currency string (OKX `volCcy24h`). |
| `timestamp` | OKX tick timestamp in epoch milliseconds string. |
| `source` | Constant `OKX`. |
| `scraped_at` | UTC ISO time when the Actor saved the row. |
| `base_currency` | Text before the first `-` in `instrument_id`, else `null`. |
| `quote_currency` | Text after the last `-` in `instrument_id`, else `null`. |
| `okx_trade_url` | `https://www.okx.com/trade-spot/<lowercase instrument id>`, else `null`. |
| `last_price` | Numeric `last`, else `null`. |
| `bid_price` | Numeric `bid`, else `null`. |
| `ask_price` | Numeric `ask`, else `null`. |
| `spread` | `ask_price - bid_price` rounded to 10 significant digits when both are positive, else `null`. |
| `change_24h_pct` | Percentage change from `open_24h` to `last_price` rounded to 6 significant digits, else `null`. |
| `has_bid_ask` | `true` when both bid and ask parse as positive numbers. |
| `is_usdt_pair` | `true` when `quote_currency` is `USDT`. |
| `timestamp_iso` | UTC ISO time with milliseconds from `timestamp`, else `null`. |
| `records_returned` | Number of ticker rows in the run. |
| `unique_base_currencies` | Distinct non-empty base currencies. |
| `unique_quote_currencies` | Distinct non-empty quote currencies. |
| `usdt_pair_count` | Rows quoted in `USDT`. |
| `bid_ask_count` | Rows with both bid and ask. |
| `total_quote_volume_24h` | Sum of numeric `quote_volume_24h` rounded to 2 decimals. |

## Cost rule

The Free Apify plan charges $0.002 per result ($2.00 per 1,000 results) plus a $0.00005 Actor Start event per GB of memory, minimum one event. Gold plans pay $0.0016 per result ($1.60 per 1,000 from the Store page) and $0.00004 per start event; Platinum pays $0.0015 per result and $0.0000375 per start; Diamond pays $0.0014 per result and $0.000035 per start. The starter computes `maxTotalChargeUsd` as `ceil(memory / 1024) * $0.00005 + maxResults * $0.002`, requests `memory=512` so the start event is charged once, and prints the request with `--dry-run` before spending. Default input caps at `$0.00605`; `maxResults=20` caps at `$0.04005`; `maxResults=1000` caps at `$2.00005`. Apify charges only for rows actually saved.

## Limits and data quirks

The Actor sends one HTTPS GET to `https://www.okx.com/api/v5/market/tickers?instType=SPOT` per run, which returned 1,255 spot tickers on December 17, 2026, with up to four attempts and linear backoff. OKX documents the endpoint rate limit as 20 requests per 2 seconds per IP. Matching is case-insensitive substring on `instrument_id` only, so `BTC` also matches `SOL-BTC`, `ETH-BTC` and `OKB-BTC`, and results stay in OKX response order. `maxResults` limits total rows for the single query. A blank query sent directly to the Actor turns off filtering and returns the first rows in OKX order. When nothing matches, the Actor saves one row `{"status":"no_results","message":...}` and ends SUCCEEDED, so check for `status` before parsing ticker fields. A few inactive or test instruments have an empty bid or ask; the Actor preserves that and the starter marks `has_bid_ask` false with `spread` null. Prices, sizes and volumes stay strings in the raw Actor fields; numeric starter copies are in `last_price`, `bid_price`, `ask_price` and the run total.

## Data rights

The OKX public market data API is documented at [OKX API Documentation V5](https://www.okx.com/docs-v5/en/) and answers without an OKX account or key. [okx.com robots.txt](https://www.okx.com/robots.txt) allows `/api/` query URLs. [OKX Terms of Service](https://www.okx.com/en-us/help/terms-of-service) grant a limited license and section 9.4 restricts commercial use without explicit OKX authorization. Review current OKX terms and market-data terms before building a commercial product or redistributing exports. Preserve `source`, `scraped_at` and `timestamp` when reusing rows. This is an independent MIT-licensed starter, not an official OKX or Apify product.

## Files

- `python/okx_market_data_cli.py` and `node/okx_market_data_cli.mjs`: zero-dependency CLIs with `--query`, `--max-results`, `--dry-run`, `--output` and `--csv`
- `examples/sample-input.json` and `examples/sample-output.json`: real input and three rows from live run `NYah0UlixP8wsyJsK`
- `docs/starter-research.md`: live pricing, adjacent listings, source behavior and verification notes
- `schema/`: input, dataset, output and actor snapshot JSON
- `llms.txt`: compact repository map
