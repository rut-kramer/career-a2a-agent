import pytest
from security import expected_incoming_key, verify_bearer
from career_logic import is_integer_like, to_int, CareerAgent
from protocol import normalize_payload


def test_hmac_bearer_round_trip():
    token = "secret"
    key = expected_incoming_key(token, "ROOM", "arena")
    assert verify_bearer(f"Bearer {key}", agent_token=token, room="ROOM", sender="arena")
    assert not verify_bearer("Bearer wrong", agent_token=token, room="ROOM", sender="arena")


def test_integral_float_normalization():
    assert to_int(300.0) == 300
    assert normalize_payload({"round": 2.0})["round"] == 2
    with pytest.raises(ValueError):
        to_int(2.5)
    with pytest.raises(ValueError):
        to_int(True)


def test_profile_only_advertises_room_topics():
    config = {"career": {
        "offers": ["Python", "SQL"],
        "needs": ["Public speaking"],
        "max_topics_per_profile": 10,
        "max_topic_length": 80,
        "max_messages_per_turn": 5,
    }}
    agent = CareerAgent(config)
    briefing = {"kind": "career", "topics": ["Python", "Public speaking"], "you": "me"}
    assert agent.profile_message(briefing) == {
        "type": "profile",
        "offers": ["Python"],
        "needs": ["Public speaking"],
    }
