from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.models.recommendation.posting_time import DAY_NAMES, recommend_posting_times
from src.pipeline.daily_update import run_daily_pipeline


ROOT = Path(__file__).resolve().parents[2]
DB_DIR = ROOT / "data" / "db"
DEFAULT_DB_PATH = DB_DIR / "fanpage_nlp.sqlite3"
ENGAGEMENT_MODEL_PATH = ROOT / "models_artifacts" / "engagement" / "engagement_baseline.joblib"
ENGAGEMENT_METRICS_PATH = ROOT / "reports" / "engagement" / "baseline_metrics.json"
RECOMMENDATION_REPORT_DIR = ROOT / "reports" / "recommendation"

COLORS = {
    "positive": "#16836f",
    "neutral": "#c58b00",
    "negative": "#d9485f",
    "primary": "#176b87",
    "ink": "#202124",
    "muted": "#66706b",
}


st.set_page_config(
    page_title="Fanpage Pulse",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      :root { --ink: #202124; --muted: #66706b; --line: #d9dfdc; --surface: #ffffff; }
      .stApp { background: #f5f7f6; color: var(--ink); }
      [data-testid="stSidebar"] { background: #eef2f0; border-right: 1px solid var(--line); }
      [data-testid="stMetric"] {
        background: var(--surface); border: 1px solid var(--line); border-radius: 6px;
        padding: 12px 14px;
      }
      [data-testid="stMetricLabel"] { color: var(--muted); }
      [data-testid="stMetricValue"] { letter-spacing: 0; }
      .block-container { max-width: 1480px; padding-top: 1.4rem; padding-bottom: 2.5rem; }
      h1, h2, h3 { color: var(--ink); letter-spacing: 0; }
      h1 { font-size: 2rem; margin-bottom: 0; }
      h2 { font-size: 1.25rem; }
      h3 { font-size: 1rem; }
      .product-kicker { color: #176b87; font-weight: 700; font-size: .78rem; text-transform: uppercase; }
      .product-subtitle { color: var(--muted); margin-top: .2rem; margin-bottom: 1.2rem; }
      .status-high { color: #b4233b; font-weight: 700; }
      div[data-baseweb="tab-list"] { gap: 4px; border-bottom: 1px solid var(--line); }
      button[data-baseweb="tab"] { border-radius: 4px 4px 0 0; }
      .stButton button { border-radius: 5px; font-weight: 650; }
    </style>
    """,
    unsafe_allow_html=True,
)


def available_databases() -> list[Path]:
    return sorted(DB_DIR.glob("*.sqlite3")) or [DEFAULT_DB_PATH]


def label_database(path: Path) -> str:
    return "Mock (dữ liệu mẫu)" if path.name == "fanpage_nlp.sqlite3" else f"{path.stem} (thật)"


with st.sidebar:
    st.subheader("Nguồn dữ liệu")
    DB_PATH = st.selectbox("Database", available_databases(), format_func=label_database)


def read_sql(query: str, db_path: Path, params: tuple = ()) -> pd.DataFrame:
    with sqlite3.connect(db_path) as connection:
        return pd.read_sql_query(query, connection, params=params)


@st.cache_data(ttl=30)
def load_data(db_path: Path) -> dict[str, pd.DataFrame]:
    posts = read_sql(
        """
        SELECT p.post_id, p.page_id, pg.page_name, p.message, p.post_type, p.created_time,
               p.engagement_score, p.comment_count, p.share_count, p.like_count,
               COALESCE(pa.positive_count, 0) AS positive_count,
               COALESCE(pa.neutral_count, 0) AS neutral_count,
               COALESCE(pa.negative_count, 0) AS negative_count,
               COALESCE(pa.negative_ratio, 0) AS negative_ratio,
               COALESCE(pa.topic_name, 'unknown') AS topic_name,
               COALESCE(pa.anomaly_score, 0) AS anomaly_score,
               COALESCE(pa.is_anomaly, 0) AS is_anomaly,
               COALESCE(pa.risk_level, 'low') AS risk_level,
               pa.anomaly_reason,
               ep.predicted_engagement, ep.residual, ep.split AS prediction_split
        FROM posts p
        JOIN pages pg ON pg.page_id = p.page_id
        LEFT JOIN post_analytics pa ON pa.post_id = p.post_id
        LEFT JOIN engagement_predictions ep ON ep.post_id = p.post_id
        ORDER BY p.created_time DESC
        """,
        db_path,
    )
    comments = read_sql(
        """
        SELECT c.comment_id, c.post_id, p.page_id, pg.page_name, c.message, c.clean_text,
               c.created_time, c.like_count, COALESCE(c.sentiment_label, 'unknown') AS sentiment_label,
               COALESCE(c.sentiment_score, 0) AS sentiment_score,
               COALESCE(pa.topic_name, 'unknown') AS topic_name
        FROM comments c
        JOIN posts p ON p.post_id = c.post_id
        JOIN pages pg ON pg.page_id = p.page_id
        LEFT JOIN post_analytics pa ON pa.post_id = p.post_id
        ORDER BY c.created_time DESC
        """,
        db_path,
    )
    recommendations = read_sql(
        """
        SELECT pr.*, pg.page_name
        FROM posting_recommendations pr
        JOIN pages pg ON pg.page_id = pr.page_id
        ORDER BY pr.generated_at DESC, pr.rank
        """,
        db_path,
    )
    pipeline_runs = read_sql(
        """
        SELECT pipeline_name, status, started_at, finished_at, pages_processed,
               posts_processed, comments_processed, error_message
        FROM pipeline_runs
        ORDER BY id DESC LIMIT 50
        """,
        db_path,
    )
    pages = read_sql("SELECT page_id, page_name FROM pages ORDER BY page_name", db_path)
    posts["created_time"] = pd.to_datetime(posts["created_time"])
    comments["created_time"] = pd.to_datetime(comments["created_time"])
    return {
        "posts": posts,
        "comments": comments,
        "recommendations": recommendations,
        "pipeline_runs": pipeline_runs,
        "pages": pages,
    }


def compact_message(value: str, limit: int = 90) -> str:
    value = value or ""
    return value if len(value) <= limit else value[: limit - 3] + "..."


def format_score(value: float) -> str:
    return f"{value:,.0f}"


data = load_data(DB_PATH)
all_posts = data["posts"]
all_comments = data["comments"]

st.markdown('<div class="product-kicker">Mini Social Listening Dashboard</div>', unsafe_allow_html=True)
st.title("Fanpage Pulse")
st.markdown(
    '<div class="product-subtitle">Theo dõi cảm xúc, chủ đề, rủi ro và hiệu quả nội dung Facebook.</div>',
    unsafe_allow_html=True,
)

with st.sidebar:
    st.subheader("Bộ lọc")
    page_options = data["pages"]["page_name"].tolist()
    selected_pages = st.multiselect("Fanpage", page_options, default=page_options)
    min_date = all_posts["created_time"].min().date()
    max_date = all_posts["created_time"].max().date()
    selected_dates = st.date_input("Khoảng ngày", value=(min_date, max_date), min_value=min_date, max_value=max_date)
    post_types = sorted(all_posts["post_type"].dropna().unique().tolist())
    selected_types = st.multiselect("Loại bài", post_types, default=post_types)
    topic_options = sorted(all_posts["topic_name"].dropna().unique().tolist())
    selected_topics = st.multiselect("Chủ đề", topic_options, default=topic_options)
    sentiment_options = ["positive", "neutral", "negative"]
    selected_sentiments = st.multiselect("Cảm xúc comment", sentiment_options, default=sentiment_options)
    if st.button("Làm mới dữ liệu", width="stretch"):
        st.cache_data.clear()
        st.rerun()

if isinstance(selected_dates, tuple) and len(selected_dates) == 2:
    start_date, end_date = selected_dates
else:
    start_date = end_date = selected_dates

posts = all_posts[
    all_posts["page_name"].isin(selected_pages)
    & all_posts["post_type"].isin(selected_types)
    & all_posts["topic_name"].isin(selected_topics)
    & (all_posts["created_time"].dt.date >= start_date)
    & (all_posts["created_time"].dt.date <= end_date)
].copy()
comments = all_comments[
    all_comments["page_name"].isin(selected_pages)
    & all_comments["topic_name"].isin(selected_topics)
    & all_comments["sentiment_label"].isin(selected_sentiments)
    & (all_comments["created_time"].dt.date >= start_date)
    & (all_comments["created_time"].dt.date <= end_date)
].copy()
comments = comments[comments["post_id"].isin(posts["post_id"])]

tabs = st.tabs(["Tổng quan", "Cảm xúc", "Chủ đề", "Cảnh báo", "Hiệu quả", "Lịch đăng", "Pipeline"])

with tabs[0]:
    metric_columns = st.columns(5)
    metric_columns[0].metric("Bài viết", f"{len(posts):,}")
    metric_columns[1].metric("Bình luận", f"{len(comments):,}")
    metric_columns[2].metric("Tổng engagement", format_score(posts["engagement_score"].sum()))
    total_sentiment = posts[["positive_count", "neutral_count", "negative_count"]].sum().sum()
    negative_ratio = posts["negative_count"].sum() / total_sentiment if total_sentiment else 0
    metric_columns[3].metric("Tỷ lệ tiêu cực", f"{negative_ratio:.1%}")
    metric_columns[4].metric("Cảnh báo", f"{int(posts['is_anomaly'].sum())}")

    left, right = st.columns([1.05, 1.4])
    sentiment_counts = pd.DataFrame(
        {
            "Cảm xúc": ["positive", "neutral", "negative"],
            "Số comment": [posts["positive_count"].sum(), posts["neutral_count"].sum(), posts["negative_count"].sum()],
        }
    )
    left.plotly_chart(
        px.bar(
            sentiment_counts,
            x="Cảm xúc",
            y="Số comment",
            color="Cảm xúc",
            color_discrete_map=COLORS,
            title="Phân bố cảm xúc",
        ).update_layout(showlegend=False, margin=dict(l=10, r=10, t=45, b=10)),
        width="stretch",
    )
    top_posts = posts.nlargest(8, "engagement_score").sort_values("engagement_score")
    top_posts["Bài viết"] = top_posts["message"].map(lambda value: compact_message(value, 55))
    right.plotly_chart(
        px.bar(
            top_posts,
            x="engagement_score",
            y="Bài viết",
            orientation="h",
            color="topic_name",
            title="Bài viết có engagement cao",
            labels={"engagement_score": "Engagement", "topic_name": "Chủ đề"},
        ).update_layout(margin=dict(l=10, r=10, t=45, b=10)),
        width="stretch",
    )

with tabs[1]:
    daily = comments.assign(date=comments["created_time"].dt.date).groupby(
        ["date", "sentiment_label"], as_index=False
    ).size()
    st.plotly_chart(
        px.line(
            daily,
            x="date",
            y="size",
            color="sentiment_label",
            markers=True,
            color_discrete_map=COLORS,
            title="Xu hướng cảm xúc theo ngày",
            labels={"date": "Ngày", "size": "Số comment", "sentiment_label": "Cảm xúc"},
        ).update_layout(margin=dict(l=10, r=10, t=45, b=10)),
        width="stretch",
    )
    negative_comments = comments[comments["sentiment_label"] == "negative"].nlargest(20, "sentiment_score")
    st.subheader("Comment tiêu cực nổi bật")
    st.dataframe(
        negative_comments[["page_name", "post_id", "message", "sentiment_score", "like_count"]].rename(
            columns={
                "page_name": "Fanpage", "post_id": "Bài viết", "message": "Comment",
                "sentiment_score": "Độ tin cậy", "like_count": "Like",
            }
        ),
        hide_index=True,
        width="stretch",
    )

with tabs[2]:
    topic_summary = posts.groupby("topic_name", as_index=False).agg(
        post_count=("post_id", "count"),
        avg_negative_ratio=("negative_ratio", "mean"),
        avg_engagement=("engagement_score", "mean"),
    )
    left, right = st.columns(2)
    left.plotly_chart(
        px.bar(
            topic_summary.sort_values("post_count", ascending=False),
            x="topic_name",
            y="post_count",
            color="avg_negative_ratio",
            color_continuous_scale=[[0, "#16836f"], [0.5, "#c58b00"], [1, "#d9485f"]],
            title="Quy mô và mức tiêu cực theo chủ đề",
            labels={"topic_name": "Chủ đề", "post_count": "Số bài", "avg_negative_ratio": "Tỷ lệ tiêu cực"},
        ).update_layout(margin=dict(l=10, r=10, t=45, b=10)),
        width="stretch",
    )
    right.plotly_chart(
        px.scatter(
            topic_summary,
            x="avg_negative_ratio",
            y="avg_engagement",
            size="post_count",
            color="topic_name",
            title="Engagement và rủi ro chủ đề",
            labels={"avg_negative_ratio": "Tỷ lệ tiêu cực", "avg_engagement": "Engagement trung bình"},
        ).update_layout(margin=dict(l=10, r=10, t=45, b=10)),
        width="stretch",
    )
    st.dataframe(
        topic_summary.rename(
            columns={
                "topic_name": "Chủ đề", "post_count": "Số bài",
                "avg_negative_ratio": "Tỷ lệ tiêu cực TB", "avg_engagement": "Engagement TB",
            }
        ),
        hide_index=True,
        width="stretch",
    )

with tabs[3]:
    alerts = posts[posts["is_anomaly"] == 1].sort_values("anomaly_score", ascending=False)
    high_count = int((alerts["risk_level"] == "high").sum())
    metric_columns = st.columns(3)
    metric_columns[0].metric("Tổng cảnh báo", len(alerts))
    metric_columns[1].metric("Mức cao", high_count)
    metric_columns[2].metric("Điểm cao nhất", f"{alerts['anomaly_score'].max():.3f}" if len(alerts) else "0")
    st.plotly_chart(
        px.scatter(
            posts,
            x="negative_ratio",
            y="anomaly_score",
            size="engagement_score",
            color="risk_level",
            hover_data=["post_id", "page_name", "topic_name"],
            color_discrete_map={"low": "#16836f", "medium": "#c58b00", "high": "#d9485f"},
            title="Bản đồ rủi ro bài viết",
            labels={"negative_ratio": "Tỷ lệ tiêu cực", "anomaly_score": "Điểm bất thường", "risk_level": "Rủi ro"},
        ).update_layout(margin=dict(l=10, r=10, t=45, b=10)),
        width="stretch",
    )
    alert_table = alerts[["post_id", "page_name", "topic_name", "risk_level", "anomaly_score", "negative_ratio", "anomaly_reason"]]
    st.dataframe(
        alert_table.rename(
            columns={
                "post_id": "Bài viết", "page_name": "Fanpage", "topic_name": "Chủ đề",
                "risk_level": "Mức độ", "anomaly_score": "Điểm", "negative_ratio": "Tỷ lệ tiêu cực",
                "anomaly_reason": "Lý do",
            }
        ),
        hide_index=True,
        width="stretch",
    )

with tabs[4]:
    metrics = json.loads(ENGAGEMENT_METRICS_PATH.read_text(encoding="utf-8")) if ENGAGEMENT_METRICS_PATH.exists() else {}
    best = metrics.get("best_metrics", {})
    metric_columns = st.columns(4)
    metric_columns[0].metric("MAE", f"{best.get('mae', 0):.2f}")
    metric_columns[1].metric("RMSE", f"{best.get('rmse', 0):.2f}")
    metric_columns[2].metric("R²", f"{best.get('r2', 0):.3f}")
    metric_columns[3].metric("Spearman", f"{best.get('spearman', 0):.3f}")
    left, right = st.columns([1.25, 1])
    all_prediction_data = posts.dropna(subset=["predicted_engagement"])
    show_train_points = left.checkbox(
        "Hiện cả điểm train (in-sample, không phải holdout)", value=False
    )
    prediction_data = (
        all_prediction_data
        if show_train_points
        else all_prediction_data[all_prediction_data["prediction_split"] == "test"]
    )
    left.caption(
        "Mặc định biểu đồ chỉ hiển thị các bài viết thuộc tập test (holdout thực sự, "
        "20% cuối theo thời gian) — đúng với MAE/RMSE/R²/Spearman ở trên. Các điểm "
        "train là in-sample (mô hình đã học từ chính các bài đó) nên sẽ khớp tốt hơn "
        "thực tế và không phản ánh độ chính xác dự đoán."
    )
    figure = px.scatter(
        prediction_data,
        x="engagement_score",
        y="predicted_engagement",
        color="prediction_split" if show_train_points else "post_type",
        hover_data=["post_id", "page_name", "topic_name", "prediction_split"],
        title="Engagement thực tế và dự đoán (tập test / holdout)",
        labels={
            "engagement_score": "Thực tế",
            "predicted_engagement": "Dự đoán",
            "post_type": "Loại bài",
            "prediction_split": "Tập dữ liệu",
        },
    )
    if len(prediction_data):
        lower = min(prediction_data["engagement_score"].min(), prediction_data["predicted_engagement"].min())
        upper = max(prediction_data["engagement_score"].max(), prediction_data["predicted_engagement"].max())
        figure.add_trace(go.Scatter(x=[lower, upper], y=[lower, upper], mode="lines", name="Lý tưởng", line=dict(dash="dash", color="#66706b")))
    left.plotly_chart(figure.update_layout(margin=dict(l=10, r=10, t=45, b=10)), width="stretch")
    importance = pd.DataFrame(metrics.get("feature_importance", [])[:12])
    if len(importance):
        right.plotly_chart(
            px.bar(
                importance.sort_values("importance"),
                x="importance",
                y="feature",
                orientation="h",
                title="Feature importance",
                color_discrete_sequence=[COLORS["primary"]],
            ).update_layout(margin=dict(l=10, r=10, t=45, b=10)),
            width="stretch",
        )

with tabs[5]:
    st.subheader("Bản nháp bài đăng")
    form_left, form_mid, form_right = st.columns([2, 1, 1])
    draft_message = form_left.text_area("Nội dung", "Giới thiệu sản phẩm mới với ưu đãi cho khách hàng", height=92)
    page_map = dict(zip(data["pages"]["page_name"], data["pages"]["page_id"]))
    draft_page_name = form_mid.selectbox("Fanpage", list(page_map))
    draft_post_type = form_mid.selectbox("Loại bài", ["image", "video", "text", "link"])
    draft_topic = form_right.selectbox("Chủ đề", topic_options)
    draft_sentiment = form_right.selectbox("Sắc thái", ["positive", "neutral", "negative"])
    if st.button("Tạo lịch đề xuất", type="primary"):
        recommend_posting_times(
            db_path=DB_PATH,
            model_path=ENGAGEMENT_MODEL_PATH,
            report_dir=RECOMMENDATION_REPORT_DIR,
            page_id=page_map[draft_page_name],
            message=draft_message,
            post_type=draft_post_type,
            topic_name=draft_topic,
            sentiment_tone=draft_sentiment,
            top_k=5,
        )
        st.cache_data.clear()
        st.rerun()

    recommendations = data["recommendations"]
    if len(recommendations):
        latest_record = recommendations.sort_values(["generated_at", "id"], ascending=False).iloc[0]
        latest = recommendations[
            (recommendations["page_id"] == latest_record["page_id"])
            & (recommendations["draft_key"] == latest_record["draft_key"])
        ].sort_values("rank").head(5).copy()
        latest["Khung giờ"] = pd.to_datetime(latest["slot_time"]).dt.strftime("%d/%m/%Y %H:%M")
        latest["Điểm"] = latest["predicted_engagement"].round(2)
        metric_columns = st.columns(min(5, len(latest)))
        for index, (_, row) in enumerate(latest.sort_values("rank").iterrows()):
            metric_columns[index].metric(f"Top {int(row['rank'])}", row["Khung giờ"], f"Điểm {row['Điểm']:.0f}")
        st.caption(f"Chiến lược: {latest.iloc[0]['strategy']} | Độ tin cậy: {latest.iloc[0]['confidence_level']}")

    heatmap_path = RECOMMENDATION_REPORT_DIR / "posting_time_heatmap.csv"
    if heatmap_path.exists():
        heatmap = pd.read_csv(heatmap_path)
        heatmap["day_name"] = pd.Categorical(heatmap["day_name"], categories=DAY_NAMES, ordered=True)
        pivot = heatmap.pivot_table(index="day_name", columns="hour_of_day", values="predicted_engagement", observed=False)
        st.plotly_chart(
            px.imshow(
                pivot,
                aspect="auto",
                color_continuous_scale=[[0, "#edf1ef"], [0.5, "#c58b00"], [1, "#176b87"]],
                title="Heatmap điểm khung giờ",
                labels={"x": "Giờ đăng", "y": "Ngày", "color": "Điểm"},
            ).update_layout(margin=dict(l=10, r=10, t=45, b=10)),
            width="stretch",
        )

with tabs[6]:
    runs = data["pipeline_runs"].copy()
    status_counts = runs["status"].value_counts()
    metric_columns = st.columns(3)
    metric_columns[0].metric("Lần chạy gần đây", len(runs))
    metric_columns[1].metric("Thành công", int(status_counts.get("success", 0)))
    metric_columns[2].metric("Thất bại", int(status_counts.get("failed", 0)))
    if st.button("Chạy pipeline ngay", type="primary"):
        with st.spinner("Đang cập nhật dữ liệu và các mô hình..."):
            try:
                run_daily_pipeline()
                st.cache_data.clear()
                st.rerun()
            except Exception as exc:
                st.error(f"Pipeline thất bại: {exc}")
    st.dataframe(
        runs.rename(
            columns={
                "pipeline_name": "Pipeline", "status": "Trạng thái", "started_at": "Bắt đầu",
                "finished_at": "Kết thúc", "pages_processed": "Page", "posts_processed": "Post",
                "comments_processed": "Comment", "error_message": "Lỗi",
            }
        ),
        hide_index=True,
        width="stretch",
    )
