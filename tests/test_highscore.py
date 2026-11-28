import json
import tempfile
import unittest
from pathlib import Path

from tetris.highscore import load_best, save_best


class HighscoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "best.json"

    def tearDown(self):
        self.tmp.cleanup()

    def test_missing_file_reads_zero(self):
        self.assertEqual(load_best(self.path), 0)

    def test_save_then_load(self):
        self.assertEqual(save_best(1500, self.path), 1500)
        self.assertEqual(load_best(self.path), 1500)

    def test_lower_score_does_not_overwrite(self):
        save_best(1500, self.path)
        self.assertEqual(save_best(900, self.path), 1500)
        self.assertEqual(load_best(self.path), 1500)

    def test_equal_score_keeps_stored(self):
        save_best(1500, self.path)
        self.assertEqual(save_best(1500, self.path), 1500)

    def test_corrupt_file_reads_zero(self):
        self.path.write_text("not json", encoding="utf-8")
        self.assertEqual(load_best(self.path), 0)

    def test_negative_stored_value_reads_zero(self):
        self.path.write_text(json.dumps({"best": -5}), encoding="utf-8")
        self.assertEqual(load_best(self.path), 0)

    def test_missing_parent_dir_is_created(self):
        nested = Path(self.tmp.name) / "a" / "b" / "best.json"
        self.assertEqual(save_best(300, nested), 300)
        self.assertEqual(load_best(nested), 300)
