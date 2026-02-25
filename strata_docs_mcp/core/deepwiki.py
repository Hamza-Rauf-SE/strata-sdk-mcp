"""
Client for forwarding questions to the DeepWiki MCP server.
"""
from __future__ import annotations

import json
from typing import Any, Dict, Optional, Tuple

import httpx


class DeepWikiClient:
    """Thin async client for the DeepWiki MCP http-stream endpoint."""

    def __init__(self, base_url: str, repo_name: str, timeout: float = 30.0):
        self.base_url = base_url
        self.repo_name = repo_name
        self.timeout = timeout

    async def get_structure(self) -> str:
        """Return DeepWiki's repository structure listing."""
        return await self._call_tool("read_wiki_structure", {"repoName": self.repo_name})

    async def get_contents(self) -> str:
        """Return DeepWiki's aggregated wiki contents."""
        return await self._call_tool("read_wiki_contents", {"repoName": self.repo_name})

    async def ask_question(self, question: str) -> str:
        """
        Forward a question to DeepWiki and return the textual response.

        Raises:
            ValueError: If the question is empty.
            RuntimeError: If DeepWiki returns an error or unexpected payload.
        """
        question = question.strip()
        if not question:
            raise ValueError("Question cannot be empty")

        return await self._call_tool(
            "ask_question",
            {
                "repoName": self.repo_name,
                "question": question,
            },
        )

    async def _call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """Shared helper to execute a DeepWiki tool call and extract text content."""
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }

        init_payload = {
            "jsonrpc": "2.0",
            "id": "deepwiki-init",
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "strata-docs-mcp", "version": "2.0.0"},
            },
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            init_data, session_id = await self._send_sse_request(
                client, headers, init_payload, expect_session=True
            )
            if "error" in init_data:
                raise RuntimeError(
                    f"DeepWiki initialization failed: {init_data['error']}"
                )

            call_payload = {
                "jsonrpc": "2.0",
                "id": f"deepwiki-{tool_name}",
                "method": "tools/call",
                "params": {
                    "name": tool_name,
                    "arguments": arguments,
                },
            }

            call_headers = {**headers, "Mcp-Session-Id": session_id}
            call_data, _ = await self._send_sse_request(client, call_headers, call_payload)
            if "error" in call_data:
                raise RuntimeError(f"DeepWiki error: {call_data['error']}")

            result = call_data.get("result")
            if not result or "content" not in result:
                raise RuntimeError("DeepWiki returned an unexpected payload")

            text_chunks = [
                block.get("text", "")
                for block in result.get("content", [])
                if block.get("type") == "text"
            ]
            answer = "\n\n".join(chunk for chunk in text_chunks if chunk).strip()
            if not answer:
                raise RuntimeError("DeepWiki did not return textual content")

            return answer

    async def _send_sse_request(
        self,
        client: httpx.AsyncClient,
        headers: Dict[str, str],
        payload: Dict,
        expect_session: bool = False,
    ) -> Tuple[Dict, Optional[str]]:
        """Send a POST request and return the first SSE message."""
        async with client.stream(
            "POST", self.base_url, headers=headers, json=payload
        ) as response:
            response.raise_for_status()
            session_id = response.headers.get("Mcp-Session-Id")

            if expect_session and not session_id:
                raise RuntimeError("DeepWiki response missing session identifier")

            message = await self._read_sse_message(response)
            return message, session_id

    async def _read_sse_message(self, response: httpx.Response) -> Dict:
        """Consume the SSE stream until the first message event is received."""
        event_name: Optional[str] = None
        data_lines = []

        async for line in response.aiter_lines():
            if line.startswith("event:"):
                event_name = line[len("event:") :].strip()
            elif line.startswith("data:"):
                data_lines.append(line[len("data:") :].strip())
            elif line == "":
                if event_name == "message" and data_lines:
                    data_str = "\n".join(data_lines).strip()
                    if data_str:
                        return json.loads(data_str)
                event_name = None
                data_lines = []

        raise RuntimeError("No message event found in DeepWiki response")

