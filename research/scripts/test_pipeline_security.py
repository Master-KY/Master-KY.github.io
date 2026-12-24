#!/usr/bin/env python3
"""Master-KY.github.io — Dedicated Pipeline, CI & Hygiene Security Regression Suite (M7)."""
from __future__ import annotations

import csv
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PIPELINE_DIR = ROOT / "vault" / "pipeline"
if str(PIPELINE_DIR) not in sys.path:
    sys.path.insert(0, str(PIPELINE_DIR))

import build_universe  # noqa: E402
import build_vault  # noqa: E402
import constituent_sync  # noqa: E402


class PipelineAndHygieneSecurityTests(unittest.TestCase):
    def test_constituent_sync_symbol_regex_rejects_unsafe_symbols(self) -> None:
        for valid in ("AAPL", "BRK-B", "0700"):
            self.assertIsNotNone(constituent_sync.SYMBOL_RE.fullmatch(valid), valid)
        for bad in ("../AAPL", "AAPL;DROP", "AAPL/US", "A" * 20, "aa$bb", ""):
            self.assertIsNone(constituent_sync.SYMBOL_RE.fullmatch(bad), bad)

    def test_safe_ticker_and_path_traversal_guards_in_both_builders(self) -> None:
        for valid in ("AAPL.US", "0700.HK", "BRK-B.US", "TSM"):
            self.assertEqual(build_vault.safe_ticker(valid), valid)
            self.assertEqual(build_universe.safe_ticker(valid), valid)

        for bad in ("../secret", "..\\secret", "AAPL/../../etc", "0700.HK/bad", "=CMD()", "AAPL..US", ""):
            with self.assertRaises(build_vault.DataQualityError):
                build_vault.safe_ticker(bad)
            with self.assertRaises(build_universe.DataQualityError):
                build_universe.safe_ticker(bad)

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "details"
            base.mkdir()
            safe = build_vault.safe_child_path(base, "us", "AAPL.US.json")
            self.assertTrue(safe.resolve().is_relative_to(base.resolve()))
            for bad_parts in (("..", "escape.json"), ("us", "..", "..", "escape.json"), (".",)):
                with self.assertRaises(build_vault.DataQualityError):
                    build_vault.safe_child_path(base, *bad_parts)
                with self.assertRaises(build_universe.DataQualityError):
                    build_universe.safe_child_path(base, *bad_parts)

    def test_csv_formula_neutralization_in_both_exporters(self) -> None:
        for mod in (build_vault, build_universe):
            self.assertEqual(mod.safe_csv_cell("=CMD|'/C calc'!A0"), "'=CMD|'/C calc'!A0")
            self.assertEqual(mod.safe_csv_cell("+1+1"), "'+1+1")
            self.assertEqual(mod.safe_csv_cell("-2+3"), "'-2+3")
            self.assertEqual(mod.safe_csv_cell("@SUM(1,2)"), "'@SUM(1,2)")
            self.assertEqual(mod.safe_csv_cell("\t=1"), "'\t=1")
            self.assertEqual(mod.safe_csv_cell("\r=1"), "'\r=1")
            self.assertEqual(mod.safe_csv_cell(-123.45), -123.45)
            self.assertIsNone(mod.safe_csv_cell(None))
            self.assertEqual(mod.safe_csv_cell("Normal Co."), "Normal Co.")

        # Exercise build_universe.export_csv end-to-end on adversarial string fields
        with tempfile.TemporaryDirectory() as tmp:
            csv_out = Path(tmp) / "test.csv"
            dim = {col: "ok" for col in build_universe.DIM_COLUMNS}
            dim["ticker"] = "AAPL.US"
            dim["name_en"] = "=HYPERLINK(\"http://evil\",\"click\")"
            ann = {col: 1 for col in build_universe.ANNUAL_COLUMNS}
            ann["ticker"] = "AAPL.US"
            ann["fiscal_year"] = 2025
            snap = {col: 1 for col in build_universe.SNAPSHOT_COLUMNS}
            snap["ticker"] = "AAPL.US"
            aud = {col: "ok" for col in build_universe.AUDIT_COLUMNS}
            aud["ticker"] = "AAPL.US"
            aud["audit_note"] = "+1+1"

            build_universe.export_csv(csv_out, [dim], [ann], [snap], [aud])
            with csv_out.open("r", encoding="utf-8-sig", newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["name_en"], "'=HYPERLINK(\"http://evil\",\"click\")")
            self.assertEqual(rows[0]["audit_note"], "'+1+1")

    def test_working_tree_hygiene_and_path_scrubbing(self) -> None:
        self.assertFalse((ROOT / "research" / "raw-notes" / "quote_9992.json").exists())
        self.assertFalse((ROOT / "research" / "raw-notes" / "quote_9992_ifind.csv").exists())

        for rel in ("research/raw-notes/fy2022_extraction.json", "research/homepage_redesign_v2_2_brief.md"):
            content = (ROOT / rel).read_text(encoding="utf-8")
            self.assertNotIn("G:/我的雲端硬碟", content, rel)
            self.assertNotIn("G:\\我的雲端硬碟", content, rel)
            self.assertNotIn("G:/我的云端硬盘", content, rel)
            self.assertNotIn("G:\\我的云端硬盘", content, rel)

    def test_deploy_pages_workflow_hardening(self) -> None:
        wf = (ROOT / ".github" / "workflows" / "deploy-pages.yml").read_text(encoding="utf-8")
        self.assertIn("permissions:\n  contents: read", wf)
        self.assertIn("deploy:\n    needs: build\n    runs-on: ubuntu-latest\n    permissions:\n      pages: write\n      id-token: write", wf)

        # Every actions/* uses reference must be pinned to a 40-hex commit SHA
        import re
        uses_lines = re.findall(r"uses:\s*([^\s#]+)", wf)
        self.assertGreaterEqual(len(uses_lines), 5)
        for ref in uses_lines:
            self.assertRegex(ref, r"^actions/[A-Za-z0-9_.-]+@[0-9a-f]{40}$", f"Unpinned action ref: {ref}")

        self.assertIn("requirements-ci.txt", wf)
        self.assertIn("npm run test:engines", wf)
        self.assertIn("python game/scripts/validate_game.py", wf)
        self.assertIn("vault/data/vault_clean_v2.csv", wf)
        self.assertNotIn("vault_dataset.json", wf)
        self.assertNotIn("vault_clean.csv", wf)
        self.assertIn("*/validate_vault*.py", wf)


if __name__ == "__main__":
    unittest.main()
