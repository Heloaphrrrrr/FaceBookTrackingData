PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS pages (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  page_id TEXT UNIQUE NOT NULL,
  page_name TEXT NOT NULL,
  category TEXT,
  fan_count INTEGER,
  created_at TEXT,
  last_synced_at TEXT
);

CREATE TABLE IF NOT EXISTS posts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  post_id TEXT UNIQUE NOT NULL,
  page_id TEXT NOT NULL,
  message TEXT,
  post_type TEXT,
  created_time TEXT,
  like_count INTEGER DEFAULT 0,
  love_count INTEGER DEFAULT 0,
  haha_count INTEGER DEFAULT 0,
  wow_count INTEGER DEFAULT 0,
  sad_count INTEGER DEFAULT 0,
  angry_count INTEGER DEFAULT 0,
  comment_count INTEGER DEFAULT 0,
  share_count INTEGER DEFAULT 0,
  permalink_url TEXT,
  engagement_score REAL,
  sentiment_seed TEXT,
  topic_seed TEXT,
  is_anomaly_seed INTEGER DEFAULT 0,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (page_id) REFERENCES pages(page_id)
);

CREATE TABLE IF NOT EXISTS comments (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  comment_id TEXT UNIQUE NOT NULL,
  post_id TEXT NOT NULL,
  message TEXT,
  created_time TEXT,
  like_count INTEGER DEFAULT 0,
  parent_comment_id TEXT,
  is_reply INTEGER DEFAULT 0,
  clean_text TEXT,
  sentiment_label TEXT,
  sentiment_score REAL,
  sentiment_model_version TEXT,
  needs_manual_review INTEGER DEFAULT 0,
  topic_id INTEGER,
  sentiment_seed TEXT,
  topic_seed TEXT,
  is_anomaly_seed INTEGER DEFAULT 0,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (post_id) REFERENCES posts(post_id)
);

CREATE TABLE IF NOT EXISTS pipeline_runs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  run_id TEXT UNIQUE NOT NULL,
  pipeline_name TEXT NOT NULL,
  status TEXT NOT NULL,
  source TEXT,
  started_at TEXT,
  finished_at TEXT,
  pages_fetched INTEGER DEFAULT 0,
  posts_fetched INTEGER DEFAULT 0,
  comments_fetched INTEGER DEFAULT 0,
  pages_processed INTEGER DEFAULT 0,
  posts_processed INTEGER DEFAULT 0,
  comments_processed INTEGER DEFAULT 0,
  error_message TEXT
);

CREATE TABLE IF NOT EXISTS model_versions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  model_name TEXT NOT NULL,
  model_type TEXT NOT NULL,
  version TEXT NOT NULL,
  metrics_json TEXT,
  artifact_path TEXT,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP,
  UNIQUE(model_name, version)
);

CREATE TABLE IF NOT EXISTS topics (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  topic_id INTEGER NOT NULL,
  topic_name TEXT NOT NULL,
  keywords TEXT NOT NULL,
  document_count INTEGER DEFAULT 0,
  model_version TEXT NOT NULL,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP,
  UNIQUE(topic_id, model_version)
);

CREATE TABLE IF NOT EXISTS post_analytics (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  post_id TEXT UNIQUE NOT NULL,
  positive_count INTEGER DEFAULT 0,
  neutral_count INTEGER DEFAULT 0,
  negative_count INTEGER DEFAULT 0,
  positive_ratio REAL DEFAULT 0,
  neutral_ratio REAL DEFAULT 0,
  negative_ratio REAL DEFAULT 0,
  main_topic_id INTEGER,
  topic_name TEXT,
  topic_keywords TEXT,
  topic_score REAL,
  topic_model_version TEXT,
  anomaly_score REAL,
  is_anomaly INTEGER DEFAULT 0,
  risk_level TEXT,
  anomaly_reason TEXT,
  anomaly_model_version TEXT,
  predicted_engagement REAL,
  recommendation_note TEXT,
  updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (post_id) REFERENCES posts(post_id)
);

CREATE TABLE IF NOT EXISTS anomaly_alerts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  post_id TEXT UNIQUE NOT NULL,
  anomaly_score REAL NOT NULL,
  risk_level TEXT NOT NULL,
  reason TEXT NOT NULL,
  model_version TEXT NOT NULL,
  detected_at TEXT DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (post_id) REFERENCES posts(post_id)
);

CREATE TABLE IF NOT EXISTS engagement_predictions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  post_id TEXT UNIQUE NOT NULL,
  actual_engagement REAL,
  predicted_engagement REAL NOT NULL,
  residual REAL,
  model_version TEXT NOT NULL,
  split TEXT NOT NULL DEFAULT 'unknown',
  predicted_at TEXT DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (post_id) REFERENCES posts(post_id)
);

CREATE TABLE IF NOT EXISTS posting_recommendations (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  page_id TEXT NOT NULL,
  draft_key TEXT NOT NULL,
  rank INTEGER NOT NULL,
  slot_time TEXT NOT NULL,
  day_of_week INTEGER NOT NULL,
  hour_of_day INTEGER NOT NULL,
  predicted_engagement REAL NOT NULL,
  confidence_level TEXT NOT NULL,
  strategy TEXT NOT NULL,
  reason TEXT NOT NULL,
  model_version TEXT NOT NULL,
  generated_at TEXT DEFAULT CURRENT_TIMESTAMP,
  UNIQUE(page_id, draft_key, rank),
  FOREIGN KEY (page_id) REFERENCES pages(page_id)
);
