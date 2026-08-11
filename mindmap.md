# Flow Do An - Facebook Fanpage NLP

## Muc Tieu

Xay dung he thong thu thap va phan tich tuong tac fanpage Facebook bang NLP tieng Viet, tap trung vao:

- Phan tich cam xuc binh luan.
- Phan tich chu de thao luan.
- Phat hien bat thuong tuong tac tieu cuc.
- Du doan hieu qua bai dang.
- Goi y thoi diem dang bai toi uu.
- Truc quan hoa bang dashboard.

## Flow Tong The

```mermaid
flowchart LR
    A["Nguon du lieu"] --> B["Thu thap / Import"]
    B --> C["Luu tru raw data"]
    C --> D["Tien xu ly tieng Viet"]
    D --> E["AI / ML processing"]
    E --> F["Luu ket qua phan tich"]
    F --> G["Dashboard"]
    F --> H["Bao cao / danh gia"]

    A1["Facebook Graph API"] --> A
    A2["CSV / JSON mock"] --> A
    A3["Dataset sentiment tieng Viet"] --> A

    E1["Sentiment analysis"] --> E
    E2["Topic modeling"] --> E
    E3["Anomaly detection"] --> E
    E4["Engagement prediction"] --> E
    E5["Posting time recommendation"] --> E
```

## Mindmap Chuc Nang

```mermaid
mindmap
  root((Fanpage Facebook NLP))
    Du lieu
      Facebook Graph API
      CSV JSON mock
      Sentiment dataset local
      Page Post Comment Reaction
    Luu tru
      SQLite cho MVP
      PostgreSQL neu nang cap
      pages
      posts
      comments
      analysis_results
      pipeline_runs
      model_versions
    Tien xu ly
      Unicode normalization
      URL email phone cleaning
      Emoji mapping
      Teencode slang normalization
      Vietnamese tokenization
      Stopword handling
    Model AI
      Sentiment
        TF-IDF Logistic Regression
        Linear SVM
        PhoBERT ViSoBERT sau
      Topic
        TF-IDF NMF KMeans
        BERTopic sau
      Anomaly
        Rule Z-score
        Isolation Forest
        LSTM Autoencoder sau
      Engagement
        Random Forest
        Gradient Boosting
        LightGBM CatBoost sau
      Recommendation
        Candidate slots
        Historical fallback
        Top 3 Top 5 khung gio
    Pipeline
      Manual run
      Daily scheduler
      Import data
      Clean text
      Run models
      Save results
      Log run status
    Dashboard
      Overview
      Sentiment trend
      Topic distribution
      Top negative comments
      Anomaly alerts
      Engagement ranking
      Posting time heatmap
      Pipeline history
    Bao cao
      Ly do chon de tai
      Kien truc he thong
      Dataset
      Phuong phap
      Ket qua thuc nghiem
      Dao duc phap ly
      Han che va huong phat trien
```

## Lo Trinh Trien Khai Chuan

### Phase 0 - Chuan Bi Nen

Muc tieu: chot scope, dataset va cau truc du an.

Viec can lam:

- Giu `Vietnamese-Sentiment-Analysis` lam dataset sentiment baseline.
- Tao cau truc thu muc du an.
- Tao `requirements.txt` va `.env.example`.
- Tao file config cho app, model va pipeline.
- Ghi ro ranh gioi du lieu hop le: khong bypass login, khong dung cookie ca nhan, khong thu thap profile ca nhan hang loat.

Output:

- Project structure.
- Dataset sentiment da chuan hoa.
- Tai lieu mo ta nguon du lieu.

### Phase 1 - Data Layer

Muc tieu: co du lieu dau vao on dinh de demo khong phu thuoc Facebook API.

Viec can lam:

- Tao `data/sample/pages.csv`.
- Tao `data/sample/posts.csv`.
- Tao `data/sample/comments.csv`.
- Dam bao co timestamp, reaction, post type, sentiment seed va anomaly seed.
- Viet CSV import pipeline.
- Khoi tao database SQLite.

Output:

- Database co bang `pages`, `posts`, `comments`, `pipeline_runs`.
- Import khong trung lap theo unique id.

### Phase 2 - Text Preprocessing

Muc tieu: bien text tho thanh text sach cho NLP tieng Viet.

Viec can lam:

- Viet `text_cleaner`.
- Chuan hoa Unicode.
- Xu ly URL, email, phone, hashtag, mention.
- Xu ly emoji thanh token cam xuc.
- Chuan hoa teencode/slang.
- Viet unit test cho cac comment kho.

Output:

- Cot `clean_text`.
- Test preprocessing pass.

### Phase 3 - Sentiment Analysis

Muc tieu: phan loai comment thanh `positive`, `neutral`, `negative`.

Viec can lam:

- Convert dataset `.txt` thanh `data/labeled/sentiment_reviews.csv`.
- Train baseline TF-IDF + Logistic Regression.
- Thu them Linear SVM neu can.
- Danh gia bang accuracy, macro F1, precision, recall, negative recall va confusion matrix.
- Luu model bang joblib.

Output:

- Model sentiment baseline.
- Bao cao metric.
- Function predict sentiment cho comment moi.

### Phase 4 - Topic Modeling

Trang thai: Hoan thanh ngay 2026-07-11.

Muc tieu: gom nhom noi dung comment/post thanh cac chu de co y nghia.

Viec can lam:

- Gom text theo post: `post_message + comments`.
- Train baseline TF-IDF + NMF hoac KMeans.
- Dat ten topic thu cong dua tren keywords.
- Luu `topic_id`, `topic_keywords`, `topic_name`.

Output:

- Danh sach topic.
- Topic distribution tren dashboard.
- Artifact `models_artifacts/topic/topic_baseline.joblib`.
- Report keywords va metric tai `reports/topic/`.
- SQLite co bang `topics`, topic cap post trong `post_analytics` va `comments.topic_id`.

### Phase 5 - Anomaly Detection

Trang thai: Hoan thanh ngay 2026-07-11.

Muc tieu: phat hien bai viet hoac khung thoi gian co dau hieu tieu cuc bat thuong.

Viec can lam:

- Tao feature theo post/time window.
- Tinh `negative_ratio`, `angry_count`, `comment_growth_rate`, `total_comment_count`.
- Cai rule/z-score baseline.
- Train Isolation Forest.
- Tao risk level `low`, `medium`, `high`.
- Luu alert va reason.

Output:

- Bang `anomaly_alerts`.
- Danh sach canh bao tren dashboard.
- Artifact `models_artifacts/anomaly/anomaly_baseline.joblib`.
- Report so sanh rule/z-score, Isolation Forest va hybrid tai `reports/anomaly/`.

### Phase 6 - Engagement Prediction

Trang thai: Hoan thanh ngay 2026-07-11.

Muc tieu: du doan diem tuong tac cua bai viet truoc khi dang.

Cong thuc label:

```text
engagement_score = like_count
                 + 2 * comment_count
                 + 3 * share_count
                 + 1.5 * love_count
                 + 2 * haha_count
                 + 2 * wow_count
                 + 2.5 * sad_count
                 + 3 * angry_count
```

Viec can lam:

- Tao feature extractor khong data leakage.
- Chi dung feature biet truoc khi bai dang xuat hien.
- Train Random Forest hoac Gradient Boosting.
- Danh gia MAE, RMSE, R2 va Spearman.
- Luu feature importance.

Output:

- Model engagement baseline.
- Metric regression.
- Du doan engagement cho post draft.
- Artifact, feature importance va bang `engagement_predictions`.

### Phase 7 - Posting Time Recommendation

Trang thai: Hoan thanh ngay 2026-07-11.

Muc tieu: goi y top khung gio dang bai co kha nang tuong tac cao.

Viec can lam:

- Tao candidate slots: 7 ngay, gio 6h den 23h.
- Gan feature thoi gian vao post draft.
- Dung engagement model de predict tung slot.
- Sap xep top 3 hoac top 5.
- Co fallback historical average khi model yeu.

Output:

- Top khung gio nen dang.
- Heatmap ngay/gio.
- Reason giai thich de dua vao dashboard.
- Bang `posting_recommendations` va report 126 candidate slots.

### Phase 8 - Dashboard

Trang thai: Hoan thanh ngay 2026-07-11.

Muc tieu: tao giao dien demo cho nguoi quan tri fanpage.

Viec can lam:

- Xay Streamlit dashboard.
- Them filter theo page, date, sentiment, topic, post type.
- Tao overview metrics.
- Ve sentiment trend.
- Ve topic distribution.
- Hien thi top negative posts/comments.
- Hien thi anomaly alerts.
- Hien thi engagement ranking.
- Hien thi posting time recommendation.
- Hien thi pipeline history.

Output:

- Streamlit app chay local.
- Dashboard tra loi duoc cau hoi nghiep vu chinh.
- Bay tab nghiep vu va bo loc dung chung.

### Phase 9 - Automation

Trang thai: Hoan thanh ngay 2026-07-11.

Muc tieu: gom cac buoc xu ly thanh pipeline co the chay lai.

Viec can lam:

- Viet `daily_pipeline`.
- Viet `retrain_pipeline`.
- Them nut `Run pipeline now` cho demo.
- Them APScheduler neu can chay tu dong.
- Moi run ghi `pipeline_runs`.
- Neu loi, luu status va error message.

Output:

- Pipeline idempotent.
- Log ro so post/comment da xu ly.
- Dashboard doc duoc lich su pipeline.
- Daily va retrain pipeline da smoke-test end-to-end.
- Scheduler dung APScheduler voi timezone Asia/Ho_Chi_Minh.

### Phase 10 - Bao Cao Va Bao Ve

Trang thai: Hoan thanh ngay 2026-07-11.

Muc tieu: trinh bay duoc bai toan, giai phap, ket qua va gioi han.

Viec can lam:

- Viet ly do chon de tai.
- Mo ta dataset va nguon du lieu.
- Ve kien truc he thong.
- Trinh bay preprocessing tieng Viet.
- Trinh bay tung model va metric.
- So sanh baseline va huong nang cap.
- Viet muc dao duc/phap ly.
- Viet han che va huong phat trien.

Output:

- Bao cao co day du dataset, method, evaluation, ethics.
- Slide bao ve co flow ro rang.
- Snapshot metric tai `reports/final/project_summary.json`.
- Deck 12 slide da render va pass overflow QA.

## Thu Tu Lam Ngay Tu Bay Gio

```mermaid
flowchart TD
    S0["1. Tao project structure"] --> S1["2. Convert sentiment dataset sang CSV"]
    S1 --> S2["3. Tao sample fanpage data"]
    S2 --> S3["4. Khoi tao database schema"]
    S3 --> S4["5. Viet CSV import pipeline"]
    S4 --> S5["6. Viet text cleaner"]
    S5 --> S6["7. Train sentiment baseline"]
    S6 --> S7["8. Topic modeling baseline"]
    S7 --> S8["9. Anomaly baseline"]
    S8 --> S9["10. Engagement prediction"]
    S9 --> S10["11. Posting time recommendation"]
    S10 --> S11["12. Streamlit dashboard"]
    S11 --> S12["13. Automation pipeline"]
    S12 --> S13["14. Bao cao va slide"]
```

## Definition Of Done Cho MVP

MVP duoc xem la dat khi:

- Co data fanpage mau va sentiment dataset local.
- Import du lieu vao database thanh cong.
- Text cleaner xu ly duoc comment tieng Viet co dau, khong dau, emoji, URL va teencode.
- Sentiment baseline co metric ro rang.
- Topic modeling tao duoc 5 den 10 topic co keywords.
- Anomaly detection tao duoc alert va reason.
- Engagement prediction khong dung feature gay data leakage.
- Recommendation tra ve top 3 hoac top 5 khung gio.
- Dashboard hien thi duoc overview, sentiment, topic, anomaly, engagement va recommendation.
- Pipeline co log thanh cong/loi.
- Bao cao co dataset, method, evaluation, ethics, limitation va future work.

## Ghi Chu Quan Trong

- MVP uu tien chay on dinh hon la model qua nang.
- Facebook Graph API la module tich hop sau, khong phu thuoc de demo.
- Dataset sentiment local chi dung cho sentiment baseline, khong thay the du lieu fanpage co timestamp/reaction.
- Khi du doan engagement, khong dung like/comment/share/reaction thuc te cua bai da dang lam input.
- He thong chi phan tich tong hop, khong ket luan ve ca nhan nguoi dung.
