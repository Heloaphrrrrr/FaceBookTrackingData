from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from statistics import mean
from typing import Iterable


NUMERIC_FEATURES = [
    "hour_of_day",
    "day_of_week",
    "month",
    "is_weekend",
    "text_length",
    "has_link",
    "has_image",
    "has_video",
    "historical_avg_engagement_by_hour",
    "historical_avg_engagement_by_day",
    "historical_avg_engagement_by_topic",
    "page_avg_engagement",
]
CATEGORICAL_FEATURES = ["post_type", "topic_name", "sentiment_tone"]
MODEL_FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES
FORBIDDEN_RAW_FEATURES = {
    "like_count",
    "love_count",
    "haha_count",
    "wow_count",
    "sad_count",
    "angry_count",
    "comment_count",
    "share_count",
    "negative_count",
    "negative_ratio",
    "engagement_score",
}


def assert_no_leakage(feature_names: Iterable[str]) -> None:
    leaked = FORBIDDEN_RAW_FEATURES & set(feature_names)
    if leaked:
        raise ValueError(f"Forbidden post-publication features detected: {sorted(leaked)}")


def _history_average(values: list[float] | None, fallback: float) -> float:
    return mean(values) if values else fallback


def build_training_features(rows: list[dict]) -> tuple[list[dict], list[float], dict]:
    assert_no_leakage(MODEL_FEATURES)
    ordered = sorted(rows, key=lambda row: row["created_time"])
    global_history: list[float] = []
    by_hour: dict[int, list[float]] = defaultdict(list)
    by_day: dict[int, list[float]] = defaultdict(list)
    by_topic: dict[str, list[float]] = defaultdict(list)
    by_page: dict[str, list[float]] = defaultdict(list)
    features: list[dict] = []
    targets: list[float] = []

    for row in ordered:
        created = datetime.fromisoformat(row["created_time"])
        # Cold start (no earlier post exists yet): fall back to a neutral 0.0 rather than
        # this row's own engagement_score, which would leak the label into its own features.
        fallback = mean(global_history) if global_history else 0.0
        topic_name = row.get("topic_name") or "unknown"
        feature = {
            "hour_of_day": created.hour,
            "day_of_week": created.weekday(),
            "month": created.month,
            "is_weekend": int(created.weekday() >= 5),
            "post_type": row.get("post_type") or "text",
            "text_length": len(row.get("message") or ""),
            "has_link": int(row.get("post_type") == "link" or "http" in (row.get("message") or "").lower()),
            "has_image": int(row.get("post_type") == "image"),
            "has_video": int(row.get("post_type") == "video"),
            "topic_name": topic_name,
            "sentiment_tone": row.get("sentiment_tone") or "neutral",
            "historical_avg_engagement_by_hour": _history_average(by_hour.get(created.hour), fallback),
            "historical_avg_engagement_by_day": _history_average(by_day.get(created.weekday()), fallback),
            "historical_avg_engagement_by_topic": _history_average(by_topic.get(topic_name), fallback),
            "page_avg_engagement": _history_average(by_page.get(row["page_id"]), fallback),
        }
        target = float(row["engagement_score"])
        features.append(feature)
        targets.append(target)
        global_history.append(target)
        by_hour[created.hour].append(target)
        by_day[created.weekday()].append(target)
        by_topic[topic_name].append(target)
        by_page[row["page_id"]].append(target)

    history = {
        "global_average": mean(global_history),
        "by_hour": {str(key): mean(values) for key, values in by_hour.items()},
        "by_day": {str(key): mean(values) for key, values in by_day.items()},
        "by_topic": {key: mean(values) for key, values in by_topic.items()},
        "by_page": {key: mean(values) for key, values in by_page.items()},
    }
    return features, targets, history


def build_draft_feature(
    *,
    message: str,
    post_type: str,
    topic_name: str,
    sentiment_tone: str,
    page_id: str,
    slot_time: datetime,
    history: dict,
) -> dict:
    fallback = float(history["global_average"])
    return {
        "hour_of_day": slot_time.hour,
        "day_of_week": slot_time.weekday(),
        "month": slot_time.month,
        "is_weekend": int(slot_time.weekday() >= 5),
        "post_type": post_type,
        "text_length": len(message),
        "has_link": int(post_type == "link" or "http" in message.lower()),
        "has_image": int(post_type == "image"),
        "has_video": int(post_type == "video"),
        "topic_name": topic_name,
        "sentiment_tone": sentiment_tone,
        "historical_avg_engagement_by_hour": float(history["by_hour"].get(str(slot_time.hour), fallback)),
        "historical_avg_engagement_by_day": float(history["by_day"].get(str(slot_time.weekday()), fallback)),
        "historical_avg_engagement_by_topic": float(history["by_topic"].get(topic_name, fallback)),
        "page_avg_engagement": float(history["by_page"].get(page_id, fallback)),
    }
