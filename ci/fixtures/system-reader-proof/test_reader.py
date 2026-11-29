import json
import tempfile
import unittest
from pathlib import Path
from cross_model_test_data import read_cross_model_json


class SourceReaderTest(unittest.TestCase):
    def test_reads_current_utf8_json_and_preserves_errors(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "data space.json"
            path.write_text('{"value":"é"}', encoding="utf-8")
            self.assertEqual(read_cross_model_json(path), {"value": "é"})
            path.write_text('{"value":2}', encoding="utf-8")
            self.assertEqual(read_cross_model_json(path), {"value": 2})
            path.write_text("{", encoding="utf-8")
            with self.assertRaises(json.JSONDecodeError):
                read_cross_model_json(path)
            with self.assertRaises(FileNotFoundError):
                read_cross_model_json(Path(root) / "missing.json")
