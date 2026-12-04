import unittest
from tools.post.common import check_manifest

BASE = {
    "id": "demo-short",
    "stages": {
        "voice": {"engine": "Kokoro local TTS files (am_michael)", "lines": 2, "duration": "8.0s"},
        "audio": {"loudness": "-14.1 LUFS", "peak": "-2.4 dBFS"},
    },
    "voice_quality": {"wpm": 203.2, "melody_st": 10.2},
    "qa": {"checks": {
        "1080x1920": True, "30fps": True, "h264+aac": True,
        "duration_matches": True, "loudness_-14±1": True, "peak<=-1dBFS": True,
    }},
}

class SupportedVoicePolicyTests(unittest.TestCase):
    def test_house_local_kokoro_is_accepted_without_chatterbox(self):
        checks = check_manifest(BASE, "demo-short")
        self.assertTrue(checks["approved_voice"])

    def test_option3_remains_accepted(self):
        m = {**BASE, "stages": {**BASE["stages"], "voice": {
            "engine": "chatterbox exag0.7 cfg0.4 ref michael-ref.wav, flow", "lines": 2}},
            "voice_quality": {}}
        self.assertTrue(check_manifest(m, "demo-short")["approved_voice"])

    def test_unknown_engine_is_rejected(self):
        m = {**BASE, "stages": {**BASE["stages"], "voice": {"engine": "unknown provider", "lines": 2}}}
        with self.assertRaisesRegex(ValueError, "supported house-voice"):
            check_manifest(m, "demo-short")

    def test_kokoro_requires_metrics_and_audio_audit(self):
        m = {**BASE, "voice_quality": {"wpm": 10, "melody_st": 0}}
        with self.assertRaisesRegex(ValueError, "supported house-voice"):
            check_manifest(m, "demo-short")

if __name__ == "__main__":
    unittest.main()
