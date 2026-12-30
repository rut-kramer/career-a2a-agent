"""Arena authentication helpers.

Incoming key = hex(HMAC-SHA256(AGENT_TOKEN, f"{room}:{sender}")).
Outgoing keys are supplied by the arena briefing and are handled by arena_client.py.
"""
import hashlib
import hmac
from collections.abc import Mapping


def expected_incoming_key(agent_token: str, room: str, sender: str) -> str:
    message = f"{room}:{sender}".encode("utf-8")
    return hmac.new(agent_token.encode("utf-8"), message, hashlib.sha256).hexdigest()


def verify_bearer(
    authorization: str | None,
    *,
    agent_token: str,
    room: str,
    sender: str,
) -> bool:
    if not authorization or not authorization.startswith("Bearer "):
        return False
    supplied = authorization[len("Bearer "):].strip()
    expected = expected_incoming_key(agent_token, room, sender)
    return hmac.compare_digest(supplied, expected)


def bearer_from_headers(headers: Mapping[str, str]) -> str | None:
    # ASGI headers are bytes; this helper is for ordinary mapping-based tests/use.
    return headers.get("authorization") or headers.get("Authorization")
