# Created and owned by Shoukhin.
"""Fixed ComfyUI routes and startup-reviewed workflow substitution."""
import copy,json,re,http.client,ssl
from urllib.parse import urlsplit
from pathlib import Path
def load(path):
    with Path(path).open("rb") as f:b=f.read(262145)
    if len(b)>262144:raise ValueError("file limit")
    return json.loads(b.decode("utf-8"))
def ident(x):
    if not isinstance(x,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",x):raise ValueError("invalid identifier")
    return x
def summarize_queue(d):
    if not isinstance(d,dict):raise ValueError("invalid queue response")
    a=d.get("queue_running");b=d.get("queue_pending")
    if not isinstance(a,list) or not isinstance(b,list) or len(a)+len(b)>10000:raise ValueError("invalid queue response")
    return {"running":len(a),"pending":len(b)}
def summarize_history(d,prompt_id):
    i=ident(prompt_id)
    if not isinstance(d,dict):raise ValueError("invalid history")
    if i not in d:return {"found":False,"completed":False}
    x=d[i]
    if not isinstance(x,dict):raise ValueError("invalid history")
    s=x.get("status",{})
    if not isinstance(s,dict) or type(s.get("completed",False)) is not bool:raise ValueError("invalid history status")
    st=s.get("status_str")
    if st not in ("success","error","running"):st="unknown"
    return {"found":True,"completed":s.get("completed",False),"state":st}
def template(d):
    if not isinstance(d,dict) or set(d)!={"workflow","text_node","seed_node"}:raise ValueError("template fields")
    g=d["workflow"];t=ident(d["text_node"]);s=ident(d["seed_node"])
    if not isinstance(g,dict) or not 1<=len(g)<=200 or len(json.dumps(g,allow_nan=False))>262144:raise ValueError("workflow limit")
    for k,v in g.items():
        ident(k)
        if not isinstance(v,dict) or not isinstance(v.get("class_type"),str) or not isinstance(v.get("inputs"),dict):raise ValueError("API workflow required")
    if t not in g or s not in g or g[t]["class_type"]!="CLIPTextEncode" or g[s]["class_type"]!="KSampler" or not isinstance(g[t]["inputs"].get("text"),str) or type(g[s]["inputs"].get("seed")) is not int:raise ValueError("unsupported selectors")
    return copy.deepcopy(d)
def prepare(d,prompt,seed):
    t=template(d)
    if not isinstance(prompt,str) or not prompt.strip() or len(prompt)>1000 or type(seed) is not int or not 0<=seed<2**63:raise ValueError("invalid prompt or seed")
    g=t["workflow"];g[t["text_node"]]["inputs"]["text"]=prompt;g[t["seed_node"]]["inputs"]["seed"]=seed
    return {"prompt":g}
def submitted(d):
    if not isinstance(d,dict) or d.get("node_errors"):raise ValueError("upstream submission rejected")
    return {"prompt_id":ident(d.get("prompt_id")),"submitted":True,"generation_verified":False}
class Client:
    def __init__(self,origin):
        if not isinstance(origin,str) or len(origin)>1000 or any(ord(c)<=32 or ord(c)==127 for c in origin) or "\\" in origin:raise ValueError("invalid origin")
        p=urlsplit(origin)
        if p.scheme not in ("http","https") or not p.hostname or p.username is not None or p.password is not None or p.path not in ("","/") or p.query or p.fragment:raise ValueError("root origin required")
        if p.scheme=="http" and p.hostname not in ("127.0.0.1","::1"):raise ValueError("HTTPS required off loopback")
        self.scheme=p.scheme;self.host=p.hostname;self.port=p.port if p.port is not None else 443 if p.scheme=="https" else 80
        if not 1<=self.port<=65535:raise ValueError("invalid port")
    def _request(self,method,path,body=None):
        c=http.client.HTTPSConnection(self.host,self.port,timeout=10,context=ssl.create_default_context()) if self.scheme=="https" else http.client.HTTPConnection(self.host,self.port,timeout=10)
        h={"Accept":"application/json","Accept-Encoding":"identity","Connection":"close"}
        try:
            payload=None
            if body is not None:h["Content-Type"]="application/json";payload=json.dumps(body,allow_nan=False).encode("utf-8")
            c.request(method,path,body=payload,headers=h);r=c.getresponse()
            if r.status!=200 or r.getheader("Content-Encoding","identity").lower()!="identity":raise ValueError("upstream request failed")
            b=r.read(2097153)
            if len(b)>2097152:raise ValueError("response limit")
            return json.loads(b.decode("utf-8"))
        finally:c.close()
    def queue(self):return summarize_queue(self._request("GET","/queue"))
    def history(self,i):return summarize_history(self._request("GET","/history/"+ident(i)),i)
    def submit(self,reviewed,prompt,seed):return submitted(self._request("POST","/prompt",prepare(reviewed,prompt,seed)))
