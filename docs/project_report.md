# Hệ Thống Thu Thập Và Phân Tích Tương Tác Fanpage Facebook Bằng NLP Tiếng Việt

## Tóm Tắt

Đồ án xây dựng một Mini Social Listening Dashboard cho fanpage Facebook. Hệ thống tiếp nhận dữ liệu page, post và comment; chuẩn hóa văn bản tiếng Việt; phân tích cảm xúc; phát hiện chủ đề; cảnh báo tương tác tiêu cực bất thường; dự đoán engagement; đề xuất thời điểm đăng bài; và trực quan hóa kết quả trên Streamlit.

Phiên bản MVP dùng dữ liệu CSV mô phỏng để demo ổn định, SQLite để lưu trữ, scikit-learn cho các baseline và APScheduler cho tự động hóa. Facebook Graph API được xác định là nguồn tích hợp sau khi có page/token/quyền hợp lệ. Hệ thống không bypass đăng nhập, không dùng cookie cá nhân và không thu thập profile cá nhân hàng loạt.

Snapshot thực nghiệm hiện tại gồm 3 fanpage, 60 bài viết và 900 bình luận. Sentiment baseline đạt macro F1 0,7001; topic modeling đạt ARI seed 1,0000 trên dữ liệu mô phỏng; Isolation Forest anomaly đạt F1 0,9167; engagement baseline đạt MAE 74,18, RMSE 82,59, R² 0,3682 và Spearman 0,9352. Các kết quả hoàn hảo trên seed mô phỏng không được xem là bằng chứng cho hiệu năng production.

## 1. Lý Do Chọn Đề Tài

Fanpage bán hàng tạo ra lượng lớn comment, reaction và chia sẻ. Người quản trị thường phải đọc thủ công để trả lời các câu hỏi:

- Người dùng đang phản hồi tích cực hay tiêu cực?
- Chủ đề nào đang được bàn luận hoặc phàn nàn nhiều?
- Bài viết nào có dấu hiệu khủng hoảng tương tác?
- Nội dung nào tạo engagement cao?
- Nên đăng bài tiếp theo vào ngày và giờ nào?

Đồ án chuyển dữ liệu tương tác rời rạc thành một pipeline phân tích có thể chạy lặp lại, giải thích được và trình bày được trên dashboard.

## 2. Mục Tiêu Và Phạm Vi

### 2.1 Mục tiêu

1. Chuẩn hóa dữ liệu page, post và comment vào database.
2. Tiền xử lý văn bản tiếng Việt có dấu, không dấu, emoji và teencode.
3. Phân loại sentiment thành positive, neutral và negative.
4. Gom nội dung thành các topic có tên và keywords.
5. Phát hiện bài viết có tương tác tiêu cực bất thường.
6. Dự đoán engagement từ feature có thể biết trước khi đăng.
7. Xếp hạng khung giờ đăng bài.
8. Cung cấp dashboard và pipeline tự động.

### 2.2 Phạm vi MVP

- 3 fanpage mô phỏng thuộc thời trang, điện tử và mỹ phẩm.
- 60 post và 900 comment.
- Dữ liệu local CSV/SQLite để demo không phụ thuộc API.
- Baseline ML ưu tiên chạy ổn định và giải thích được.
- Dashboard local bằng Streamlit.

### 2.3 Ngoài phạm vi

- Crawl toàn Facebook hoặc bypass login.
- Thu thập profile cá nhân hàng loạt.
- Suy luận thuộc tính nhạy cảm của người dùng.
- Cam kết realtime/production scale.

## 3. Kiến Trúc Hệ Thống

```mermaid
flowchart LR
    A[CSV mock / Graph API sau] --> B[Import và validation]
    B --> C[(SQLite)]
    C --> D[Tiền xử lý tiếng Việt]
    D --> E[Sentiment]
    D --> F[Topic]
    E --> G[Anomaly]
    F --> G
    F --> H[Engagement]
    H --> I[Posting recommendation]
    C --> J[Streamlit dashboard]
    E --> J
    F --> J
    G --> J
    H --> J
    I --> J
```

Các lớp chính:

- Data layer: CSV, SQLite, unique ID và upsert.
- Processing layer: Unicode NFC, token đặc biệt, emoji và slang.
- AI layer: sentiment, topic, anomaly, engagement và recommendation.
- Automation layer: daily pipeline, retrain pipeline và scheduler.
- Serving layer: dashboard Streamlit và report artifacts.

## 4. Dữ Liệu Và Database

### 4.1 Dữ liệu fanpage mô phỏng

Mỗi post có timestamp, post type, reaction counts, comment count, share count, engagement score, topic seed và anomaly seed. Comment có nội dung tiếng Việt, emoji, teencode, sentiment seed và topic seed.

Seed chỉ phục vụ kiểm thử trên dữ liệu mô phỏng. Seed không được đưa trực tiếp vào sentiment, topic hoặc anomaly feature trong quá trình huấn luyện.

### 4.2 Dataset sentiment

Dataset local được chuyển thành `data/labeled/sentiment_reviews.csv`:

- Tổng: 6.150 mẫu.
- Train: 5.100 mẫu.
- Test: 1.050 mẫu.
- Positive: 2.050.
- Neutral: 2.050.
- Negative: 2.050.

### 4.3 Các bảng chính

- `pages`, `posts`, `comments`.
- `post_analytics`, `topics`, `anomaly_alerts`.
- `engagement_predictions`, `posting_recommendations`.
- `model_versions`, `pipeline_runs`.

## 5. Tiền Xử Lý Tiếng Việt

Module tiền xử lý thực hiện:

- Unicode NFC normalization.
- Thay URL, email, phone và mention bằng token.
- Giữ nội dung hashtag cho topic modeling.
- Map emoji thành `emoji_positive` hoặc `emoji_negative`.
- Chuẩn hóa teencode: `ko → khong`, `dc → duoc`, `sp → san pham`.
- Hai mode: TF-IDF và transformer.

Ví dụ:

```text
Input:  Giao hang cham qua, minh ko nhan dc hang
Output: giao hang cham qua minh khong nhan duoc hang
```

## 6. Sentiment Analysis

Hai baseline được so sánh:

- TF-IDF + Logistic Regression.
- TF-IDF + Linear SVM.

Model được chọn: TF-IDF + Logistic Regression.

| Metric | Kết quả |
|---|---:|
| Accuracy | 0,6990 |
| Macro F1 | 0,7001 |
| Negative recall | 0,6914 |
| Test size | 1.050 |

Ngưỡng review thủ công là 0,45. Comment có confidence thấp được gắn `needs_manual_review` để tránh tự động hóa tuyệt đối.

## 7. Topic Modeling

Topic baseline dùng TF-IDF + NMF ở cấp post. Document được tạo từ nội dung post và comment của post; nội dung post được tăng trọng số để tránh comment lặp lại lấn át chủ đề chính.

Năm topic hiện tại:

1. `doi_tra`.
2. `san_pham_moi`.
3. `giao_hang_cham`.
4. `khuyen_mai`.
5. `giao_hang`.

ARI so với mock seed đạt 1,0000 và mean topic confidence đạt 0,9954. Kết quả cao do dữ liệu mô phỏng có template/seed rõ; cần manual inspection và coherence khi dùng dữ liệu thật.

## 8. Anomaly Detection

Feature gồm negative ratio, neutral ratio, angry count, sad count, share count, comment count, comment growth rate và engagement score.

Ba hướng được so sánh:

| Phương pháp | Precision | Recall | F1 |
|---|---:|---:|---:|
| Rule/Z-score | 1,0000 | 0,7500 | 0,8571 |
| Isolation Forest | 0,9167 | 0,9167 | 0,9167 |
| Hybrid trên mock seed | 1,0000 | 1,0000 | 1,0000 |

Hybrid dùng Isolation Forest kết hợp business crisis rules để chỉ hiển thị anomaly có ý nghĩa tiêu cực. Mỗi alert có score, risk level và reason.

## 9. Engagement Prediction

Label:

```text
engagement_score = like
                 + 2 × comment
                 + 3 × share
                 + 1,5 × love
                 + 2 × haha
                 + 2 × wow
                 + 2,5 × sad
                 + 3 × angry
```

Random Forest và Gradient Boosting được so sánh. Best model là Gradient Boosting với chronological 80/20 split:

| Metric | Kết quả |
|---|---:|
| MAE | 74,18 |
| RMSE | 82,59 |
| R² | 0,3682 |
| Spearman | 0,9352 |

Spearman cao cho thấy model xếp hạng tương đối tốt hơn khả năng dự đoán giá trị tuyệt đối.

### 9.1 Finding Đã Xử Lý

Ba finding rò rỉ dữ liệu ghi nhận ở phiên bản trước đã được xử lý:

- Topic feature dùng cho engagement hiện được dự đoán chỉ từ nội dung post (pre-publication), không còn dùng `post_analytics.topic_name` vốn được gán từ post cộng toàn bộ comment của bài đó.
- Protocol walk-forward được ghi rõ trong `reports/engagement/baseline_metrics.json` (`feature_temporality`, `evaluation_protocol`): các đặc trưng `historical_avg_*` chỉ dùng dữ liệu của các bài đăng trước đó theo thời gian (causal expanding window); đánh giá vẫn dùng fixed chronological holdout 80/20.
- Bảng `engagement_predictions` hiện lưu dự đoán từ đúng model dùng để tính headline metrics (fit chỉ trên 80% train), kèm cột `split` phân biệt `train`/`test`. Model production (fit trên 100% dữ liệu) chỉ dùng để lưu artifact và cập nhật `post_analytics.predicted_engagement`, không còn bị trộn vào số liệu đánh giá hiển thị trên dashboard.

Hạn chế còn lại không phải lỗi kỹ thuật mà do bản chất MVP: dữ liệu vẫn là mock scale nhỏ (60 post), nên metric holdout hiện tại (MAE/RMSE/R²/Spearman) cần được đánh giá lại khi có dữ liệu Facebook thật với số lượng bài đăng lớn hơn.

## 10. Posting Time Recommendation

Hệ thống tạo 126 candidate slots:

- 7 ngày.
- Mỗi ngày từ 06:00 đến 23:00.

Khi engagement validation đạt `R² ≥ 0,2` và `Spearman ≥ 0,3`, ranking dùng 80% model prediction và 20% historical score để phá điểm đồng hạng. Nếu không đạt ngưỡng, hệ thống dùng historical fallback theo giờ, ngày, topic và page.

Output gồm top 5 slots, confidence, strategy, reason và heatmap.

## 11. Dashboard Fanpage Pulse

Dashboard có bộ lọc fanpage, date range, post type, topic và sentiment. Bảy tab nghiệp vụ:

1. Tổng quan.
2. Cảm xúc.
3. Chủ đề.
4. Cảnh báo.
5. Hiệu quả.
6. Lịch đăng.
7. Pipeline.

Người dùng có thể nhập draft post và tạo recommendation trực tiếp. Tab Pipeline hiển thị lịch sử run và có nút chạy pipeline thủ công.

## 12. Automation Pipeline

### 12.1 Daily pipeline

```mermaid
flowchart TD
    A[Import/upsert data] --> B[Preprocess comments]
    B --> C[Predict sentiment]
    C --> D[Train/apply topic baseline]
    D --> E[Train/apply anomaly baseline]
    E --> F[Train engagement baseline]
    F --> G[Generate recommendations]
    G --> H[Save outputs và success log]
```

### 12.2 Retrain pipeline

Retrain bổ sung convert sentiment dataset và train sentiment model trước toàn bộ các bước daily.

### 12.3 Scheduler và logging

- Daily mặc định: 06:00, Asia/Ho_Chi_Minh.
- Retrain mặc định: Chủ nhật 02:00.
- `max_instances=1`, `coalesce=True` để tránh job chồng nhau.
- Top-level run ghi `running`, `success` hoặc `failed` cùng step lỗi.

Hai pipeline đã được smoke-test end-to-end trên database hiện tại.

## 13. Đánh Giá Tổng Hợp

| Module | Model/baseline | Metric chính | Trạng thái |
|---|---|---|---|
| Sentiment | TF-IDF + Logistic Regression | Macro F1 0,7001 | Baseline chạy ổn |
| Topic | TF-IDF + NMF | ARI seed 1,0000 | Cần dữ liệu thật |
| Anomaly | Isolation Forest + rules | IF F1 0,9167 | Hybrid phụ thuộc mock seed |
| Engagement | Gradient Boosting | R² 0,3682; Spearman 0,9352 | Cần sửa leakage protocol |
| Recommendation | Model blend/fallback | 126 slots | Chạy được |
| Dashboard | Streamlit + Plotly | AppTest không exception | Chạy local |
| Automation | APScheduler | Daily/retrain success | Chạy được |

## 14. Đạo Đức Và Pháp Lý

- Chỉ dùng dữ liệu công khai hoặc dữ liệu được cấp quyền.
- Không bypass login hoặc dùng cookie cá nhân trái phép.
- Không thu thập profile cá nhân hàng loạt.
- Không kết luận về cá nhân; chỉ phân tích tổng hợp.
- Mask thông tin nhạy cảm nếu dữ liệu thật có email, phone hoặc định danh.
- Alert và sentiment prediction cần human review trước quyết định quan trọng.

## 15. Hạn Chế

1. Dữ liệu fanpage hiện là mock data, quy mô nhỏ và có template rõ.
2. Sentiment baseline khó xử lý mỉa mai, ngữ cảnh dài và slang mới.
3. Topic/anomaly seed làm metric dễ hơn dữ liệu thật.
4. Engagement feature/evaluation còn finding leakage đã ghi ở Mục 9.1.
5. Chưa tích hợp Facebook Graph API thực tế.
6. SQLite phù hợp MVP nhưng cần PostgreSQL khi nhiều user/job.
7. Scheduler local phụ thuộc máy đang chạy.

## 16. Hướng Phát Triển

Ưu tiên gần:

1. Sửa topic feature chỉ dựa trên draft post hoặc topic người dùng chọn.
2. Chốt fixed holdout/walk-forward protocol và lưu out-of-sample predictions.
3. Tích hợp Graph API với quyền hợp lệ.
4. Bổ sung dữ liệu label thật và manual review workflow.

Ưu tiên nâng cao:

- PhoBERT/ViSoBERT cho sentiment.
- BERTopic/embedding tiếng Việt cho topic.
- CatBoost/LightGBM cho engagement.
- PostgreSQL, FastAPI và dashboard nhiều người dùng.
- Monitoring data drift và model drift.

## 17. Kết Luận

Đồ án đã xây dựng được một pipeline social listening hoàn chỉnh ở mức MVP: dữ liệu → NLP/ML → alert/recommendation → dashboard → automation. Giá trị chính không nằm ở một metric đơn lẻ mà ở khả năng kết nối toàn bộ quy trình, lưu version, log run và cung cấp output giải thích được.

Phiên bản hiện tại phù hợp để demo kiến trúc, luồng nghiệp vụ và baseline. Trước khi tuyên bố chất lượng trên dữ liệu thật, cần sửa các finding engagement leakage, đánh giá lại với holdout sạch và tích hợp nguồn dữ liệu Facebook hợp lệ.

## Phụ Lục A. Lệnh Demo

```powershell
python -m src.pipeline.daily_update
python -m src.pipeline.retrain
python -m src.pipeline.scheduler
python -m streamlit run src/dashboard/streamlit_app.py
python scripts/generate_project_summary.py
python -m unittest discover -s tests
```

## Phụ Lục B. Artifact Chính

- `data/db/fanpage_nlp.sqlite3`.
- `models_artifacts/sentiment/`.
- `models_artifacts/topic/`.
- `models_artifacts/anomaly/`.
- `models_artifacts/engagement/`.
- `reports/final/project_summary.json`.
- `reports/*/baseline_metrics.json`.
- `src/dashboard/streamlit_app.py`.
- `configs/pipeline.json`.
