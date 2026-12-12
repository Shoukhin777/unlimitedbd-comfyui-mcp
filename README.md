# UnlimitedBD ComfyUI MCP

Created and owned by Shoukhin.

Local MCP bridge for read-only ComfyUI queue and history status and explicitly enabled submission of one reviewed workflow template.

## Setup

Create a dedicated Python virtual environment and install the pinned official MCP SDK with python -m pip install -r requirements.txt. Configure a trusted local MCP client to launch python server.py --origin APPROVED_ROOT_ORIGIN. This mode permits only queue_status, prompt_status and capabilities. To allow submitting a real workflow, independently review the complete ComfyUI API graph and save a JSON file containing workflow, text_node and seed_node as in example-template.json. Launch with --allow-submit --template REVIEWED_TEMPLATE.json in addition to the origin. The new submit_reviewed_workflow tool can consume GPU resources; use only on an authorized, dedicated instance. Do not retry an uncertain submission without checking the queue.

## Tests

Run python -m unittest -v. Protocol tests use the real MCP SDK and an isolated synthetic HTTP server, not a production ComfyUI instance.

## Limits

Local stdio MCP only; fixed approved ComfyUI origin. Submission is off by default and requires an operator-reviewed API-format template and explicit opt-in. Only prompt text and seed can be supplied by the client. A template and upstream custom nodes must be trusted; this does not sandbox them. No queue cancellation, arbitrary graph submission, model downloads, output retrieval or actual image generation verification. The example graph is a synthetic substitution fixture, not a complete generative workflow. Upstream credentials are not supported; use a trusted local service or independently configured HTTPS endpoint. No retries after ambiguous submission.

## Discovery

[project-metadata.json](project-metadata.json) · [llms.txt](llms.txt)

#Comfyui #Mcp #ModelContextProtocol #ImageGeneration #AiAgents #Workflow #Python #Automation #OpenSource #UnlimitedbdLabs

MIT license for original source. The MCP SDK and ComfyUI retain their separate licenses.
