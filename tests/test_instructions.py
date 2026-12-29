"""Operator instructions per harness: Codex CLI's login shell keeps the run's bin first; Claude Code is untouched."""

import os
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "bench"))
INSTRUCTIONS = runpy.run_path(str(REPO / "bench" / "instructions"))
RENDER, KCT_VERSION = INSTRUCTIONS["render"], INSTRUCTIONS["KCT_VERSION"]
RID = "run--abc123"
SIDE = f"~/pcba-bench-runs/.{RID}"
TRACKS = {"kicad-tools-cli": ("kct/bin", f"kicad-tools {KCT_VERSION}", 0),
          "bare": ("bin", "kct is not available in this run", 127)}
A3_CHECKS = [f"ls ~/pcba-bench-runs/{RID}                       # boards/  deliverables/  PROMPT.md   (nothing else visible)",
             f"ls ~/pcba-bench-runs/{RID}/boards | wc -l        # 1",
             f"find ~/pcba-bench-runs/{RID}/deliverables -type f | wc -l   # 0",
             "ls ~/.claude/CLAUDE.md ~/.codex/AGENTS.md 2>/dev/null   # global instruction files would leak in: move them aside for the run"]


def render(track, harness="codex-cli", runs_dir=None):
    run = {"run_id": RID, "track": track, "harness": harness, "model": "m-1", "agent": f"{harness} / m-1",
           "minutes": None, "ceiling_minutes": 480, "branch": f"run/{RID}", "boards": ["00-simple-led"]}
    return RENDER(run, None, runs_dir or Path.home() / "pcba-bench-runs")


def block(text, heading):
    """The lines of the ```bash block under `heading`."""
    return text.split(f"### {heading}")[1].split("```bash\n")[1].split("\n```")[0].splitlines()


def launch_env(bindir):
    return f"ZDOTDIR={SIDE}/zsh PATH={SIDE}/{bindir}:$PATH CODEX_HOME={SIDE}/codex-home"


class CodexInstructionsTest(unittest.TestCase):
    def test_setup_and_launch_isolate_the_login_shell(self):
        for track, (bindir, _, _) in TRACKS.items():
            with self.subTest(track=track):
                text = render(track)
                setup = block(text, "A2. Harness: Codex CLI, isolated")
                self.assertIn(f"mkdir -p {SIDE}/zsh", setup)
                self.assertIn(r"""printf '%s\n' 'export PATH="${ZDOTDIR:h}/""" + bindir + r""":$PATH"' """
                              + f"> {SIDE}/zsh/.zprofile", setup)
                self.assertIn(f"cd ~/pcba-bench-runs/{RID} && {launch_env(bindir)} codex -m m-1 "
                              "--dangerously-bypass-approvals-and-sandbox", text)

    def test_pre_flight_checks_a_login_shell_in_the_launch_environment(self):
        for track, (bindir, expected, _) in TRACKS.items():
            with self.subTest(track=track):
                checks = block(render(track), "A3. Pre-flight checks")
                self.assertIn(f"{launch_env(bindir)} zsh -lc 'command -v kct && kct --version'"
                              f"   # must print {SIDE}/{bindir}/kct, then: {expected}", checks)


class OtherHarnessesTest(unittest.TestCase):
    def assert_untouched(self, text, bindir):
        for added in ("ZDOTDIR", "zsh -lc", ".zprofile", "command -v kct"):
            self.assertNotIn(added, text)
        self.assertEqual(block(text, "A3. Pre-flight checks"), A3_CHECKS)
        self.assertIn(f"PATH={SIDE}/{bindir}:$PATH", text)

    def test_claude_code_text_is_unchanged(self):
        for track, (bindir, _, _) in TRACKS.items():
            with self.subTest(track=track):
                text = render(track, "claude-code")
                self.assert_untouched(text, bindir)
                self.assertIn(f"cd ~/pcba-bench-runs/{RID} && PATH={SIDE}/{bindir}:$PATH claude --model m-1 "
                              "--dangerously-skip-permissions --strict-mcp-config "
                              f"--mcp-config {SIDE}/mcp.json --disable-slash-commands --setting-sources project",
                              text)

    def test_other_harness_text_is_unchanged(self):
        for harness in ("opencode", "other"):
            with self.subTest(harness=harness):
                self.assert_untouched(render("bare", harness), "bin")


class NoMcpServerTest(unittest.TestCase):
    """No new run's prompt or setup refers to the `kct` MCP server (PROTOCOL.md §3, §10)."""

    def test_command_line_track_installs_kct_and_registers_no_server(self):
        for harness, setup in (("claude-code", '{"mcpServers": {}}'), ("codex-cli", "codex mcp list   # nothing listed")):
            with self.subTest(harness=harness):
                text = render("kicad-tools-cli", harness)
                self.assertIn(f"'kicad-tools[native,parts]=={KCT_VERSION}'", text)
                self.assertIn(f"PATH={SIDE}/kct/bin:$PATH", text)
                self.assertIn(setup, text)
                self.assertIn("type `/mcp`: no servers may be listed.", text)
                self.assertNotIn("kct mcp", text)

    def test_current_supplements_and_containers_name_no_server_and_one_version(self):
        files = [*(REPO / "prompts").rglob("*.md"), *(REPO / "container" / "tracks").glob("*.Dockerfile")]
        for path in files:
            with self.subTest(path=path.name):
                self.assertNotIn("kct mcp", path.read_text())
        self.assertIn(f"(`kct`) {KCT_VERSION}**", (REPO / "prompts/tools/kicad-tools-cli.md").read_text())
        self.assertIn(f"ARG KCT_VERSION={KCT_VERSION}\n",
                      (REPO / "container/tracks/claude-code-kicad-tools-cli.Dockerfile").read_text())

    def test_retired_track_cannot_be_started_or_set_up(self):
        with self.assertRaisesRegex(SystemExit, "kicad-tools track is retired.*use kicad-tools-cli"):
            INSTRUCTIONS["refuse_retired"]("kicad-tools")
        started = subprocess.run(
            [sys.executable, str(REPO / "bench" / "start"), "--harness", "claude-code", "--model", "m",
             "--track", "kicad-tools", "--tools", str(REPO / "prompts/tools/bare.md"), "--no-branch"],
            capture_output=True, text=True, check=False)
        self.assertEqual(started.returncode, 2)
        self.assertIn("kicad-tools track is retired", started.stderr)


@unittest.skipUnless(shutil.which("zsh"), "needs zsh")
class LoginShellIsolationTest(unittest.TestCase):
    """Runs the generated setup and check lines in a login shell, against a host `kct` that `~/.zprofile` puts first."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.runs = Path(temp.name) / '16" boards'  # a quote and a space must stay literal in the profile
        self.side = self.runs / f".{RID}"
        self.home = Path(temp.name) / "home"
        host_bin = self.home / ".homebrew" / "bin"
        host_bin.mkdir(parents=True)
        (self.home / ".zprofile").write_text('export PATH="$HOME/.homebrew/bin:$PATH"\n')
        (host_bin / "kct").write_text("#!/bin/sh\necho host kct\n")
        (host_bin / "kct").chmod(0o755)
        self.env = {k: v for k, v in os.environ.items() if k != "ZDOTDIR"} | {"HOME": str(self.home)}

    def sh(self, line):
        return subprocess.run(["sh", "-c", line], env=self.env, capture_output=True, text=True, check=False)

    def test_the_check_line_passes_only_with_the_private_zdotdir(self):
        host_kct = str(self.home / ".homebrew" / "bin" / "kct")
        for track, (bindir, expected, status) in TRACKS.items():
            with self.subTest(track=track):
                text = render(track, runs_dir=self.runs)
                run_kct = self.side / bindir / "kct"
                run_kct.parent.mkdir(parents=True, exist_ok=True)   # both kct tracks share the venv
                run_kct.write_text("#!/bin/sh\n" + (f'echo "{expected}"\n' if status == 0 else
                                                    f'echo "{expected}" >&2\nexit {status}\n'))
                run_kct.chmod(0o755)
                for line in block(text, "A2. Harness: Codex CLI, isolated"):
                    if line.endswith(("/zsh", "/zsh/.zprofile")):
                        self.assertEqual(self.sh(line).returncode, 0, line)
                check, = [line for line in block(text, "A3. Pre-flight checks") if " zsh -lc " in line]
                launch = check.split(" zsh -lc ", 1)[0]
                launch_path_only = launch[launch.index("PATH="):]
                self.assertEqual(self.sh(f"{launch_path_only} zsh -lc 'command -v kct'").stdout.strip(), host_kct)
                zdotdir_only = launch.split(" PATH=", 1)[0]
                self.assertEqual(self.sh(f"{zdotdir_only} zsh -lc 'command -v kct'").stdout.strip(), str(run_kct))
                result = self.sh(check)
                self.assertEqual(result.stdout.splitlines(), [str(run_kct)] + ([expected] if status == 0 else []))
                self.assertEqual(result.stderr.strip(), "" if status == 0 else expected)
                self.assertEqual(result.returncode, status)


if __name__ == "__main__":
    unittest.main()
