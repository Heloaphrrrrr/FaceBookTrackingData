# Engagement Cold-Start Fallback Leak Fix Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Remove the one remaining data-leakage bug in the engagement model's rolling-history feature builder, where the chronologically-first post uses its own true `engagement_score` as the fallback for its historical-average features.

**Architecture:** `build_training_features()` in `src/models/engagement/feature_extractor.py` walks posts in chronological order and, for each post, computes `historical_avg_engagement_by_hour/day/topic` and `page_avg_engagement` from only strictly-earlier posts. When no earlier post exists yet (`global_history` is empty), it currently falls back to the **current row's own** `engagement_score` — i.e., the label leaks directly into 4 of that row's features. Replace that self-referential fallback with a neutral constant (`0.0`) that carries no label information, since no non-target information is available for a true cold start.

**Tech Stack:** Python, scikit-learn, SQLite, unittest.

## Global Constraints

- Do not touch `FORBIDDEN_RAW_FEATURES` / `assert_no_leakage` allowlist logic — out of scope, already correct.
- Do not change `build_draft_feature()` (used by posting-time recommendation) — its fallback (`history["global_average"]`) is not self-referential and is out of scope.
- After the fix, `python -m unittest discover -s tests` must stay green (currently 25/25 pass).
- Retrain and regenerate artifacts/reports so the checked-in `reports/engagement/baseline_metrics.json` and `data/db/fanpage_nlp.sqlite3` reflect the fixed feature builder — never leave stale pre-fix metrics on disk.

---

### Task 1: Fix the cold-start fallback and add a regression test

**Files:**
- Modify: `src/models/engagement/feature_extractor.py:61-89` (the `build_training_features` loop)
- Test: `tests/test_engagement_features.py`

**Interfaces:**
- Consumes: nothing new.
- Produces: `build_training_features(rows)` keeps its existing signature/return shape `(features, targets, history)`; only the *value* used for row-zero's fallback changes, from `float(row["engagement_score"])` to `0.0`.

- [ ] **Step 1: Write the failing test**

Add to `tests/test_engagement_features.py`:

```python
    def test_first_row_history_does_not_leak_its_own_target(self) -> None:
        rows = [
            {
                "post_id": "p1", "page_id": "page", "message": "a", "post_type": "text",
                "created_time": "2026-01-01T08:00:00", "engagement_score": 999,
                "topic_name": "topic", "sentiment_tone": "neutral",
            },
        ]
        features, _, _ = build_training_features(rows)
        first = features[0]
        self.assertNotEqual(first["historical_avg_engagement_by_hour"], 999)
        self.assertNotEqual(first["historical_avg_engagement_by_day"], 999)
        self.assertNotEqual(first["historical_avg_engagement_by_topic"], 999)
        self.assertNotEqual(first["page_avg_engagement"], 999)
        self.assertEqual(first["historical_avg_engagement_by_hour"], 0.0)
        self.assertEqual(first["page_avg_engagement"], 0.0)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m unittest tests.test_engagement_features -v`
Expected: FAIL on `test_first_row_history_does_not_leak_its_own_target` — the `assertNotEqual` calls fail because the fallback currently equals `999` (the row's own `engagement_score`).

- [ ] **Step 3: Fix the fallback in the implementation**

In `src/models/engagement/feature_extractor.py`, inside `build_training_features`, replace:

```python
        fallback = mean(global_history) if global_history else float(row["engagement_score"])
```

with:

```python
        # Cold start (no earlier post exists yet): fall back to a neutral 0.0 rather than
        # this row's own engagement_score, which would leak the label into its own features.
        fallback = mean(global_history) if global_history else 0.0
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m unittest discover -s tests -v`
Expected: all tests PASS, including the new `test_first_row_history_does_not_leak_its_own_target`.

- [ ] **Step 5: Commit**

```bash
git add src/models/engagement/feature_extractor.py tests/test_engagement_features.py
git commit -m "fix: remove self-referential cold-start fallback in engagement history features"
```

---

### Task 2: Retrain and regenerate downstream artifacts

**Files:**
- No source changes — this task only re-runs existing pipeline entry points and checks in their outputs.
- Regenerated: `models_artifacts/engagement/engagement_baseline.joblib` (+ new versioned copy), `reports/engagement/baseline_metrics.json`, `reports/engagement/feature_importance.csv`, `data/db/fanpage_nlp.sqlite3` (`engagement_predictions`, `post_analytics.predicted_engagement`, `model_versions`, `pipeline_runs`), `models_artifacts/recommendation` outputs / `posting_recommendations` table, `reports/posting_time/` (if the recommendation script writes there — check `src/models/recommendation/posting_time.py` for its actual output paths first).

**Interfaces:**
- Consumes: `train_engagement_baseline(db_path, sentiment_model_path, artifact_dir, report_dir, topic_model_path=...)` from Task 1's fixed `feature_extractor.py` (unchanged signature).
- Produces: nothing new for later tasks; this is a data-refresh step.

- [ ] **Step 1: Retrain the engagement baseline**

Run: `python -m src.models.engagement.train_baseline`
Expected: prints `Trained engagement baseline: best=..., MAE=..., RMSE=..., R2=..., Spearman=...` with exit code 0. Note the new MAE/RMSE/R2/Spearman values — they should be close to the previous run (MAE 74.18, RMSE 82.59, R2 0.3682, Spearman 0.9352) since only 1 of 60 rows changed, but confirm they did not get worse in a way that suggests a mistake (e.g., R2 collapsing to a large negative number).

- [ ] **Step 2: Regenerate posting-time recommendations**

First check how recommendations are produced in production (read `src/pipeline/daily_update.py` and `src/models/recommendation/posting_time.py` to find the exact CLI/entry point already used in this repo — do not invent a new one). Run that existing entry point so `posting_recommendations` and any heatmap/report files pick up the retrained model's `history` dict.

- [ ] **Step 3: Run the full test suite**

Run: `python -m unittest discover -s tests`
Expected: all tests pass (25 previous + 1 new from Task 1 = 26).

- [ ] **Step 4: Commit the regenerated artifacts**

```bash
git add reports/engagement/ models_artifacts/engagement/ data/db/fanpage_nlp.sqlite3
git status
```

Review the `git status`/`git diff --stat` output before committing — confirm only the expected engagement/recommendation-related files changed (plus whatever the recommendation step above touched), nothing unrelated. Then:

```bash
git commit -m "chore: retrain engagement baseline after cold-start leak fix"
```

---

### Task 3: Reconcile SESSION_CONTEXT.md with the current codebase state

**Files:**
- Modify: `SESSION_CONTEXT.md` (section 22.8, section 22.15, and a new "Ngay 12" entry under section 23)

**Interfaces:**
- None (documentation only).

- [ ] **Step 1: Update section 22.8 checklist items**

The two `[CAN SUA]` lines in section 22.8 currently say the topic-leakage and evaluation-protocol issues are unresolved. They are actually already resolved in the codebase (verified 2026-08-13: `src/models/engagement/train_baseline.py` uses `predict_topic_for_message` on the raw post message only — not `post_analytics.topic_name` — and trains a separate holdout-only `evaluation_model` vs a full-refit `production_model`, with predictions labeled `split='train'/'test'` in `engagement_predictions`, and the dashboard already defaults to showing only the `test` split per `src/dashboard/streamlit_app.py:375-394`). Update both lines from `[CAN SUA]` to `✅` with a short note on what was verified and today's additional cold-start fix.

- [ ] **Step 2: Update section 22.15**

Change the `[CAN SUA]` engagement-prediction line to `✅`, noting the cold-start fallback fix and retrain.

- [ ] **Step 3: Add "Ngay 12 - 2026-08-13" entry to section 23**

Document: (a) the audit finding that topic-leakage and evaluation-protocol fixes from the Phase 6-8 review were already present in the codebase (dated artifact `baseline_20260803_160514`) despite the checklist not being updated, (b) the one remaining bug found and fixed (cold-start fallback self-leak on the chronologically-first post), (c) the regression test added, (d) the retrain results (new MAE/RMSE/R2/Spearman), (e) that posting recommendations were regenerated, (f) test suite pass count.

- [ ] **Step 4: Commit**

```bash
git add SESSION_CONTEXT.md
git commit -m "docs: reconcile SESSION_CONTEXT.md with fixed engagement leakage state"
```
