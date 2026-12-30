# Career Arena A2A Agent (Python)

Starter implementation for the Career Arena protocol.

## Features

- A2A 0.3 JSON-RPC endpoint at `/a2a` using `a2a-sdk[http-server]>=1.4,<2`.
- Agent Card served at `/.well-known/agent-card.json`.
- Incoming Bearer authentication using the arena HMAC-SHA256 rule.
- Career profile message generation and topic/limit validation.
- Integral float normalization (for example, `300.0` to `300`).
- Official A2A SDK client adapter; JSON-RPC is not manually constructed.

## Setup

Python 3.11+ recommended.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export AGENT_TOKEN="YOUR_ARENA_TOKEN"
export PUBLIC_AGENT_URL="https://YOUR-PUBLIC-HOST"
python main.py
```

On Windows PowerShell, activate with `.venv\\Scripts\\Activate.ps1`.

The arena must be able to reach your public HTTPS host. localhost is only for local testing.

## Configure profile

Edit `agent_config.json`. The current profile is:

- Can help: `שיפור קורות חיים`, `שיחת מיקוד`.
- Needs help with: `סימולציית ראיון`, `System Design`.

The protocol handout lists standard Career topics such as interview simulation, System Design, and CV improvement. The agent filters its profile against the actual `topics` list sent in the room briefing. Therefore, `שיחת מיקוד` will only be advertised if that exact topic is enabled by the arena.

## Tests

Run `pytest -q`.

## Integration status — WIP

This repository currently contains a starter scaffold, not a verified live-arena agent.
The three protocol-independent tests pass. The A2A SDK 1.4.x transport constructor,
AgentCard schema, response parsing, middleware behavior, and live arena exchange
have not yet been integration-tested.

The Career `request` handler currently fails closed with `reject` because the
protocol event does not itself carry the current briefing state. The briefing
endpoint/HITL flow is not yet wired. Do not deploy this version as a finished agent.

Before live use, verify SDK API signatures and add integration tests against the
current arena server. Contract reference:
https://github.com/rivkamos/a2a-agent-arena/blob/main/docs/03-protocol-contracts.md

## Security

- Never commit `.env`, `AGENT_TOKEN`, or briefing keys.
- Incoming HMAC key is derived from `AGENT_TOKEN` and `room:from`.
- Outgoing calls use recipient keys supplied by the arena briefing.
- Use HTTPS in deployment.
