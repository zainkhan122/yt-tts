import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import preflight


class PublishPreflightTests(unittest.TestCase):
    def test_unqueued_review_is_advisory_not_a_false_block(self):
        with tempfile.TemporaryDirectory() as temp:
            queue_file = Path(temp) / "publish.json"
            queue_file.write_text(json.dumps({"items": []}))
            with patch.object(preflight, "QUEUE", queue_file):
                result = preflight.check_publish_integrity("demo-short")
        self.assertEqual(result[0]["status"], "NOTE")
        self.assertIn("after enqueue", result[0]["detail"])

    def test_all_downstream_failures_are_reported_together(self):
        with tempfile.TemporaryDirectory() as temp:
            queue_file = Path(temp) / "publish.json"
            queue_file.write_text(json.dumps({"items": [{"video_id": "demo-short", "approval": "held"}]}))
            with patch.object(preflight, "QUEUE", queue_file), \
                 patch("tools.ship.check", return_value=["panel hash drift"]), \
                 patch("tools.house_outro_gate.errors_for", return_value=["outro receipt missing"]), \
                 patch("tools.dedicated_cover_gate.errors_for", return_value=["cover receipt missing"]), \
                 patch("tools.post.media.read_kit", side_effect=ValueError("unsupported voice audit")):
                result = preflight.check_publish_integrity("demo-short")
        blockers = [x["detail"] for x in result if x["status"] == "BLOCK"]
        self.assertEqual(len(blockers), 4)
        self.assertTrue(any("panel hash drift" in x for x in blockers))
        self.assertTrue(any("outro receipt missing" in x for x in blockers))
        self.assertTrue(any("cover receipt missing" in x for x in blockers))
        self.assertTrue(any("unsupported voice audit" in x for x in blockers))

    def test_valid_pinned_kit_and_all_receipts_pass_together(self):
        item = {"video_id": "demo-short", "approval": "approved"}
        manifest = {"qa": {"checks": {"1080x1920": True, "approved_voice": True}}}
        with tempfile.TemporaryDirectory() as temp:
            queue_file = Path(temp) / "publish.json"
            queue_file.write_text(json.dumps({"items": [item]}))
            with patch.object(preflight, "QUEUE", queue_file), \
                 patch("tools.ship.check", return_value=[]), \
                 patch("tools.house_outro_gate.errors_for", return_value=[]), \
                 patch("tools.dedicated_cover_gate.errors_for", return_value=[]), \
                 patch("tools.post.media.read_kit", return_value=manifest):
                result = preflight.check_publish_integrity("demo-short")
        self.assertTrue(any(x["status"] == "PASS" and x["check"] == "publish_integrity" for x in result))
        self.assertFalse(any(x["status"] == "BLOCK" for x in result))


if __name__ == "__main__":
    unittest.main()
