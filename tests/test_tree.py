import tempfile
import unittest
from pathlib import Path

from dirtree.store import connect, largest, record
from dirtree.tree import human_size, normalise_patterns, render, scan


class TreeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "src").mkdir()
        (self.root / "src" / "app.py").write_text("x = 1\n")
        (self.root / ".git").mkdir()
        (self.root / ".git" / "config").write_text("noise\n")
        (self.root / "big.bin").write_bytes(b"0" * 4096)

    def tearDown(self):
        self.tmp.cleanup()

    def test_ignores_patterns(self):
        result = scan(self.root, ignore=(".git",))
        names = [entry.name for entry in result.entries]
        self.assertNotIn(".git", names)

    def test_depth_prunes(self):
        result = scan(self.root, depth=0, ignore=())
        src = next(entry for entry in result.entries if entry.name == "src")
        self.assertTrue(src.pruned)
        self.assertEqual(src.children, [])

    def test_render_marks_pruned(self):
        text = render(scan(self.root, depth=0, ignore=()))
        self.assertIn("[pruned]", text)

    def test_min_size_filters(self):
        result = scan(self.root, depth=2, ignore=(), min_size=2048)
        names = [entry.name for entry in result.entries if not entry.is_dir]
        self.assertEqual(names, ["big.bin"])

    def test_patterns_split_commas(self):
        self.assertEqual(normalise_patterns([".git,node_modules"]), (".git", "node_modules"))

    def test_human_size(self):
        self.assertEqual(human_size(512), "512B")
        self.assertEqual(human_size(4096), "4.0K")


class StoreTest(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "tree"
            root.mkdir()
            (root / "a.txt").write_text("hello\n")
            result = scan(root, ignore=())
            conn = connect(Path(tmp) / "db.sqlite3")
            scan_id = record(conn, result, 2)
            self.assertEqual(scan_id, 1)
            rows = largest(conn, 5)
            self.assertEqual(rows[0]["name"], "a.txt")


if __name__ == "__main__":
    unittest.main()
