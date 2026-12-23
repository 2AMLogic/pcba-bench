"""bench/scrub: the rules that find and replace a home directory's spellings and a user name."""

import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "bench"))
import scrub  # noqa: E402

HOME_DIR, USER = "/Users/someone", "someone"


def replace(text: str, homes: list[str], users: tuple[str, ...] = ()) -> str:
    for pattern, repl in scrub.patterns(homes, users):
        text = pattern.sub(repl, text)
    return text


class ScrubRulesTest(unittest.TestCase):
    def test_every_spelling_of_a_home_directory_becomes_a_placeholder(self):
        slashed, dashed = HOME_DIR.replace("/", r"\/"), HOME_DIR.replace("/", "-")
        text = (f"cd {HOME_DIR}/runs; cwd:{slashed}/x; "
                f"projects/{dashed}-runs/run--12345678/memory")
        self.assertEqual(replace(text, [HOME_DIR]),
                         "cd $HOME/runs; cwd:$HOME/x; projects/-Users-<user>-runs/run--12345678/memory")

    def test_a_user_name_is_replaced_only_as_a_whole_word(self):
        self.assertEqual(replace("drwxr-xr-x 12 someone staff; someones; Someone1", [HOME_DIR], [USER]),
                         "drwxr-xr-x 12 <user> staff; someones; Someone1")

    def test_leaks_lists_text_files_zip_members_and_a_file_named_zip_that_is_not_one(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            (out / "transcript.jsonl").write_text(f'{{"cwd":"{HOME_DIR}/runs"}}\n')
            (out / "notes.md").write_text("nothing here\n")
            with zipfile.ZipFile(out / "fab.zip", "w") as archive:
                archive.writestr("fab/gerbers.txt", f"made in {HOME_DIR.replace('/', '-')}-runs\n")
            (out / "broken.zip").write_bytes(f"not an archive: {HOME_DIR}\n".encode())
            self.assertEqual(scrub.leaks(out, scrub.spellings(HOME_DIR)),
                             ["broken.zip", "fab.zip:fab/gerbers.txt", "transcript.jsonl"])


if __name__ == "__main__":
    unittest.main()
