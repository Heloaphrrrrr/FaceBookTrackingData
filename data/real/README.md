# Dữ liệu thật trong thư mục này

`pages.csv`, `posts.csv`, `comments.csv` đang chứa **399 comment Facebook/YouTube thật**, lấy mẫu tự động từ bộ dữ liệu học thuật công khai **UIT-ViHSD** (xem `scripts/import_vihsd_sample.py`) — không phải gõ tay, không phải scrape Facebook.

## Nguồn gốc và giới hạn cần biết

- **Thật**: nội dung `message` trong `comments.csv` — comment thật thu thập từ các fanpage/kênh YouTube tương tác cao, do nhóm UIT NLP gán nhãn hate-speech và công bố cho mục đích nghiên cứu.
- **Không thật (giàn dựng để khớp schema)**: `pages.csv` chỉ có 1 page đại diện gộp (không phải 1 fanpage cụ thể), `posts.csv` là các "post container" giả (không có nội dung, không có like/share/reaction thật — để 0), `created_time` của post/comment là thời gian giả lập rải đều, không phải thời điểm đăng thật.
- Nhãn gốc CLEAN/OFFENSIVE/HATE của ViHSD được giữ riêng ở `vihsd_reference_labels.csv` (map theo `comment_id`), **không** đưa vào `sentiment_seed`/`topic_seed`/`is_anomaly_seed` vì đó là seed dành riêng cho đánh giá trên mock, ý nghĩa khác với nhãn hate-speech.
- **Dùng được cho**: kiểm chứng lại Sentiment baseline trên văn bản fanpage thật (thay vì product review như dataset hiện tại).
- **Không dùng được cho**: Engagement/Anomaly/Posting-time — các module này cần số liệu tương tác cấp bài viết thật, ViHSD không có.
- Điều khoản sử dụng của ViHSD: "chỉ dùng cho mục đích nghiên cứu" — trích dẫn khi đưa vào báo cáo:

```
Luu, S.T., Nguyen, K.V., Nguyen, N.L.T. (2021).
A Large-Scale Dataset for Hate Speech Detection on Vietnamese Social Media Texts.
In: Advances and Trends in Artificial Intelligence. Springer. pp. 415-426.
https://arxiv.org/abs/2103.11528
```

## Tạo lại / lấy mẫu khác

```powershell
python scripts/import_vihsd_sample.py --sample-size 400 --seed 42
```

## Import vào một database riêng (không lẫn với dữ liệu mock)

```powershell
python -m src.pipeline.import_sample_data --sample-dir data/real --db-path data/db/fanpage_nlp_real.sqlite3
python -m src.pipeline.preprocess_comments --db-path data/db/fanpage_nlp_real.sqlite3
python -m src.pipeline.predict_comment_sentiment --db-path data/db/fanpage_nlp_real.sqlite3
```

Sau khi file `data/db/fanpage_nlp_real.sqlite3` tồn tại, nó tự xuất hiện trong dropdown "Nguồn dữ liệu" ở sidebar dashboard (`streamlit run src/dashboard/streamlit_app.py`) để so sánh với mock.

## Nếu sau này bạn có quyền admin một fanpage thật

Có thể vẫn điền tay `pages.csv`/`posts.csv`/`comments.csv` theo đúng schema hiện tại để có thêm engagement metrics thật — không xung đột với dữ liệu ViHSD, chỉ cần đặt `page_id`/`post_id`/`comment_id` không trùng tiền tố `page_vihsd_sample` / `post_vihsd_` / `cmt_vihsd_`.
