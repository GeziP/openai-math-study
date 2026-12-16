import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build  # noqa: E402
import preview  # noqa: E402


def touch(path, when):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not os.path.exists(path):
        open(path, "w").close()
    os.utime(path, (when, when))


class StaleInputs(unittest.TestCase):
    """改完源文件却忘了重新构建，预览出来的是旧页面。preview.py 要在启动时说一声。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = os.path.join(self._tmp.name, "repo")
        self.site = os.path.join(self._tmp.name, "site")
        for rel in ("src/001.txt", "labs_src/lab-a.html", "assets/style.css", "data/families.json", "tools/build.py", "tools/art.py"):
            touch(os.path.join(self.root, rel), 1000)
        touch(os.path.join(self.site, preview.MARK), 2000)

    def check(self):
        return preview.stale_inputs(self.site, root=self.root)

    def test_fresh_site_is_quiet(self):
        self.assertEqual(self.check(), [])

    def test_edited_source_is_reported(self):
        touch(os.path.join(self.root, "src/001.txt"), 3000)
        self.assertEqual(self.check(), ["src/001.txt"])

    def test_newest_first_and_every_input_is_watched(self):
        for i, rel in enumerate(("src/001.txt", "labs_src/lab-a.html", "assets/style.css", "data/families.json", "tools/build.py", "tools/art.py")):
            touch(os.path.join(self.root, rel), 3000 + i)
        self.assertEqual(self.check(), ["tools/art.py", "tools/build.py", "data/families.json", "assets/style.css", "labs_src/lab-a.html", "src/001.txt"])

    def test_new_file_in_a_source_dir_counts(self):
        touch(os.path.join(self.root, "src/386.txt"), 3000)
        self.assertEqual(self.check(), ["src/386.txt"])

    def test_one_second_of_slack(self):
        touch(os.path.join(self.root, "src/001.txt"), 2001)
        self.assertEqual(self.check(), [])

    def test_unrelated_files_are_ignored(self):
        touch(os.path.join(self.root, "README.md"), 3000)
        touch(os.path.join(self.root, "docs/img/home.png"), 3000)
        touch(os.path.join(self.root, "tools/shots.py"), 3000)
        self.assertEqual(self.check(), [])

    def test_site_not_made_by_build_is_not_judged(self):
        os.remove(os.path.join(self.site, preview.MARK))
        touch(os.path.join(self.root, "src/001.txt"), 3000)
        self.assertEqual(self.check(), [])

    def test_missing_inputs_do_not_crash(self):
        os.remove(os.path.join(self.root, "tools/art.py"))
        self.assertEqual(self.check(), [])


class MarkerContract(unittest.TestCase):
    def test_preview_and_build_agree_on_the_marker_name(self):
        self.assertEqual(preview.MARK, build.MARK)

    def test_every_watched_input_exists_in_the_repo(self):
        for rel in preview.INPUTS:
            self.assertTrue(os.path.exists(os.path.join(preview.ROOT, rel)), rel)


if __name__ == "__main__":
    unittest.main()
