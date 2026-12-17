# OKX Market Data Scraper Starter: Python and Node.js CLI for OKX Spot Tickers

Fetch OKX spot tickers with the [OKX Market Data Scraper Apify Actor](https://apify.com/benthepythondev/okx-market-data-scraper) in one terminal command. Each row returns `instrument_id`, `instrument_type`, `last`, `last_size`, `ask`, `bid`, `open_24h`, `high_24h`, `low_24h`, `volume_24h`, `quote_volume_24h`, `timestamp`, `source` and `scraped_at`, plus starter fields `base_currency`, `quote_currency`, `okx_trade_url`, `last_price`, `bid_price`, `ask_price`, `spread`, `change_24h_pct`, `has_bid_ask`, `is_usdt_pair`, `timestamp_iso` and run totals. Python 3.9+ and Node.js 18+ clients share the same flags and have no third-party dependencies. You need only a free Apify API token. OKX's public tickers endpoint needs no account, API key or passphrase.

The default input is `{"query": "BTC-USDT", "maxResults": 3}`. `query` is a case-insensitive substring of the OKX instrument id, so `BTC-USDT` matches one pair while `BTC` matched 11 spot pairs in the live catalog on December 17, 2026. On that date the Actor's default public feed returned 1,255 spot tickers, and a live run with `{"query": "BTC", "maxResults": 3}` returned `BTC-USDC`, `BTC-USDT` and `SOL-BTC` in upstream order (run `NYah0UlixP8wsyJsK`, dataset `dsMbGaMAtPJTWEoFQ`).

Last verified: December 17, 2026 against live Actor `1eDavbJc8Rl4ThXsO`, build `1.0.2` (`G7hOdQhfLRfXfXyOJ`), sample run `NYah0UlixP8wsyJsK` (3 rows), default run `zcPWiYzPpS6jfzoJR` (1 row) and no-match run `W792o2YJrwCNGlRE4` (one status row).

## Quick start

1. Create a free Apify account and copy an API token from [Apify Console - API and Integrations](https://console.apify.com/settings/integrations). The Free plan includes $5 of monthly platform usage.
2. Export the token in your shell:

```bash
export APIFY_TOKEN="apify_api_..."
```

3. Fetch 3 rows matching `BTC` with Python or Node.js:

```bash
python3 python/okx_market_data_cli.py --query BTC --max-results 3
node node/okx_market_data_cli.mjs --query BTC --max-results 3
```

4. Fetch every USDT pair substring `ETH` and write JSON plus CSV:

```bash
python3 python/okx_market_data_cli.py --query ETH --max-results 20 --output tickers.json --csv tickers.csv
```

5. Preview the request and worst-case charge without calling Apify or reading a token:

```bash
node node/okx_market_data_cli.mjs --query BTC --max-results 20 --dry-run
```

Both commands print a JSON array of ticker rows. Add `--output tickers.json` to save the full rows or `--csv tickers.csv` to write a flat table.

### curl equivalent

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/benthepythondev~okx-market-data-scraper/run-sync-get-dataset-items?maxTotalChargeUsd=0.00605&memory=512" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"BTC-USDT","maxResults":3}'
```

For `maxResults=10` use `maxTotalChargeUsd=0.02005`. For `maxResults=20` use `maxTotalChargeUsd=0.04005`. For `maxResults=1000` use `maxTotalChargeUsd=2.00005`.

## What is included

| File | Purpose |
| --- | --- |
| `python/okx_market_data_cli.py` | Zero-dependency Python 3.9+ CLI for `run-sync-get-dataset-items`, with `--query`, `--max-results`, dry-run preview, computed charge cap, JSON and CSV output |
| `node/okx_market_data_cli.mjs` | Zero-dependency Node.js 18+ ESM CLI with the same flags, validation, charge cap and dry-run output |
| `examples/sample-input.json` | Ready input for the default 3 rows matching `BTC` |
| `examples/sample-output.json` | Three real rows from live Actor run `NYah0UlixP8wsyJsK` on December 17, 2026 (dataset `dsMbGaMAtPJTWEoFQ`), plus starter derived fields |
| `tests/test_starter.py` | Offline unit tests for query cleaning, max result clamping, cost caps, number and timestamp parsing, currency split, derived fields, run totals, CSV output, sample contracts and both CLIs in dry-run mode |
| `docs/starter-research.md` | Live pricing, adjacent listings, source behavior, data rights and verification notes |
| `schema/input-schema.json` | Input schema copied from the Actor package |
| `schema/dataset-schema.json` | Dataset view schema copied from the Actor package |
| `schema/output-schema.json` | Output schema copied from the Actor package |
| `schema/actor-snapshot.json` | Live Actor identity, per-plan pricing, latest build and sample run snapshot |
| `skills/okx-market-data-scraper-starter/SKILL.md` | Agent Skill for coding assistants |
| `llms.txt` | Short machine-readable map for coding agents |

## CLI options

| Option | Python | Node.js | Description |
| --- | --- | --- | --- |
| Query | `--query BTC` | `--query BTC` | Case-insensitive substring of the OKX instrument id. Whitespace is collapsed and a blank value falls back to `BTC-USDT`. Default `BTC-USDT`. |
| Max results | `--max-results 3` | `--max-results 3` | Maximum rows for the query, 1 to 1000. Schema and CLI default 3. |
| Spending cap | `--max-charge 0.01` | `--max-charge 0.01` | Sent as Apify `maxTotalChargeUsd`. Default: computed worst case from `maxResults` and memory. |
| Timeout | `--timeout 300` | `--timeout 300` | Apify run timeout in seconds. |
| Memory | `--memory 512` | `--memory 512` | Apify run memory in MB, 512 to 1024 (default 512, keeps `apify-actor-start` at one event). |
| Token | `--token ...` | `--token ...` | Apify token. Default: `APIFY_TOKEN` environment variable. |
| JSON file | `--output tickers.json` | `--output tickers.json` | Write full rows to a file. |
| CSV file | `--csv tickers.csv` | `--csv tickers.csv` | Write the flat ticker table. |
| Dry run | `--dry-run` | `--dry-run` | Print the exact request, input and charge cap without calling Apify. |

Examples:

```bash
# Preview the request and spending cap before running
python3 python/okx_market_data_cli.py --dry-run

# Search pairs whose instrument id contains ETH and write JSON plus CSV
node node/okx_market_data_cli.mjs --query ETH --max-results 20 --output tickers.json --csv tickers.csv

# Cap an explicit run at 20 rows and a $0.03 ceiling
python3 python/okx_market_data_cli.py --query SOL --max-results 20 --max-charge 0.03

# An exact pair such as BTC-USDT returns one row when listed
python3 python/okx_market_data_cli.py --query BTC-USDT --max-results 5
```

The starter clamps `--max-results` to 1 to 1000, normalizes blank queries to `BTC-USDT` and validates memory between 512 and 1024 MB. `--dry-run` never reads `APIFY_TOKEN`.

## Output and derived fields

Every row keeps the Actor fields:

| Field | Meaning |
| --- | --- |
| `instrument_id` | OKX instrument id such as `BTC-USDT`, `BTC-USDC` or `SOL-BTC`. |
| `instrument_type` | OKX instrument type, `SPOT` for every row from this Actor. |
| `last` | Last traded price as a string, in the quote currency. |
| `last_size` | Size of the last trade as a string. |
| `ask` | Best ask price as a string; empty when OKX has no ask, which happens on a few inactive or test instruments. |
| `bid` | Best bid price as a string; empty when OKX has no bid. |
| `open_24h` | Open price 24 hours ago as a string. |
| `high_24h` | Highest price over 24 hours as a string. |
| `low_24h` | Lowest price over 24 hours as a string. |
| `volume_24h` | 24-hour volume in base currency as a string (OKX `vol24h`). |
| `quote_volume_24h` | 24-hour volume in quote currency as a string (OKX `volCcy24h`). |
| `timestamp` | OKX tick timestamp in epoch milliseconds as a string. |
| `source` | Constant `OKX`. |
| `scraped_at` | UTC ISO-8601 time when the Actor saved the row. |

The starter preserves every Actor field and adds derived fields that make joins, sorting and dashboard loads easier:

| Field | Meaning |
| --- | --- |
| `base_currency` | Text before the first `-` in `instrument_id`, else `null`. |
| `quote_currency` | Text after the last `-` in `instrument_id`, else `null`. |
| `okx_trade_url` | `https://www.okx.com/trade-spot/<lowercase instrument id>` when an id exists, else `null`. |
| `last_price` | Numeric value of `last`, else `null`. |
| `bid_price` | Numeric value of `bid`, else `null`. |
| `ask_price` | Numeric value of `ask`, else `null`. |
| `spread` | `ask_price - bid_price` rounded to 10 significant digits when both are positive, else `null`. |
| `change_24h_pct` | `(last_price - open_24h) / open_24h * 100` rounded to 6 significant digits when both parse and open is non-zero, else `null`. |
| `has_bid_ask` | `true` when both `bid_price` and `ask_price` are positive numbers. |
| `is_usdt_pair` | `true` when `quote_currency` is `USDT`. |
| `timestamp_iso` | `timestamp` as UTC ISO-8601 with milliseconds, for example `2026-12-17T05:17:42.261Z`, else `null`. |
| `records_returned` | Number of ticker rows in the run. |
| `unique_base_currencies` | Distinct non-empty `base_currency` values in the run. |
| `unique_quote_currencies` | Distinct non-empty `quote_currency` values in the run. |
| `usdt_pair_count` | Rows whose `is_usdt_pair` is `true`. |
| `bid_ask_count` | Rows whose `has_bid_ask` is `true`. |
| `total_quote_volume_24h` | Sum of numeric `quote_volume_24h` values rounded to 2 decimals, `0` when none parse. |

In CSV files, booleans are written as `true` or `false`, integer-valued floats are written without a decimal point and non-integer floats keep their JSON number form. Values that are `null` or missing become empty cells.

## Behavior, coverage and limits

On each run the Actor sends one HTTPS `GET` to `https://www.okx.com/api/v5/market/tickers?instType=SPOT`. OKX documents this public endpoint as the latest price snapshot with best bid and ask and 24-hour volume, with a rate limit of 20 requests per 2 seconds per IP. The Actor retries a failed request up to four attempts with linear backoff (2, 4 and 6 seconds), follows redirects, times out at 90 seconds per request and sends the User-Agent `benthepythondev Apify Actor/1.0 (+https://apify.com/benthepythondev)`.

It then filters rows where `instId` contains the query as a case-insensitive substring. Matching is plain substring matching, not fuzzy search: `BTC` also matches `SOL-BTC`, `ETH-BTC` and `OKB-BTC` because those instrument ids contain `BTC`. Results stay in OKX response order rather than relevance or volume order. `maxResults` limits total saved rows for the query, 1 to 1000, default 3.

An input with an explicit blank `query` skips filtering entirely because the Actor treats a blank string as missing, so a live run with `{"query": "  ", "maxResults": 3}` returned the first three OKX spot tickers (`PEOPLE-EUR`, `XASTS-USDT`, `BOME-USDC` on December 17, 2026). The CLI avoids that trap by collapsing blank input to `BTC-USDT`. When the Actor finds no matching ticker it saves one row `{"status": "no_results", "message": "The run finished and found no results for this input."}` instead of failing, and that row is still a dataset item. Check for `status` before treating the output as ticker rows.

The Actor returns a flat row per instrument and does not include order-book depth, candlesticks, funding rates, open interest, instrument metadata, base precision or tick size, trading status, or historical prices. It does not query margin, futures, perpetual, options or event-contract instruments because it requests `instType=SPOT`. It has no cross-run state and does not deduplicate across runs.

## Cost formula

The Actor uses pay-per-event pricing with no monthly fee:

| Event | Free | Bronze | Silver | Gold | Platinum | Diamond |
| --- | --- | --- | --- | --- | --- | --- |
| `apify-actor-start` | $0.00005 | $0.000045 | $0.0000425 | $0.00004 | $0.0000375 | $0.000035 |
| `apify-default-dataset-item` | $0.002 | $0.0018 | $0.0017 | $0.0016 | $0.0015 | $0.0014 |

The Free plan price is $2.00 per 1,000 results. The Store page lists "from $1.60 / 1,000 results", which is the Gold plan rate; Platinum is $0.0015 and Diamond is $0.0014 per result. The start event is charged once per GB of memory, minimum one event. The starter requests `memory=512`, so the start event is charged once.

The starter sends `maxTotalChargeUsd` equal to `ceil(memory / 1024) * $0.00005 + maxResults * $0.002` on the Free plan. Default input caps at `$0.00605`; `maxResults=20` caps at `$0.04005`; `maxResults=1000` caps at `$2.00005`. The cap is a ceiling, not a fixed charge: Apify charges only for rows the Actor actually saves. A run that matched fewer rows than `maxResults` is charged for the rows it saved. Use `--dry-run` to inspect the exact request and cap before running, and `--max-charge` to set your own lower ceiling.

## What the Actor does, and what it does not do

The Actor validates the input, downloads the full OKX spot ticker snapshot, filters by instrument id substring, maps each OKX field to a flat record and saves up to `maxResults` rows with `source` and `scraped_at`. It takes one query string per run.

It does not read account data, place orders, sign requests, use OKX API keys, query futures or options, compute indicators, write a database or schedule itself. It does not bypass OKX rate limits; a single run makes one request. If you need many instruments on a schedule, keep one query per run or widen `query` and raise `maxResults`, and respect OKX's rate limit.

## Data rights and attribution

OKX publishes the public market data API at `https://www.okx.com/api/v5/market/tickers` with documentation at [OKX API Documentation V5](https://www.okx.com/docs-v5/en/). The endpoint answers without an OKX account, API key or passphrase. OKX's [robots.txt](https://www.okx.com/robots.txt) allows `/api/` query URLs and disallows many account and private paths. OKX's [Terms of Service](https://www.okx.com/en-us/help/terms-of-service) grant a limited license for permitted uses and state in section 9.4 that you may not use the platform or services for a commercial purpose unless explicitly authorized by OKX. Market data may also carry OKX-specific terms. Review current OKX terms and confirm your intended use before building a commercial product or redistributing exports. This starter is an independent MIT-licensed project and is not affiliated with or endorsed by OKX or Apify.

OKX is a trademark of its owner. This project uses the name only to describe the data source and the Actor that reads it.

## Who is this for?

Traders and analysts checking spot prices, bid/ask spreads and 24-hour moves across OKX pairs; developers building a price dashboard, alert or spreadsheet export; data engineers who want a scheduled snapshot without writing an OKX API client; and coding agents that need a tested Apify run-sync example with a computed charge cap.

## FAQ

### What is the OKX Market Data Scraper API?

It is an Apify Actor that returns OKX spot ticker snapshots as flat JSON rows. Each row contains `instrument_id`, `instrument_type`, `last`, `last_size`, `ask`, `bid`, `open_24h`, `high_24h`, `low_24h`, `volume_24h`, `quote_volume_24h`, `timestamp`, `source` and `scraped_at`. You call it with a free Apify API token; OKX's public endpoint needs no key.

### What does the default input return?

The default input `{"query": "BTC-USDT", "maxResults": 3}` filters to instruments whose id contains `BTC-USDT`. On December 17, 2026 only the exact `BTC-USDT` pair matched, so a live run returned one row. With `{"query": "BTC", "maxResults": 3}` the same Actor returned `BTC-USDC`, `BTC-USDT` and `SOL-BTC`. The public catalog held 1,255 spot tickers and 11 matched `BTC` on that date.

### Does `query` match only one field?

It matches only `instId` (the Actor field `instrument_id`) as a case-insensitive substring. It does not search base or quote currency fields separately, and it does not do fuzzy matching or relevance ranking. A query that is blank after trimming turns off filtering and returns OKX's first rows in response order.

### Does the Actor need an OKX API key?

No. It calls the public `https://www.okx.com/api/v5/market/tickers?instType=SPOT` endpoint without keys, signatures or passphrases. You need only a free Apify token.

### How much does a run cost?

On the Apify Free plan, `$0.00005` for the Actor Start event plus `$0.002` per result row ($2.00 per 1,000 results), with one start event per GB of memory. The starter requests `memory=512`, so the start event is charged once. Default input caps at `$0.00605`; `maxResults=20` caps at `$0.04005`; `maxResults=1000` caps at `$2.00005`. The Store page shows "from $1.60 / 1,000 results" on the Gold plan. Preview the request with `--dry-run` before running.

### Can I export the rows to CSV?

Yes. Add `--csv tickers.csv`. The CSV columns are `instrument_id, instrument_type, last, last_size, ask, bid, open_24h, high_24h, low_24h, volume_24h, quote_volume_24h, timestamp, source, scraped_at, base_currency, quote_currency, okx_trade_url, last_price, bid_price, ask_price, spread, change_24h_pct, has_bid_ask, is_usdt_pair, timestamp_iso, records_returned, unique_base_currencies, unique_quote_currencies, usdt_pair_count, bid_ask_count, total_quote_volume_24h`.

### What happens when nothing matches?

A live run with `{"query": "ZZZ-NOPE-NOTHING", "maxResults": 3}` ended SUCCEEDED and saved one row `{"status": "no_results", "message": "The run finished and found no results for this input."}`. The row is a dataset item, so check for `status` before treating rows as tickers.

### Can I run it on a schedule?

Yes. Save an Apify Task with `query` and `maxResults`, attach an Apify Schedule, or call the documented Apify API endpoint from cron, n8n, Make, Zapier or your own service. The Actor takes one query per run. For many pairs, run one task per query or use a wider substring.

### Do `ask` and `bid` ever come back empty?

Yes. On December 17, 2026, 9 of the 1,255 spot tickers had an empty `askPx`, `bidPx` or both, including some `TEST` instruments and inactive pairs. The Actor keeps the string as returned, the starter sets `has_bid_ask` to `false` for those rows and `spread` stays `null`. It never invents a quote.

### Is this an official product of OKX or Apify?

No. This is an independent MIT-licensed starter and an independent Apify Actor that reads OKX's public market data API. It is not affiliated with or endorsed by OKX or Apify. Review OKX's terms before commercial use or redistribution.

## Attribution and data source

- Apify Actor: [OKX Market Data Scraper - Spot Tickers](https://apify.com/benthepythondev/okx-market-data-scraper)
- Upstream endpoint: [OKX public spot tickers](https://www.okx.com/api/v5/market/tickers?instType=SPOT)
- Upstream documentation: [OKX API Documentation V5](https://www.okx.com/docs-v5/en/)
- Crawl rules checked: [okx.com robots.txt](https://www.okx.com/robots.txt)
- Platform terms: [OKX Terms of Service](https://www.okx.com/en-us/help/terms-of-service)
- Independent MIT-licensed starter, not an official OKX or Apify product.

## Related links

- [OKX Market Data Scraper on Apify Store](https://apify.com/benthepythondev/okx-market-data-scraper)
- [Actor markdown twin](https://apify.com/benthepythondev/okx-market-data-scraper.md)
- [Actor OpenAPI definition](https://apify.com/benthepythondev/okx-market-data-scraper/api/openapi)
- [Apify API token and integrations](https://console.apify.com/settings/integrations)
- [Apify run-sync-get-dataset-items API](https://docs.apify.com/api/v2#/reference/actors/run-collection/run-sync-get-dataset-items)
- [Other Apify Actors by benthepythondev](https://apify.com/benthepythondev)
- [OKX Instruments Scraper](https://apify.com/benthepythondev/okx-instruments-scraper)
- [OKX Tickers Public Scraper](https://apify.com/benthepythondev/okx-tickers-public-scraper)
- [OKX Instruments Public Scraper](https://apify.com/benthepythondev/okx-instruments-public-scraper)
- [CoinGecko Crypto Intelligence](https://apify.com/benthepythondev/coingecko-crypto-intelligence)
- [Crypto Intelligence](https://apify.com/benthepythondev/crypto-intelligence)

## Development

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
```

The tests call no external API. Live checks use `APIFY_TOKEN`, and `--dry-run` never reads it. MIT licensed.
