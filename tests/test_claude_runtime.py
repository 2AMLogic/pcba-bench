import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import tomllib
import unittest


ROOT = Path(__file__).resolve().parents[1]
VERIFY = ROOT / "judging/verify-claude-runtime"
PANEL = tomllib.loads((ROOT / "judging/panel.toml").read_text())
MODEL = next(row["model"] for row in PANEL["judge"] if row["vendor"] == "anthropic")


def events(session="one", billed=None):
    return [
        {"type": "system", "subtype": "init", "session_id": session},
        {"type": "assistant", "session_id": session, "message": {"model": MODEL, "content": ["private fixture text"]}},
        {"type": "result", "subtype": "success", "session_id": session, "is_error": False,
         "modelUsage": billed if billed is not None else {MODEL: {"canonicalModel": MODEL}}},
    ]


class VerifyClaudeRuntime(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def stream(self, name, records):
        path = self.folder / name
        path.write_bytes(b"".join(json.dumps(row).encode() + b"\n" for row in records))
        return path

    def verify(self, *args):
        return subprocess.run([str(VERIFY), *map(str, args)], text=True, capture_output=True)

    def test_several_native_results_and_resumed_turn(self):
        a = self.stream("one.jsonl", events() + events())
        b = self.stream("two.jsonl", events())
        proc = self.verify("--session-id", "one", a, b)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        receipt = json.loads(proc.stdout)
        self.assertEqual([r["results"] for r in receipt["turns"]], [2, 1])
        self.assertEqual(receipt["turns"][0]["sha256"], hashlib.sha256(a.read_bytes()).hexdigest())
        self.assertNotIn("private fixture text", proc.stdout)

    def test_mixed_models_detected_in_both_sources(self):
        for kind in ("usage", "assistant", "canonical"):
            with self.subTest(kind=kind):
                rows = events()
                if kind == "usage":
                    rows[2]["modelUsage"]["helper"] = {"outputTokens": 100}
                elif kind == "assistant":
                    rows[1]["message"]["model"] = "helper"
                else:
                    rows[2]["modelUsage"][MODEL]["canonicalModel"] = "helper"
                proc = self.verify(self.stream("mixed.jsonl", rows))
                self.assertNotEqual(proc.returncode, 0)
                self.assertIn("helper", proc.stderr)

    def test_incomplete_and_missing_evidence(self):
        for records in (events()[:-1], events() + events()[:2], events()[:-1] + events(), events(billed={}), events()[2:]):
            with self.subTest(records=records):
                self.assertNotEqual(self.verify(self.stream("incomplete.jsonl", records)).returncode, 0)

    def test_wrong_session_and_duplicate_turns(self):
        a = self.stream("one.jsonl", events())
        b = self.stream("two.jsonl", events("two"))
        self.assertNotEqual(self.verify(a, b).returncode, 0)
        self.assertNotEqual(self.verify("--session-id", "other", a).returncode, 0)
        self.assertNotEqual(self.verify(a, a).returncode, 0)


if __name__ == "__main__":
    unittest.main()
