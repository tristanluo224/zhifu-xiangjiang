"""
智赋香江｜B 模块单元测试与 A/B 联调契约测试（对应 Issue #2 与 docs/10_TEST_PLAN.md）

运行方式（任选其一，纯标准库、零网络请求）：
  /usr/local/bin/python3 -B -m unittest tests/test_tools.py -v
"""

from __future__ import annotations

import csv
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.orchestrator import _discover_default_tools, _run_fixed_tool_pipeline
from tools.official_lookup import lookup_official
from tools.scam_db import search_scam_db
from tools.url_check import url_check

try:
    from schemas import ToolResult
except ImportError:
    from Schemas import ToolResult

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCAM_DB_PATH = PROJECT_ROOT / "data" / "scam_db.json"
OFFICIAL_CSV_PATH = PROJECT_ROOT / "data" / "official_sources.csv"
TEST_CASES_PATH = PROJECT_ROOT / "tests" / "test_cases.json"

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
VALID_SCAM_TYPES = {
    "impersonation",
    "delivery",
    "government",
    "family_impersonation",
    "investment",
    "other",
}
VALID_EVIDENCE_TYPES = {"official_case", "official_alert", "official_advice"}
VALID_CONFIDENCE = {"high", "medium", "low"}
VALID_CATEGORIES = {"high_risk", "needs_check", "normal", "edge_case"}
VALID_RISK_LEVELS = {"HIGH", "CHECK", "NO_OBVIOUS_RISK", "UNKNOWN"}


class TestDataFilesValidation(unittest.TestCase):
    """校验 data/scam_db.json、data/official_sources.csv 与 tests/test_cases.json 结构及配额。"""

    def test_scam_db_schema_and_three_themes(self) -> None:
        self.assertTrue(SCAM_DB_PATH.exists())
        payload = json.loads(SCAM_DB_PATH.read_text(encoding="utf-8"))
        self.assertEqual(payload.get("schema_version"), "1.0")
        cases = payload.get("cases")
        self.assertIsInstance(cases, list)
        self.assertGreaterEqual(len(cases), 3)

        scam_types = set()
        seen_ids = set()
        for case in cases:
            self.assertNotIn(case["case_id"], seen_ids)
            seen_ids.add(case["case_id"])
            self.assertIn(case["scam_type"], VALID_SCAM_TYPES)
            scam_types.add(case["scam_type"])
            self.assertTrue(case["summary"].startswith("摘要："))
            self.assertIn(case["evidence_type"], VALID_EVIDENCE_TYPES)
            self.assertIn(case["confidence"], VALID_CONFIDENCE)
            self.assertIsInstance(case["common_tactics"], list)
            self.assertGreater(len(case["common_tactics"]), 0)
            self.assertIsInstance(case["indicators"], list)
            self.assertGreater(len(case["indicators"]), 0)
            self.assertIsInstance(case["recommended_actions"], list)
            self.assertGreater(len(case["recommended_actions"]), 0)

            src = case["official_source"]
            for field in ("organization", "title", "url", "checked_date"):
                self.assertIsInstance(src.get(field), str)
                self.assertTrue(src[field].strip())
            self.assertTrue(src["url"].startswith("https://"))
            self.assertRegex(src["checked_date"], DATE_RE)
            if src.get("published_date") is not None:
                self.assertRegex(src["published_date"], DATE_RE)

        # 覆盖 Issue #2 要求的三个核心主题
        self.assertTrue({"family_impersonation", "delivery", "government"}.issubset(scam_types))

    def test_official_sources_csv_schema_and_quota(self) -> None:
        self.assertTrue(OFFICIAL_CSV_PATH.exists())
        with OFFICIAL_CSV_PATH.open("r", encoding="utf-8", newline="") as fh:
            reader = csv.DictReader(fh)
            self.assertEqual(
                reader.fieldnames,
                ["organization", "title", "domain", "url", "checked_date"],
            )
            rows = list(reader)

        self.assertGreaterEqual(len(rows), 5)
        for row in rows:
            for col in ("organization", "title", "domain", "url", "checked_date"):
                self.assertTrue(row[col].strip())
            self.assertTrue(row["url"].startswith("https://"))
            self.assertRegex(row["checked_date"], DATE_RE)

    def test_regression_test_cases_schema_and_quota(self) -> None:
        self.assertTrue(TEST_CASES_PATH.exists())
        payload = json.loads(TEST_CASES_PATH.read_text(encoding="utf-8"))
        self.assertEqual(payload.get("schema_version"), "1.0")
        cases = payload.get("cases")
        self.assertIsInstance(cases, list)

        counts = {cat: 0 for cat in VALID_CATEGORIES}
        seen_ids = set()
        for case in cases:
            self.assertNotIn(case["test_id"], seen_ids)
            seen_ids.add(case["test_id"])
            cat = case["category"]
            self.assertIn(cat, VALID_CATEGORIES)
            counts[cat] += 1
            self.assertIn(case["expected_risk_level"], VALID_RISK_LEVELS)
            self.assertTrue(case["input_text"].startswith("【虚构】"))
            self.assertIsInstance(case["expected_evidence_types"], list)
            self.assertIsInstance(case["expected_recommendations"], list)
            self.assertTrue(case["notes"].strip())

        # docs/10_TEST_PLAN.md 配额：高风险>=3、需核实>=3、正常>=5、边界/故障>=3
        self.assertGreaterEqual(counts["high_risk"], 3)
        self.assertGreaterEqual(counts["needs_check"], 3)
        self.assertGreaterEqual(counts["normal"], 5)
        self.assertGreaterEqual(counts["edge_case"], 3)

    def test_sprint_data_verification_six_cases_and_ten_sources(self) -> None:
        scam_payload = json.loads(SCAM_DB_PATH.read_text(encoding="utf-8"))
        cases = scam_payload["cases"]
        self.assertEqual(len(cases), 8)
        by_id = {c["case_id"]: c for c in cases}

        case_0005 = by_id["HK-SCAM-0005"]
        self.assertEqual(case_0005["official_source"]["published_date"], "2023-09-20")
        self.assertEqual(
            case_0005["official_source"]["url"],
            "https://www.adcc.gov.hk/zh-hk/alerts-detail/alerts-1704438670600503297.html",
        )

        case_0006 = by_id["HK-SCAM-0006"]
        self.assertEqual(
            case_0006["official_source"]["url"],
            "https://www.hkma.gov.hk/chi/smart-consumers/beware-of-fraudsters/",
        )

        with OFFICIAL_CSV_PATH.open("r", encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        domains = [row["domain"] for row in rows]
        self.assertEqual(len(rows), 12)
        self.assertEqual(len(set(domains)), 12)
        self.assertTrue({"hketoll.gov.hk", "td.gov.hk", "hkma.gov.hk", "gov.hk", "sfc.hk", "ird.gov.hk"}.issubset(set(domains)))
        for row in rows:
            self.assertTrue(row["url"].startswith("https://"))
            self.assertTrue(row["checked_date"].strip())


class TestUrlCheckTool(unittest.TestCase):
    """url_check 工具单测：官方白名单、仿冒、短链、同形字符、SSRF、畸形与异常。"""

    def test_official_whitelist_url_is_not_flagged(self) -> None:
        res = url_check("请自行访问 https://www.hongkongpost.hk 查询包裹。")
        self.assertIsInstance(res, ToolResult)
        res.validate()
        self.assertTrue(res.ok)
        self.assertEqual(res.tool, "url_check")
        self.assertIsNone(res.error)
        self.assertEqual(res.data["domains"], ["www.hongkongpost.hk"])
        self.assertFalse(res.data["has_suspicious_url"])
        self.assertTrue(res.data["urls_found"][0]["is_official_whitelist"])
        self.assertGreater(len(res.sources), 0)

    def test_brand_impersonation_and_lookalike_domains(self) -> None:
        samples = (
            "https://hongkongpost.hk.evil.invalid/pay",
            "https://hkpost-fee-demo.invalid/update",
            "https://fake-immd.xyz/verify",
        )
        for url in samples:
            res = url_check(f"请查看 {url}")
            self.assertTrue(res.ok)
            self.assertTrue(res.data["has_suspicious_url"], msg=url)
            signals = res.data["urls_found"][0]["risk_signals"]
            self.assertIn("brand_impersonation", signals, msg=url)
            self.assertFalse(res.data["urls_found"][0]["is_official_whitelist"])

    def test_shortener_punycode_homograph_and_ssrf(self) -> None:
        res = url_check(
            "短链 https://bit.ly/demo-elder-test "
            "IDN https://xn--hkpost-99a.invalid "
            "同形 https://рaypal.invalid "
            "私网 http://127.0.0.1:8080/login "
            "元数据 http://169.254.169.254/latest/meta-data "
            "本地 http://localhost/admin"
        )
        self.assertTrue(res.ok)
        self.assertTrue(res.data["has_suspicious_url"])
        by_domain = {item["domain"]: set(item["risk_signals"]) for item in res.data["urls_found"]}
        self.assertIn("url_shortener", by_domain["bit.ly"])
        self.assertIn("punycode_or_homograph", by_domain["xn--hkpost-99a.invalid"])
        self.assertIn("punycode_or_homograph", by_domain["рaypal.invalid"])
        self.assertIn("ip_or_local_host", by_domain["127.0.0.1"])
        self.assertIn("insecure_http_with_sensitive_path", by_domain["127.0.0.1"])
        self.assertIn("ip_or_local_host", by_domain["169.254.169.254"])
        self.assertIn("ip_or_local_host", by_domain["localhost"])

    def test_no_url_email_and_malformed_url(self) -> None:
        no_url = url_check("阿妈今晚回家吃饭，联系电邮 fake@example.invalid，金额 128.5 元。")
        self.assertTrue(no_url.ok)
        self.assertEqual(no_url.data["domains"], [])
        self.assertEqual(no_url.data["malformed_urls"], [])
        self.assertFalse(no_url.data["has_suspicious_url"])

        bad = url_check("可疑残缺链接 https://:bad-url 和 http://")
        self.assertTrue(bad.ok)
        self.assertGreaterEqual(len(bad.data["malformed_urls"]), 1)
        self.assertTrue(bad.data["has_suspicious_url"])

    def test_non_http_scheme_and_userinfo(self) -> None:
        res = url_check("请勿运行 javascript:alert(1) 或访问 https://hongkongpost.hk@evil.invalid/login")
        self.assertTrue(res.ok)
        self.assertTrue(res.data["has_suspicious_url"])
        all_signals = {sig for item in res.data["urls_found"] for sig in item["risk_signals"]}
        self.assertIn("non_http_scheme", all_signals)
        self.assertIn("embedded_userinfo", all_signals)

    def test_invalid_input_and_corrupt_csv(self) -> None:
        bad_input = url_check(123)  # type: ignore[arg-type]
        self.assertFalse(bad_input.ok)
        self.assertEqual(bad_input.error, "INVALID_INPUT_TYPE")

        with tempfile.TemporaryDirectory() as tmp:
            bad_csv = Path(tmp) / "official.csv"
            bad_csv.write_text("col_a,col_b\n1,2\n", encoding="utf-8")
            res = url_check("https://example.invalid", official_sources_path=bad_csv)
            self.assertFalse(res.ok)
            self.assertEqual(res.error, "OFFICIAL_SOURCES_LOAD_ERROR")
            self.assertNotIn("example.invalid", str(res.error))


class TestSearchScamDbTool(unittest.TestCase):
    """search_scam_db 工具单测：繁简命中、排序与 k 上限、正常未命中、脏数据失败。"""

    def test_hits_all_three_themes_traditional_and_simplified(self) -> None:
        queries = (
            ("爸，你猜猜我是誰？我換了新電話急需用錢，朋友代收現金。", "HK-SCAM-0001"),
            ("香港邮政包裹无法派递，请点击链接补缴邮费并输入信用卡验证码。", "HK-SCAM-0002"),
            ("內地旅遊局話我回鄉證被盜用，要配合調查交保證金做資產審查。", "HK-SCAM-0003"),
        )
        for text, expected_id in queries:
            res = search_scam_db(text, k=3)
            res.validate()
            self.assertTrue(res.ok, msg=text)
            self.assertEqual(res.tool, "search_scam_db")
            self.assertIsNone(res.error)
            matches = res.data["matches"]
            self.assertGreater(len(matches), 0, msg=text)
            self.assertEqual(matches[0]["case_id"], expected_id, msg=text)
            self.assertGreater(len(res.sources), 0)

    def test_multi_case_similarity_and_k_cap(self) -> None:
        res_k1 = search_scam_db(
            "香港入境处出入境工作人员声称回乡证被盗用，要求配合调查并提供身份证及银行密码。",
            k=1,
        )
        res_k2 = search_scam_db(
            "香港入境处出入境工作人员声称回乡证被盗用，要求配合调查并提供身份证及银行密码。",
            k=2,
        )
        self.assertTrue(res_k1.ok and res_k2.ok)
        self.assertEqual(len(res_k1.data["matches"]), 1)
        self.assertEqual(len(res_k2.data["matches"]), 2)
        self.assertGreaterEqual(
            res_k2.data["matches"][0]["score"],
            res_k2.data["matches"][1]["score"],
        )

    def test_normal_messages_do_not_match(self) -> None:
        payload = json.loads(TEST_CASES_PATH.read_text(encoding="utf-8"))
        normal_cases = [c for c in payload["cases"] if c["category"] == "normal"]
        for case in normal_cases:
            res = search_scam_db(case["input_text"], k=3)
            self.assertTrue(res.ok)
            self.assertEqual(
                res.data["matches"],
                [],
                msg=f"正常样例不应命中诈骗案例: {case['test_id']}",
            )
            self.assertEqual(res.sources, [])
            self.assertIsNone(res.error)
            self.assertIn("不代表安全", res.data["note"])

    def test_missing_or_corrupt_db_and_invalid_args(self) -> None:
        self.assertEqual(search_scam_db(None).error, "INVALID_INPUT_TYPE")  # type: ignore[arg-type]
        self.assertEqual(search_scam_db("测试", k=0).error, "INVALID_K")

        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "missing.json"
            self.assertEqual(search_scam_db("秘密短信原文", db_path=missing).error, "SCAM_DB_NOT_FOUND")

            bad_json = Path(tmp) / "bad.json"
            bad_json.write_text("{not-json", encoding="utf-8")
            self.assertEqual(search_scam_db("秘密短信原文", db_path=bad_json).error, "SCAM_DB_INVALID_JSON")

            missing_source = Path(tmp) / "nosrc.json"
            missing_source.write_text(
                json.dumps(
                    {
                        "schema_version": "1.0",
                        "cases": [
                            {
                                "case_id": "HK-BAD-1",
                                "title": "测试",
                                "scam_type": "other",
                                "summary": "摘要：缺出处",
                                "official_source": {
                                    "organization": "某机构",
                                    "title": "标题",
                                    "url": "",
                                    "checked_date": "2026-12-24",
                                },
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            res = search_scam_db("秘密短信原文", db_path=missing_source)
            self.assertFalse(res.ok)
            self.assertEqual(res.error, "SCAM_DB_INVALID_SOURCE_FIELDS")
            self.assertNotIn("秘密短信原文", str(res.error))

    def test_simplified_and_cantonese_normalization_and_benign_boundaries(self) -> None:
        from agent.orchestrator import analyze_message
        from agent.provider import ModelConfig

        # 简体中文匹配新增官方案例与 HK-SCAM-0001（依赖 車/輛/貼/補/敗/級/設/暫/數 映射）
        r_etoll = search_scam_db("易通行车辆贴自助缴费失败，请补交隧道费", k=3)
        self.assertTrue(r_etoll.ok and r_etoll.data["matches"])
        self.assertEqual(r_etoll.data["matches"][0]["case_id"], "HK-SCAM-0005")

        r_bank = search_scam_db("金管局提醒网上银行保安升级重设密码，请输入一次性验证码", k=3)
        self.assertTrue(r_bank.ok and r_bank.data["matches"])
        self.assertEqual(r_bank.data["matches"][0]["case_id"], "HK-SCAM-0006")

        r_fps = search_scam_db("我急用想暂时借一笔钱，快点用转数快转过来", k=3)
        self.assertTrue(r_fps.ok and r_fps.data["matches"])
        self.assertEqual(r_fps.data["matches"][0]["case_id"], "HK-SCAM-0001")

        # 粤语换号催促转账命中「轉帳到陌生戶口」（修复 帐/账 目标错字）
        r_cantonese = search_scam_db("媽，我換咗電話，急住用錢，請立即轉帳畀我，唔好打嚟。", k=3)
        self.assertTrue(r_cantonese.ok and r_cantonese.data["matches"])
        top = r_cantonese.data["matches"][0]
        self.assertEqual(top["case_id"], "HK-SCAM-0001")
        self.assertIn("轉帳到陌生戶口", top["matched_indicators"])

        # 正常粤语「唔好打的 / 唔好打擾」不得误报
        for benign in (
            "【虛構】阿媽，今晚落雨唔好打的返屋企，我急住收工車你。",
            "【虛構】阿仔急住溫書，唔好打擾佢休息。",
        ):
            r_db = search_scam_db(benign, k=3)
            self.assertTrue(r_db.ok)
            self.assertEqual(r_db.data["matches"], [], msg=benign)
            r_agent = analyze_message(benign, config=ModelConfig(provider="mock"))
            self.assertEqual(r_agent.risk_level, "NO_OBVIOUS_RISK", msg=benign)


class TestLookupOfficialTool(unittest.TestCase):
    """lookup_official 工具单测：精确/子域匹配、仿冒不误判、无效域名与脏 CSV。"""

    def test_exact_and_subdomain_match(self) -> None:
        exact = lookup_official("hongkongpost.hk")
        exact.validate()
        self.assertTrue(exact.ok)
        self.assertTrue(exact.data["matched"])
        self.assertEqual(exact.data["matches"][0]["match_type"], "exact")
        self.assertGreater(len(exact.sources), 0)

        sub = lookup_official("https://www.hongkongpost.hk/tc/index.html")
        self.assertTrue(sub.ok)
        self.assertTrue(sub.data["matched"])
        self.assertEqual(sub.data["matches"][0]["match_type"], "subdomain")

    def test_lookalike_and_unknown_domain_return_no_match(self) -> None:
        for domain in ("hongkongpost.hk.evil.invalid", "fakehongkongpost.hk", "unknown-demo.invalid"):
            res = lookup_official(domain)
            self.assertTrue(res.ok)
            self.assertFalse(res.data["matched"])
            self.assertEqual(res.data["matches"], [])
            self.assertEqual(res.sources, [])
            self.assertIsNone(res.error)
            self.assertIn("不代表安全", res.data["note"])

    def test_invalid_domain_and_missing_csv(self) -> None:
        for bad_dom in ("", "   ", "not a domain", "http://:80"):
            res = lookup_official(bad_dom)
            self.assertFalse(res.ok)
            self.assertEqual(res.error, "INVALID_DOMAIN")

        with tempfile.TemporaryDirectory() as tmp:
            missing_csv = Path(tmp) / "missing.csv"
            res = lookup_official("hongkongpost.hk", csv_path=missing_csv)
            self.assertFalse(res.ok)
            self.assertEqual(res.error, "OFFICIAL_SOURCES_NOT_FOUND")


class TestOfflineAndModuleAIntegration(unittest.TestCase):
    """证明三个工具严格离线运行，并可被 A 模块 orchestrator 自动发现和串联执行。"""

    def test_all_tools_run_strictly_offline(self) -> None:
        with patch("urllib.request.urlopen", side_effect=AssertionError("禁止联网")), patch(
            "socket.create_connection", side_effect=AssertionError("禁止建立网络连接")
        ):
            r1 = url_check("请点击 https://hkpost-demo.invalid/pay")
            r2 = search_scam_db("香港邮政包裹无法派递补缴邮费")
            r3 = lookup_official("www.hongkongpost.hk")
            self.assertTrue(r1.ok and r2.ok and r3.ok)

    def test_orchestrator_discovers_and_runs_module_b_pipeline(self) -> None:
        discovered = _discover_default_tools()
        self.assertEqual(
            set(discovered.keys()),
            {"url_check", "search_scam_db", "lookup_official"},
        )

        with patch("urllib.request.urlopen", side_effect=AssertionError("禁止联网")), patch(
            "socket.create_connection", side_effect=AssertionError("禁止建立网络连接")
        ):
            outputs, status_map, audit_log = _run_fixed_tool_pipeline(
                "【虚构】香港邮政通知包裹无法派递，请访问 https://hkpost-demo.invalid/pay 补缴邮费。",
                discovered,
                tool_timeout_seconds=5.0,
            )

        self.assertEqual(status_map.url_check, "success")
        self.assertEqual(status_map.search_scam_db, "success")
        self.assertEqual(status_map.lookup_official, "success")
        self.assertEqual(len(audit_log), 3)
        self.assertEqual(outputs["url_check"]["data"]["domains"], ["hkpost-demo.invalid"])
        self.assertEqual(outputs["search_scam_db"]["data"]["matches"][0]["case_id"], "HK-SCAM-0002")
        self.assertFalse(outputs["lookup_official"]["data"]["matched"])

    def test_new_hk_official_cases_and_traditional_chinese_tool_copy(self) -> None:
        # 1. 易通行 HKeToll 釣魚（HK-SCAM-0005）
        etoll_msg = "【虛構】易通行通知：您的隧道費自助繳費失敗，請點擊連結 https://hketoll-pay-demo.xyz/fee 輸入信用卡補交隧道費。"
        r_url = url_check(etoll_msg)
        r_db = search_scam_db(etoll_msg, k=3)
        self.assertTrue(r_url.ok and r_url.data["has_suspicious_url"])
        self.assertIn("brand_impersonation", r_url.data["urls_found"][0]["risk_signals"])
        self.assertIn("共檢測到", r_url.data["summary"])
        self.assertNotIn("共检测到", r_url.data["summary"])
        self.assertTrue(r_db.ok and r_db.data["matches"])
        self.assertEqual(r_db.data["matches"][0]["case_id"], "HK-SCAM-0005")

        # 2. 偽冒香港銀行／金管局附超連結索取驗證碼（HK-SCAM-0006）
        bank_msg = "【虛構】金管局及網上銀行通知：您的帳戶凍結，請立即點擊連結重設密碼並輸入一次性驗證碼。"
        r_bank = search_scam_db(bank_msg, k=3)
        self.assertTrue(r_bank.ok and r_bank.data["matches"])
        self.assertEqual(r_bank.data["matches"][0]["case_id"], "HK-SCAM-0006")

        # 3. 官方來源表新入庫域名核對（繁體備註）
        r_off = lookup_official("https://www.hketoll.gov.hk")
        self.assertTrue(r_off.ok and r_off.data["matched"])
        self.assertIn("僅核對本地已登記官方來源表", r_off.data["note"])

    def test_white_domain_cover_bypass_routes_lookup_to_suspicious_domain(self) -> None:
        msg = (
            "【虛構】參考官網 https://www.hongkongpost.hk ，"
            "請立即按 https://hkpost-fee-demo.invalid/pay 補繳郵費。"
        )
        r_url = url_check(msg)
        self.assertTrue(r_url.ok)
        self.assertTrue(r_url.data["has_suspicious_url"])
        self.assertEqual(
            r_url.data["domains"],
            ["www.hongkongpost.hk", "hkpost-fee-demo.invalid"],
        )

        discovered = _discover_default_tools()
        outputs, status_map, _audit_log = _run_fixed_tool_pipeline(
            msg,
            discovered,
            tool_timeout_seconds=5.0,
        )
        self.assertEqual(status_map.url_check, "success")
        self.assertEqual(status_map.lookup_official, "success")
        self.assertEqual(outputs["lookup_official"]["data"]["query_domain"], "hkpost-fee-demo.invalid")
        self.assertFalse(outputs["lookup_official"]["data"]["matched"])

    def test_2026_investment_whatsapp_cases_and_sfc_ird_sources(self) -> None:
        # 1. SFC 投資群組騙案（HK-SCAM-0007，繁簡均應命中）
        inv_trad = "【虛構】股評人老師帶單內幕貼士，保證回報，不斷入金後無法提現要交解凍費。"
        inv_simp = "【虚构】股评人老师带单内幕贴士，保证回报，虚假投资虚拟资产平台无法提现。"
        for msg in (inv_trad, inv_simp):
            res = search_scam_db(msg, k=3)
            self.assertTrue(res.ok and res.data["matches"], msg=msg)
            self.assertEqual(res.data["matches"][0]["case_id"], "HK-SCAM-0007")

        # 2. WhatsApp 帳號騎劫／二維碼／AI 仿聲（HK-SCAM-0008）
        wa_msg = "【虛構】請用網頁版登入掃二維碼登入，再將六位數轉移碼發我，急事 AI 仿聲幫手過數。"
        r_wa = search_scam_db(wa_msg, k=3)
        self.assertTrue(r_wa.ok and r_wa.data["matches"])
        self.assertEqual(r_wa.data["matches"][0]["case_id"], "HK-SCAM-0008")

        # 3. 新增 SFC / IRD 官方域名白名單與仿冒攔截
        self.assertTrue(lookup_official("https://www.sfc.hk/tc/alert-list").data["matched"])
        self.assertTrue(lookup_official("https://www.ird.gov.hk").data["matched"])
        for fake_url in ("https://whatsapp-web-hk.invalid/qr", "https://sfc-hk-invest.xyz/app"):
            r_url = url_check(f"請查看 {fake_url}")
            self.assertTrue(r_url.ok and r_url.data["has_suspicious_url"], msg=fake_url)
            self.assertIn("brand_impersonation", r_url.data["urls_found"][0]["risk_signals"], msg=fake_url)

        # 4. 確認 T-CHECK-003 不會因新增 HK-SCAM-0007 而誤升為 HIGH
        cases = json.loads(TEST_CASES_PATH.read_text(encoding="utf-8"))["cases"]
        c3 = next(c for c in cases if c["test_id"] == "T-CHECK-003")
        r_c3 = search_scam_db(c3["input_text"], k=3)
        self.assertEqual(r_c3.data["matches"], [], msg="T-CHECK-003 must not trigger scam_db match")


if __name__ == "__main__":
    unittest.main()
