# Dữ liệu fanpage thật (điền tay)

3 file trong thư mục này cùng schema với `data/sample/*.csv`, để trống sẵn cho bạn điền dữ liệu thu thập thủ công từ fanpage công khai thật (xem quy trình đã thống nhất trong hội thoại: không bypass login, không thu thập profile cá nhân, ẩn danh người bình luận).

## Cách điền

- `pages.csv`: mỗi dòng 1 fanpage. `page_id` tự đặt (vd `page_r1`), không trùng với `data/sample/pages.csv`.
- `posts.csv`: mỗi dòng 1 bài viết công khai. `post_id` tự đặt (vd `post_r001`), `page_id` phải khớp với `pages.csv`. Các cột `*_count` lấy từ số hiển thị công khai trên bài viết.
- `comments.csv`: mỗi dòng 1 comment công khai. `comment_id` tự đặt, `post_id` phải khớp với `posts.csv`. **Không lưu tên hoặc link profile người bình luận.**
- Để trống `sentiment_seed`, `topic_seed`, `is_anomaly_seed` — các cột này chỉ là nhãn giả định dùng để đánh giá trên dữ liệu mock, không áp dụng cho dữ liệu thật.

## Import vào một database riêng (không lẫn với dữ liệu mock)

```powershell
python -m src.pipeline.import_sample_data --sample-dir data/real --db-path data/db/fanpage_nlp_real.sqlite3
python -m src.pipeline.preprocess_comments --db-path data/db/fanpage_nlp_real.sqlite3
python -m src.pipeline.predict_comment_sentiment --db-path data/db/fanpage_nlp_real.sqlite3
```

Sau khi file `data/db/fanpage_nlp_real.sqlite3` tồn tại, nó tự xuất hiện trong dropdown "Nguồn dữ liệu" ở sidebar dashboard (`streamlit run src/dashboard/streamlit_app.py`) để so sánh với mock.
