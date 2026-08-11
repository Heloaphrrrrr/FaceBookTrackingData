"""Import a small sample of real Facebook/YouTube comments from the public
UIT-ViHSD dataset into data/real/, so the project has genuine social-media
text without manual typing or scraping Facebook directly.

ViHSD ( https://github.com/sonlam1102/vihsd ) contains ~33,400 human-annotated
comments collected from real, high-interaction Vietnamese Facebook pages and
YouTube channels, released by the UIT NLP Group for research use. It has no
post-level metadata (no likes/shares/reactions/timestamps, no single source
page), so the rows below are grouped under synthetic placeholder posts only
to satisfy this project's relational schema. Only the comment text itself is
real; post engagement numbers and timestamps are NOT real Facebook data.

Usage: python scripts/import_vihsd_sample.py [--sample-size 400] [--seed 42]
"""
from __future__ import annotations

import argparse
import csv
import io
import sys
import urllib.request
import zipfile
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CACHE_DIR = ROOT / "data" / "real" / ".vihsd_cache"
REAL_DIR = ROOT / "data" / "real"
VIHSD_ZIP_URL = "https://raw.githubusercontent.com/sonlam1102/vihsd/main/data/vihsd.zip"
COMMENTS_PER_POST = 20
LABEL_NAMES = {0: "clean", 1: "offensive", 2: "hate"}

CITATION = """Luu, S.T., Nguyen, K.V., Nguyen, N.L.T. (2021).
A Large-Scale Dataset for Hate Speech Detection on Vietnamese Social Media Texts.
In: Advances and Trends in Artificial Intelligence. Springer. pp. 415-426.
https://arxiv.org/abs/2103.11528
Dataset used for research purposes only, per the ViHSD authors' terms."""


def download_and_extract(cache_dir: Path) -> Path:
    cache_dir.mkdir(parents=True, exist_ok=True)
    train_csv = cache_dir / "train.csv"
    if train_csv.exists():
        return train_csv
    with urllib.request.urlopen(VIHSD_ZIP_URL) as response:
        raw_zip = response.read()
    with zipfile.ZipFile(io.BytesIO(raw_zip)) as archive:
        with archive.open("vihsd/train.csv") as source:
            train_csv.write_bytes(source.read())
    return train_csv


def stratified_sample(train_csv: Path, sample_size: int, seed: int) -> pd.DataFrame:
    frame = pd.read_csv(train_csv)
    frame = frame.dropna(subset=["free_text"])
    frame = frame[frame["free_text"].str.strip() != ""]
    labels = sorted(frame["label_id"].unique())
    per_label = max(1, sample_size // len(labels))
    parts = [
        frame[frame["label_id"] == label].sample(
            n=min((frame["label_id"] == label).sum(), per_label), random_state=seed
        )
        for label in labels
    ]
    sampled = pd.concat(parts, ignore_index=True)
    return sampled.sample(frac=1, random_state=seed).reset_index(drop=True)


def build_real_csvs(sampled: pd.DataFrame, out_dir: Path) -> dict[str, int]:
    now = datetime.now().replace(microsecond=0)
    page_id = "page_vihsd_sample"

    pages_rows = [
        {
            "page_id": page_id,
            "page_name": "ViHSD public sample (nhieu fanpage/kenh that, xem README)",
            "category": "mixed_public_dataset",
            "fan_count": "",
            "created_at": now.isoformat(),
            "last_synced_at": now.isoformat(),
        }
    ]

    post_count = max(1, -(-len(sampled) // COMMENTS_PER_POST))
    posts_rows = []
    for i in range(post_count):
        post_time = now - timedelta(days=post_count - i)
        posts_rows.append(
            {
                "post_id": f"post_vihsd_{i + 1:04d}",
                "page_id": page_id,
                "message": "",
                "post_type": "text",
                "created_time": post_time.isoformat(),
                "like_count": 0,
                "love_count": 0,
                "haha_count": 0,
                "wow_count": 0,
                "sad_count": 0,
                "angry_count": 0,
                "comment_count": 0,
                "share_count": 0,
                "permalink_url": "",
                "engagement_score": "",
                "sentiment_seed": "",
                "topic_seed": "",
                "is_anomaly_seed": 0,
            }
        )

    comments_rows = []
    reference_rows = []
    for idx, row in sampled.iterrows():
        post = posts_rows[idx % post_count]
        comment_time = datetime.fromisoformat(post["created_time"]) + timedelta(minutes=int(idx))
        comment_id = f"cmt_vihsd_{idx + 1:05d}"
        comments_rows.append(
            {
                "comment_id": comment_id,
                "post_id": post["post_id"],
                "message": row["free_text"],
                "created_time": comment_time.isoformat(),
                "like_count": 0,
                "parent_comment_id": "",
                "is_reply": 0,
                "sentiment_seed": "",
                "topic_seed": "",
                "is_anomaly_seed": 0,
            }
        )
        reference_rows.append(
            {
                "comment_id": comment_id,
                "vihsd_label_id": int(row["label_id"]),
                "vihsd_label_name": LABEL_NAMES.get(int(row["label_id"]), "unknown"),
            }
        )

    def write_csv(path: Path, rows: list[dict]) -> None:
        with path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)

    write_csv(out_dir / "pages.csv", pages_rows)
    write_csv(out_dir / "posts.csv", posts_rows)
    write_csv(out_dir / "comments.csv", comments_rows)
    write_csv(out_dir / "vihsd_reference_labels.csv", reference_rows)

    return {"pages": len(pages_rows), "posts": len(posts_rows), "comments": len(comments_rows)}


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample-size", type=int, default=400)
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    train_csv = download_and_extract(CACHE_DIR)
    sampled = stratified_sample(train_csv, args.sample_size, args.seed)
    counts = build_real_csvs(sampled, REAL_DIR)
    print(
        f"Wrote {counts['comments']} real ViHSD comments across {counts['posts']} "
        f"placeholder posts into {REAL_DIR}"
    )
    print("\nCitation (required for research use):\n" + CITATION)
    print(
        "\nNext: python -m src.pipeline.import_sample_data "
        "--sample-dir data/real --db-path data/db/fanpage_nlp_real.sqlite3"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
