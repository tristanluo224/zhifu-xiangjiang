"""Offline checks for D. No model, application imports or network calls."""
import json
from pathlib import Path
import re
import unittest
from xml.etree import ElementTree
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
TOOLS = {"url_check", "search_scam_db", "lookup_official"}


def sample(path):
    doc = (ROOT / path).read_text(encoding="utf-8")
    block, = re.findall(r"```json\s+(.*?)```", doc, re.S)
    return json.loads(block)


def valid_mock(row):
    """Check the static demonstration fixture only, not A's production schema."""
    if not isinstance(row, dict) or row.get("is_mock") is not True:
        return False
    level = row.get("risk_level")
    if level not in ("HIGH", "CHECK", "NO_OBVIOUS_RISK", "UNKNOWN"):
        return False
    if row.get("guardian_alert") is not (level == "HIGH"):
        return False
    if row.get("tool_status") != dict.fromkeys(TOOLS, "not_run"):
        return False
    for key in ("summary", "voice_text"):
        if not isinstance(row.get(key), str) or not row[key].strip():
            return False
    for key in ("recommendations", "limitations"):
        if not isinstance(row.get(key), list) or not row[key]:
            return False
        if not all(isinstance(v, str) and v.strip() for v in row[key]):
            return False
    evidence = row.get("evidence")
    return isinstance(evidence, list) and all(
        isinstance(e, dict) and e.get("source_type") == "mock" for e in evidence
    )


class Preflight(unittest.TestCase):
    def test_static_risk_example(self):
        self.assertTrue(valid_mock(sample("docs/03_TECH_SPEC_DRAFT.md")))

    def test_reject_misleading_examples(self):
        row = sample("docs/03_TECH_SPEC_DRAFT.md")
        for patch in ({"is_mock": 1}, {"risk_level": "SAFE"},
                      {"risk_level": "UNKNOWN", "guardian_alert": True},
                      {"tool_status": dict.fromkeys(TOOLS, "success")},
                      {"evidence": [{"source_type": "official"}]}):
            self.assertFalse(valid_mock({**row, **patch}))
        for key in row:
            self.assertFalse(valid_mock({k: v for k, v in row.items() if k != key}))

    def test_offline_no_match_example(self):
        self.assertEqual(sample("SPEC.md"), {
            "tool": "lookup_official", "ok": True, "data": {"matches": []},
            "sources": [], "error": None,
        })

    def test_mock_configuration_example(self):
        config = dict(line.split("=", 1) for line in
                      (ROOT / ".env.example").read_text(encoding="utf-8").splitlines()
                      if line and not line.startswith("#"))
        self.assertTrue(config.get("MODEL_PROVIDER") == "mock")
        self.assertTrue(config.get("MODEL_API_KEY") == "")

    def proposal(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        links = re.findall(r"\[提案\]\((deliverables/proposal_draft_v[\d.]+\.pptx)\)", readme)
        if links:
            self.assertEqual(len(links), 1, "README must point to one rehearsal deck")
            return ROOT / links[0]
        drafts = sorted((ROOT / "deliverables").glob("proposal_draft_v*.pptx"))
        self.assertTrue(drafts, "No rehearsal proposal draft found in deliverables/")
        return drafts[-1]

    def test_proposal_draft_structure(self):
        path = self.proposal()
        self.assertLessEqual(path.stat().st_size, 10_000_000)
        with ZipFile(path) as deck:
            self.assertIsNone(deck.testzip())
            slides = ElementTree.fromstring(deck.read("ppt/presentation.xml"))
            count = len(slides.findall("./{*}sldIdLst/{*}sldId"))
            self.assertTrue(1 <= count <= 10)
            files = [p for p in deck.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", p)]
            self.assertEqual(count, len(files))
            for slide in files:
                ElementTree.fromstring(deck.read(slide))

    def test_rehearsal_assets(self):
        deck = self.proposal()
        image = deck.with_name(deck.stem.replace("proposal_draft", "architecture") + ".png")
        self.assertTrue(deck.with_suffix(".pdf").read_bytes().startswith(b"%PDF-"))
        self.assertTrue(image.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))
        with ZipFile(deck) as archive:
            cover = "".join(ElementTree.fromstring(archive.read("ppt/slides/slide1.xml")).itertext())
            for label in ("CLYM", "OC-SS-1095"):
                self.assertIn(label, cover)

    def test_subtitles_match_script(self):
        folder = ROOT / "deliverables"
        script = (folder / "DEMO_SCRIPT.md").read_text(encoding="utf-8")
        rows = re.findall(r"^\| (\d\d:\d\d)–(\d\d:\d\d) \| [^|]+ \| (.+?) \|$", script, re.M)
        self.assertTrue(rows)
        data = (folder / "demo_zh-HK.srt").read_text(encoding="utf-8-sig")
        previous = "00:00:00,000"
        narration = []
        for index, block in enumerate(data.strip().split("\n\n"), 1):
            number, timing, *lines = block.splitlines()
            self.assertEqual(number, str(index))
            start, end = timing.split(" --> ")
            self.assertRegex(end, r"^00:[0-5]\d:[0-5]\d,\d{3}$")
            self.assertLessEqual(previous, start)
            self.assertLess(start, end)
            previous = end
            self.assertTrue("".join(lines).strip())
            narration.extend(lines)
        self.assertEqual(previous, "00:" + rows[-1][1] + ",000")
        self.assertEqual("".join(narration), "".join(row[2] for row in rows))

    def test_final_proposal_pptx_integrity(self):
        path = ROOT / "deliverables" / "OC-SS-1095_CLYM_Proposal.pptx"
        self.assertTrue(path.exists(), "Final 10-slide Proposal PPTX missing")
        self.assertLessEqual(path.stat().st_size, 10_000_000)
        with ZipFile(path) as deck:
            self.assertIsNone(deck.testzip())
            slides = ElementTree.fromstring(deck.read("ppt/presentation.xml"))
            count = len(slides.findall("./{*}sldIdLst/{*}sldId"))
            self.assertEqual(count, 10)
            all_text = []
            for idx in range(1, count + 1):
                xml = deck.read(f"ppt/slides/slide{idx}.xml")
                all_text.append("".join(ElementTree.fromstring(xml).itertext()))
            joined = "\n".join(all_text)
            self.assertIn("CLYM", joined)
            self.assertIn("OC-SS-1095", joined)
            self.assertNotIn("20 通過 / 1 Skip", joined)
            self.assertNotIn("香港新聞社", joined)
            self.assertNotIn("goodgoodbuddy.com", joined)

    def test_local_references(self):
        docs = [ROOT / "README.md", ROOT / "SPEC.md", Path(__file__).with_name("README.md")]
        for folder in ("docs", "deliverables"):
            docs.extend((ROOT / folder).glob("*.md"))
        for path in docs:
            for target in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
                if target.startswith(("http:", "https:", "#", "mailto:")):
                    continue
                item = (path.parent / target.split("#")[0]).resolve()
                self.assertTrue(item.is_relative_to(ROOT) and item.exists(), f"{path.name}: {target}")


if __name__ == "__main__":
    unittest.main()
