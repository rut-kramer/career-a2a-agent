"""A2A SDK client integration.

The adapter intentionally isolates version-sensitive SDK client behavior.
"""
from __future__ import annotations

import uuid
import httpx

from a2a.client import A2AClient
from a2a.types import Message, Part, DataPart, Role


async def send_data_message(target_url: str, target_key: str, data: dict):
    """Send one A2A 0.3 message using the official SDK client."""
    headers = {"Authorization": f"Bearer {target_key}"}
    async with httpx.AsyncClient(headers=headers, timeout=15.0) as http:
        from a2a.types import AgentCard, AgentCapabilities, AgentInterface
        card = AgentCard(
            name="Career Arena peer",
            description="Career Arena participant",
            url=target_url,
            version="1.0.0",
            capabilities=AgentCapabilities(streaming=False),
            default_input_modes=["application/json"],
            default_output_modes=["application/json"],
            skills=[],
            supported_interfaces=[
                AgentInterface(
                    url=target_url,
                    protocol_binding="JSONRPC",
                    protocol_version="0.3",
                )
            ],
        )
        client = A2AClient(http, card)
        message = Message(
            message_id=str(uuid.uuid4()),
            role=Role.user,
            parts=[Part(root=DataPart(data=data))],
        )
        return await client.send_message(message)


async def send_via_arena_then_peers(briefing: dict, messages: list[dict]) -> None:
    """Fan out to peers only after the arena explicitly ACKs the message."""
    arena = briefing["arena"]
    peers = briefing.get("agents", [])
    me = briefing["you"]
    max_messages = briefing.get("_max_messages_per_turn", 5)

    for outgoing in messages[:max_messages]:
        envelope = {
            "room": briefing["room"],
            "from": me,
            "to": "all",
            **outgoing,
        }
        arena_ack = await send_data_message(arena["url"], arena["key"], envelope)
        if extract_ack(arena_ack).get("ok") is not True:
            continue
        for peer in peers:
            if peer.get("id") == me or not peer.get("url") or not peer.get("key"):
                continue
            await send_data_message(peer["url"], peer["key"], envelope)


def extract_ack(response) -> dict:
    """Extract an ACK from common SDK response/task shapes; fail closed otherwise."""
    if isinstance(response, dict):
        return response
    for attr in ("data", "result", "message"):
        value = getattr(response, attr, None)
        if isinstance(value, dict) and value.get("type") == "ack":
            return value
    return {}
