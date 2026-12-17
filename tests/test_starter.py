import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import okx_market_data_cli  # noqa: E402

RAW_ROWS = [
    {
        "instrument_id": "BTC-USDC",
        "instrument_type": "SPOT",
        "last": "45077.3",
        "last_size": "0.00000001",
        "ask": "45068.5",
        "bid": "45068.4",
        "open_24h": "44979.3",
        "high_24h": "45319.5",
        "low_24h": "42463.7",
        "volume_24h": "2027.82776098",
        "quote_volume_24h": "88584879.691591455",
        "timestamp": "1797484662261",
        "source": "OKX",
        "scraped_at": "2026-12-17T05:17:43.039808+00:00",
    },
    {
        "instrument_id": "BTC-USDT",
        "instrument_type": "SPOT",
        "last": "45117.7",
        "last_size": "0.00128808",
        "ask": "45117.8",
        "bid": "45117.7",
        "open_24h": "45029.2",
        "high_24h": "45375.9",
        "low_24h": "42511.6",
        "volume_24h": "15391.21640283",
        "quote_volume_24h": "674584907.324432928",
        "timestamp": "1797484662269",
        "source": "OKX",
        "scraped_at": "2026-12-17T05:17:43.039856+00:00",
    },
    {
        "instrument_id": "SOL-BTC",
        "instrument_type": "SPOT",
        "last": "0.0012325",
        "last_size": "0.1114",
        "ask": "0.0012338",
        "bid": "0.0012318",
        "open_24h": "0.0012435",
        "high_24h": "0.001265",
        "low_24h": "0.0012179",
        "volume_24h": "14456.4855",
        "quote_volume_24h": "17.99148782926",
        "timestamp": "1797484662027",
        "source": "OKX",
        "scraped_at": "2026-12-17T05:17:43.039986+00:00",
    },
]

EDGE_ROW = {
    "instrument_id": "AUDM-AUD",
    "instrument_type": "SPOT",
    "last": "0.9996",
    "last_size": "0",
    "ask": "",
    "bid": "0.9996",
    "open_24h": "0.9996",
    "high_24h": "1",
    "low_24h": "0.99",
    "volume_24h": "0",
    "quote_volume_24h": "0",
    "timestamp": "1797485000000",
    "source": "OKX",
    "scraped_at": "2026-12-17T05:24:16+00:00",
}

MISSING_ROW = {
    "instrument_id": "",
    "instrument_type": "SPOT",
    "last": "",
    "last_size": "",
    "ask": "",
    "bid": "",
    "open_24h": "",
    "high_24h": "",
    "low_24h": "",
    "volume_24h": "",
    "quote_volume_24h": ",",
    "timestamp": "",
    "source": "OKX",
    "scraped_at": "2026-12-17T05:24:16+00:00",
}

SAMPLE = json.loads((ROOT / "examples/sample-output.json").read_text(encoding="utf-8"))


class OkxStarterTests(unittest.TestCase):
    def test_build_input_defaults_and_clamping(self) -> None:
        self.assertEqual(
            okx_market_data_cli.build_input(), {"query": "BTC-USDT", "maxResults": 3}
        )
        self.assertEqual(
            okx_market_data_cli.build_input("  BTC   USDT ", 5000),
            {"query": "BTC USDT", "maxResults": 1000},
        )
        self.assertEqual(
            okx_market_data_cli.build_input("BTC", 0),
            {"query": "BTC", "maxResults": 1},
        )
        self.assertEqual(
            okx_market_data_cli.build_input("BTC", -4),
            {"query": "BTC", "maxResults": 1},
        )
        self.assertEqual(
            okx_market_data_cli.build_input("  ", "20"),
            {"query": "BTC-USDT", "maxResults": 20},
        )
        self.assertEqual(
            okx_market_data_cli.build_input(None, "nope"),
            {"query": "BTC-USDT", "maxResults": 3},
        )
        self.assertEqual(
            okx_market_data_cli.build_input("ETH-USDT"),
            {"query": "ETH-USDT", "maxResults": 3},
        )

    def test_estimate_cap_and_run_url(self) -> None:
        default = okx_market_data_cli.build_input()
        self.assertAlmostEqual(okx_market_data_cli.estimate_cap(default), 0.00605, places=6)
        one = okx_market_data_cli.build_input(max_results=1)
        self.assertAlmostEqual(okx_market_data_cli.estimate_cap(one), 0.00205, places=6)
        twenty = okx_market_data_cli.build_input(max_results=20)
        self.assertAlmostEqual(okx_market_data_cli.estimate_cap(twenty), 0.04005, places=6)
        schema_max = okx_market_data_cli.build_input(max_results=1000)
        self.assertAlmostEqual(okx_market_data_cli.estimate_cap(schema_max), 2.00005, places=6)
        self.assertAlmostEqual(
            okx_market_data_cli.estimate_cap(default, memory_mb=2048),
            0.0061,
            places=6,
        )
        url = okx_market_data_cli.build_run_url(max_charge_usd=0.00605, memory_mb=512)
        self.assertIn(
            "/acts/benthepythondev~okx-market-data-scraper/run-sync-get-dataset-items?",
            url,
        )
        self.assertIn("maxTotalChargeUsd=0.00605", url)
        self.assertIn("memory=512", url)

    def test_number_and_timestamp_helpers(self) -> None:
        self.assertEqual(okx_market_data_cli._number("0.0025"), 0.0025)
        self.assertIsNone(okx_market_data_cli._number(""))
        self.assertIsNone(okx_market_data_cli._number(","))
        self.assertIsNone(okx_market_data_cli._number(None))
        self.assertIsNone(okx_market_data_cli._number(True))
        self.assertIsNone(okx_market_data_cli._number("nan"))
        self.assertEqual(
            okx_market_data_cli.timestamp_iso("1797484662261"),
            "2026-12-17T05:17:42.261Z",
        )
        self.assertEqual(
            okx_market_data_cli.timestamp_iso(1797484662269),
            "2026-12-17T05:17:42.269Z",
        )
        self.assertEqual(
            okx_market_data_cli.timestamp_iso(1797485000000),
            "2026-12-17T05:23:20.000Z",
        )
        self.assertIsNone(okx_market_data_cli.timestamp_iso(""))
        self.assertIsNone(okx_market_data_cli.timestamp_iso("0"))
        self.assertIsNone(okx_market_data_cli.timestamp_iso("-5"))
        self.assertIsNone(okx_market_data_cli.timestamp_iso("99999999999999999"))
        self.assertIsNone(okx_market_data_cli.timestamp_iso("abc"))
        self.assertEqual(okx_market_data_cli.round_sig(0.1, 10), 0.1)
        self.assertEqual(okx_market_data_cli.round_money(763169805.005), 763169805.01)
        self.assertEqual(okx_market_data_cli.round_money(None), 0.0)

    def test_currency_and_url_helpers(self) -> None:
        self.assertEqual(okx_market_data_cli.base_currency("BTC-USDT"), "BTC")
        self.assertEqual(okx_market_data_cli.quote_currency("BTC-USDT"), "USDT")
        self.assertEqual(okx_market_data_cli.base_currency("SOL-BTC"), "SOL")
        self.assertEqual(okx_market_data_cli.quote_currency("SOL-BTC"), "BTC")
        self.assertIsNone(okx_market_data_cli.base_currency("NODASH"))
        self.assertIsNone(okx_market_data_cli.quote_currency(None))
        self.assertIsNone(okx_market_data_cli.base_currency(""))
        self.assertIsNone(okx_market_data_cli.base_currency("-USDT"))
        self.assertEqual(
            okx_market_data_cli.okx_trade_url("BTC-USDT"),
            "https://www.okx.com/trade-spot/btc-usdt",
        )
        self.assertEqual(
            okx_market_data_cli.okx_trade_url("PEOPLE-EUR"),
            "https://www.okx.com/trade-spot/people-eur",
        )
        self.assertIsNone(okx_market_data_cli.okx_trade_url(None))

    def test_normalize_rows_adds_derived_fields_and_run_stats(self) -> None:
        normalized = okx_market_data_cli.normalize_rows(RAW_ROWS)
        self.assertEqual(normalized, SAMPLE)
        first = normalized[0]
        self.assertEqual(first["base_currency"], "BTC")
        self.assertEqual(first["quote_currency"], "USDC")
        self.assertEqual(
            first["okx_trade_url"], "https://www.okx.com/trade-spot/btc-usdc"
        )
        self.assertEqual(first["last_price"], 45077.3)
        self.assertEqual(first["bid_price"], 45068.4)
        self.assertEqual(first["ask_price"], 45068.5)
        self.assertEqual(first["spread"], 0.1)
        self.assertEqual(first["change_24h_pct"], 0.217878)
        self.assertTrue(first["has_bid_ask"])
        self.assertFalse(first["is_usdt_pair"])
        self.assertEqual(first["timestamp_iso"], "2026-12-17T05:17:42.261Z")
        self.assertEqual(first["records_returned"], 3)
        self.assertEqual(first["unique_base_currencies"], 2)
        self.assertEqual(first["unique_quote_currencies"], 3)
        self.assertEqual(first["usdt_pair_count"], 1)
        self.assertEqual(first["bid_ask_count"], 3)
        self.assertAlmostEqual(first["total_quote_volume_24h"], 763169805.01, places=2)

        edge = okx_market_data_cli.normalize_rows([EDGE_ROW, MISSING_ROW])
        self.assertFalse(edge[0]["has_bid_ask"])
        self.assertIsNone(edge[0]["spread"])
        self.assertEqual(edge[0]["change_24h_pct"], 0)
        self.assertEqual(edge[0]["last_price"], 0.9996)
        self.assertEqual(edge[0]["quote_currency"], "AUD")
        self.assertEqual(edge[0]["records_returned"], 2)
        self.assertEqual(edge[0]["unique_base_currencies"], 1)
        self.assertEqual(edge[0]["usdt_pair_count"], 0)
        self.assertEqual(edge[0]["bid_ask_count"], 0)
        self.assertEqual(edge[0]["total_quote_volume_24h"], 0)
        self.assertIsNone(edge[1]["base_currency"])
        self.assertIsNone(edge[1]["quote_currency"])
        self.assertIsNone(edge[1]["okx_trade_url"])
        self.assertIsNone(edge[1]["last_price"])
        self.assertIsNone(edge[1]["change_24h_pct"])
        self.assertIsNone(edge[1]["timestamp_iso"])
        self.assertEqual(edge[1]["records_returned"], 2)
        self.assertEqual(okx_market_data_cli.normalize_rows([]), [])

    def test_csv_output(self) -> None:
        rows = okx_market_data_cli.normalize_rows(RAW_ROWS)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tickers.csv"
            okx_market_data_cli.write_csv(rows, str(path))
            with path.open(encoding="utf-8", newline="") as handle:
                parsed = list(csv.DictReader(handle))
        self.assertEqual(len(parsed), 3)
        self.assertEqual(
            list(parsed[0].keys()),
            okx_market_data_cli.ACTOR_FIELDS + okx_market_data_cli.DERIVED_FIELDS,
        )
        self.assertEqual(parsed[0]["instrument_id"], "BTC-USDC")
        self.assertEqual(parsed[0]["base_currency"], "BTC")
        self.assertEqual(parsed[0]["quote_currency"], "USDC")
        self.assertEqual(parsed[0]["has_bid_ask"], "true")
        self.assertEqual(parsed[0]["is_usdt_pair"], "false")
        self.assertEqual(parsed[1]["is_usdt_pair"], "true")
        self.assertEqual(parsed[0]["spread"], "0.1")
        self.assertEqual(parsed[0]["timestamp_iso"], "2026-12-17T05:17:42.261Z")

    def test_cli_dry_run_matches_python_and_node(self) -> None:
        args = [
            "--query",
            "  BTC  ",
            "--max-results",
            "20",
            "--max-charge",
            "0.05",
            "--timeout",
            "120",
            "--dry-run",
        ]
        py = subprocess.run(
            [sys.executable, "python/okx_market_data_cli.py", *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        node = subprocess.run(
            ["node", "node/okx_market_data_cli.mjs", *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        py_payload = json.loads(py.stdout)
        node_payload = json.loads(node.stdout)
        self.assertEqual(py_payload, node_payload)
        self.assertEqual(py_payload["input"], {"query": "BTC", "maxResults": 20})
        self.assertAlmostEqual(py_payload["max_total_charge_usd"], 0.05, places=6)
        self.assertAlmostEqual(py_payload["estimated_max_charge_usd"], 0.04005, places=6)
        self.assertEqual(py_payload["estimated_max_rows"], 20)
        self.assertIn("memory=512", py_payload["url"])
        self.assertIn("maxTotalChargeUsd=0.05000", py_payload["url"])

    def test_cli_default_dry_run_and_errors(self) -> None:
        for cmd in (
            [sys.executable, "python/okx_market_data_cli.py", "--dry-run"],
            ["node", "node/okx_market_data_cli.mjs", "--dry-run"],
        ):
            result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, check=True)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["input"], {"query": "BTC-USDT", "maxResults": 3})
            self.assertAlmostEqual(payload["max_total_charge_usd"], 0.00605, places=6)
            self.assertEqual(payload["estimated_max_rows"], 3)
        for cmd in (
            [sys.executable, "python/okx_market_data_cli.py", "--query", "   ", "--dry-run"],
            ["node", "node/okx_market_data_cli.mjs", "--query", "   ", "--dry-run"],
        ):
            result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, check=True)
            self.assertEqual(
                json.loads(result.stdout)["input"]["query"], "BTC-USDT"
            )
        for cmd in (
            [sys.executable, "python/okx_market_data_cli.py", "--memory", "2048", "--dry-run"],
            ["node", "node/okx_market_data_cli.mjs", "--memory", "2048", "--dry-run"],
            [sys.executable, "python/okx_market_data_cli.py", "--max-charge", "0", "--dry-run"],
            ["node", "node/okx_market_data_cli.mjs", "--max-charge", "0", "--dry-run"],
        ):
            result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("Input error", result.stderr)
        env = {key: value for key, value in os.environ.items() if key != "APIFY_TOKEN"}
        for cmd in (
            [sys.executable, "python/okx_market_data_cli.py"],
            ["node", "node/okx_market_data_cli.mjs"],
        ):
            result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, env=env)
            self.assertEqual(result.returncode, 2)
            self.assertIn("Missing APIFY_TOKEN", result.stderr)

    def test_sample_output_and_snapshot_contract(self) -> None:
        self.assertEqual(
            json.loads((ROOT / "examples/sample-input.json").read_text(encoding="utf-8")),
            {"query": "BTC", "maxResults": 3},
        )
        self.assertEqual(len(SAMPLE), 3)
        self.assertEqual(
            [row["instrument_id"] for row in SAMPLE],
            ["BTC-USDC", "BTC-USDT", "SOL-BTC"],
        )
        snapshot = json.loads(
            (ROOT / "schema/actor-snapshot.json").read_text(encoding="utf-8")
        )
        self.assertEqual(snapshot["actor"]["id"], "1eDavbJc8Rl4ThXsO")
        self.assertEqual(
            snapshot["actor"]["fullName"], "benthepythondev/okx-market-data-scraper"
        )
        self.assertEqual(
            snapshot["actor"]["title"], "OKX Market Data Scraper - Spot Tickers"
        )
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-actor-start"]["FREE"], 0.00005, places=7
        )
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-actor-start"]["GOLD"], 0.00004, places=7
        )
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-default-dataset-item"]["FREE"], 0.002, places=7
        )
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-default-dataset-item"]["GOLD"], 0.0016, places=7
        )
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-default-dataset-item"]["DIAMOND"], 0.0014, places=7
        )
        self.assertEqual(snapshot["storeOffer"], "from $1.60 / 1,000 results")
        self.assertEqual(snapshot["sampleRun"]["runId"], "NYah0UlixP8wsyJsK")
        self.assertEqual(snapshot["sampleRun"]["datasetId"], "dsMbGaMAtPJTWEoFQ")
        self.assertEqual(snapshot["sampleRun"]["rows"], 3)
        self.assertEqual(snapshot["sampleRun"]["buildNumber"], "1.0.2")
        self.assertEqual(snapshot["latestBuild"]["buildId"], "G7hOdQhfLRfXfXyOJ")
        self.assertEqual(snapshot["defaultRunOptions"]["memoryMbytes"], 512)
        self.assertEqual(snapshot["defaultRunOptions"]["timeoutSecs"], 300)
        self.assertEqual(snapshot["verifiedAt"], "2026-12-17")

    def test_schema_copies_are_valid(self) -> None:
        input_schema = json.loads(
            (ROOT / "schema/input-schema.json").read_text(encoding="utf-8")
        )
        self.assertEqual(input_schema["properties"]["query"]["default"], "BTC-USDT")
        self.assertEqual(input_schema["properties"]["query"]["prefill"], "BTC-USDT")
        self.assertEqual(input_schema["properties"]["maxResults"]["default"], 3)
        self.assertEqual(input_schema["properties"]["maxResults"]["prefill"], 3)
        self.assertEqual(input_schema["properties"]["maxResults"]["minimum"], 1)
        self.assertEqual(input_schema["properties"]["maxResults"]["maximum"], 1000)
        self.assertEqual(input_schema["required"], [])
        dataset_schema = json.loads(
            (ROOT / "schema/dataset-schema.json").read_text(encoding="utf-8")
        )
        fields = dataset_schema["views"]["overview"]["transformation"]["fields"]
        self.assertEqual(fields, okx_market_data_cli.ACTOR_FIELDS)
        output_schema = json.loads(
            (ROOT / "schema/output-schema.json").read_text(encoding="utf-8")
        )
        self.assertIn("results", output_schema["properties"])

    def test_readme_and_skill_contract(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in (
            "https://apify.com/benthepythondev/okx-market-data-scraper",
            "python/okx_market_data_cli.py",
            "node/okx_market_data_cli.mjs",
            "maxTotalChargeUsd",
            "maxResults",
            "query",
            "okx.com/api/v5/market/tickers",
            "BTC-USDC",
            "okx_trade_url",
            "change_24h_pct",
            "0.00605",
            "0.04005",
            "2.00005",
        ):
            self.assertIn(needle, readme)
        skill = (
            ROOT / "skills/okx-market-data-scraper-starter/SKILL.md"
        ).read_text(encoding="utf-8")
        self.assertTrue(skill.startswith("---\nname: okx-market-data-scraper-starter\n"))
        llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
        self.assertIn("OKX Market Data Scraper", llms)
        self.assertIn("query", llms)
        self.assertIn("okx_trade_url", llms)
        self.assertIn("okx.com/api/v5/market/tickers", llms)


if __name__ == "__main__":
    unittest.main()
