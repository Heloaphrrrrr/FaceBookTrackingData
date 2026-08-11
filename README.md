# Facebook Fanpage NLP

MVP project for collecting, storing, and analyzing Vietnamese Facebook fanpage interactions.

## Phase 1 - Data Layer

This phase creates a deterministic mock fanpage dataset with:

- 3 pages.
- 60 posts.
- 900 comments.
- Timestamp, post type, reactions, engagement score, sentiment seed, topic seed, and anomaly seed.

Generate sample fanpage data:

```powershell
python scripts/generate_sample_data.py
```

Import sample CSV files into SQLite:

```powershell
python -m src.pipeline.import_sample_data
```

Default outputs:

- `data/sample/pages.csv`
- `data/sample/posts.csv`
- `data/sample/comments.csv`
- `data/db/fanpage_nlp.sqlite3`

The import pipeline uses upsert by unique IDs, so running it multiple times updates existing records without duplicating pages, posts, or comments.

## Phase 2 - Text Preprocessing

Run unit tests for the Vietnamese text cleaner:

```powershell
python -m unittest discover -s tests
```

Clean all comments in SQLite and update `comments.clean_text`:

```powershell
python -m src.pipeline.preprocess_comments
```

The cleaner currently handles:

- Unicode normalization.
- URL, email, phone, and mention replacement.
- Hashtag topic preservation.
- Positive/negative emoji mapping.
- Vietnamese teencode/slang normalization such as `ko -> khong`, `dc -> duoc`, `sp -> san pham`.
- Separate `tfidf` and `transformer` cleaning modes.

## Phase 3 - Sentiment Baseline

Convert the local Vietnamese sentiment dataset to a single CSV:

```powershell
python scripts/convert_sentiment_dataset.py
```

Train TF-IDF baseline models and save the best model:

```powershell
python -m src.models.sentiment.train_baseline
```

Predict sentiment for all comments in SQLite:

```powershell
python -m src.pipeline.predict_comment_sentiment
```

Default outputs:

- `data/labeled/sentiment_reviews.csv`
- `models_artifacts/sentiment/sentiment_baseline.joblib`
- `reports/sentiment/baseline_metrics.json`
- `reports/sentiment/baseline_confusion_matrix.csv`

The prediction step updates `comments.sentiment_label`, `comments.sentiment_score`, `comments.sentiment_model_version`, and `comments.needs_manual_review`.

## Phase 4 - Topic Modeling Baseline

Train TF-IDF + NMF on each post and its comments, then write topic results to SQLite:

```powershell
python -m src.models.topic.train_baseline
```

Default outputs:

- `models_artifacts/topic/topic_baseline.joblib`
- `reports/topic/baseline_metrics.json`
- `reports/topic/topic_keywords.csv`
- SQLite tables `topics` and `post_analytics`; `comments.topic_id` is also updated.

The baseline creates five business topics and evaluates clustering against mock `topic_seed` labels. Seeds are used only for evaluation, never as model input.

## Phase 5 - Negative Interaction Anomaly Detection

Train rule/z-score and Isolation Forest baselines, create explainable alerts, and update SQLite:

```powershell
python -m src.models.anomaly.train_baseline
```

Default outputs:

- `models_artifacts/anomaly/anomaly_baseline.joblib`
- `reports/anomaly/baseline_metrics.json`
- `reports/anomaly/anomaly_alerts.csv`
- SQLite table `anomaly_alerts` and anomaly fields in `post_analytics`.

The final alert decision combines Isolation Forest with explicit negative-interaction rules. The report keeps separate rule, model, and hybrid metrics so their behavior can be compared.

## Phase 6 - Engagement Prediction

Train leakage-safe Random Forest and Gradient Boosting baselines with a chronological split:

```powershell
python -m src.models.engagement.train_baseline
```

Default outputs:

- `models_artifacts/engagement/engagement_baseline.joblib`
- `reports/engagement/baseline_metrics.json`
- `reports/engagement/feature_importance.csv`
- SQLite table `engagement_predictions` and `post_analytics.predicted_engagement`.

Like, comment, share, reaction, actual sentiment distribution, and actual engagement are blocked by the feature-name guard. The topic feature is predicted from the post message alone (pre-publication), not from post-plus-comment topic modeling. `engagement_predictions` stores the holdout-only evaluation model's predictions labeled by `split` (train/test); the production model (fit on 100% of history) is used only for the saved artifact and `post_analytics.predicted_engagement`.

## Phase 7 - Posting Time Recommendation

Generate 126 candidate slots for the next seven days from 06:00 to 23:00:

```powershell
python -m src.models.recommendation.posting_time
```

Default outputs:

- `reports/recommendation/latest_recommendations.json`
- `reports/recommendation/posting_time_heatmap.csv`
- SQLite table `posting_recommendations`.

The engagement model is the main ranking signal when validation passes the configured threshold. Historical averages remain available as a fallback and tie-break signal.

## Phase 8 - Streamlit Dashboard

Start the local dashboard:

```powershell
python -m streamlit run src/dashboard/streamlit_app.py
```

Open `http://localhost:8501`. The dashboard includes shared filters and views for overview, sentiment, topics, anomaly alerts, engagement prediction, posting recommendations, and pipeline history.

### Desktop app

`desktop_app.py` runs the same dashboard inside a native desktop window (via `pywebview`) instead of a browser tab:

```powershell
python desktop_app.py
```

Or double-click `run_desktop_app.bat` on Windows. Closing the window stops the underlying Streamlit server automatically.

### Docker

Run the dashboard in a container, without installing Python locally:

```powershell
docker compose up --build dashboard
```

Open `http://localhost:8501`. `data/`, `models_artifacts/`, `reports/`, and `outputs/` are bind-mounted, so the SQLite DB and generated artifacts persist on the host across container restarts.

Run any one-off pipeline command inside the same image via the `cli` service:

```powershell
docker compose run --rm cli -m src.pipeline.daily_update
docker compose run --rm cli -m unittest discover -s tests
```

## Phase 9 - Automation

Run the complete daily pipeline manually:

```powershell
python -m src.pipeline.daily_update
```

Retrain sentiment and refresh every downstream model/output:

```powershell
python -m src.pipeline.retrain
```

Start the APScheduler process:

```powershell
python -m src.pipeline.scheduler
```

Default schedule and draft recommendation settings are stored in `configs/pipeline.json`. Daily runs execute at 06:00; full retraining runs Sunday at 02:00 in `Asia/Ho_Chi_Minh`. Top-level runs record `running`, `success`, or `failed` with the failing step.

The dashboard Pipeline tab also provides a `Chạy pipeline ngay` action.

## Phase 10 - Report and Defense Deck

Final deliverables:

- `docs/project_report.md`
- `reports/final/project_summary.json`
- `outputs/facebook_fanpage_nlp_defense.pptx`

Refresh the metrics snapshot after retraining:

```powershell
python scripts/generate_project_summary.py
```

The report and deck explicitly document the remaining engagement leakage/evaluation findings and do not present mock-seed results as production accuracy.

## Run Through Phase 10

```powershell
python -m src.pipeline.import_sample_data
python -m src.pipeline.preprocess_comments
python -m src.pipeline.predict_comment_sentiment
python -m src.models.topic.train_baseline
python -m src.models.anomaly.train_baseline
python -m src.models.engagement.train_baseline
python -m src.models.recommendation.posting_time
python -m src.pipeline.daily_update
python scripts/generate_project_summary.py
python -m unittest discover -s tests
```
