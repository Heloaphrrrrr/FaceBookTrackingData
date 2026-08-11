# Hướng Dẫn Sử Dụng Fanpage Pulse

Tài liệu này dành cho người không chuyên về công nghệ, cần sử dụng công cụ để theo dõi và phân tích hoạt động fanpage Facebook.

Bạn không cần biết lập trình để đọc báo cáo, lọc dữ liệu, xem cảnh báo hoặc tạo lịch đăng bài đề xuất.

---

## 1. Công Cụ Này Giúp Bạn Làm Gì?

**Fanpage Pulse** hỗ trợ:

- Xem tổng quan số bài viết, bình luận và mức độ tương tác.
- Theo dõi bình luận tích cực, trung lập và tiêu cực.
- Tìm các chủ đề đang được khách hàng quan tâm.
- Phát hiện bài viết có dấu hiệu tiêu cực bất thường.
- So sánh mức tương tác thực tế với mức hệ thống dự đoán.
- Đề xuất ngày và giờ phù hợp để đăng bài.

> **Lưu ý:** Phiên bản hiện tại là bản demo dùng dữ liệu mẫu. Kết quả phân tích và dự đoán dùng để tham khảo, không phải quyết định kinh doanh tuyệt đối.

## 2. Mở Công Cụ

Người phụ trách kỹ thuật cần khởi động công cụ trước. Sau đó:

1. Mở **Google Chrome** hoặc **Microsoft Edge**.
2. Nhập địa chỉ sau vào thanh địa chỉ:

   [http://localhost:8501](http://localhost:8501)

3. Chờ vài giây để màn hình **Fanpage Pulse** xuất hiện.

Nếu không mở được trang, hãy liên hệ người phụ trách kỹ thuật hoặc xem file [HUONG_DAN_CHAY_THU.md](HUONG_DAN_CHAY_THU.md).

## 3. Làm Quen Với Màn Hình

Màn hình gồm hai khu vực:

- **Bộ lọc bên trái:** Chọn dữ liệu cần xem.
- **Bảy tab ở giữa màn hình:** Tổng quan, Cảm xúc, Chủ đề, Cảnh báo, Hiệu quả, Lịch đăng và Pipeline.

Bạn có thể bấm vào tên từng tab để chuyển nội dung. Việc chuyển tab không làm mất các lựa chọn trong bộ lọc.

## 4. Sử Dụng Bộ Lọc

Bộ lọc bên trái áp dụng cho phần lớn biểu đồ và bảng dữ liệu.

### Fanpage

Chọn một hoặc nhiều fanpage muốn phân tích.

- Muốn xem toàn bộ: giữ nguyên tất cả fanpage.
- Muốn xem riêng một fanpage: bỏ các fanpage còn lại.

### Khoảng ngày

Chọn ngày bắt đầu và ngày kết thúc của giai đoạn cần xem.

Ví dụ: chọn từ ngày `01/06/2026` đến `30/06/2026` để xem dữ liệu trong tháng 6.

### Loại bài

Có thể chọn:

| Giá trị | Ý nghĩa |
|---|---|
| `image` | Bài đăng có hình ảnh |
| `video` | Bài đăng có video |
| `text` | Bài đăng chỉ có nội dung chữ |
| `link` | Bài đăng có đường dẫn |

### Chủ đề

Chọn một hoặc nhiều nhóm nội dung cần phân tích, ví dụ sản phẩm mới, khuyến mãi, giao hàng hoặc đổi trả.

### Cảm xúc comment

| Giá trị | Ý nghĩa |
|---|---|
| `positive` | Bình luận tích cực |
| `neutral` | Bình luận trung lập |
| `negative` | Bình luận tiêu cực |

### Làm mới dữ liệu

Bấm **Làm mới dữ liệu** khi:

- Người phụ trách vừa cập nhật dữ liệu.
- Bạn vừa chạy lại pipeline.
- Màn hình chưa hiển thị kết quả mới nhất.

Nếu biểu đồ trống, hãy kiểm tra bộ lọc trước. Có thể các điều kiện đang chọn không có dữ liệu phù hợp.

## 5. Tab Tổng Quan

Tab **Tổng quan** dùng để nắm tình hình nhanh.

### Các chỉ số

| Chỉ số | Cách hiểu |
|---|---|
| Bài viết | Tổng số bài trong phạm vi đang lọc |
| Bình luận | Tổng số bình luận phù hợp với bộ lọc |
| Tổng engagement | Tổng mức tương tác của các bài viết |
| Tỷ lệ tiêu cực | Tỷ lệ bình luận tiêu cực trên tổng bình luận |
| Cảnh báo | Số bài viết được hệ thống đánh dấu bất thường |

### Các biểu đồ

- **Phân bố cảm xúc:** So sánh số bình luận tích cực, trung lập và tiêu cực.
- **Bài viết có engagement cao:** Cho biết những bài thu hút nhiều tương tác nhất.

Nên bắt đầu tại tab này để nhận biết xu hướng chung, sau đó chuyển sang các tab chi tiết.

## 6. Tab Cảm Xúc

Tab **Cảm xúc** giúp theo dõi phản ứng của khách hàng.

### Xu hướng cảm xúc theo ngày

Biểu đồ đường thể hiện số lượng bình luận của từng nhóm cảm xúc qua thời gian.

Một số dấu hiệu nên chú ý:

- Bình luận tiêu cực tăng nhanh trong một ngày.
- Bình luận tích cực giảm liên tục.
- Một fanpage có xu hướng tiêu cực cao hơn các fanpage khác.

### Comment tiêu cực nổi bật

Bảng này hiển thị các bình luận tiêu cực đáng chú ý, gồm:

- Fanpage liên quan.
- Mã bài viết.
- Nội dung bình luận.
- Độ tin cậy của kết quả phân tích.
- Số lượt thích của bình luận.

Nên ưu tiên kiểm tra bình luận có độ tin cậy và số lượt thích cao. Đây có thể là vấn đề đang được nhiều khách hàng đồng tình.

## 7. Tab Chủ Đề

Tab **Chủ đề** cho biết khách hàng đang phản hồi về nhóm nội dung nào.

### Quy mô và mức tiêu cực theo chủ đề

Biểu đồ giúp so sánh:

- Số bài thuộc mỗi chủ đề.
- Mức độ tiêu cực trung bình của chủ đề đó.

### Engagement và rủi ro chủ đề

Biểu đồ giúp nhận biết:

- Chủ đề có tương tác cao và ít tiêu cực: có thể tiếp tục khai thác.
- Chủ đề có tương tác cao nhưng tiêu cực cao: cần kiểm tra kỹ nội dung và phản hồi khách hàng.
- Chủ đề có ít tương tác: có thể cần thay đổi cách trình bày hoặc thời điểm đăng.

Bảng phía dưới cung cấp số liệu cụ thể để so sánh các chủ đề.

## 8. Tab Cảnh Báo

Tab **Cảnh báo** dùng để tìm các bài viết có dấu hiệu bất thường.

### Ba chỉ số chính

- **Tổng cảnh báo:** Tổng số bài đang bị đánh dấu.
- **Mức cao:** Số cảnh báo cần ưu tiên kiểm tra.
- **Điểm cao nhất:** Mức bất thường lớn nhất trong dữ liệu đang xem.

### Mức độ rủi ro

| Mức độ | Hành động gợi ý |
|---|---|
| `high` | Kiểm tra ngay nội dung bài và bình luận |
| `medium` | Theo dõi và kiểm tra trong ngày |
| `low` | Ghi nhận, chưa cần xử lý khẩn cấp |

### Cách xử lý một cảnh báo

1. Ưu tiên các dòng có mức `high`.
2. Đọc cột **Lý do** và **Tỷ lệ tiêu cực**.
3. Ghi lại mã bài viết.
4. Kiểm tra bình luận liên quan tại tab **Cảm xúc**.
5. Chuyển thông tin cho người quản lý fanpage hoặc bộ phận chăm sóc khách hàng.

> Cảnh báo là dấu hiệu để con người kiểm tra, không khẳng định chắc chắn rằng bài viết có khủng hoảng.

## 9. Tab Hiệu Quả

Tab **Hiệu quả** cho biết khả năng dự đoán mức tương tác của hệ thống.

### Biểu đồ thực tế và dự đoán

- Mỗi điểm đại diện cho một bài viết.
- Điểm càng gần đường **Lý tưởng**, kết quả dự đoán càng gần thực tế.
- Khoảng cách lớn cho thấy hệ thống dự đoán chưa chính xác với bài đó.

Các chỉ số `MAE`, `RMSE`, `R²` và `Spearman` phục vụ đánh giá mô hình. Người dùng thông thường chỉ cần quan sát biểu đồ và không cần tự tính các chỉ số này.

> Dự đoán engagement hiện chỉ mang tính tham khảo vì mô hình được huấn luyện trên bộ dữ liệu demo có quy mô nhỏ.

## 10. Tab Lịch Đăng

Tab **Lịch đăng** giúp đề xuất thời điểm đăng cho một bài viết dự kiến.

### Tạo lịch đề xuất

1. Nhập nội dung dự kiến vào ô **Nội dung**.
2. Chọn **Fanpage** sẽ đăng bài.
3. Chọn **Loại bài**: hình ảnh, video, chữ hoặc đường dẫn.
4. Chọn **Chủ đề** phù hợp với nội dung.
5. Chọn **Sắc thái**:
   - `positive`: tích cực.
   - `neutral`: trung lập.
   - `negative`: tiêu cực.
6. Bấm **Tạo lịch đề xuất** một lần.
7. Chờ màn hình tải lại và xem năm khung giờ được đề xuất.

### Đọc kết quả

- **Top 1** là khung giờ được hệ thống ưu tiên nhất.
- **Điểm** càng cao thì mức tương tác dự đoán càng tốt.
- **Độ tin cậy** cho biết mức chắc chắn tương đối của đề xuất.
- **Heatmap điểm khung giờ** giúp so sánh các ngày và giờ trong tuần.

Không nên chỉ dựa vào Top 1. Hãy chọn một trong các khung giờ phù hợp với lịch vận hành và thời gian trực phản hồi của đội ngũ.

## 11. Tab Pipeline

Tab **Pipeline** dành chủ yếu cho người phụ trách vận hành dữ liệu.

### Bảng lịch sử

| Trạng thái | Ý nghĩa |
|---|---|
| `success` | Lần cập nhật đã hoàn thành |
| `failed` | Quá trình cập nhật gặp lỗi |
| `running` | Hệ thống đang cập nhật |

Bảng còn cho biết thời gian bắt đầu, thời gian kết thúc và số fanpage, bài viết, bình luận đã xử lý.

### Nút Chạy pipeline ngay

Nút này cập nhật lại dữ liệu và toàn bộ kết quả phân tích.

Chỉ bấm khi:

- Bạn được giao quyền cập nhật hệ thống.
- Dữ liệu mới đã sẵn sàng.
- Không có lần chạy nào đang ở trạng thái `running`.

Sau khi bấm:

1. Chờ hệ thống hoàn thành.
2. Không bấm nút nhiều lần liên tiếp.
3. Kiểm tra dòng mới nhất có trạng thái `success`.
4. Bấm **Làm mới dữ liệu** ở thanh bên nếu cần.

Nếu trạng thái là `failed`, ghi lại nội dung trong cột **Lỗi** và gửi cho người phụ trách kỹ thuật.

## 12. Các Tình Huống Sử Dụng Thường Gặp

### Xem tình hình một fanpage

1. Tại bộ lọc, chỉ chọn fanpage cần xem.
2. Chọn khoảng ngày.
3. Mở tab **Tổng quan**.
4. Xem tỷ lệ tiêu cực và số cảnh báo.

### Tìm nguyên nhân bình luận tiêu cực tăng

1. Mở tab **Cảm xúc** để xác định ngày tăng.
2. Đọc bảng comment tiêu cực.
3. Mở tab **Chủ đề** để xác định nhóm nội dung liên quan.
4. Mở tab **Cảnh báo** để kiểm tra bài viết bất thường.

### Chuẩn bị đăng bài mới

1. Mở tab **Lịch đăng**.
2. Nhập thông tin bản nháp.
3. Bấm **Tạo lịch đề xuất**.
4. Chọn khung giờ phù hợp trong Top 5.

### Lập báo cáo nhanh

1. Chọn fanpage và khoảng ngày cần báo cáo.
2. Ghi nhận năm chỉ số tại tab **Tổng quan**.
3. Ghi nhận chủ đề nổi bật tại tab **Chủ đề**.
4. Ghi nhận cảnh báo mức cao tại tab **Cảnh báo**.
5. Ghi nhận các bình luận cần xử lý tại tab **Cảm xúc**.

## 13. Xử Lý Sự Cố Đơn Giản

### Trang không mở được

- Kiểm tra địa chỉ có đúng là `http://localhost:8501`.
- Thử tải lại trang bằng phím `F5`.
- Liên hệ người phụ trách để kiểm tra công cụ đã được khởi động chưa.

### Biểu đồ hoặc bảng bị trống

- Chọn lại tất cả fanpage.
- Mở rộng khoảng ngày.
- Chọn lại tất cả loại bài, chủ đề và cảm xúc.
- Bấm **Làm mới dữ liệu**.

### Màn hình đang tải quá lâu

- Chờ quá trình hiện tại hoàn thành.
- Không bấm lại nút **Tạo lịch đề xuất** hoặc **Chạy pipeline ngay**.
- Nếu sau vài phút vẫn không có kết quả, chụp màn hình và gửi cho người phụ trách kỹ thuật.

### Kết quả có vẻ chưa đúng

- Kiểm tra lại bộ lọc.
- Đối chiếu nội dung gốc của bài viết và bình luận.
- Xem kết quả như một gợi ý hỗ trợ, không thay thế đánh giá của con người.

## 14. Nguyên Tắc Sử Dụng An Toàn

- Không chia sẻ dữ liệu khách hàng ra bên ngoài khi chưa được phép.
- Không kết luận một khách hàng tiêu cực chỉ dựa trên nhãn của hệ thống.
- Luôn đọc nội dung thực tế trước khi phản hồi hoặc xử lý khủng hoảng.
- Không bấm nút chạy pipeline nhiều lần.
- Không đóng cửa sổ đang chạy hệ thống nếu những người khác vẫn đang sử dụng.

## 15. Ghi Nhớ Nhanh

| Nhu cầu | Nơi cần mở |
|---|---|
| Xem tình hình chung | Tổng quan |
| Đọc bình luận tiêu cực | Cảm xúc |
| So sánh nhóm nội dung | Chủ đề |
| Kiểm tra rủi ro | Cảnh báo |
| Xem khả năng dự đoán | Hiệu quả |
| Chọn ngày giờ đăng | Lịch đăng |
| Kiểm tra lần cập nhật | Pipeline |

Đối với người dùng thông thường, quy trình ngắn nhất là:

**Chọn bộ lọc → Xem Tổng quan → Kiểm tra Cảm xúc → Kiểm tra Cảnh báo → Tạo lịch đăng khi cần.**
