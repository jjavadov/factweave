"""Local socket tests. No account, external gateway or task data required."""

import asyncio
import base64
import json
import unittest
from functools import partial
from pathlib import Path

import httpx
from websockets.asyncio.client import connect
from websockets.asyncio.server import serve

import serve as adapter
import taskbridge

TASK = {
    "type": "task",
    "protocol": 1,
    "instruction": "Save the decision to result.txt",
    "workdir": "/app",
    "limits": {"agent_timeout_sec": 300},
}
EXAMPLE = Path(__file__).with_name("example.json").read_text(encoding="utf8")


def call(name, **kwargs):
    return {
        "type": "function",
        "id": name,
        "function": {"name": name, "arguments": json.dumps(kwargs)},
    }


class AdapterTest(unittest.IsolatedAsyncioTestCase):
    async def test_wire(self):
        requests = []
        chosen = adapter.strategy.evaluate(json.loads(EXAMPLE))["directive"]

        def gateway(req):
            msg = json.loads(req.content)
            requests.append(msg)
            if len(requests) == 1:
                reply = {"tool_calls": [call("experiment", payload=EXAMPLE)]}
            elif len(requests) == 2:
                result = json.loads(msg["messages"][-1]["content"])
                reply = {
                    "tool_calls": [
                        call(
                            "save",
                            path="result.txt",
                            text=result["current_experiment_guidance"],
                        )
                    ]
                }
            else:
                reply = {"content": "Saved result.txt"}
            return httpx.Response(
                200,
                json={
                    "choices": [{"message": reply}],
                    "usage": {"prompt_tokens": 53, "completion_tokens": 20},
                },
            )

        async with httpx.AsyncClient(
            transport=httpx.MockTransport(gateway),
            base_url="https://fixture.invalid/v1/",
        ) as client:

            async def handler(session):
                return await adapter.run(
                    session, partial(adapter.complete, client), "offline"
                )

            async with serve(
                lambda ws: taskbridge._session(ws, handler), "127.0.0.1", 0
            ) as server:
                port = server.sockets[0].getsockname()[1]
                async with connect(f"ws://127.0.0.1:{port}") as ws:
                    await ws.send(json.dumps(TASK))
                    seen = []
                    while True:
                        msg = json.loads(await asyncio.wait_for(ws.recv(), 4))
                        seen.append(msg["type"])
                        if msg["type"] == "write_file":
                            self.assertEqual(msg["path"], "result.txt")
                            payload = base64.b64decode(msg["content_b64"])
                            self.assertEqual(payload.decode(), chosen)
                            await ws.send(
                                json.dumps(
                                    {
                                        "type": "result",
                                        "ok": True,
                                        "id": msg["id"],
                                        "size": len(payload),
                                    }
                                )
                            )
                        if msg["type"] in ("done", "error"):
                            break
                    self.assertEqual(
                        seen, ["usage", "usage", "write_file", "usage", "done"]
                    )
                    self.assertEqual(msg.get("final_message"), "Saved result.txt")
        self.assertEqual(len(requests), 3)

    async def test_cancel(self):
        async def handler(session):
            await session.exec("pwd")

        async with serve(
            lambda ws: taskbridge._session(ws, handler), "127.0.0.1", 0
        ) as server:
            port = server.sockets[0].getsockname()[1]
            async with connect(f"ws://127.0.0.1:{port}") as ws:
                await ws.send(json.dumps(TASK))
                msg = json.loads(await asyncio.wait_for(ws.recv(), 4))
                self.assertEqual(msg["type"], "exec")
                await ws.send(json.dumps({"type": "cancel", "reason": "timeout"}))
                self.assertEqual(
                    json.loads(await asyncio.wait_for(ws.recv(), 5))["type"], "done"
                )

    async def test_bad_payload(self):
        result = await adapter.Workspace(None).reply(call("experiment", payload="{}"))
        self.assertIn("error", json.loads(result["content"]))

    async def test_mcp(self):
        class Apps:
            mcp_servers = [{"url": "http://task.invalid/"}]

            async def http(self, url, method, headers, body, timeout_sec):
                request = json.loads(body)
                data = {
                    "initialize": {"protocolVersion": "2025-06-18"},
                    "notifications/initialized": {},
                    "tools/list": {"tools": [{"name": "sum"}]},
                    "tools/call": {
                        "value": sum(
                            request.get("params", {}).get("arguments", {}).values()
                        )
                    },
                }
                response = {"id": request.get("id"), "result": data[request["method"]]}
                return {
                    "headers": {},
                    "body": json.dumps(response).encode(),
                    "status": 200,
                }

        workspace = adapter.Workspace(Apps())
        page = await workspace.invoke("catalog", dict(query="sum", offset="0"))
        self.assertEqual(page["matches"][0]["key"], "0/sum")
        self.assertEqual(
            await workspace.invoke(
                "application", dict(key="0/sum", payload='{"a":2,"b":5}')
            ),
            {"value": 7},
        )
