from __future__ import annotations

from pathlib import Path


DEFAULT_RETENTION_COUNT = 3


def prune_versioned_artifacts(
    artifact_dir: Path, prefix: str, keep: int = DEFAULT_RETENTION_COUNT
) -> list[Path]:
    """Delete old timestamped model artifacts, keeping only the most recent ones.

    Versioned files look like "{prefix}_baseline_20260711_082636.joblib", sortable
    lexically because the timestamp is fixed-width. The bare "{prefix}_baseline.joblib"
    pointer that downstream code loads is never touched: it has no "_YYYYMMDD_HHMMSS"
    suffix, so it never matches the versioned glob pattern below.
    """
    versioned = sorted(artifact_dir.glob(f"{prefix}_baseline_*.joblib"))
    stale = versioned[:-keep] if keep > 0 else versioned
    for path in stale:
        path.unlink()
    return stale
