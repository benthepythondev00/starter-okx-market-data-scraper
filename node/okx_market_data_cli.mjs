#!/usr/bin/env node
// Zero-dependency CLI starter for the OKX Market Data Scraper Apify Actor.
//
// Usage:
//   export APIFY_TOKEN="apify_api_..."
//   node node/okx_market_data_cli.mjs
//   node node/okx_market_data_cli.mjs --query BTC --max-results 10
//   node node/okx_market_data_cli.mjs --query BTC --max-results 20 --output tickers.json --csv tickers.csv
//   node node/okx_market_data_cli.mjs --dry-run

import { writeFileSync } from "node:fs";

const ACTOR_ID = "benthepythondev~okx-market-data-scraper";
const API_BASE = "https://api.apify.com/v2";
const PRODUCT_URL = "https://apify.com/benthepythondev/okx-market-data-scraper";
const TOKEN_URL = "https://console.apify.com/settings/integrations";
const TRADE_SPOT_BASE = "https://www.okx.com/trade-spot";
const DEFAULT_QUERY = "BTC-USDT";
const DEFAULT_MAX_RESULTS = 3;
const MAX_RESULTS_LIMIT = 1000;
const START_EVENT_USD = 0.00005;
const RESULT_EVENT_USD = 0.002;
const DEFAULT_MEMORY_MB = 512;
const MIN_MEMORY_MB = 512;
const MAX_MEMORY_MB = 1024;
const MAX_TIMESTAMP_MS = 253402300799999;

const ACTOR_FIELDS = [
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
];

const DERIVED_FIELDS = [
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
];

const CSV_COLUMNS = [...ACTOR_FIELDS, ...DERIVED_FIELDS];

function cleanQuery(value = null) {
  if (value === null || value === undefined) return DEFAULT_QUERY;
  const text = String(value).trim().split(/\s+/).filter(Boolean).join(" ");
  return text || DEFAULT_QUERY;
}

function parseIntStrict(value, fallback) {
  if (typeof value === "number" && Number.isFinite(value)) return Math.trunc(value);
  if (typeof value === "string" && /^[+-]?\d+$/.test(value.trim())) {
    return Number.parseInt(value.trim(), 10);
  }
  return fallback;
}

function buildInput(query = DEFAULT_QUERY, maxResults = DEFAULT_MAX_RESULTS) {
  const maxInt = parseIntStrict(maxResults, DEFAULT_MAX_RESULTS);
  return {
    query: cleanQuery(query),
    maxResults: Math.max(1, Math.min(MAX_RESULTS_LIMIT, maxInt)),
  };
}

function maxRows(actorInput) {
  return Math.max(0, parseIntStrict(actorInput.maxResults, 0));
}

function estimateCap(actorInput, memoryMb = DEFAULT_MEMORY_MB) {
  const rows = maxRows(actorInput);
  const startEvents = Math.max(1, Math.ceil(Number(memoryMb) / 1024));
  return Number((startEvents * START_EVENT_USD + rows * RESULT_EVENT_USD).toFixed(6));
}

function buildRunUrl(maxChargeUsd = null, timeoutSecs = null, memoryMb = null, apiBase = API_BASE) {
  const params = new URLSearchParams();
  if (maxChargeUsd !== null) params.set("maxTotalChargeUsd", Number(maxChargeUsd).toFixed(5));
  if (timeoutSecs !== null) params.set("timeout", String(Number.parseInt(timeoutSecs, 10)));
  if (memoryMb !== null) params.set("memory", String(Number.parseInt(memoryMb, 10)));
  const query = params.toString();
  return `${apiBase}/acts/${ACTOR_ID}/run-sync-get-dataset-items${query ? `?${query}` : ""}`;
}

function textValue(value) {
  if (value === null || value === undefined) return null;
  if (typeof value === "string") {
    const text = value.trim();
    return text || null;
  }
  if (typeof value === "number" && Number.isFinite(value)) return String(value);
  return null;
}

function numberValue(value) {
  if (value === null || value === undefined || typeof value === "boolean") return null;
  if (typeof value === "number") return Number.isFinite(value) ? value : null;
  if (typeof value !== "string") return null;
  const text = value.trim();
  if (!text) return null;
  const parsed = Number(text);
  return Number.isFinite(parsed) ? parsed : null;
}

function timestampMs(value) {
  if (value === null || value === undefined || typeof value === "boolean") return null;
  if (typeof value === "number") return Number.isFinite(value) ? Math.trunc(value) : null;
  if (typeof value === "string" && /^[+-]?\d+(?:\.\d+)?$/.test(value.trim())) {
    const parsed = Number(value.trim());
    return Number.isFinite(parsed) ? Math.trunc(parsed) : null;
  }
  return null;
}

function roundSig(value, sig = 10) {
  if (value === null || value === undefined || !Number.isFinite(value) || value === 0) return value;
  const exponent = Math.floor(Math.log10(Math.abs(value)));
  const factor = Number(`1e${sig - 1 - exponent}`);
  return Math.round(value * factor) / factor;
}

function roundMoney(value) {
  if (value === null || value === undefined || !Number.isFinite(value)) return 0;
  return Math.round(value * 100) / 100;
}

function timestampIso(value) {
  const ms = timestampMs(value);
  if (ms === null || ms <= 0 || ms > MAX_TIMESTAMP_MS) return null;
  const seconds = Math.trunc(ms / 1000);
  const millis = ((ms % 1000) + 1000) % 1000;
  const date = new Date(seconds * 1000);
  if (Number.isNaN(date.getTime())) return null;
  const iso = date.toISOString().slice(0, 19);
  return `${iso}.${String(millis).padStart(3, "0")}Z`;
}

function splitInstrument(instrumentId) {
  if (typeof instrumentId !== "string" || !instrumentId.includes("-")) return [null, null];
  const firstDash = instrumentId.indexOf("-");
  const lastDash = instrumentId.lastIndexOf("-");
  const base = instrumentId.slice(0, firstDash).trim();
  const quote = instrumentId.slice(lastDash + 1).trim();
  if (!base || !quote) return [null, null];
  return [base, quote];
}

function baseCurrency(instrumentId) {
  return splitInstrument(instrumentId)[0];
}

function quoteCurrency(instrumentId) {
  return splitInstrument(instrumentId)[1];
}

function encodeInstrument(value) {
  return encodeURIComponent(value).replace(
    /[!'()*]/g,
    (char) => `%${char.charCodeAt(0).toString(16).toUpperCase()}`,
  );
}

function okxTradeUrl(instrumentId) {
  if (!instrumentId) return null;
  return `${TRADE_SPOT_BASE}/${encodeInstrument(instrumentId.toLowerCase())}`;
}

function rowFields(row) {
  const instrumentId = textValue(row.instrument_id);
  const last = numberValue(row.last);
  const bid = numberValue(row.bid);
  const ask = numberValue(row.ask);
  const open24h = numberValue(row.open_24h);
  const hasBidAsk = bid !== null && ask !== null && bid > 0 && ask > 0;
  const spread = hasBidAsk ? roundSig(ask - bid, 10) : null;
  const change =
    last !== null && open24h !== null && open24h !== 0
      ? roundSig(((last - open24h) / open24h) * 100, 6)
      : null;
  const quote = quoteCurrency(instrumentId);
  return {
    base_currency: baseCurrency(instrumentId),
    quote_currency: quote,
    okx_trade_url: okxTradeUrl(instrumentId),
    last_price: last,
    bid_price: bid,
    ask_price: ask,
    spread,
    change_24h_pct: change,
    has_bid_ask: hasBidAsk,
    is_usdt_pair: quote === "USDT",
    timestamp_iso: timestampIso(row.timestamp),
  };
}

function baseOf(row) {
  return typeof row.base_currency === "string" && row.base_currency
    ? row.base_currency
    : baseCurrency(textValue(row.instrument_id));
}

function quoteOf(row) {
  return typeof row.quote_currency === "string" && row.quote_currency
    ? row.quote_currency
    : quoteCurrency(textValue(row.instrument_id));
}

function runStats(rows) {
  const bases = new Set(rows.map(baseOf).filter(Boolean));
  const quotes = new Set(rows.map(quoteOf).filter(Boolean));
  const volumes = rows
    .map((row) => numberValue(row.quote_volume_24h))
    .filter((value) => value !== null);
  return {
    records_returned: rows.length,
    unique_base_currencies: bases.size,
    unique_quote_currencies: quotes.size,
    usdt_pair_count: rows.filter((row) => row.is_usdt_pair === true).length,
    bid_ask_count: rows.filter((row) => row.has_bid_ask === true).length,
    total_quote_volume_24h: volumes.length
      ? roundMoney(volumes.reduce((sum, value) => sum + value, 0))
      : 0,
  };
}

function normalizeRows(rows) {
  const normalized = [];
  for (const row of rows) {
    if (row === null || typeof row !== "object" || Array.isArray(row)) continue;
    normalized.push({ ...row, ...rowFields(row) });
  }
  const stats = runStats(normalized);
  return normalized.map((row) => ({ ...row, ...stats }));
}

function csvCell(value) {
  if (value === null || value === undefined) return "";
  if (typeof value === "boolean") return value ? "true" : "false";
  if (Array.isArray(value)) {
    if (value.some((item) => item !== null && typeof item === "object")) {
      return JSON.stringify(value);
    }
    return value
      .filter((item) => item !== null && item !== undefined)
      .map(csvCell)
      .join("; ");
  }
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

function csvValue(text) {
  if (/[",\r\n]/.test(text)) return `"${text.replaceAll('"', '""')}"`;
  return text;
}

function writeCsv(rows, path) {
  const lines = [CSV_COLUMNS.join(",")];
  for (const row of rows) {
    lines.push(CSV_COLUMNS.map((column) => csvValue(csvCell(row[column]))).join(","));
  }
  writeFileSync(path, `${lines.join("\n")}\n`, "utf8");
}

function summarize(rows) {
  if (!rows.length) return "0 OKX ticker records returned";
  const stats = runStats(rows);
  return (
    `${stats.records_returned} OKX ticker record(s), ` +
    `${stats.unique_base_currencies} base currency(ies), ` +
    `${stats.usdt_pair_count} USDT pair(s)`
  );
}

function parseArgs(argv) {
  const args = {
    query: DEFAULT_QUERY,
    maxResults: DEFAULT_MAX_RESULTS,
    maxCharge: null,
    timeout: null,
    memory: DEFAULT_MEMORY_MB,
    token: null,
    output: null,
    csvPath: null,
    dryRun: false,
  };
  const valueFlags = new Map([
    ["--query", "query"],
    ["--max-results", "maxResults"],
    ["--max-charge", "maxCharge"],
    ["--timeout", "timeout"],
    ["--memory", "memory"],
    ["--token", "token"],
    ["--output", "output"],
    ["--csv", "csvPath"],
  ]);
  for (let i = 0; i < argv.length; i += 1) {
    const item = argv[i];
    if (item === "--dry-run") {
      args.dryRun = true;
      continue;
    }
    if (item === "--help" || item === "-h") {
      printHelp();
      process.exit(0);
    }
    if (!valueFlags.has(item)) {
      fail(`unknown option ${item}`);
    }
    const key = valueFlags.get(item);
    i += 1;
    if (i >= argv.length) fail(`${item} requires a value`);
    const raw = argv[i];
    if (["maxResults", "timeout", "memory"].includes(key)) {
      if (!/^-?\d+$/.test(raw)) fail(`${item} requires an integer`);
      args[key] = Number.parseInt(raw, 10);
    } else if (key === "maxCharge") {
      const num = Number(raw);
      if (!Number.isFinite(num)) fail(`${item} requires a number`);
      args[key] = num;
    } else {
      args[key] = raw;
    }
  }
  return args;
}

function printHelp() {
  console.log(
    [
      "Fetch OKX spot tickers with the OKX Market Data Scraper Apify Actor.",
      "",
      "Options:",
      '  --query TEXT         Case-insensitive substring of the instrument id such as BTC or BTC-USDT (default "BTC-USDT")',
      "  --max-results N      Maximum rows to return, 1-1000 (default 3)",
      "  --max-charge USD     Apify maxTotalChargeUsd cap; defaults to the computed worst case",
      "  --timeout SECS       Apify run timeout in seconds",
      "  --memory MB          Apify run memory in MB, 512-1024 (default 512)",
      "  --token TOKEN        Apify token (default: APIFY_TOKEN environment variable)",
      "  --output FILE        Write the full JSON rows to this file",
      "  --csv FILE           Write a flat CSV to this file",
      "  --dry-run            Print the request without calling Apify",
      "",
      `Actor page: ${PRODUCT_URL}`,
    ].join("\n"),
  );
}

function fail(message) {
  console.error(`Input error: ${message}`);
  process.exit(2);
}

async function fetchRows(actorInput, token, maxChargeUsd, timeoutSecs, memoryMb) {
  const url = buildRunUrl(maxChargeUsd, timeoutSecs, memoryMb);
  let response;
  try {
    response = await fetch(url, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
        "User-Agent": "starter-okx-market-data-scraper/1.0",
        "X-IE-Probe": "1",
      },
      body: JSON.stringify(actorInput),
    });
  } catch (error) {
    throw new Error(`Could not reach the Apify API: ${error.message}`);
  }
  const text = await response.text();
  if (!response.ok) {
    throw new Error(`Apify API returned HTTP ${response.status}: ${text.slice(0, 500)}`);
  }
  let payload;
  try {
    payload = JSON.parse(text);
  } catch {
    throw new Error(`Unexpected response from the Apify API: ${text.slice(0, 500)}`);
  }
  if (!Array.isArray(payload)) {
    throw new Error(`Unexpected response from the Apify API: ${text.slice(0, 500)}`);
  }
  return payload;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.memory < MIN_MEMORY_MB || args.memory > MAX_MEMORY_MB) {
    fail(`--memory must be between ${MIN_MEMORY_MB} and ${MAX_MEMORY_MB}`);
  }
  const payload = buildInput(args.query, args.maxResults);
  const computedCap = estimateCap(payload, args.memory);
  const cap = args.maxCharge !== null ? args.maxCharge : computedCap;
  if (!(cap > 0)) fail("--max-charge must be greater than 0");
  const url = buildRunUrl(cap, args.timeout, args.memory);
  if (args.dryRun) {
    console.log(
      JSON.stringify(
        {
          url,
          input: payload,
          max_total_charge_usd: cap,
          estimated_max_charge_usd: computedCap,
          estimated_max_rows: maxRows(payload),
        },
        null,
        2,
      ),
    );
    return;
  }
  const token = args.token || process.env.APIFY_TOKEN || "";
  if (!token) {
    console.error(
      `Missing APIFY_TOKEN. Get a free token at ${TOKEN_URL} and export APIFY_TOKEN.`,
    );
    process.exit(2);
  }
  let rows;
  try {
    rows = await fetchRows(payload, token, cap, args.timeout, args.memory);
  } catch (error) {
    console.error(error.message);
    process.exit(1);
  }
  const normalized = normalizeRows(rows);
  if (args.output) {
    writeFileSync(args.output, `${JSON.stringify(normalized, null, 2)}\n`, "utf8");
  }
  if (args.csvPath) {
    writeCsv(normalized, args.csvPath);
  }
  if (args.output || args.csvPath) {
    console.error(summarize(normalized));
    if (args.output) console.error(`JSON: ${args.output}`);
    if (args.csvPath) console.error(`CSV: ${args.csvPath}`);
  } else {
    console.log(JSON.stringify(normalized, null, 2));
  }
}

await main();
