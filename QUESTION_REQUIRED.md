# Bộ Câu Hỏi Chi Tiết Hóa Đồ Án Fanpage Facebook NLP

## Tên đồ án

**Hệ thống thu thập và phân tích tương tác fanpage Facebook bằng NLP tiếng Việt**

Tên mở rộng có thể dùng trong báo cáo:

**Mini Social Listening Dashboard cho Fanpage Facebook sử dụng NLP tiếng Việt và Machine Learning**

---

## 1. Câu hỏi về bối cảnh và ngành dữ liệu

Phần này giúp xác định rõ fanpage thuộc lĩnh vực nào. Khi chọn ngành cụ thể, toàn bộ dataset, topic, sentiment, anomaly và dashboard sẽ có ý nghĩa thực tế hơn.

### Câu hỏi cần tự đặt

- Fanpage thuộc ngành nào?
  - Bán hàng online?
  - Mỹ phẩm?
  - Đồ ăn?
  - Thời trang?
  - Giáo dục?
  - Công nghệ?
  - Dịch vụ giao hàng?
  - Du lịch?
- Vì sao chọn ngành đó?
- Ngành này có nhiều bình luận để phân tích không?
- Người dùng thường bình luận về vấn đề gì?
- Bình luận tiêu cực trong ngành này thường liên quan đến điều gì?
- Topic nào có thể xuất hiện nhiều nhất?
- Engagement cao trong ngành này có ý nghĩa gì?
- Một bài viết bị “bất thường tiêu cực” trong ngành này là như thế nào?

### Ví dụ nếu chọn fanpage bán hàng online

Các topic hợp lý có thể là:

```text
giao hàng chậm
giá sản phẩm
khuyến mãi
chất lượng sản phẩm
đổi trả
hoàn tiền
tư vấn chậm
hàng lỗi
```

### Ví dụ nếu chọn fanpage giáo dục

Các topic hợp lý có thể là:

```text
học phí
lịch học
giảng viên
khóa học
chứng chỉ
tư vấn tuyển sinh
tài liệu học
chất lượng đào tạo
```

### Hướng nên chốt

```text
Fanpage thuộc lĩnh vực bán hàng online / thương mại điện tử quy mô nhỏ.
```

Lý do: ngành này dễ mô phỏng dữ liệu, dễ giải thích sentiment, dễ tạo anomaly và dễ làm dashboard.

---

## 2. Câu hỏi về dataset

Phần này làm rõ dataset đến từ đâu, gồm những bảng nào, số lượng bao nhiêu và có nhãn hay không.

### Câu hỏi cần tự đặt

- Dataset lấy từ Facebook Graph API hay CSV/JSON mô phỏng?
- Nếu dùng CSV/JSON thì dữ liệu được tạo như thế nào?
- Dataset có bao nhiêu page?
- Mỗi page có bao nhiêu bài viết?
- Mỗi bài viết có bao nhiêu comment?
- Comment có tiếng Việt không dấu, có dấu, emoji, teencode không?
- Dataset có đủ comment tích cực, trung lập, tiêu cực không?
- Dataset có reaction như like, love, haha, angry, sad không?
- Dataset có timestamp thật để phân tích theo giờ/ngày không?
- Dataset có bài viết hình ảnh/video/link không?
- Dataset có nhãn sentiment sẵn không?
- Nếu không có nhãn sentiment thì lấy nhãn từ đâu?
- Có cần tự gán nhãn thủ công một phần dữ liệu không?
- Có cần dùng thêm dataset public tiếng Việt để train sentiment không?
- Dataset có dữ liệu anomaly thật không hay phải mô phỏng?
- Nếu mô phỏng anomaly thì quy tắc mô phỏng là gì?

### Cách mô tả đề xuất

```text
Dataset chính của hệ thống gồm posts.csv và comments.csv mô phỏng theo cấu trúc Facebook fanpage thuộc lĩnh vực bán hàng online. Ngoài ra, hệ thống có thể sử dụng thêm dataset sentiment tiếng Việt công khai để train hoặc đánh giá mô hình phân tích cảm xúc.
```

---

## 3. Câu hỏi về dữ liệu NLP sẽ xử lý

Phần này giúp làm rõ NLP xử lý cái gì, input là gì và output là gì.

### Câu hỏi cần tự đặt

- NLP xử lý trên post, comment hay cả hai?
- Sentiment analysis chạy trên comment hay post?
- Topic modeling chạy trên từng comment, từng post hay gom comment theo post?
- Text đầu vào có cần ghép `post_message + comments` không?
- Có xử lý emoji không?
- Emoji có được chuyển thành ý nghĩa cảm xúc không?
- Có xử lý teencode không?
- Có xử lý từ viết tắt như `ko`, `k`, `kh`, `dc`, `đc`, `sp`, `shop` không?
- Có bỏ URL, hashtag, mention không?
- Có giữ lại hashtag không nếu hashtag mang ý nghĩa topic?
- Có cần tách từ tiếng Việt không?
- Khi dùng PhoBERT/ViSoBERT thì preprocessing có khác TF-IDF không?
- Output NLP được lưu ở bảng nào?
- Có lưu `clean_text` không?
- Có lưu confidence/probability của sentiment không?

### Output NLP nên có

```text
comment_id
raw_text
clean_text
sentiment_label
sentiment_score
topic_id
topic_keywords
processed_at
model_version
```

---

## 4. Câu hỏi về schema database

Schema hiện tại đã ổn, nhưng nên tự hỏi thêm để biết có thiếu bảng nào không.

### Câu hỏi cần tự đặt

- Có cần tách bảng `sentiment_results` riêng không?
- Có cần tách bảng `topics` riêng không?
- Có cần bảng lưu model version không?
- Có cần bảng lưu recommendation result không?
- Có cần bảng lưu alert/anomaly không?
- Có cần bảng lưu raw data riêng và processed data riêng không?
- Một comment có thể được phân tích lại nhiều lần bằng model khác nhau không?
- Nếu có, có nên lưu lịch sử kết quả phân tích không?
- Có cần lưu `source`, ví dụ `facebook_api`, `csv`, `mock` không?
- Có cần lưu `pipeline_run_id` cho từng batch dữ liệu không?
- Có cần lưu thông tin page theo thời gian, ví dụ fan_count thay đổi theo ngày không?
- Có cần bảng aggregate theo ngày/giờ không để dashboard chạy nhanh hơn?

### Các bảng nên bổ sung

```text
analysis_results
topics
anomaly_alerts
posting_recommendations
model_versions
time_window_metrics
```

### Ví dụ bảng `model_versions`

```sql
CREATE TABLE model_versions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  model_name TEXT NOT NULL,
  model_type TEXT NOT NULL,
  version TEXT NOT NULL,
  metrics_json TEXT,
  artifact_path TEXT,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

### Ví dụ bảng `anomaly_alerts`

```sql
CREATE TABLE anomaly_alerts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  post_id TEXT,
  alert_type TEXT,
  risk_level TEXT,
  anomaly_score REAL,
  reason TEXT,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

### Ví dụ bảng `posting_recommendations`

```sql
CREATE TABLE posting_recommendations (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  post_draft_text TEXT,
  recommended_day TEXT,
  recommended_hour INTEGER,
  predicted_engagement REAL,
  reason TEXT,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

---

## 5. Câu hỏi về sentiment analysis

Sentiment analysis là module trung tâm của đồ án, nên cần được đặt câu hỏi kỹ.

### Câu hỏi cần tự đặt

- Sentiment có mấy lớp?
  - positive
  - neutral
  - negative
- Comment mỉa mai/châm biếm xử lý thế nào?
- Comment có emoji nhưng ít chữ thì model xử lý được không?
- Dữ liệu train sentiment lấy từ đâu?
- Có dùng dataset public tiếng Việt không?
- Có tự label thêm comment fanpage không?
- Dùng baseline nào trước?
- Dùng model nâng cao nào sau?
- So sánh TF-IDF + Logistic Regression với PhoBERT/ViSoBERT như thế nào?
- Metric nào quan trọng nhất?
- Có ưu tiên phát hiện negative không?
- Nếu model dự đoán sai negative thành neutral thì ảnh hưởng gì?
- Có lưu confidence score không?
- Nếu confidence thấp thì có đánh dấu cần kiểm tra thủ công không?

### Cách mô tả đề xuất trong báo cáo

```text
Trong bài toán này, lớp negative được xem là quan trọng hơn vì nó ảnh hưởng trực tiếp đến chức năng cảnh báo rủi ro truyền thông.
```

---

## 6. Câu hỏi về topic modeling

Topic modeling dễ bị mơ hồ, nên cần làm rõ nó phục vụ dashboard như thế nào.

### Câu hỏi cần tự đặt

- Topic được tạo từ comment hay từ post?
- Một post có một topic chính hay nhiều topic?
- Topic có cần đặt tên thủ công sau khi model gom nhóm không?
- Topic keywords có đủ dễ hiểu với người dùng không?
- Bao nhiêu topic là hợp lý?
- Topic quá nhỏ có nên gộp lại không?
- Có lọc stopword tiếng Việt không?
- Có xử lý từ đồng nghĩa không?
- Topic nào có negative ratio cao nhất?
- Topic nào có engagement cao nhất?
- Topic có thay đổi theo thời gian không?
- Dashboard sẽ hiển thị topic bằng biểu đồ gì?

### Câu hỏi nghiệp vụ hay

```text
Người dùng đang phàn nàn nhiều nhất về chủ đề nào?
```

```text
Chủ đề nào tạo ra nhiều tương tác nhưng cũng có tỷ lệ tiêu cực cao?
```

---

## 7. Câu hỏi về anomaly detection

Phần này cần định nghĩa “bất thường” thật rõ, nếu không báo cáo sẽ bị chung chung.

### Câu hỏi cần tự đặt

- Anomaly là bất thường theo bài viết hay theo khung thời gian?
- Dữ liệu anomaly có label không?
- Nếu không có label thì đánh giá bằng cách nào?
- Negative ratio bao nhiêu thì đáng cảnh báo?
- Angry reaction tăng bao nhiêu thì bất thường?
- So với trung bình toàn page hay trung bình cùng topic?
- Một post nhiều comment tiêu cực có phải luôn là anomaly không?
- Nếu bài post vốn nói về chủ đề nhạy cảm thì negative cao có bất thường không?
- Có phân cấp risk level không?
  - low
  - medium
  - high
- Alert cần giải thích lý do không?
- Dashboard cần hiển thị top anomaly theo ngày hay theo post?

### Định nghĩa anomaly đề xuất

```text
Một bài viết được xem là bất thường nếu có negative_ratio, angry_count hoặc tốc độ tăng comment tiêu cực cao hơn đáng kể so với mức trung bình lịch sử của fanpage hoặc của cùng nhóm chủ đề.
```

---

## 8. Câu hỏi về engagement prediction

Phần này cần làm rõ bài toán là regression hay ranking và tránh lỗi dùng nhầm feature tương lai.

### Câu hỏi cần tự đặt

- Engagement score được tính theo công thức nào?
- Vì sao comment/share có trọng số cao hơn like?
- Angry/sad có tính vào engagement không?
- Có nên tách engagement tích cực và tiêu cực không?
- Model dự đoán số tuyệt đối hay nhóm thấp/trung bình/cao?
- Feature nào dùng trước khi đăng bài?
- Feature nào chỉ biết sau khi đăng bài?
- Có bị data leakage không?
- `comment_count`, `share_count`, `like_count` có được dùng làm feature khi dự đoán bài chưa đăng không?
- Có dùng nội dung bài viết không?
- Có dùng topic dự kiến không?
- Có dùng giờ đăng, ngày đăng không?
- Có dùng lịch sử fanpage không?
- Metric đánh giá là MAE/RMSE/R2 hay Spearman?
- Dashboard sẽ hiển thị predicted engagement như thế nào?

### Câu hỏi rất quan trọng

```text
Khi dự đoán engagement cho bài viết chưa đăng, hệ thống được phép biết những thông tin nào?
```

Câu hỏi này giúp tránh lỗi dùng nhầm feature tương lai, ví dụ dùng `comment_count` hoặc `share_count` làm input khi bài viết chưa được đăng.

---

## 9. Câu hỏi về posting time recommendation

Module này nên dựa trên engagement prediction, không nên làm riêng lẻ hoàn toàn.

### Câu hỏi cần tự đặt

- Gợi ý thời điểm dựa trên dữ liệu lịch sử hay model dự đoán?
- Gợi ý theo toàn fanpage hay theo từng topic?
- Một bài viết về khuyến mãi nên đăng giờ nào?
- Một bài viết chăm sóc khách hàng nên đăng giờ nào?
- Có xét ngày trong tuần không?
- Có xét cuối tuần không?
- Có xét giờ hoạt động cao của người dùng không?
- Có tạo heatmap ngày/giờ không?
- Top 3 thời điểm được chọn như thế nào?
- Có giải thích vì sao chọn giờ đó không?
- Nếu dữ liệu lịch sử ít thì recommendation có đáng tin không?
- Có fallback bằng historical average không?

### Logic fallback hợp lý

```text
Nếu model engagement prediction chưa đủ tốt, hệ thống sẽ dùng trung bình engagement lịch sử theo ngày và giờ làm baseline recommendation.
```

---

## 10. Câu hỏi về dashboard

Dashboard không chỉ để đẹp, mà phải trả lời được câu hỏi nghiệp vụ.

### Câu hỏi cần tự đặt

- Người dùng dashboard là ai?
  - Quản trị fanpage?
  - Nhân viên marketing?
  - Chủ shop?
- Người đó cần biết gì đầu tiên?
- Dashboard có filter theo page không?
- Có filter theo ngày không?
- Có filter theo sentiment không?
- Có xem được top bài viết tiêu cực không?
- Có xem được comment tiêu cực nổi bật không?
- Có xem được topic đang tăng mạnh không?
- Có xem được cảnh báo anomaly không?
- Có xem được khung giờ nên đăng không?
- Có export report không?
- Dashboard có cần realtime không hay batch daily là đủ?

### Câu hỏi dashboard nên trả lời

```text
Hôm nay fanpage có vấn đề gì bất thường không?
Người dùng đang nói tích cực hay tiêu cực?
Chủ đề nào đang bị phàn nàn nhiều?
Bài viết nào có hiệu quả tương tác cao?
Nên đăng bài tiếp theo vào lúc nào?
```

---

## 11. Câu hỏi về pipeline

Pipeline giúp đồ án giống một hệ thống thật hơn.

### Câu hỏi cần tự đặt

- Pipeline chạy thủ công hay theo lịch?
- Mỗi lần chạy pipeline làm những bước nào?
- Nếu bước sentiment lỗi thì pipeline có dừng không?
- Có log lỗi không?
- Có lưu số post/comment đã xử lý không?
- Có tránh xử lý trùng dữ liệu không?
- Có lưu model version không?
- Có thể chạy lại pipeline cho dữ liệu cũ không?
- Có tách daily pipeline và retrain pipeline không?
- Có dashboard xem lịch sử pipeline run không?

### Câu hỏi hay cho báo cáo

```text
Nếu dữ liệu comment mới được thêm vào, hệ thống phát hiện và xử lý phần mới như thế nào?
```

---

## 12. Câu hỏi về đánh giá kết quả

Phần này giúp báo cáo có tính khoa học hơn.

### Câu hỏi cần tự đặt

- Sentiment model đạt accuracy/F1 bao nhiêu?
- Negative class có recall bao nhiêu?
- Topic model có tạo topic dễ hiểu không?
- Anomaly detection có phát hiện đúng các case mô phỏng không?
- Engagement prediction có MAE/RMSE/R2 bao nhiêu?
- Ranking dự đoán có gần ranking thực tế không?
- Dashboard có giúp ra quyết định không?
- Baseline và model nâng cao khác nhau thế nào?
- Model nào chạy ổn nhất với dữ liệu ít?
- Hạn chế lớn nhất là gì?

---

## 13. Câu hỏi về đạo đức và pháp lý

Phần này nên có trong báo cáo vì đồ án làm với dữ liệu mạng xã hội.

### Câu hỏi cần tự đặt

- Dữ liệu có phải dữ liệu công khai không?
- Có thu thập thông tin cá nhân không?
- Có lưu tên/user id thật không?
- Có cần ẩn danh user id không?
- Có phân tích cá nhân người dùng không?
- Có dùng cookie cá nhân không?
- Có bypass login không?
- Có tuân thủ điều khoản nền tảng không?
- Hệ thống phân tích ở mức tổng hợp hay cá nhân?
- Nếu comment chứa thông tin nhạy cảm thì xử lý thế nào?

### Cách nhấn mạnh trong báo cáo

```text
Hệ thống chỉ phân tích dữ liệu ở mức tổng hợp để hỗ trợ quản lý fanpage, không nhằm đánh giá hay theo dõi cá nhân người dùng.
```

---

## 14. Những câu hỏi quan trọng nhất cần chốt ngay

Nếu rút gọn, cần trả lời trước các câu sau:

```text
1. Fanpage thuộc ngành nào?
2. Dataset lấy từ đâu: API, CSV/JSON, mock hay dataset public?
3. Dữ liệu gồm bao nhiêu page, post, comment?
4. NLP xử lý trên comment, post hay cả hai?
5. Sentiment model học từ dataset nào?
6. Topic modeling tạo topic ở cấp comment hay cấp post?
7. Anomaly được định nghĩa cụ thể là gì?
8. Engagement score tính theo công thức nào?
9. Khi dự đoán engagement, feature nào được phép dùng trước khi bài đăng xuất hiện?
10. Posting time recommendation dựa trên model hay historical average?
11. Database có cần lưu model version, anomaly alert, recommendation không?
12. Dashboard trả lời những câu hỏi nghiệp vụ nào?
```

---

## 15. Hướng chốt đề xuất cho đồ án

```text
Ngành dữ liệu: Fanpage bán hàng online / thương mại điện tử nhỏ.
Nguồn dữ liệu: CSV/JSON mô phỏng + có thể tích hợp Facebook Graph API sau.
NLP chính: xử lý comment tiếng Việt để phân tích sentiment và topic.
Anomaly: phát hiện bài viết hoặc khung thời gian có negative_ratio/angry reaction tăng bất thường.
Engagement prediction: dự đoán điểm tương tác dựa trên nội dung, topic, loại bài, ngày giờ đăng và lịch sử page.
Dashboard: Streamlit hiển thị overview, sentiment, topic, anomaly và gợi ý thời điểm đăng.
```

Đây là hướng vừa đủ thực tế, vừa dễ làm demo, vừa có nhiều nội dung để viết báo cáo và bảo vệ.

