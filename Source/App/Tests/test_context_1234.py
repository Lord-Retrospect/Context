import sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import empire_data

class Context1234Tests(unittest.TestCase):
    def test_latest_snapshot_is_not_extrapolated_to_2026(self):
        rows = [
            {"Year": 1900, "Name": "Documented polity", "AreaSqKM": 10, "Color": "#112233"},
        ]
        segments = empire_data.dominant_segments(rows)
        self.assertEqual(len(segments), 1)
        self.assertEqual((segments[0]["start"], segments[0]["end"]), (1900, 1900))
        self.assertEqual(segments[0]["name"], "Documented polity")

    def test_intervals_end_before_next_snapshot_and_final_year_is_evidence_bounded(self):
        rows = [
            {"Year": 1000, "Name": "Earlier polity", "AreaSqKM": 10, "Color": "#112233"},
            {"Year": 1100, "Name": "Later polity", "AreaSqKM": 20, "Color": "#223344"},
        ]
        segments = empire_data.dominant_segments(rows)
        self.assertEqual((segments[0]["start"], segments[0]["end"]), (1000, 1099))
        self.assertEqual((segments[1]["start"], segments[1]["end"]), (1100, 1100))

    def test_timeline_supports_a_documented_2026_snapshot(self):
        rows = [{"Year": 2026, "Name": "Current documented polity", "AreaSqKM": 30, "Color": "#334455"}]
        segments = empire_data.dominant_segments(rows)
        self.assertEqual((segments[0]["start"], segments[0]["end"]), (2026, 2026))

if __name__ == "__main__":
    unittest.main()
