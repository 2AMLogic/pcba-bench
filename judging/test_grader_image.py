"""Check the image selected by the preparation and finalization workflow."""

import os
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch


FLOW = Path(__file__).resolve().with_name("flow.py")


class GraderImage(unittest.TestCase):
    def test_docker_inspects_and_runs_the_selected_image(self):
        pinned = "pcba-local/grader@sha256:" + "a" * 64
        for override, expected in [(None, "pcba-bench/base"), (pinned, pinned)]:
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
