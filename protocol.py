"""Validation and normalization for the arena's A2A data payloads."""
from career_logic import to_int


SUPPORTED_INCOMING = {"ping", "turn", "request", "offer", "sold", "say", "match", "reject"}


def normalize_payload(payload: dict) -> dict:
    if not isinstance(payload, dict):
        raise ValueError("Data part must contain an object")
    result = dict(payload)
    # SDKs can deserialize integral JSON values as floats.
    for field in ("round", "max_rounds", "give_limit", "take_limit",
                  "give_left", "take_left", "price"):
        if field in result and isinstance(result[field], (int, float)) and not isinstance(result[field], bool):
            result[field] = to_int(result[field])
    return result


def validate_common(payload: dict) -> None:
    for field in ("room", "from", "type"):
        if not isinstance(payload.get(field), str) or not payload[field]:
            raise ValueError(f"Missing or invalid '{field}'")
    if payload["type"] not in SUPPORTED_INCOMING:
        raise ValueError(f"Unsupported message type: {payload['type']}")
