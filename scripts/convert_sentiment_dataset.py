from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.preprocessing.text_cleaner import clean_text

DEFAULT_SOURCE_DIR = ROOT / "Vietnamese-Sentiment-Analysis"
DEFAULT_OUTPUT_PATH = ROOT / "data" / "labeled" / "sentiment_reviews.csv"

TRAIN_FILES = {
    "positive": "train_positive_tokenized.txt",
    "negative": "train_negative_tokenized.txt",
    "neutral": "train_neutral_tokenized.txt",
}

TEST_LABELS = {
    "POS": "positive",
    "NEG": "negative",
    "NEU": "neutral",
}


def read_training_rows(source_dir: Path) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []

    for label, filename in TRAIN_FILES.items():
        path = source_dir / filename
        lines = path.read_text(encoding="utf-8-sig").splitlines()
        for line in lines:
            text = line.strip()
            if not text:
                continue
            rows.append(
                {
                    "text": text,
                    "clean_text": clean_text(text, mode="tfidf"),
                    "label": label,
                    "split": "train",
                    "source": filename,
                }
            )

    return rows


def read_test_rows(source_dir: Path) -> list[dict[str, str]]:
    path = source_dir / "test_tokenized_ANS.txt"
    rows: list[dict[str, str]] = []
    buffer: list[str] = []

    for raw_line in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw_line.strip()
        if not line:
            continue

        if line in TEST_LABELS:
            text = " ".join(buffer).strip()
            if not text:
                raise ValueError(f"Found label {line} without preceding text in {path}")
            rows.append(
                {
                    "text": text,
                    "clean_text": clean_text(text, mode="tfidf"),
                    "label": TEST_LABELS[line],
                    "split": "test",
                    "source": path.name,
                }
            )
            buffer = []
        else:
            buffer.append(line)

    if buffer:
        raise ValueError(f"Found trailing text without label in {path}: {' '.join(buffer)[:80]}")

    return rows


def write_dataset(rows: list[dict[str, str]], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["sample_id", "text", "clean_text", "label", "split", "source"]
    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for index, row in enumerate(rows, start=1):
            writer.writerow({"sample_id": f"sent_{index:05d}", **row})


def convert_dataset(source_dir: Path, output_path: Path) -> dict[str, int]:
    rows = read_training_rows(source_dir) + read_test_rows(source_dir)
    write_dataset(rows, output_path)

    summary: dict[str, int] = {"total": len(rows)}
    for split in ("train", "test"):
        summary[split] = sum(1 for row in rows if row["split"] == split)
    for label in ("positive", "neutral", "negative"):
        summary[label] = sum(1 for row in rows if row["label"] == label)
    return summary


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Convert Vietnamese sentiment txt files to CSV.")
    parser.add_argument("--source-dir", type=Path, default=DEFAULT_SOURCE_DIR)
    parser.add_argument("--output-path", type=Path, default=DEFAULT_OUTPUT_PATH)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    summary = convert_dataset(args.source_dir, args.output_path)
    print(f"Converted sentiment dataset to {args.output_path}")
    print(summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
