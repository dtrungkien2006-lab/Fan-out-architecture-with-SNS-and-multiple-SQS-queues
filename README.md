# Fan-out Architecture with Amazon SNS and Multiple SQS Queues

Đồ án môn **Điện toán đám mây (Cloud Computing — HK1 2026–2027)**  
**Sinh viên thực hiện:** Đoàn Trung Kiên (MSSV: `24110262`)  
**Môi trường triển khai:** AWS Academy Learner Lab — Region `us-east-1`

---

## 1. Tổng quan kiến trúc

Hệ thống áp dụng mô hình **Publish/Subscribe (Fan-out)** trên AWS Serverless: một sự kiện đơn hàng (*order event*) gửi lên **Amazon SNS** sẽ được lọc theo `eventType` thông qua **Subscription Filter Policy** và phân phối song song đến **3 hàng đợi Amazon SQS độc lập** (`inventory`, `payment`, `email`), được xử lý bởi **3 AWS Lambda consumers** và ghi kết quả vào **Amazon DynamoDB**.

Các message xử lý thất bại sau 5 lần thử (`maxReceiveCount = 5`, `VisibilityTimeout = 60s`) sẽ tự động chuyển về **Dead-Letter Queue (`order-dlq`)**, kích hoạt **CloudWatch Alarm (`order-dlq-alarm`)** gửi email cảnh báo qua SNS topic **`dlq-alert`**.

![Sơ đồ kiến trúc hệ thống](docs/architecture-v1.png)

### Ma trận định tuyến (Subscription Filter Policy)

| `eventType` | `inventory` | `payment` | `email` | Số queue nhận |
| :--- | :---: | :---: | :---: | :---: |
| `order_created` | ✔ | ✔ | ✔ | 3 |
| `order_paid` | | ✔ | ✔ | 2 |
| `order_cancelled` | ✔ | | ✔ | 2 |
| `order_shipped` | | | ✔ | 1 |
| Giá trị khác (ví dụ `order_viewed`) | | | | 0 |

### Thiết kế bảo mật & giới hạn Learner Lab
* **IAM:** Không tạo IAM User/Role mới; cả 3 Lambda tham chiếu trực tiếp `LabRole` có sẵn qua `AWS::AccountId`.
* **Concurrency:** Đặt `ReservedConcurrentExecutions = 3` cho mỗi Lambda (tổng $9 \le 10$ theo giới hạn đề bài).
* **Queue Policy:** Giới hạn `sqs:SendMessage` chỉ cho phép dịch vụ `sns.amazonaws.com` với điều kiện `ArnEquals` trên `aws:SourceArn` trỏ đúng topic `order-events`.
* **Mã hóa dữ liệu (Encryption at rest):** SNS `order-events` bật KMS (`alias/aws/sns`), tất cả SQS queues bật **SSE-SQS**, DynamoDB bật **AWS managed KMS key**.
* **Gắn tag:** Toàn bộ tài nguyên hỗ trợ tag đều gắn `Project = FanOut-SNS-SQS` và `Owner = 24110262`.

---

## 2. Cấu trúc thư mục

```text
.
├── infra/
│   └── fanout-stack.yaml         # Template CloudFormation duy nhất đóng gói toàn bộ hạ tầng + Dashboard
├── lambda/
│   └── consumer.py               # Mã nguồn Lambda consumer dùng chung (biến môi trường CONSUMER)
├── scripts/
│   ├── publisher.py              # Script phát sự kiện đơn hàng (--count, --type, --workers, --simulate-failure)
│   └── verify_burst.py           # Script đếm bản ghi trước/sau burst và tính lag (min/avg/p95/max), throughput
├── docs/
│   ├── architecture-v1.png       # Sơ đồ kiến trúc hệ thống
│   ├── event-schema.md           # Đặc tả schema sự kiện và Filter Policy
│   ├── retry-dlq-analysis.md     # Phân tích thực nghiệm Retry/DLQ và tính khả dụng Multi-AZ
│   ├── week1-report.md           # Báo cáo tuần 1
│   ├── week2-report.md           # Báo cáo tuần 2
│   └── week3-report.md           # Báo cáo tuần 3
└── evidence/
    ├── week-1/                   # Ảnh minh chứng tuần 1
    ├── week-2/                   # Ảnh minh chứng tuần 2
    └── week-3/                   # Ảnh minh chứng tuần 3
```

---

## 3. Hướng dẫn triển khai bằng CloudFormation (AWS CloudShell — `us-east-1`)

### Bước 1: Kiểm tra cú pháp template
```bash
aws cloudformation validate-template \
  --template-body file://infra/fanout-stack.yaml \
  --region us-east-1
```

### Bước 2: Deploy toàn bộ hệ thống
Thay `<your-email@example.com>` bằng email nhận cảnh báo DLQ (không commit email cá nhân vào repo):
```bash
aws cloudformation deploy \
  --template-file infra/fanout-stack.yaml \
  --stack-name order-fanout-stack \
  --region us-east-1 \
  --parameter-overrides \
    AlertEmail=<your-email@example.com> \
    EnableSnsEncryption=true \
  --tags Project=FanOut-SNS-SQS Owner=24110262
```
*(Có thể tùy chỉnh Filter Policy khi deploy bằng các tham số `InventoryFilterEvents`, `PaymentFilterEvents`, `EmailFilterEvents` dạng danh sách phân tách dấu phẩy. Sau khi deploy, mở hộp thư bấm **Confirm subscription** cho topic `dlq-alert`.)*

---

## 4. Hướng dẫn kiểm thử

### 4.1. Kiểm thử lọc thông điệp (5 loại event)
```bash
for t in order_created order_paid order_cancelled order_shipped order_viewed; do
  python3 scripts/publisher.py --count 1 --type "$t"
done
python3 scripts/verify_burst.py
```

### 4.2. Kiểm thử lỗi giả lập, Retry/DLQ và CloudWatch Alarm
```bash
python3 scripts/publisher.py --count 1 --type order_paid --simulate-failure
```
Sau khoảng 5 phút (5 lần nhận $\times$ 60 giây Visibility Timeout), message sẽ chuyển vào `order-dlq`, kích hoạt `order-dlq-alarm` sang trạng thái `ALARM` và gửi email cảnh báo qua `dlq-alert`.

### 4.3. Kiểm thử tải đột biến (Burst Test 2.000 events) & Đo Lag/Throughput
```bash
# 1. Xác nhận số bản ghi trước burst (mục tiêu: 0)
python3 scripts/verify_burst.py

# 2. Bắn burst 2.000 events song song 5 luồng
python3 scripts/publisher.py --count 2000 --type mix --workers 5 --log burst-2000.csv

# 3. Sau khi các SQS queue rút về 0, đối chiếu 0% message loss và tính lag/throughput
python3 scripts/verify_burst.py --expected-csv burst-2000.csv
```
Quan sát trực quan các chỉ số SNS, SQS và Lambda tại **CloudWatch $\rightarrow$ Dashboards $\rightarrow$ `order-fanout-dashboard`**.

---

## 5. Dọn dẹp tài nguyên (Cleanup)

Xóa toàn bộ hạ tầng bằng 1 lệnh duy nhất để tránh phát sinh chi phí:
```bash
aws cloudformation delete-stack \
  --stack-name order-fanout-stack \
  --region us-east-1

aws cloudformation wait stack-delete-complete \
  --stack-name order-fanout-stack \
  --region us-east-1
```
