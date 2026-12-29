# Fan-out Architecture with Amazon SNS and Multiple SQS Queues

Đồ án môn **Điện toán đám mây (Cloud Computing — HK1 2026–2027)**  
**Sinh viên thực hiện:** Đoàn Trung Kiên (MSSV: `24110262`)  
**Môi trường triển khai:** AWS Academy Learner Lab — Region `us-east-1`

---

## 1. Tổng quan kiến trúc

Hệ thống áp dụng mô hình **Publish/Subscribe (Fan-out)** trên AWS Serverless: một sự kiện đơn hàng (*order event*) gửi lên **Amazon SNS** sẽ được lọc theo `eventType` thông qua **Subscription Filter Policy** và phân phối song song đến **3 hàng đợi Amazon SQS độc lập** (`inventory`, `payment`, `email`), được xử lý bởi **3 AWS Lambda consumers** và ghi kết quả vào **Amazon DynamoDB**.

Các message xử lý thất bại sau 5 lần thử (`maxReceiveCount = 5`, `VisibilityTimeout = 60s`) sẽ tự động chuyển về **Dead-Letter Queue (`order-dlq`)**, kích hoạt **CloudWatch Alarm (`order-dlq-alarm`)** gửi email cảnh báo qua SNS topic **`dlq-alert`**. Toàn bộ **25 tài nguyên** (bao gồm CloudWatch Dashboard và 3 CloudWatch Log Groups có thời hạn lưu 7 ngày) được đóng gói trong **1 template CloudFormation duy nhất**.

![Sơ đồ kiến trúc hệ thống v2](docs/architecture-v2.png)

### Ma trận định tuyến (Subscription Filter Policy)

| `eventType` | `inventory` | `payment` | `email` | Số queue nhận |
| :--- | :---: | :---: | :---: | :---: |
| `order_created` | ✔ | ✔ | ✔ | 3 |
| `order_paid` | | ✔ | ✔ | 2 |
| `order_cancelled` | ✔ | | ✔ | 2 |
| `order_shipped` | | | ✔ | 1 |
| Giá trị khác (ví dụ `order_viewed`) | | | | 0 |

### Thiết kế bảo mật, Multi-AZ & giới hạn Learner Lab
* **IAM:** Không tạo IAM User/Role mới; cả 3 Lambda tham chiếu trực tiếp `LabRole` có sẵn qua `AWS::AccountId`.
* **Concurrency:** Đặt `ReservedConcurrentExecutions = 3` cho mỗi Lambda (tổng 9 ≤ 10 theo giới hạn đề bài).
* **Multi-AZ:** Toàn bộ dịch vụ (SNS, SQS, DynamoDB) là managed Multi-AZ; 3 Lambda không gắn vào VPC tùy chỉnh nên AWS tự động phân bổ xuyên suốt nhiều AZ trong `us-east-1`.
* **Queue Policy:** Giới hạn `sqs:SendMessage` chỉ cho phép `sns.amazonaws.com` với điều kiện `ArnEquals` trên `aws:SourceArn` trỏ đúng topic `order-events`.
* **Mã hóa dữ liệu (Encryption at rest):** SNS `order-events` bật KMS (`alias/aws/sns`), tất cả SQS queues bật **SSE-SQS**, DynamoDB bật **AWS managed KMS key**.
* **Gắn tag:** Toàn bộ tài nguyên hỗ trợ tag đều gắn `Project = FanOut-SNS-SQS` và `Owner = 24110262`.

---

## 2. Cấu trúc thư mục

```text
.
├── infra/
│   └── fanout-stack.yaml         # Template CloudFormation duy nhất (25 tài nguyên, 7 tham số, 0 IAM Role)
├── lambda/
│   └── consumer.py               # Mã nguồn tham chiếu đầy đủ comment cho 3 Lambda consumer
├── scripts/
│   ├── publisher.py              # Script phát sự kiện (--count, --type, --workers, --simulate-failure)
│   ├── verify_burst.py           # Script đối chiếu 0% loss, tính lag (min/avg/p95/max) & throughput
│   └── run_e2e_verify.sh         # Script kiểm thử End-to-End chuẩn phục vụ kiểm chứng độc lập
├── docs/
│   ├── architecture-v1.png       # Sơ đồ kiến trúc ban đầu (tuần 1)
│   ├── architecture-v2.png       # Sơ đồ kiến trúc hoàn chỉnh khớp triển khai thực tế (tuần 4)
│   ├── event-schema.md           # Đặc tả schema sự kiện và Filter Policy
│   ├── retry-dlq-analysis.md     # Phân tích thực nghiệm Retry/DLQ và tính khả dụng Multi-AZ
│   ├── week1-report.md           # Báo cáo tuần 1
│   ├── week2-report.md           # Báo cáo tuần 2
│   ├── week3-report.md           # Báo cáo tuần 3
│   └── week4-report.md           # Báo cáo tổng kết tuần 4
└── evidence/
    ├── week-1/                   # Ảnh minh chứng tuần 1
    ├── week-2/                   # Ảnh minh chứng tuần 2
    ├── week-3/                   # Ảnh minh chứng tuần 3
    └── week-4/                   # Ảnh minh chứng tuần 4 (E2E, VPC/Multi-AZ, Cost, Cleanup)
```

---

## 3. Hướng dẫn tái lập & kiểm chứng độc lập (Independent Verification Guide)

Bất kỳ người đánh giá nào (GVHD/GVPB) có tài khoản AWS Academy Learner Lab tại `us-east-1` (có sẵn `LabRole`) đều có thể tự dựng lại toàn bộ hệ thống và kiểm chứng lại mọi số liệu trong khoảng **15 phút** theo đúng 5 bước sau trên **AWS CloudShell (`us-east-1`)**:

### Bước 1: Clone repository & kiểm tra cú pháp template
```bash
git clone https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues.git
cd Fan-out-architecture-with-SNS-and-multiple-SQS-queues

aws cloudformation validate-template \
  --template-body file://infra/fanout-stack.yaml \
  --region us-east-1
```

### Bước 2: Dọn trước Log Group cũ (nếu tài khoản từng chạy thủ công trước đó) và Deploy Stack
Thay `<your-email@example.com>` bằng địa chỉ email nhận cảnh báo DLQ:
```bash
# (Tùy chọn) Xóa log group cũ nếu đã tồn tại ngoài CloudFormation
for lg in /aws/lambda/consumer-inventory /aws/lambda/consumer-payment /aws/lambda/consumer-email; do
  aws logs delete-log-group --log-group-name "$lg" --region us-east-1 2>/dev/null || true
done

# Deploy toàn bộ 25 tài nguyên bằng 1 lệnh
aws cloudformation deploy \
  --template-file infra/fanout-stack.yaml \
  --stack-name order-fanout-stack \
  --region us-east-1 \
  --parameter-overrides \
    AlertEmail=<your-email@example.com> \
    EnableSnsEncryption=true \
  --tags Project=FanOut-SNS-SQS Owner=24110262
```
*(Có thể ghi đè Filter Policy trực tiếp qua các tham số `InventoryFilterEvents`, `PaymentFilterEvents`, `EmailFilterEvents`. Sau khi deploy, mở hộp thư email vừa nhập và bấm **Confirm subscription** cho topic `dlq-alert`.)*

### Bước 3: Chạy kiểm thử tự động End-to-End bằng `scripts/run_e2e_verify.sh`
Có thể chạy từng kịch bản độc lập hoặc chạy toàn bộ:
```bash
# 3.1. Burst Test trên bảng trống (0 bản ghi) -> đối chiếu 0% message loss, lag & throughput
bash scripts/run_e2e_verify.sh --mode burst --count 2000 --workers 5

# 3.2. Kiểm thử lọc đủ 5 loại event (gồm cả order_viewed không khớp queue nào)
bash scripts/run_e2e_verify.sh --mode filter

# 3.3. Kiểm thử lỗi giả lập -> Retry 5 lần x 60s -> order-dlq -> order-dlq-alarm -> Email
bash scripts/run_e2e_verify.sh --mode dlq

# 3.4. (Sau khi burst ~2 phút) Xuất bảng tổng hợp CloudWatch Metrics
bash scripts/run_e2e_verify.sh --mode metrics
```

### Bước 4: Tiêu chí đối chiếu khi kiểm chứng độc lập
* **CloudFormation:** Stack `order-fanout-stack` đạt `CREATE_COMPLETE` với **25 tài nguyên**, **0 tài nguyên `AWS::IAM::*`**, cả 3 Lambda đều dùng `LabRole`, `ReservedConcurrentExecutions = 3` và không gắn VPC.
* **Filter Policy:** 5 event (`created`, `paid`, `cancelled`, `shipped`, `viewed`) tạo ra đúng **8 bản ghi** tăng thêm trong DynamoDB (`order_viewed` = 0).
* **Burst Test:** `verify_burst.py --expected-csv ...` in ra **Thiếu (message loss): 0 (0.00%)**; `Sum SQS Sent` trên CloudWatch khớp tuyệt đối tổng bản ghi trong DynamoDB; `Max ConcurrentExecutions = 3` và `Sum Errors = 0` trên cả 3 hàm.
* **DLQ & Alarm:** Sau ~5–7 phút kể từ lệnh `--mode dlq`, log `/aws/lambda/consumer-payment` hiện đủ 5 dòng `receiveCount=1..5` cách nhau ~60 giây, `order-dlq` có 1 message, `order-dlq-alarm` chuyển `In alarm`, và hộp thư nhận email `ALARM: "order-dlq-alarm"`.
* **Dashboard:** Mở **CloudWatch → Dashboards → `order-fanout-dashboard`** quan sát 5 biểu đồ trực quan.

### Bước 5: Dọn dẹp hoàn toàn (100% Clean-up kể cả Log Groups)
```bash
aws cloudformation delete-stack \
  --stack-name order-fanout-stack \
  --region us-east-1

aws cloudformation wait stack-delete-complete \
  --stack-name order-fanout-stack \
  --region us-east-1

# Kiểm chứng 0 tài nguyên còn sót (SQS, Lambda, DynamoDB, Log Groups)
aws sqs list-queues --region us-east-1
aws lambda list-functions --region us-east-1 --query "Functions[*].FunctionName"
aws dynamodb list-tables --region us-east-1
aws logs describe-log-groups --log-group-name-prefix /aws/lambda/consumer- --region us-east-1 --query "logGroups[*].logGroupName"
```
