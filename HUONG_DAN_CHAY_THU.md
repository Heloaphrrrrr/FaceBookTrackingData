# Hướng Dẫn Chạy Thử Đồ Án Cho Người Mới

Tài liệu này dành cho người chưa biết Python hoặc chưa từng chạy một đồ án trên máy tính.

## 1. Chương Trình Này Làm Gì?

Đồ án mô phỏng hệ thống phân tích tương tác fanpage Facebook:

- Đọc dữ liệu fanpage, bài viết và bình luận mẫu.
- Phân tích bình luận tích cực, trung lập hoặc tiêu cực.
- Nhóm bài viết theo chủ đề.
- Cảnh báo bài viết có tương tác tiêu cực bất thường.
- Dự đoán mức độ tương tác.
- Gợi ý ngày và giờ đăng bài.
- Hiển thị kết quả bằng dashboard trên trình duyệt.

Bạn không cần tài khoản Facebook và không cần Facebook API để chạy bản demo.

## 2. Những Thứ Cần Có

Máy tính Windows cần cài:

1. Python phiên bản 3.11 hoặc 3.12.
2. Kết nối Internet trong lần cài thư viện đầu tiên.

Kiểm tra Python:

1. Nhấn phím `Windows`.
2. Gõ `PowerShell`.
3. Mở **Windows PowerShell**.
4. Chạy lệnh:

```powershell
python --version
```

Nếu kết quả giống `Python 3.12.x` thì có thể tiếp tục.

Nếu máy báo không nhận diện được lệnh `python`, hãy cài Python từ trang chính thức và nhớ chọn **Add Python to PATH** khi cài.

## 3. Mở PowerShell Đúng Thư Mục

Thư mục đồ án:

```text
C:\Users\ACER\OneDrive\Desktop\Facebook scrapping
```

Trong PowerShell, chạy:

```powershell
cd "C:\Users\ACER\OneDrive\Desktop\Facebook scrapping"
```

Dấu ngoặc kép là bắt buộc vì tên thư mục có khoảng trắng.

Kiểm tra đang ở đúng nơi:

```powershell
Get-ChildItem
```

Bạn phải nhìn thấy các file hoặc thư mục như:

```text
README.md
requirements.txt
src
data
reports
```

## 4. Cài Thư Viện

Chỉ cần làm bước này trong lần chạy đầu tiên hoặc khi `requirements.txt` thay đổi.

```powershell
python -m pip install -r requirements.txt
```

Quá trình có thể mất vài phút. Hãy chờ đến khi PowerShell hiện lại dấu nhắc lệnh.

## 5. Cách Chạy Nhanh Nhất

### Bước 1: Chạy toàn bộ pipeline

```powershell
python -m src.pipeline.daily_update
```

Khi thành công, màn hình sẽ có kết quả gần giống:

```text
Daily pipeline completed. Run=..., posts=60, comments=900.
```

Pipeline sẽ tự động:

1. Đưa dữ liệu mẫu vào SQLite.
2. Làm sạch 900 bình luận.
3. Phân tích cảm xúc.
4. Phân tích chủ đề.
5. Phát hiện bất thường.
6. Huấn luyện model dự đoán engagement.
7. Tạo gợi ý thời điểm đăng cho các fanpage.

### Bước 2: Mở dashboard

Chạy:

```powershell
python -m streamlit run src/dashboard/streamlit_app.py
```

Chờ đến khi PowerShell hiện địa chỉ giống:

```text
Local URL: http://localhost:8501
```

Trình duyệt thường tự mở. Nếu không tự mở, hãy mở Chrome hoặc Edge và truy cập:

[http://localhost:8501](http://localhost:8501)

Không đóng cửa sổ PowerShell khi đang sử dụng dashboard.

## 6. Cách Xem Dashboard

Dashboard có bảy tab:

### Tổng quan

Xem số bài viết, bình luận, tổng engagement, tỷ lệ tiêu cực và số cảnh báo.

### Cảm xúc

Xem xu hướng positive, neutral và negative cùng các comment tiêu cực nổi bật.

### Chủ đề

Xem các chủ đề như giao hàng, khuyến mãi, đổi trả và sản phẩm mới.

### Cảnh báo

Xem bài viết bất thường, điểm rủi ro và lý do cảnh báo.

### Hiệu quả

Xem metric của model engagement và so sánh giá trị thực tế với dự đoán.

### Lịch đăng

1. Nhập nội dung bài viết dự kiến.
2. Chọn fanpage, loại bài, chủ đề và sắc thái.
3. Nhấn **Tạo lịch đề xuất**.
4. Xem top 5 thời điểm đăng và heatmap ngày/giờ.

### Pipeline

Xem lịch sử chạy thành công hoặc thất bại.

Nhấn **Chạy pipeline ngay** nếu muốn cập nhật lại toàn bộ dữ liệu và model. Quá trình này có thể mất một lúc; không nhấn nút nhiều lần liên tiếp.

## 7. Cách Dừng Dashboard

Quay lại cửa sổ PowerShell đang chạy Streamlit và nhấn:

```text
Ctrl + C
```

Dashboard sẽ dừng và địa chỉ `http://localhost:8501` không còn truy cập được.

## 8. Chạy Retrain Toàn Bộ Model

Lệnh này huấn luyện lại sentiment model và toàn bộ các model phía sau:

```powershell
python -m src.pipeline.retrain
```

Chỉ cần dùng khi muốn demo chức năng retrain hoặc khi dataset sentiment thay đổi.

Sau khi retrain, cập nhật snapshot số liệu cho báo cáo:

```powershell
python scripts/generate_project_summary.py
```

## 9. Chạy Kiểm Thử

Để kiểm tra code có hoạt động đúng không:

```powershell
python -m unittest discover -s tests
```

Kết quả thành công sẽ có chữ:

```text
OK
```

## 10. Chạy Scheduler Tự Động

Đây là chức năng nâng cao. Chạy:

```powershell
python -m src.pipeline.scheduler
```

Lịch mặc định:

- Daily pipeline: 06:00 mỗi ngày.
- Retrain pipeline: 02:00 Chủ nhật.
- Múi giờ: `Asia/Ho_Chi_Minh`.

Máy tính và cửa sổ PowerShell phải tiếp tục chạy thì scheduler mới hoạt động.

Dừng scheduler bằng `Ctrl + C`.

## 11. Các File Quan Trọng

| File hoặc thư mục | Ý nghĩa |
|---|---|
| `data/sample/` | Dữ liệu Facebook mô phỏng |
| `data/db/fanpage_nlp.sqlite3` | Database SQLite |
| `models_artifacts/` | Các model đã huấn luyện |
| `reports/` | Metric và kết quả phân tích |
| `src/dashboard/streamlit_app.py` | Dashboard Streamlit |
| `configs/pipeline.json` | Giờ chạy scheduler và cấu hình pipeline |
| `docs/project_report.md` | Báo cáo đồ án |
| `outputs/facebook_fanpage_nlp_defense.pptx` | Slide bảo vệ |
| `SESSION_CONTEXT.md` | Nhật ký phát triển đồ án |

## 12. Lỗi Thường Gặp

### Lỗi: `python is not recognized`

Nguyên nhân: Python chưa được cài hoặc chưa có trong PATH.

Cách xử lý: cài lại Python và chọn **Add Python to PATH**.

### Lỗi: `No module named streamlit`

Chạy lại:

```powershell
python -m pip install -r requirements.txt
```

### Lỗi: `No module named src`

Nguyên nhân: PowerShell đang đứng sai thư mục.

Chạy lại:

```powershell
cd "C:\Users\ACER\OneDrive\Desktop\Facebook scrapping"
```

Sau đó chạy lại lệnh cần thiết.

### Lỗi: cổng `8501` đã được sử dụng

Chạy dashboard bằng cổng khác:

```powershell
python -m streamlit run src/dashboard/streamlit_app.py --server.port 8502
```

Sau đó truy cập:

```text
http://localhost:8502
```

### Dashboard mở nhưng chưa có dữ liệu

Chạy pipeline trước:

```powershell
python -m src.pipeline.daily_update
```

Sau đó tải lại trang dashboard.

### Pipeline báo lỗi

1. Đọc dòng cuối của lỗi trong PowerShell.
2. Mở tab **Pipeline** trên dashboard để xem step thất bại.
3. Kiểm tra đã cài đủ thư viện chưa.
4. Không xóa thư mục `data`, `models_artifacts` hoặc `reports` nếu chưa có bản sao.

## 13. Bộ Lệnh Tối Thiểu Cần Nhớ

```powershell
cd "C:\Users\ACER\OneDrive\Desktop\Facebook scrapping"
python -m pip install -r requirements.txt
python -m src.pipeline.daily_update
python -m streamlit run src/dashboard/streamlit_app.py
```

Sau đó mở [http://localhost:8501](http://localhost:8501).

## 14. Lưu Ý Về Kết Quả

- Dữ liệu fanpage hiện tại là dữ liệu mô phỏng.
- Metric cao trên mock seed không đồng nghĩa model đạt chất lượng production.
- Các finding rò rỉ dữ liệu ở engagement model (topic feature, protocol split, in-sample vs holdout) đã được xử lý; xem mục 9.1 trong `docs/project_report.md`.
- Bản demo dùng để trình bày pipeline, kiến trúc, baseline và dashboard.
- Không dùng hệ thống để thu thập dữ liệu Facebook trái phép.
