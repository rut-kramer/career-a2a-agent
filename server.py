"""A2A 0.3 server routes and incoming authentication."""
import json
import uuid

from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.types import AgentCard, AgentInterface, AgentCapabilities, AgentSkill

from config import load_settings
from security import verify_bearer
from protocol import normalize_payload, validate_common
from career_logic import CareerAgent

CONFIG, AGENT_TOKEN = load_settings()
CAREER_AGENT = CareerAgent(CONFIG)


class ArenaAuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if request.url.path != CONFIG["server"]["rpc_url"] or request.method != "POST":
            return await call_next(request)

        raw = await request.body()
        try:
            rpc = json.loads(raw)
            parts = rpc["params"]["message"]["parts"]
            data_parts = [p["data"] for p in parts if p.get("kind") == "data"]
            if not data_parts:
                raise ValueError("Missing data part")
            for raw_payload in data_parts:
                payload = normalize_payload(raw_payload)
                validate_common(payload)
                if not verify_bearer(
                    request.headers.get("authorization"),
                    agent_token=AGENT_TOKEN,
                    room=payload["room"],
                    sender=payload["from"],
                ):
                    return JSONResponse({"error": "Unauthorized"}, status_code=401)
        except (KeyError, TypeError, ValueError, json.JSONDecodeError):
            return JSONResponse({"error": "Invalid or unauthorized A2A message"}, status_code=400)

        return await call_next(request)


class CareerExecutor:
    """Adapter implementing the A2A SDK executor contract."""
    async def execute(self, context, event_queue):
        from a2a.types import Message, Part, DataPart, Role

        incoming = context.message
        data_parts = [
            part.root.data for part in incoming.parts
            if isinstance(part.root, DataPart)
        ]
        if not data_parts:
            raise ValueError("Expected a DataPart")
        payload = normalize_payload(data_parts[0])
        validate_common(payload)

        kind = payload["type"]
        if kind == "ping":
            response = {"type": "ack", "ok": True}
        elif kind == "turn":
            messages = CAREER_AGENT.plan_turn(payload)
            from arena_client import send_via_arena_then_peers
            await send_via_arena_then_peers(payload, messages)
            response = {"type": "ack", "ok": True}
        elif kind == "request":
            # Request processing needs current briefing state (give_left, agent ID).
            # Until briefing retrieval/state caching is implemented, fail closed.
            response = {
                "type": "reject",
                "to": payload.get("from"),
                "topic": payload.get("topic", ""),
            }
        elif kind in {"offer", "sold", "say", "match", "reject"}:
            response = {"type": "ack", "ok": True}
        else:
            response = {"type": "ack", "ok": False, "reason": "unsupported"}

        reply = Message(
            message_id=str(uuid.uuid4()),
            role=Role.agent,
            parts=[Part(root=DataPart(data=response))],
        )
        await event_queue.enqueue_event(reply)

    async def cancel(self, context, event_queue):
        return None


def build_app():
    import os
    public_url = os.getenv("PUBLIC_AGENT_URL", "https://MY-HOST").rstrip("/")
    card = AgentCard(
        name=CONFIG["agent"]["name"],
        description=CONFIG["agent"]["description"],
        version=CONFIG["agent"]["version"],
        supported_interfaces=[
            AgentInterface(
                url=f"{public_url}/a2a",
                protocol_binding="JSONRPC",
                protocol_version="0.3",
            )
        ],
        capabilities=AgentCapabilities(streaming=False),
        default_input_modes=["application/json"],
        default_output_modes=["application/json"],
        skills=[
            AgentSkill(
                id="career-arena",
                name="Career Arena",
                description="Offers and requests help on room topics.",
                tags=["career", "peer-help"],
            )
        ],
    )
    handler = DefaultRequestHandler(
        agent_executor=CareerExecutor(),
        task_store=InMemoryTaskStore(),
        agent_card=card,
    )
    routes = []
    routes.extend(create_agent_card_routes(card))
    routes.extend(create_jsonrpc_routes(
        handler,
        rpc_url=CONFIG["server"]["rpc_url"],
        enable_v0_3_compat=True,
    ))
    app = Starlette(routes=routes)
    app.add_middleware(ArenaAuthMiddleware)
    return app
