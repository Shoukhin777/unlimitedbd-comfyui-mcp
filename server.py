# Created and owned by Shoukhin.
import argparse,anyio
from typing import Any
from mcp.server import MCPServer
from mcp.types import ToolAnnotations
import core
def make_server(client,reviewed=None):
    mcp=MCPServer("unlimitedbd-comfyui-mcp",version="0.1.0",instructions="Only fixed routes on the trusted configured ComfyUI instance. Submission is disabled by default. A reviewed template never guarantees safe behavior of custom nodes.")
    read=ToolAnnotations(readOnlyHint=True,destructiveHint=False,idempotentHint=True,openWorldHint=True)
    write=ToolAnnotations(readOnlyHint=False,destructiveHint=False,idempotentHint=False,openWorldHint=True)
    gate=anyio.Semaphore(1)
    @mcp.tool(annotations=read,structured_output=True)
    async def queue_status()->dict[str,Any]:
        """Report pending and running counts without revealing workflow contents."""
        try:return await anyio.to_thread.run_sync(client.queue)
        except Exception:raise ValueError("queue unavailable") from None
    @mcp.tool(annotations=read,structured_output=True)
    async def prompt_status(prompt_id:str)->dict[str,Any]:
        """Report completion and status for an explicit prompt ID."""
        try:return await anyio.to_thread.run_sync(client.history,prompt_id)
        except Exception:raise ValueError("history unavailable") from None
    @mcp.tool(annotations=read,structured_output=True)
    def capabilities()->dict[str,Any]:
        """Report whether an operator enabled template submission."""
        return {"submission_enabled":reviewed is not None,"generation_verified":False}
    if reviewed is not None:
        @mcp.tool(annotations=write,structured_output=True)
        async def submit_reviewed_workflow(prompt:str,seed:int)->dict[str,Any]:
            """Queue one operator-reviewed template with only text and seed substituted. May consume GPU resources."""
            try:
                async with gate:return await anyio.to_thread.run_sync(client.submit,reviewed,prompt,seed)
            except Exception:raise ValueError("submission failed or uncertain; check queue before retry") from None
    return mcp
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--origin",required=True);p.add_argument("--allow-submit",action="store_true");p.add_argument("--template");a=p.parse_args()
    try:
        c=core.Client(a.origin)
        if a.allow_submit!=bool(a.template):raise ValueError("explicit submission opt-in and template required")
        t=core.template(core.load(a.template)) if a.allow_submit else None
    except (OSError,ValueError,TypeError,KeyError):p.error("invalid operator configuration")
    make_server(c,t).run(transport="stdio")
