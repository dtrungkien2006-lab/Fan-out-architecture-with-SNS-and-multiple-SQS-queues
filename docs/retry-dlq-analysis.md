# Phân tích cơ chế Retry, Dead-Letter Queue (DLQ) và Tính khả dụng Đa AZ (Multi-AZ)

Tài liệu này ghi nhận kết quả thực nghiệm hành vi retry và chuyển tiếp sang Dead-Letter Queue (`order-dlq`) dưới lỗi giả lập, cùng cơ sở kiến trúc đảm bảo tính khả dụng đa Availability Zone (Multi-AZ) của hệ thống Fan-out SNS + SQS + Lambda trên AWS Learner Lab (`us-east-1`).

---

## 1. Cấu hình liên quan đến Retry và DLQ

| Thành phần | Thông số cấu hình | Ý nghĩa |
| :--- | :--- | :--- |
| SQS `payment` (Queue nguồn) | `VisibilityTimeout = 60` giây | Sau khi Lambda nhận message mà xử lý thất bại, message bị ẩn trong 60 giây trước khi hiển thị lại để thử lần tiếp theo. |
| SQS Redrive Policy | `maxReceiveCount = 5`, đích `order-dlq` | Message được phép nhận tối đa 5 lần; nếu lần thứ 5 vẫn thất bại, SQS tự động chuyển sang `order-dlq`. |
| SQS `order-dlq` (DLQ dùng chung) | `MessageRetentionPeriod = 14 ngày` (1.209.600 giây), `SSE-SQS` | Lưu giữ message lỗi dài hạn phục vụ phân tích nguyên nhân và xử lý lại (redrive). |
| Lambda `consumer-payment` | `Timeout = 10` giây, `BatchSize = 10`, bật `ReportBatchItemFailures` | Tuân thủ khuyến nghị AWS `VisibilityTimeout (60s) >= 6 × Lambda Timeout (10s)`; chỉ báo lỗi đúng `messageId` thất bại thay vì làm lỗi cả batch. |
| CloudWatch Alarm `order-dlq-alarm` | Metric `ApproximateNumberOfMessagesVisible > 0`, `Period = 60s`, `EvaluationPeriods = 1`, `Statistic = Maximum`, `TreatMissingData = notBreaching` | Phát hiện ngay khi có ít nhất 1 message đi vào `order-dlq` và kích hoạt SNS topic `dlq-alert` gửi email cảnh báo. |

---

## 2. Kịch bản mô phỏng lỗi (Simulated Failure)

* **Lệnh thực thi (22/12/2026, `us-east-1`):**
  ```bash
  python3 scripts/publisher.py --count 1 --type order_paid --simulate-failure
  ```
* **Event đã phát sinh:**
  * `eventId`: `aad20b7e-9430-4e76-b462-48f79f80a0cc`
  * `orderId`: `ORD3440`
  * `eventType`: `order_paid` (theo Filter Policy, định tuyến đến `payment` và `email`)
  * `createdAt`: `2026-12-22T14:22:42.015927+00:00` (21:22:42 UTC+7)
  * `simulateFailure`: `true` (chỉ `consumer-payment` chủ động ném `RuntimeError`, trong khi `consumer-email` vẫn xử lý thành công bình thường — chứng minh tính độc lập giữa các consumer).
* **SQS `messageId` tại queue `payment`:** `7c12b9ff-8cf0-4334-9b87-87543090cac2`.

---

## 3. Bảng đối chiếu dấu thời gian từng lần Retry (CloudWatch Logs)

Dữ liệu trích xuất trực tiếp từ Log Group `/aws/lambda/consumer-payment` (bằng chứng: [`evidence/week-3/14_retry_logs_receive_count.png`](../evidence/week-3/14_retry_logs_receive_count.png)):

| Lần nhận (`ApproximateReceiveCount`) | Thời điểm ghi log lỗi (UTC) | Khoảng cách so với lần trước | Lambda Request ID | Kết quả / Hành vi hệ thống |
| :---: | :---: | :---: | :--- | :--- |
| **1** | `14:22:42.152Z` | *(+0,14s sau khi publish)* | `b7de7fba-7ff6-5c15-9e8c-1c1ef61dbd4b` | `consumer-payment` báo `batchItemFailures`; message ẩn 60 giây. |
| **2** | `14:23:42.192Z` | **+60,04 giây** | `e1e227d1-0b5d-55d2-9bda-4475817af877` | Thử lại lần 2 thất bại; message tiếp tục ẩn 60 giây. |
| **3** | `14:24:42.192Z` | **+60,00 giây** | `f19bc1a3-e9d3-58ab-a96f-a2076385f62b` | Thử lại lần 3 thất bại; message tiếp tục ẩn 60 giây. |
| **4** | `14:25:42.168Z` | **+59,98 giây** | `c3417289-d236-52cb-a180-112d58af4b02` | Thử lại lần 4 thất bại; message tiếp tục ẩn 60 giây. |
| **5** | `14:26:42.145Z` | **+59,98 giây** | `61a5d775-503e-59f8-bbe4-b4d1daf01b64` | Thử lại lần cuối (`maxReceiveCount = 5`) thất bại; message ẩn 60 giây cuối. |
| **Chuyển sang DLQ** | `~14:27:42Z` | **+60 giây sau lần 5** | — | Hết `VisibilityTimeout` của lần 5, SQS tự động chuyển message sang `order-dlq`. |
| **CloudWatch Metric** | `14:28:00Z` | +18 giây | — | Metric `ApproximateNumberOfMessagesVisible` của `order-dlq` ghi nhận datapoint `1.0` (> ngưỡng `0.0`). |
| **Alarm & Email** | `14:30:01Z` (21:30 VN) | ~7 phút 19 giây từ lúc publish | — | `order-dlq-alarm` chuyển `OK -> ALARM`, kích hoạt `dlq-alert` gửi email cảnh báo thành công. |

### Nhận xét từ số liệu thực nghiệm
1. **Độ chính xác của `VisibilityTimeout`:** Khoảng cách giữa 5 lần nhận liên tiếp đo được là **60,04s – 60,00s – 59,98s – 59,98s**, khớp gần như tuyệt đối với cấu hình `VisibilityTimeout = 60` giây.
2. **Tổng thời gian tới DLQ:** Từ lúc publish (`14:22:42Z`) đến lúc vào `order-dlq` (`~14:27:42Z`) là **5 phút (300 giây)** = $5 \times 60\text{s}$. Đây là nguyên nhân ở tuần 2 khi quan sát thủ công thấy mất khoảng 5–6 phút.
3. **Cô lập lỗi (Fault Isolation):** Trong suốt quá trình `payment` lỗi và retry, `email` vẫn xử lý thành công sự kiện `order_paid` ngay lập tức mà không bị ảnh hưởng.
4. **Cảnh báo tự động:** Khi message vào `order-dlq` (ảnh [`11_dlq_message_received.png`](../evidence/week-3/11_dlq_message_received.png)), CloudWatch Alarm chuyển sang trạng thái `In alarm` (ảnh [`12_cloudwatch_dlq_alarm.png`](../evidence/week-3/12_cloudwatch_dlq_alarm.png)) và email cảnh báo được gửi tự động tới quản trị viên (ảnh [`13_dlq_alert_email.png`](../evidence/week-3/13_dlq_alert_email.png)).

---

## 4. Đảm bảo vận hành Đa Availability Zone (Multi-AZ)

Toàn bộ kiến trúc được thiết kế thuần **Serverless Managed Services** trong cùng Region `us-east-1`, nhờ đó mặc định đạt tính khả dụng cao xuyên suốt nhiều Availability Zones (Multi-AZ) mà không cần tự cấu hình Load Balancer hay Auto Scaling Group:

* **Amazon SNS (`order-events`, `dlq-alert`):** Dịch vụ quản lý ở cấp Region; mọi message publish vào SNS đều được lưu trữ đồng bộ trên nhiều Availability Zones trước khi trả về thành công cho publisher.
* **Amazon SQS (`inventory`, `payment`, `email`, `order-dlq`):** Standard Queue của AWS tự động nhân bản (redundant storage) mỗi thông điệp trên nhiều máy chủ đặt tại nhiều AZ khác nhau trong `us-east-1`, đảm bảo ngay cả khi một AZ gặp sự cố thì queue vẫn hoạt động và không mất message.
* **AWS Lambda (`consumer-inventory`, `consumer-payment`, `consumer-email`):** Cả 3 function **không gắn vào VPC tùy chỉnh** (chạy trên hạ tầng managed của AWS Lambda). AWS tự động phân bổ các execution environment của Lambda trải đều trên nhiều AZ trong `us-east-1` và tự failover sang AZ khác nếu một AZ gián đoạn.
* **Amazon DynamoDB (`order-processing-logs`):** Lưu trữ dữ liệu đồng bộ xuyên suốt nhiều AZ trong Region `us-east-1` ở chế độ On-demand, đảm bảo độ bền và tính sẵn sàng cao cho bảng log xử lý.
