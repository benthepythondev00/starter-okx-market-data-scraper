# OKX Market Data Scraper starter: research and verification notes

Checked on 2026-12-17 against the live Apify API, the live Actor build, the Actor source, the public OKX spot tickers endpoint, okx.com robots.txt, OKX API documentation, OKX Terms of Service and live Actor runs.

## Product facts

- Actor: `benthepythondev/okx-market-data-scraper` (id `1eDavbJc8Rl4ThXsO`), page https://apify.com/benthepythondev/okx-market-data-scraper
- Live title: "OKX Market Data Scraper - Spot Tickers"
- Actor stats from the live API on 2026-12-17 before this job's runs: 130 total runs, 1 total user, 0 users in the last 30 days, 29 of 29 public runs succeeded in the last 30 days, 0 ratings, 0 reviews, 0 bookmarks
- Default run options: build `latest`, timeout 300 seconds, memory 512 MB
- Latest build is `1.0.2` (`G7hOdQhfLRfXfXyOJ`), finished 2026-11-25T00:46:48.659Z, SUCCEEDED
- Input schema: `query` (string, default and prefill `BTC-USDT`) and `maxResults` (integer 1 to 1000, default 3, prefill 3); `required` is empty
- Output: one row per matching OKX spot ticker with `instrument_id`, `instrument_type`, `last`, `last_size`, `ask`, `bid`, `open_24h`, `high_24h`, `low_24h`, `volume_24h`, `quote_volume_24h`, `timestamp`, `source` and `scraped_at`
- Store markdown twin on 2026-12-17 reports "from $1.60 / 1,000 results" and 100.0% runs succeeded

### Live pricing (pay per event, per plan)

| Event | Free | Bronze | Silver | Gold | Platinum | Diamond |
| --- | --- | --- | --- | --- | --- | --- |
| `apify-actor-start` | $0.00005 | $0.000045 | $0.0000425 | $0.00004 | $0.0000375 | $0.000035 |
| `apify-default-dataset-item` | $0.002 | $0.0018 | $0.0017 | $0.0016 | $0.0015 | $0.0014 |

The Free plan price is $2.00 per 1,000 results. The Store page offer "from $1.60 / 1,000 results" is the Gold plan rate; Platinum is $0.0015 per result and Diamond is $0.0014 per result. The start event is charged once per GB of memory, minimum one event. The pricing started on 2026-07-18.

## Source behavior verified from okx-market-data-scraper/apify-actor/src/main.py

- Reads `query` and `maxResults` from input; `maxResults` clamps to 1 to 1000 with default 3.
- Sends `GET https://www.okx.com/api/v5/market/tickers?instType=SPOT` with User-Agent `benthepythondev Apify Actor/1.0 (+https://apify.com/benthepythondev)`, follows redirects, times out at 90 seconds and retries up to four attempts with linear backoff (2, 4 and 6 seconds) for non-200 responses and request errors.
- Filters rows whose `instId` contains `query` as a case-insensitive substring. A blank query is falsy in the Actor, so filtering is skipped and the first rows in OKX response order are saved.
- Emits `instrument_id` (`instId`), `instrument_type` (`instType`), `last`, `last_size` (`lastSz`), `ask` (`askPx`), `bid` (`bidPx`), `open_24h` (`open24h`), `high_24h` (`high24h`), `low_24h` (`low24h`), `volume_24h` (`vol24h`), `quote_volume_24h` (`volCcy24h`), `timestamp` (`ts`), `source` (`OKX`) and `scraped_at`.
- Slices rows to `maxResults` and pushes each row separately. When nothing matches or the upstream fetch fails after retries, it logs a warning and ends, and the wrapper saves one row `{"status": "no_results", "message": "The run finished and found no results for this input."}`.
- Does not return order-book depth, candlesticks, funding rate, open interest, instrument metadata, precision or tick size, trading status, or historical prices. It requests `instType=SPOT` only, so no margin, futures, perpetual, options or event-contract rows.
- Uses no proxy, no OKX key, no JavaScript execution and no cross-run state.

## Live sample runs (2026-12-17)

- Run `NYah0UlixP8wsyJsK`, dataset `dsMbGaMAtPJTWEoFQ`, started 2026-12-17T05:17:40.154Z, finished 2026-12-17T05:17:43.344Z, build `G7hOdQhfLRfXfXyOJ` (`1.0.2`), SUCCEEDED, 3 rows for `{"query":"BTC","maxResults":3}` with `memory=512` and `maxTotalChargeUsd=0.00605`; charged events were 1 `apify-actor-start` and 3 `apify-default-dataset-item`. Rows: `BTC-USDC` (last 45077.3, ask 45068.5, bid 45068.4), `BTC-USDT` (last 45117.7, ask 45117.8, bid 45117.7) and `SOL-BTC` (last 0.0012325, ask 0.0012338, bid 0.0012318).
- Run `zcPWiYzPpS6jfzoJR`, dataset `UT1FKEb6vcAtLItkA`, with the default input `{"query":"BTC-USDT","maxResults":3}`: 1 row (`BTC-USDT`), SUCCEEDED, 1 start event and 1 result event.
- Run `W792o2YJrwCNGlRE4`, dataset `qUhPugJgnTGkj1fqi`, with `{"query":"ZZZ-NOPE-NOTHING","maxResults":3}`: SUCCEEDED, one `no_results` status row.
- Blank-query run with `{"query":"  ","maxResults":3}`: 3 rows (`PEOPLE-EUR`, `XASTS-USDT`, `BOME-USDC`), confirming that a blank query sent directly to the Actor turns off filtering.

## Live upstream probes (2026-12-17)

- `https://www.okx.com/api/v5/market/tickers?instType=SPOT` answered HTTP 200 with `code: "0"` and 1,255 spot ticker rows (393,654 bytes).
- Quote currencies in the live response: USDT 496, USDC 315, EUR 271, TRY 135, BRL 11, AUD 8, AED 6, BTC 3, PLN 3, SGD 3, ETH 2, USD 1, and one more.
- Every live `instId` has exactly one hyphen. Query `BTC` matched 11 instruments (`BTC-USDC`, `BTC-USDT`, `SOL-BTC`, `BTC-PLN`, `BTC-EUR`, `BTC-AUD`, `ETH-BTC`, `OKB-BTC`, and more), while `BTC-USDT` matched exactly 1.
- 9 of 1,255 tickers had an empty `askPx`, `bidPx` or both on 2026-12-17 (`AUDM-AUD`, `XCSCO-USDC`, `MMT-EUR`, `TEST002-USDC`, `TEST002-USDT`, `TRUMP-BRL`, `TEST14-USDT`, `TEST14-USDC`, `XTESTA-USDT`), and no ticker had ask below bid.
- `https://www.okx.com/docs-v5/en/` answered HTTP 200. The docs describe GET `/api/v5/market/tickers` as "Retrieve the latest price snapshot, best bid/ask price, and trading volume in the last 24 hours", rate limit "20 requests per 2 seconds", rule "IP", and define `volCcy24h` for SPOT as quantity in quote currency and `vol24h` as quantity in base currency.
- `https://www.okx.com/robots.txt` answered HTTP 200, `User-agent: *` with `Allow: /api/*?` and disallow rules on account and private paths.
- `https://www.okx.com/en-us/help/terms-of-service` and `https://www.okx.com/en-eu/help/terms-of-service` answered HTTP 200. Section 8.1 grants a limited license for uses permitted by OKX, and section 9.4 says: "You may not use the OKX Platform or the Services for any commercial purpose unless otherwise explicitly authorized by OKX."
- `https://www.okx.com/trade-spot/btc-usdt` and `https://www.okx.com/trade-spot/BOGUS-USDT` both answer 302 to the locale-prefixed trade page and then HTTP 200, so the derived `okx_trade_url` is a navigation link to the spot page, not proof of an active instrument.

## Adjacent and competing Store listings (Apify Store API, 2026-12-17)

The Store search for `okx` returned 25 listings on the first page; market-data and OKX ticker listings have small user counts and mostly no written reviews. Adoption is modest across the niche, so discovery and first-run clarity are the main gaps. Our Actor had 0 monthly users, 130 total runs and 0 ratings while 29 of 29 public runs succeeded in the last 30 days.

| Actor | Monthly users | Total users | Rating | Price | Notes |
| --- | --- | --- | --- | --- | --- |
| https://apify.com/publicmoney/okx-scraper | 0 | 4 | 5.00 from 1 rating, no written review | from $1.00 / 1,000 records ($0.002 finance-item Free, $0.001 Gold, $0.00005 start) | OKX API Scraper; per requested instrument with bid/ask sizes, base and quote volume, exchange timestamp; verified seller |
| https://apify.com/b2b_lead_generation/okx-market-data-scraper | 1 | 2 | 0 | from $2.99 / 1,000 results ($0.00599 Free, $0.00299 Gold) | Okx Market Data Scraper; tickers and order book, pick instrument IDs, item limits |
| https://apify.com/parseforge/okx-spot-prices-scraper | 0 | 3 | 0 | from $30.00 / 1,000 results ($0.04 result-item Free, $0.03 Gold) | OKX spot trading pairs with last price, 24h volumes and change; filter by quote and sort by volume or price |
| https://apify.com/zaiqltd/crypto-prices | 1 | 2 | 0 | from $0.08 / 1,000 crypto prices ($0.0001 price Free, $0.00008 Gold, $0.00005 start) | Crypto Prices; multi-exchange CoinGecko, Coinbase, Kraken, OKX, Bybit and GeckoTerminal |
| https://apify.com/benthepythondev/okx-tickers-public-scraper | 0 | 1 | 0 | $0.0025 per result ($0.00005 start) | Same publisher; OKX tickers with ts, last, askpx, asksz, bidpx, bidsz |
| https://apify.com/benthepythondev/okx-instruments-scraper | 1 | 2 | 0 | $0.0025 per result ($0.00005 start) | Same publisher; OKX instrument records |
| https://apify.com/benthepythondev/okx-market-data-scraper (this Actor) | 0 | 1 | 0 | from $1.60 / 1,000 results ($2.00 per 1,000 on Free, $0.0016 Gold) | Spot tickers with bid/ask, 24h OHLC and volumes; free Python and Node.js CLI in this starter |

The adjacent category shows OKX spot tickers at $0.001 to $0.006 per record on Free plans, with one listing at $0.04 per record. This Actor is mid-priced, has no reviews yet, and the starter's difference is a runnable Python and Node.js CLI with a `--dry-run` preview, a computed worst-case charge cap, currency split, numeric price and spread copies, 24-hour percentage change, ISO timestamp, trade-page URL, USDT and bid/ask availability flags, run totals, and preservation of every Actor field. The Actor returns no bid/ask sizes even though the upstream ticker payload carries `askSz` and `bidSz`; this starter documents that gap honestly rather than changing the Actor's output.

## Voice of the customer and market context

- No written reviews or ratings exist on this Actor on 2026-12-17: `https://apify.com/api/actor-text-reviews?actorId=1eDavbJc8Rl4ThXsO` returned `{"json":{"textReviews":[]}}`.
- The closest competing OKX listing with a rating (publicmoney/okx-scraper, 5 stars, 1 rating) has no written review text on its reviews page; `https://apify.com/api/actor-text-reviews?actorId=iU06nh7c1OI3S3B3H` returned empty `textReviews`.
- Adjacent crypto data review verified through the public Apify actor-text-reviews response on 2026-12-17: "API integration was silky smooth." by brawny_trend, 5 stars, 2026-08-15, on the CoinMarketCap Scraper reviews page https://apify.com/shahidirfan/coinmarketcap-scraper/reviews (actor id 2RPObsTL0dTOCCYai). Other compared crypto listings returned empty textReviews arrays or unrelated short comments.
- Apify buyer preferences recorded in the engine playbook: buyers value clean data, per-run spending caps and easy API or n8n use, and dislike costs that climb at scale and runs without a cost estimate (https://www.trustpilot.com/review/apify.com?page=3 was cited in the playbook; direct probes from this host answered HTTP 403 on 2026-12-17). Exact category revenue and conversion rates are not public, so this research makes no revenue claim.
- The Actor's own cost is clear before the first run through `--dry-run`, and the starter caps the worst case at `$0.00005 + maxResults * $0.002` on the Free plan. A query such as `ZZZ-NOPE-NOTHING` still saves one `no_results` row and charges one result event, which the README documents.

## Data rights and attribution

- The Actor requests the documented public OKX market data API without signing in, bypassing access controls or using an OKX key. It does not copy competitor code, branding or listing text.
- [OKX API Documentation V5](https://www.okx.com/docs-v5/en/) documents GET `/api/v5/market/tickers` with a 20 requests per 2 seconds IP rate limit and SPOT/MARGIN volume units. The Actor makes one request per run, well inside the limit.
- [okx.com robots.txt](https://www.okx.com/robots.txt) allows `/api/` query URLs and disallows private account paths; the starter relies on the documented public API rather than crawling site pages.
- [OKX Terms of Service](https://www.okx.com/en-us/help/terms-of-service) section 9.4 restricts commercial use without explicit OKX authorization. The starter tells users to review current OKX terms and market data terms before building a commercial product or redistributing exports.
- Every row preserves `source`, `scraped_at` and `timestamp`. The starter links only to Apify pages, Apify API documentation and OKX pages.
- The Actor package metadata paths in `.actor/actor.json` were changed from `./Dockerfile` and `./README.md` to `../Dockerfile` and `../README.md` so apify-cli accepts the package layout. No Actor source behavior, Store title, description, README or pricing was changed by this starter job.

## Why a starter for this Actor

- No public starter repository existed for this Actor: `gh api repos/benthepythondev00/starter-okx-market-data-scraper` returned 404 on 2026-12-17, and no okx starter directory existed under `_marketing/ecosystem/`.
- The Actor had 0 monthly users and 1 total user while 29 of 29 public runs succeeded in the last 30 days. The gap is discovery and a clear first run rather than reliability.
- The default input (`BTC-USDT`) matches one pair, so the README's sample uses `query: "BTC"` to show three real rows from run `NYah0UlixP8wsyJsK`. The starter makes the substring semantics, upstream order, blank-query behavior, `no_results` status row and partial bid/ask rows explicit, shows a dry-run cost cap before spending, and records run provenance.
- The Actor README documents its core fields, but the starter adds currency split, numeric prices, spread, 24-hour percentage change, ISO timestamp, trade-page URL, USDT flag, bid/ask availability flag and run totals so joins and dashboards need less glue code.

## What the starter adds beyond the raw Actor

| Field | Rule |
| --- | --- |
| `base_currency` | Text before the first `-` in `instrument_id`, else null |
| `quote_currency` | Text after the last `-` in `instrument_id`, else null |
| `okx_trade_url` | `https://www.okx.com/trade-spot/<lowercase instrument_id>` when an id exists, else null |
| `last_price` | Numeric value of `last`, else null |
| `bid_price` | Numeric value of `bid`, else null |
| `ask_price` | Numeric value of `ask`, else null |
| `spread` | `ask_price - bid_price` rounded to 10 significant digits when both are positive numbers, else null |
| `change_24h_pct` | `(last_price - open_24h) / open_24h * 100` rounded to 6 significant digits when both parse and open is non-zero, else null |
| `has_bid_ask` | True when both `bid_price` and `ask_price` are positive numbers |
| `is_usdt_pair` | True when `quote_currency` is `USDT` |
| `timestamp_iso` | `timestamp` epoch milliseconds to UTC ISO-8601 with milliseconds, else null |
| `records_returned` | Number of ticker rows in the run |
| `unique_base_currencies` | Distinct non-empty base currencies |
| `unique_quote_currencies` | Distinct non-empty quote currencies |
| `usdt_pair_count` | Rows whose `is_usdt_pair` is true |
| `bid_ask_count` | Rows whose `has_bid_ask` is true |
| `total_quote_volume_24h` | Sum of numeric `quote_volume_24h` rounded to 2 decimals, 0 when none parse |

The CLIs validate and clamp `--max-results` to 1 to 1000, collapse query whitespace and fall back to `BTC-USDT` on blank input, validate memory between 512 and 1024 MB, compute the Free-plan worst-case `maxTotalChargeUsd` from `maxResults` and memory, support JSON and CSV output and print the exact request with `--dry-run` without reading `APIFY_TOKEN`.

## Verified commands

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
python3 python/okx_market_data_cli.py --query BTC --max-results 20 --dry-run
node node/okx_market_data_cli.mjs --query BTC --max-results 20 --dry-run
```

## Sources

- https://apify.com/benthepythondev/okx-market-data-scraper
- https://api.apify.com/v2/acts/1eDavbJc8Rl4ThXsO
- https://apify.com/benthepythondev/okx-market-data-scraper.md
- https://apify.com/benthepythondev/okx-market-data-scraper/api/openapi
- https://www.okx.com/api/v5/market/tickers?instType=SPOT
- https://www.okx.com/docs-v5/en/
- https://www.okx.com/robots.txt
- https://www.okx.com/en-us/help/terms-of-service
- https://www.okx.com/trade-spot/btc-usdt
- https://apify.com/publicmoney/okx-scraper
- https://apify.com/b2b_lead_generation/okx-market-data-scraper
- https://apify.com/parseforge/okx-spot-prices-scraper
- https://apify.com/zaiqltd/crypto-prices
- https://apify.com/benthepythondev/okx-tickers-public-scraper
- https://apify.com/benthepythondev/okx-instruments-scraper
- https://apify.com/benthepythondev/okx-instruments-public-scraper
- https://apify.com/benthepythondev/coingecko-crypto-intelligence
- https://apify.com/benthepythondev/crypto-intelligence
- https://apify.com/shahidirfan/coinmarketcap-scraper/reviews
