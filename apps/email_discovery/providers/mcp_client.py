"""MCP Client for external email verification services (OpenLeads, OpenEnrich)."""

from __future__ import annotations

import asyncio
import json
import subprocess
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from apps.email_discovery.config import EmailDiscoveryConfig


class MCPClient:
    """Client for communicating with OpenLeads/OpenEnrich MCP servers."""

    def __init__(self, config: "EmailDiscoveryConfig" | None = None):
        self.config = config
        self._openleads_process = None
        self._openenrich_process = None

    async def start_openleads(self) -> bool:
        """Start OpenLeads MCP server."""
        try:
            self._openleads_process = await asyncio.create_subprocess_exec(
                "openleads", "mcp",
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            return True
        except FileNotFoundError:
            return False

    async def start_openenrich(self) -> bool:
        """Start OpenEnrich MCP server."""
        try:
            self._openenrich_process = await asyncio.create_subprocess_exec(
                "npx", "-y", "openenrich-mcp",
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            return True
        except FileNotFoundError:
            return False

    async def call_openleads(self, method: str, params: dict) -> dict | None:
        """Call OpenLeads MCP method."""
        if not self._openleads_process:
            return None
        return await self._mcp_call(self._openleads_process, method, params)

    async def call_openenrich(self, method: str, params: dict) -> dict | None:
        """Call OpenEnrich MCP method."""
        if not self._openenrich_process:
            return None
        return await self._mcp_call(self._openenrich_process, method, params)

    async def _mcp_call(self, process, method: str, params: dict) -> dict | None:
        """Send JSON-RPC call to MCP server."""
        request = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": method,
            "params": params,
        }
        try:
            data = json.dumps(request).encode() + b"\n"
            process.stdin.write(data)
            await process.stdin.drain()
            line = await process.stdout.readline()
            if line:
                response = json.loads(line.decode())
                return response.get("result")
        except Exception:
            pass
        return None

    async def verify_email_smtp(self, email: str, domain: str) -> dict:
        """Verify email via SMTP using OpenEnrich."""
        result = await self.call_openenrich("verify_emails", {"emails": [email]})
        if result and result.get("results"):
            return result["results"][0]
        return {"verified": False, "catch_all": False, "reachable": False}

    async def enrich_person(self, name: str, domain: str) -> dict:
        """Enrich person using OpenLeads."""
        result = await self.call_openleads("enrich_person", {"name": name, "domain": domain})
        return result or {}

    async def close(self):
        """Close MCP connections."""
        for proc in [self._openleads_process, self._openenrich_process]:
            if proc:
                proc.terminate()
                try:
                    await asyncio.wait_for(proc.wait(), timeout=5)
                except asyncio.TimeoutError:
                    proc.kill()
                    await proc.wait()