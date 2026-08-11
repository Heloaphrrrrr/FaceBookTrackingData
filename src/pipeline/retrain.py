from __future__ import annotations

import argparse
import sys
from pathlib import Path

from src.pipeline.daily_update import DEFAULT_CONFIG_PATH, execute_pipeline


def run_retrain_pipeline(config_path: Path = DEFAULT_CONFIG_PATH) -> dict:
    return execute_pipeline(
        config_path=config_path,
        pipeline_name="retrain_pipeline",
        retrain_sentiment=True,
    )


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Retrain all models and refresh analysis outputs.")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG_PATH)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    output = run_retrain_pipeline(args.config)
    print(f"Retrain pipeline completed. Run={output['run_id']}, steps={len(output['steps'])}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
