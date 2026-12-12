# Created and owned by Shoukhin.
import unittest,sys,json,threading
from pathlib import Path
from http.server import HTTPServer,BaseHTTPRequestHandler
try:from mcp import Client,StdioServerParameters
except ImportError:Client=None
P=Path(__file__).parent
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def payload(self,d):
        b=json.dumps(d).encode();self.send_response(200);self.send_header("Content-Length",str(len(b)));self.end_headers();self.wfile.write(b)
    def do_GET(self):
        if self.path=="/queue":self.payload({"queue_running":[["synthetic"]],"queue_pending":[]})
        elif self.path=="/history/demo":self.payload({"demo":{"status":{"completed":True,"status_str":"success"}}})
        else:self.send_error(404)
    def do_POST(self):
        if self.path!="/prompt":self.send_error(404);return
        n=int(self.headers["Content-Length"]);d=json.loads(self.rfile.read(n))
        self.server.requests.append(d);self.payload({"prompt_id":"demo"})
@unittest.skipIf(Client is None,"MCP SDK unavailable")
class ProtocolTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.s=HTTPServer(("127.0.0.1",0),Handler);self.s.requests=[];self.t=threading.Thread(target=self.s.serve_forever,daemon=True);self.t.start()
    def tearDown(self):self.s.shutdown();self.s.server_close();self.t.join(5)
    def params(self,write=False):
        args=["-B",str(P/"server.py"),"--origin","http://127.0.0.1:"+str(self.s.server_port)]
        if write:args+=["--allow-submit","--template",str(P/"example-template.json")]
        return StdioServerParameters(command=sys.executable,args=args,cwd=str(P))
    async def test_default_tools(self):
        async with Client(self.params(),read_timeout_seconds=15) as c:
            r=await c.list_tools();self.assertEqual({x.name for x in r.tools},{"queue_status","prompt_status","capabilities"})
    async def test_queue(self):
        async with Client(self.params(),read_timeout_seconds=15) as c:
            r=await c.call_tool("queue_status",{});self.assertFalse(r.is_error);self.assertEqual(r.structured_content["running"],1)
    async def test_history(self):
        async with Client(self.params(),read_timeout_seconds=15) as c:
            r=await c.call_tool("prompt_status",{"prompt_id":"demo"});self.assertFalse(r.is_error);self.assertTrue(r.structured_content["completed"])
    async def test_denial(self):
        async with Client(self.params(),read_timeout_seconds=15) as c:
            r=await c.call_tool("submit_reviewed_workflow",{"prompt":"Demo","seed":42});self.assertTrue(r.is_error);self.assertEqual(self.s.requests,[])
    async def test_opt_in_submission(self):
        async with Client(self.params(True),read_timeout_seconds=15) as c:
            r=await c.call_tool("submit_reviewed_workflow",{"prompt":"Demo","seed":42});self.assertFalse(r.is_error);self.assertFalse(r.structured_content["generation_verified"]);self.assertEqual(self.s.requests[0]["prompt"]["2"]["inputs"]["seed"],42)
