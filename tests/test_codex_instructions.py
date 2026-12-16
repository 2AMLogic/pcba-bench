"""Codex CLI instructions preserve isolated PATH order across macOS login-shell startup (#21)."""

import importlib.machinery
import importlib.util
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _load_instructions():
    loader = importlib.machinery.SourceFileLoader("bench_instructions", str(REPO / "bench" / "instructions"))
    spec = importlib.util.spec_from_loader("bench_instructions", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


class CodexInstructionsTest(unittest.TestCase):
    def _render(self, track):
        mod = _load_instructions()
        with tempfile.TemporaryDirectory() as tmp:
            runs_dir = Path(tmp) / "runs"
            run = {
                "run_id": "run--test",
                "track": track,
                "agent": "codex-cli / gpt-5",
                "boards": ["00-simple-led"],
                "minutes": 90,
            }
            return mod.render(run, "gpt-5", runs_dir)

    def test_kicad_tools_uses_isolated_zdotdir(self):
        md = self._render("kicad-tools")
        self.assertIn("ZDOTDIR=", md)
        self.assertIn("/.run--test/zdot/.zprofile", md)
        self.assertIn("/.run--test/kct/bin", md)

    def test_bare_uses_isolated_zdotdir(self):
        md = self._render("bare")
        self.assertIn("ZDOTDIR=", md)
        self.assertIn("/.run--test/zdot/.zprofile", md)
        self.assertIn("/.run--test/bin", md)


if __name__ == "__main__":
    unittest.main()
