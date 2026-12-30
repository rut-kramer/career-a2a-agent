"""Load local configuration and validate all user-controlled limits."""
import json
import os
from pathlib import Path
from typing import Any

CONFIG_PATH = Path(__file__).with_name("agent_config.json")


def load_settings() -> tuple[dict[str, Any], str]:
    with CONFIG_PATH.open(encoding="utf-8") as f:
        config = json.load(f)

    career = config["career"]
    integer_limits = (
        "max_messages_per_turn",
        "max_topic_length",
        "max_topics_per_profile",
    )
    for key in integer_limits:
        value = career[key]
        # bool is a subclass of int in Python; reject it explicitly.
        if type(value) is not int or value <= 0:
            raise ValueError(f"career.{key} must be a positive integer")

    token = os.getenv("AGENT_TOKEN")
    if not token:
        raise RuntimeError("Set AGENT_TOKEN in the environment; never put it in agent_config.json")
    return config, token


def validate_topics(topics: object, *, max_items: int, max_length: int) -> list[str]:
    if not isinstance(topics, list) or len(topics) > max_items:
        raise ValueError("Topics must be a list within the configured item limit")
    clean: list[str] = []
    for topic in topics:
        if not isinstance(topic, str):
            raise ValueError("Every topic must be text")
        topic = topic.strip()
        if not topic or len(topic) > max_length:
            raise ValueError("Topic is empty or exceeds the configured length limit")
        clean.append(topic)
    return clean
