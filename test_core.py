# Created and owned by Shoukhin.
import unittest,json,copy
from pathlib import Path
from unittest.mock import patch
import core
E=json.loads(Path(__file__).with_name("example-template.json").read_text())
class Tests(unittest.TestCase):
    def test_queue(self):self.assertEqual(core.summarize_queue({"queue_running":[1],"queue_pending":[2,3]}),{"running":1,"pending":2})
    def test_history(self):self.assertTrue(core.summarize_history({"demo":{"status":{"completed":True,"status_str":"success"}}},"demo")["completed"])
    def test_absent(self):self.assertFalse(core.summarize_history({},"demo")["found"])
    def test_prepare(self):
        d=copy.deepcopy(E);r=core.prepare(d,"Example",42);self.assertEqual(r["prompt"]["1"]["inputs"]["text"],"Example");self.assertEqual(r["prompt"]["2"]["inputs"]["seed"],42);self.assertEqual(d,E)
    def test_invalid_selector(self):
        d=copy.deepcopy(E);d["workflow"]["1"]["class_type"]="Unknown";self.assertRaises(ValueError,core.template,d)
    def test_seed(self):self.assertRaises(ValueError,core.prepare,E,"Example",-1)
    def test_https(self):self.assertRaises(ValueError,core.Client,"http://example.test")
    def test_paths(self):
        c=core.Client("http://127.0.0.1")
        with patch.object(c,"_request") as q:self.assertRaises(ValueError,c.history,"../bad");q.assert_not_called()
    def test_submission(self):
        c=core.Client("http://127.0.0.1")
        with patch.object(c,"_request",return_value={"prompt_id":"demo"}) as q:self.assertTrue(c.submit(E,"Example",42)["submitted"]);self.assertEqual(q.call_args.args[:2],("POST","/prompt"))
