"""Compare predicted sentiment between the mock DB and the real (ViHSD sample) DB.

Prints:
1. Predicted sentiment_label distribution + avg score + needs_manual_review rate,
   for each database.
2. Mock only: agreement between predicted sentiment_label and the mock's
   template-generated sentiment_seed (not independent ground truth, just a
   sanity check that the model matches the mock template).
3. Real only: cross-tab of the original ViHSD hate-speech label
   (clean/offensive/hate) against predicted sentiment_label, using
   data/real/vihsd_reference_labels.csv. This is the most meaningful check —
   it shows whether the sentiment baseline (trained on product reviews)
   tracks real toxicity direction on genuine Facebook/YouTube text.

Prerequisite: both DBs must already have sentiment predictions, i.e. you've
run `python -m src.pipeline.predict_comment_sentiment --db-path <db>` for
each one first.

Usage:
    python scripts/compare_sentiment_mock_vs_real.py
    python scripts/compare_sentiment_mock_vs_real.py --mock-db data/db/fanpage_nlp.sqlite3 --real-db data/db/fanpage_nlp_real.sqlite3
"""
from __future__ import annotations

import argparse
import csv
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MOCK_DB = ROOT / "data" / "db" / "fanpage_nlp.sqlite3"
DEFAULT_REAL_DB = ROOT / "data" / "db" / "fanpage_nlp_real.sqlite3"
DEFAULT_REFERENCE_LABELS = ROOT / "data" / "real" / "vihsd_reference_labels.csv"
LABELS = ["negative", "neutral", "positive"]


def print_distribution(title: str, db_path: Path) -> None:
    conn = sqlite3.connect(db_path)
    total = conn.execute("SELECT COUNT(*) FROM comments").fetchone()[0]
    rows = dict(
        (label, (count, avg_score, avg_review))
        for label, count, avg_score, avg_review in conn.execute(
            "SELECT sentiment_label, COUNT(*), AVG(sentiment_score), AVG(needs_manual_review) "
            "FROM comments GROUP BY sentiment_label"
        )
    )
    conn.close()

    print(f"=== {title} ({db_path.name}) ===")
    print(f"total comments: {total}")
    for label in LABELS:
        count, avg_score, avg_review = rows.get(label, (0, 0.0, 0.0))
        share = count / total if total else 0.0
        print(
            f"  {label:10s} count={count:4d} ({share:.1%})  "
            f"avg_score={avg_score:.3f}  needs_review={avg_review:.1%}"
        )
    print()


def print_mock_seed_agreement(db_path: Path) -> None:
    conn = sqlite3.connect(db_path)
    total = conn.execute("SELECT COUNT(*) FROM comments").fetchone()[0]
    match = conn.execute(
        "SELECT COUNT(*) FROM comments WHERE sentiment_label = sentiment_seed"
    ).fetchone()[0]
    conn.close()
    print(
        f"MOCK: predicted == sentiment_seed (template label) for "
        f"{match}/{total} = {match / total:.1%} (not independent ground truth, "
        f"just a template sanity check)"
    )
    print()


def print_vihsd_crosstab(real_db_path: Path, reference_labels_path: Path) -> None:
    if not reference_labels_path.exists():
        print(f"(skipping ViHSD cross-tab: {reference_labels_path} not found)")
        return

    with reference_labels_path.open(encoding="utf-8") as file:
        reference = {row["comment_id"]: row["vihsd_label_name"] for row in csv.DictReader(file)}

    conn = sqlite3.connect(real_db_path)
    predicted = dict(conn.execute("SELECT comment_id, sentiment_label FROM comments").fetchall())
    conn.close()

    cross: dict[str, Counter] = defaultdict(Counter)
    for comment_id, hate_label in reference.items():
        cross[hate_label][predicted.get(comment_id, "?")] += 1

    print("REAL: ViHSD hate-speech label -> predicted sentiment (rows = ViHSD label)")
    print(f"{'':10s} {'negative':>9s} {'neutral':>9s} {'positive':>9s}  total")
    for hate_label in ["clean", "offensive", "hate"]:
        row = cross[hate_label]
        total = sum(row.values())
        print(
            f"{hate_label:10s} {row['negative']:9d} {row['neutral']:9d} "
            f"{row['positive']:9d}  {total}"
        )
    print()


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mock-db", type=Path, default=DEFAULT_MOCK_DB)
    parser.add_argument("--real-db", type=Path, default=DEFAULT_REAL_DB)
    parser.add_argument("--reference-labels", type=Path, default=DEFAULT_REFERENCE_LABELS)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])

    for path in (args.mock_db, args.real_db):
        if not path.exists():
            print(f"ERROR: database not found: {path}", file=sys.stderr)
            return 1

    print_distribution("MOCK", args.mock_db)
    print_distribution("REAL / ViHSD sample", args.real_db)
    print_mock_seed_agreement(args.mock_db)
    print_vihsd_crosstab(args.real_db, args.reference_labels)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
