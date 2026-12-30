"""Deterministic Career Arena strategy, separate from A2A transport."""
from config import validate_topics


class CareerAgent:
    def __init__(self, config: dict):
        self.settings = config["career"]
        self.offers = validate_topics(
            self.settings["can_help"],
            max_items=self.settings["max_topics_per_profile"],
            max_length=self.settings["max_topic_length"],
        )
        self.needs = validate_topics(
            self.settings["need_help"],
            max_items=self.settings["max_topics_per_profile"],
            max_length=self.settings["max_topic_length"],
        )

    @staticmethod
    def _career_briefing(payload: dict) -> None:
        if payload.get("kind") != "career":
            raise ValueError("Expected a Career Arena briefing (kind='career')")

    def profile_message(self, briefing: dict) -> dict:
        self._career_briefing(briefing)
        topics = briefing.get("topics", [])
        allowed = set(topics) if isinstance(topics, list) else set()
        return {
            "type": "profile",
            "offers": [x for x in self.offers if x in allowed],
            "needs": [x for x in self.needs if x in allowed],
        }

    def handle_request(self, payload: dict, briefing: dict) -> dict:
        """Accept only a topic this agent explicitly offers and has capacity to give."""
        topic = payload.get("topic")
        if not isinstance(topic, str):
            return {"type": "reject", "to": payload.get("from"), "topic": ""}
        if topic not in self.offers:
            return {"type": "reject", "to": payload.get("from"), "topic": topic}

        me = briefing.get("you")
        my_state = next(
            (a for a in briefing.get("agents", []) if a.get("id") == me), {}
        )
        give_left = my_state.get("give_left", 0)
        if not is_integer_like(give_left) or int(give_left) <= 0:
            return {"type": "reject", "to": payload.get("from"), "topic": topic}

        return {"type": "accept", "to": payload.get("from"), "topic": topic}

    def plan_turn(self, briefing: dict) -> list[dict]:
        self._career_briefing(briefing)
        return [self.profile_message(briefing)]


def is_integer_like(value: object) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return value.is_integer() if isinstance(value, float) else True


def to_int(value: object) -> int:
    if not is_integer_like(value):
        raise ValueError("Expected a whole number")
    return int(value)
