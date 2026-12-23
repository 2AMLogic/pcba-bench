"""Check the image selected by the preparation and finalization workflow and by bench/curve."""

import io
import os
from pathlib import Path
import runpy
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch


REPO = Path(__file__).resolve().parents[1]
FLOW = REPO / "judging" / "flow.py"
CURVE = REPO / "bench" / "curve"
sys.path.insert(0, str(REPO / "bench"))
PINNED = "pcba-local/grader@sha256:" + "a" * 64


class GraderImage(unittest.TestCase):
    def test_docker_inspects_and_runs_the_selected_image(self):
        for override, expected in [(None, "pcba-bench/base"), (PINNED, PINNED)]:
            with self.subTest(override=override), patch.dict(os.environ), tempfile.TemporaryDirectory() as tmp:
                os.environ.pop("PCBA_BENCH_LCSC_SNAPSHOT", None)
                os.environ.pop("PCBA_BENCH_LCSC_SHA256", None)
                if override is None:
                    os.environ.pop("PCBA_BENCH_GRADER_IMAGE", None)
                else:
                    os.environ["PCBA_BENCH_GRADER_IMAGE"] = override
                grade = runpy.run_path(str(FLOW))["run_grader"]
                root = Path(tmp)
                output = root / "packs"
                evidence = output / "synthetic-board" / "evidence"
                evidence.mkdir(parents=True)
                (evidence / "summary.json").write_text("{}")
                with patch.dict(grade.__globals__, {"submission_dir": lambda _: root,
                                                    "attempted": lambda _: ["synthetic-board"]}), \
                     patch("shutil.which", return_value="/usr/bin/docker"), \
                     patch("subprocess.run") as docker:
                    docker.return_value.returncode = 0
                    grade("synthetic-run", output)
                inspect, run = [call.args[0] for call in docker.call_args_list]
                self.assertEqual(inspect, ["docker", "image", "inspect", expected])
                self.assertEqual(run[run.index("bash") - 1], expected)
                self.assertNotIn("--network", run)
                self.assertNotIn("--no-network", run[-1].split())

    def test_curve_inspects_and_runs_the_selected_image(self):
        archive = io.BytesIO()
        with tarfile.open(fileobj=archive, mode="w"):
            pass
        for override, expected in [(None, "pcba-bench/base"), (PINNED, PINNED)]:
            with self.subTest(override=override), patch.dict(os.environ), patch.dict(sys.modules), \
                 tempfile.TemporaryDirectory() as tmp:
                os.environ.pop("PCBA_BENCH_GRADER_IMAGE", None)
                if override is not None:
                    os.environ["PCBA_BENCH_GRADER_IMAGE"] = override
                sys.modules.pop("flow", None)
                grade = runpy.run_path(str(CURVE))["grade"]
                with patch.dict(grade.__globals__, {"git": lambda *_, **__: archive.getvalue()}), \
                     patch("shutil.which", return_value="/usr/bin/docker"), \
                     patch("subprocess.run") as docker:
                    docker.return_value.returncode = 0
                    grade({"synthetic-tree": "synthetic-board"}, Path(tmp), False)
                inspect, run = [call.args[0] for call in docker.call_args_list]
                self.assertEqual(inspect, ["docker", "image", "inspect", expected])
                self.assertEqual(run[run.index("bash") - 1], expected)
