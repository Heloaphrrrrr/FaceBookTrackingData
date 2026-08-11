from __future__ import annotations

import argparse
import sys
from datetime import time
from pathlib import Path
from zoneinfo import ZoneInfo

from src.pipeline.daily_update import DEFAULT_CONFIG_PATH, load_pipeline_config, run_daily_pipeline
from src.pipeline.retrain import run_retrain_pipeline


def parse_clock(value: str) -> time:
    try:
        hour, minute = (int(part) for part in value.split(":"))
        return time(hour=hour, minute=minute)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid time '{value}', expected HH:MM") from exc


def run_scheduler(config_path: Path = DEFAULT_CONFIG_PATH) -> None:
    try:
        from apscheduler.schedulers.blocking import BlockingScheduler
        from apscheduler.triggers.cron import CronTrigger
    except ImportError as exc:
        raise RuntimeError("APScheduler is required. Install dependencies from requirements.txt.") from exc

    config = load_pipeline_config(config_path)
    timezone = ZoneInfo(config.get("timezone", "Asia/Ho_Chi_Minh"))
    daily_at = parse_clock(config.get("daily_time", "06:00"))
    retrain_at = parse_clock(config.get("retrain_time", "02:00"))
    scheduler = BlockingScheduler(timezone=timezone)
    scheduler.add_job(
        run_daily_pipeline,
        CronTrigger(hour=daily_at.hour, minute=daily_at.minute, timezone=timezone),
        kwargs={"config_path": config_path},
        id="daily_pipeline",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    scheduler.add_job(
        run_retrain_pipeline,
        CronTrigger(
            day_of_week=config.get("retrain_day_of_week", "sun"),
            hour=retrain_at.hour,
            minute=retrain_at.minute,
            timezone=timezone,
        ),
        kwargs={"config_path": config_path},
        id="retrain_pipeline",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    print(
        f"Scheduler started ({timezone.key}). Daily={daily_at.strftime('%H:%M')}; "
        f"retrain={config.get('retrain_day_of_week', 'sun')} {retrain_at.strftime('%H:%M')}."
    )
    scheduler.start()


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Schedule daily and retrain fanpage NLP pipelines.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG_PATH)
    parser.add_argument("--once", choices=["daily", "retrain"])
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    if args.once == "daily":
        run_daily_pipeline(args.config)
    elif args.once == "retrain":
        run_retrain_pipeline(args.config)
    else:
        run_scheduler(args.config)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
