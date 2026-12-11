# BÁO CÁO TUẦN 1

- **Họ và tên:** Đoàn Trung Kiên
- **MSSV:** 24110262
- **Đề tài:** Fan-out architecture with SNS and multiple SQS queues (AWS Learner Lab - `us-east-1`)
- **Link repo GitHub:** https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues
- **Tổng số giờ tuần 1:** 8.5 giờ (07/12: 2.5 giờ; 08/12: 2.5 giờ; 09/12: 3.5 giờ)

## Tóm tắt công việc đã làm trong tuần 1

1. Nghiên cứu cơ chế các dịch vụ: SNS, SQS, Lambda, DynamoDB, DLQ, CloudWatch, CloudFormation (mục 1).
2. Vẽ sơ đồ kiến trúc v1 (mục 2) và mô tả luồng hoạt động 7 bước (mục 3).
3. Lập danh sách dịch vụ AWS kèm lý do chọn (mục 4).
4. Tạo Git repo, đưa sơ đồ và bằng chứng lên repo (mục 5).
5. Lập kế hoạch tag (mục 6).
6. Khởi động Learner Lab tại `us-east-1`, tạo tài nguyên đầu tiên (SNS topic, SQS queue) có gắn tag và chụp bằng chứng (mục 7).
7. Ghi worklog tuần 1 (mục 8) và lập kế hoạch tuần 2 (mục 9).

---

## 1. Tìm hiểu các dịch vụ cốt lõi

### Amazon SNS (Simple Notification Service)
Đây là dịch vụ gửi và phân phối thông điệp theo mô hình Publish/Subscribe. SNS giống như một người phát thanh sẽ gửi thông báo đến tất cả những nơi đã đăng ký nhận tin.

Cụ thể trong hệ thống Fan-out:
- **Inventory** đăng ký nhận thông tin đơn hàng.
- **Payment** đăng ký nhận thông tin đơn hàng.
- **Email** đăng ký nhận thông tin đơn hàng.

Mỗi subscription có một **Filter Policy** dựa trên message attributes, nhờ đó mỗi hàng đợi chỉ nhận những event phù hợp với mình.

**Tóm lại:** SNS Topic là nơi nhận và phân phối thông điệp.

### Amazon SQS (Simple Queue Service)
Là dịch vụ hàng đợi message.

Cụ thể trong hệ thống Fan-out sẽ có 3 hộp thư:
- Hộp thư **Inventory**.
- Hộp thư **Payment**.
- Hộp thư **Email**.

SNS gửi bản sao thông điệp đến các hộp thư phù hợp. Giả sử Payment đang bận hoặc tạm thời bị lỗi, message vẫn nằm trong Payment Queue để chờ xử lý. Trong khi đó, Inventory và Email vẫn có thể lấy message của chúng ra xử lý. Nhờ vậy SQS có thể tách biệt tốc độ xử lý giữa các dịch vụ.

**Tóm lại:** SQS Queue là nơi lưu trữ thông điệp chờ xử lý.

### AWS Lambda
Là dịch vụ chạy code, thực thi logic xử lý message.

Cụ thể trong hệ thống Fan-out:

| Lambda | Code thực hiện |
| :--- | :--- |
| Inventory Lambda | Kiểm tra và trừ tồn kho |
| Payment Lambda | Mô phỏng xử lý thanh toán |
| Email Lambda | Gửi email |

Khi SQS có message, Lambda Event Source Mapping sẽ tự động lấy message từ Queue (theo batch) và gọi Lambda để xử lý:
- Nếu xử lý thành công, message sẽ được xóa khỏi Queue theo cơ chế tích hợp này.
- Nếu xử lý thất bại, message không bị xóa, sẽ hiện lại sau Visibility Timeout để thử lại; vượt quá `maxReceiveCount` thì chuyển sang DLQ.

**Cấu hình Concurrency trong giới hạn của Learner Lab:** Learner Lab giới hạn tối đa 10 lượt Lambda chạy đồng thời. Dự kiến đặt reserved concurrency cho 3 Lambda là 3/3/3 (tổng 9, chừa 1). Khi burst, phần message vượt khả năng xử lý sẽ nằm chờ trong queue và được thử lại. Điểm cần kiểm chứng ở tuần 2: Learner Lab có cho đặt reserved concurrency không (nếu không thì dùng Maximum concurrency của Event Source Mapping), và message bị throttle có làm tăng số lần nhận (receive count) hay không.

**Quyền truy cập:** Learner Lab không cho tạo IAM user/role, nên cả 3 Lambda dùng role có sẵn `LabRole` (trong CloudFormation khai báo bằng ARN của `LabRole`, không tạo role mới).

**Tóm lại:** Lambda là nơi thực hiện công việc đối với message lấy từ SQS.

### Amazon DynamoDB
Là dịch vụ cơ sở dữ liệu NoSQL dạng key-value và document, dùng để lưu trữ trạng thái/kết quả xử lý của từng nghiệp vụ, hỗ trợ kiểm tra kết quả và hạn chế việc xử lý trùng lặp thông điệp.

**Dữ liệu lưu trữ:** log xử lý của từng consumer (không lưu trạng thái đơn hàng), mỗi lần một Lambda xử lý xong một event thì ghi một bản ghi. Mục đích là đối chiếu số event đã publish với số event đã xử lý để chứng minh không mất message.

**Thiết kế khóa (dự kiến):**
- **Partition Key:** `eventId` (String) – mã định danh duy nhất của mỗi sự kiện.
- **Sort Key:** `consumer` (String: `inventory` | `payment` | `email`) – mỗi event có tối đa 3 bản ghi, mỗi consumer một bản.
- Thuộc tính khác: `orderId`, `eventType`, `status`, `processedAt`.
- Lý do chọn: một đơn hàng (`orderId`) có thể phát sinh nhiều event khác nhau, nên dùng `eventId` làm khóa để mỗi bản ghi là duy nhất; cặp (`eventId`, `consumer`) cũng giúp chống ghi trùng khi SQS giao message nhiều hơn một lần (ghi có điều kiện `attribute_not_exists`).
- Chế độ tính phí: On-demand, không cần cấu hình capacity.

### Dead Letter Queue (DLQ)
Là hàng đợi dành riêng để chứa những message không thể xử lý thành công sau số lần thử được cấu hình.

Ví dụ: Khách hàng đặt đơn `ORD001`. SNS gửi message đến ba SQS Queue. Inventory và Email xử lý thành công, nhưng Payment gặp lỗi liên tục. Khi message vượt quá số lần nhận được phép theo `maxReceiveCount`, SQS sẽ chuyển message từ Payment Queue sang DLQ được cấu hình.

**Tóm lại:** DLQ là nơi chứa và hỗ trợ xử lý các message lỗi quá số lần thử ở giai đoạn SQS và Lambda.

### Amazon CloudWatch
Là dịch vụ theo dõi, giám sát và cảnh báo tình trạng hoạt động của AWS resources. Trong hệ thống, nó sẽ giám sát số message đang hiển thị và có thể được nhận trong Queue; nếu số message trong DLQ lớn hơn 0 thì kích hoạt cảnh báo.

**Cách cảnh báo (dự kiến):** tạo Alarm trên metric `ApproximateNumberOfMessagesVisible` của DLQ với điều kiện `> 0`; khi Alarm chuyển sang `ALARM`, action gửi vào SNS topic `dlq-alert` và topic này gửi email cho quản trị viên.

### AWS CloudFormation
Là dịch vụ Infrastructure as Code (IaC – Hạ tầng dưới dạng mã) cho phép định nghĩa, khởi tạo và quản lý toàn bộ tài nguyên AWS thông qua một file cấu hình (template dạng YAML hoặc JSON), thay vì phải thao tác thủ công từng bước trên giao diện Console.

Cụ thể trong hệ thống Fan-out:
Thay vì tạo riêng lẻ từng thành phần, toàn bộ hệ thống gồm SNS Topic, 3 SQS Queue, Dead Letter Queue (DLQ), 3 Lambda Consumer và các thiết lập liên kết sẽ được đóng gói vào **một file CloudFormation template duy nhất**, có khai báo sẵn tham số (`Parameters`) cho **Filter Policy** để dễ dàng tùy chỉnh điều kiện lọc thông điệp.
- **Khi triển khai:** Chỉ cần chạy file template, CloudFormation sẽ tự động tạo đồng bộ toàn bộ tài nguyên và gắn sẵn quyền `LabRole` theo đúng cấu trúc đã định nghĩa.
- **Khi dọn dẹp:** Chỉ cần xóa Stack là toàn bộ tài nguyên liên quan sẽ được thu hồi sạch sẽ, giúp tránh bỏ sót tài nguyên gây tốn ngân sách trên AWS Learner Lab.

**Tóm lại:** CloudFormation giúp tự động hóa việc dựng lại, cấu hình và dọn dẹp toàn bộ hệ thống Fan-out một cách nhất quán, nhanh chóng và hạn chế sai sót thủ công.

---

## 2. Sơ đồ kiến trúc hệ thống

Sơ đồ kiến trúc v1 (file trong repo: `docs/architecture-v1.png`):

![Sơ đồ kiến trúc Fan-out SNS + SQS](./architecture-v1.png)

---

## 3. Luồng hoạt động dự kiến của hệ thống (System Workflow)

Hệ thống sử dụng kiến trúc Fan-out kết hợp mô hình Publish/Subscribe, trong đó Amazon SNS chịu trách nhiệm phân phối sự kiện và Amazon SQS đảm nhiệm việc lưu trữ các thông điệp chờ xử lý. Mục tiêu là cho phép nhiều dịch vụ xử lý độc lập cùng nhận được thông tin về một đơn hàng mà không phụ thuộc trực tiếp vào nhau.

Quy trình hoạt động của hệ thống được chia thành các bước như sau:

- **Bước 1: Phát sinh và gửi sự kiện đơn hàng (Publish Order Event)**
  Publisher là một chương trình được xây dựng bằng script và thực thi thông qua CloudShell. Khi có một đơn hàng mới, Publisher tạo một message chứa các thông tin cần thiết như mã đơn hàng (`orderId`), sản phẩm, số lượng, giá trị đơn hàng và thông tin khách hàng. Sau đó, Publisher gửi message cùng các message attributes đến Amazon SNS Topic có tên `order-events`.

- **Bước 2: Phân phối thông điệp đến các hàng đợi (Fan-out Distribution)**
  Sau khi nhận được message, SNS Topic `order-events` thực hiện phân phối thông điệp đến ba SQS Queue đã đăng ký subscription, bao gồm:
  - **Inventory Queue:** Tiếp nhận các sự kiện phục vụ xử lý tồn kho.
  - **Payment Queue:** Tiếp nhận các sự kiện phục vụ xử lý thanh toán.
  - **Email Queue:** Tiếp nhận các sự kiện phục vụ gửi thông báo cho khách hàng.
  Mỗi SNS Subscription được cấu hình một Filter Policy riêng dựa trên message attributes. Nhờ đó, hệ thống có thể lọc và phân phối thông điệp đến đúng hàng đợi tương ứng với từng loại nghiệp vụ. Ba hàng đợi hoạt động độc lập, giúp các dịch vụ xử lý message theo tốc độ riêng mà không ảnh hưởng trực tiếp đến nhau.

- **Bước 3: Tiếp nhận và xử lý thông điệp (Message Consumption)**
  Các AWS Lambda Function được tích hợp với từng SQS Queue thông qua cơ chế Event Source Mapping. Khi có message trong hàng đợi, Lambda tự động nhận và thực thi logic xử lý tương ứng:
  - **Lambda Inventory:** Kiểm tra thông tin sản phẩm và thực hiện cập nhật số lượng tồn kho.
  - **Lambda Payment:** Thực hiện logic xử lý thanh toán hoặc mô phỏng giao dịch thanh toán.
  - **Lambda Email:** Thực hiện logic gửi thông báo liên quan đến đơn hàng cho khách hàng.
  Ba Lambda Function hoạt động độc lập, cho phép các nghiệp vụ được xử lý song song.

- **Bước 4: Lưu trữ kết quả xử lý (Store Processing Results)**
  Sau khi thực hiện nghiệp vụ, mỗi Lambda Function ghi nhận kết quả xử lý vào Amazon DynamoDB. Thông tin lưu trữ có thể bao gồm mã sự kiện (`eventId`), mã đơn hàng (`orderId`), loại dịch vụ xử lý, trạng thái thực hiện và thời điểm xử lý. Dữ liệu này phục vụ việc theo dõi trạng thái xử lý của từng dịch vụ, hỗ trợ kiểm tra kết quả và hạn chế việc xử lý trùng lặp thông điệp. Đối với các message được xử lý thành công, SQS sẽ xóa message khỏi hàng đợi theo cơ chế tích hợp với Lambda Event Source Mapping.

- **Bước 5: Xử lý thông điệp thất bại (Retry and Dead Letter Queue)**
  Trong trường hợp Lambda Function không thể xử lý message thành công, message sẽ được giữ lại trong SQS Queue và có thể được nhận lại để thử xử lý theo cơ chế retry. Hệ thống sử dụng Visibility Timeout để kiểm soát khoảng thời gian message tạm thời không hiển thị trong khi đang được xử lý. Đồng thời, Redrive Policy được cấu hình với tham số `maxReceiveCount` để giới hạn số lần nhận message. Nếu message tiếp tục thất bại và vượt quá số lần nhận được cho phép, SQS sẽ tự động chuyển message từ hàng đợi chính sang Dead Letter Queue (DLQ) dùng chung. DLQ có nhiệm vụ lưu giữ các message không thể xử lý thành công, phục vụ việc kiểm tra nguyên nhân lỗi và hỗ trợ xử lý lại khi cần thiết.

- **Bước 6: Giám sát và phát hiện lỗi (Monitoring and Alerting)**
  Amazon CloudWatch theo dõi các chỉ số hoạt động của hệ thống, đặc biệt là số lượng message đang chờ xử lý trong DLQ thông qua metric `ApproximateNumberOfMessagesVisible`. Một CloudWatch Alarm được thiết lập với điều kiện số lượng message trong DLQ lớn hơn 0. Khi điều kiện cảnh báo được đáp ứng, CloudWatch Alarm chuyển sang trạng thái `ALARM` và kích hoạt Amazon SNS Topic thứ hai có tên `dlq-alert`.

- **Bước 7: Gửi thông báo cho quản trị viên (Administrator Notification)**
  Sau khi nhận được thông báo kích hoạt từ CloudWatch Alarm, SNS Topic `dlq-alert` thực hiện gửi email đến địa chỉ của quản trị viên đã đăng ký subscription. Thông báo giúp quản trị viên kịp thời phát hiện tình trạng message bị lỗi, kiểm tra DLQ và thực hiện các biện pháp xử lý phù hợp.

---

## 4. Danh sách các dịch vụ AWS và lý do chọn

| Thành phần | Vai trò | Lý do chọn |
| :--- | :--- | :--- |
| SNS topic `order-events` | Nhận order event và phân phối (fan-out) | Publish một lần, nhiều subscriber; hỗ trợ filter policy; giảm coupling |
| SQS `inventory` / `payment` / `email` | Bộ đệm riêng cho từng service | Hấp thụ tải đột biến, retry, mỗi service xử lý theo tốc độ riêng |
| SQS DLQ | Chứa message lỗi quá `maxReceiveCount` | Không mất message lỗi, phục vụ phân tích và cảnh báo |
| Lambda ×3 (`LabRole`) | Consumer cho từng queue | Serverless, SQS event source mapping, không tạo IAM role mới |
| DynamoDB | Lưu kết quả xử lý | Đo số message đã xử lý để chứng minh không mất message |
| CloudWatch | Metric, dashboard, alarm | Đo lag/throughput, cảnh báo DLQ |
| SNS topic cảnh báo | Gửi email khi alarm kích hoạt | Đáp ứng yêu cầu nâng cao #3 |
| CloudFormation | IaC một template | Đáp ứng yêu cầu nâng cao #4; tham chiếu `LabRole` bằng ARN |

---

## 5. Git repo và bằng chứng

- **Link repo:** https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues
- **Thư mục bằng chứng tuần 1:** https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/tree/main/evidence/week-1
  - [week1-sns-topic-tags.jpg](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-1/week1-sns-topic-tags.jpg)
  - [week1-sqs-queue-tags.jpg](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-1/week1-sqs-queue-tags.jpg)

---

## 6. Kế hoạch tag

Quy ước tag áp dụng thống nhất cho toàn bộ tài nguyên: **`Project = FanOut-SNS-SQS`** và **`Owner = 24110262`**.

| Tài nguyên | Tên chuẩn hóa (dự kiến) | Tag Project | Tag Owner |
| :--- | :--- | :---: | :---: |
| SNS topic chính | `order-events` | ✔ | ✔ |
| SNS topic cảnh báo | `dlq-alert` | ✔ | ✔ |
| SQS queue ×3 | `inventory`, `payment`, `email` | ✔ | ✔ |
| SQS DLQ | `order-dlq` | ✔ | ✔ |
| Lambda ×3 | `consumer-inventory`, `consumer-payment`, `consumer-email` | ✔ | ✔ |
| DynamoDB table | `order-processing-logs` | ✔ | ✔ |
| CloudWatch alarm | `order-dlq-alarm` | ✔ | ✔ |
| CloudFormation stack | `order-fanout-stack` | ✔ | ✔ |

---

## 7. Tạo tài nguyên đầu tiên

Đã khởi động môi trường AWS Learner Lab tại region `us-east-1`, tạo thử SNS topic `test-order-topic` và SQS queue `test-order-queue` với đầy đủ 2 tag `Project = FanOut-SNS-SQS` và `Owner = 24110262`, chụp ảnh minh chứng (thấy rõ Account ID, Region và thời gian thực hiện) lưu tại `evidence/week-1/`, sau đó đã dọn dẹp tài nguyên thử nghiệm để tiết kiệm ngân sách Lab.

- Ảnh SNS: [week1-sns-topic-tags.jpg](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-1/week1-sns-topic-tags.jpg)
- Ảnh SQS: [week1-sqs-queue-tags.jpg](https://github.com/dtrungkien2006-lab/Fan-out-architecture-with-SNS-and-multiple-SQS-queues/blob/main/evidence/week-1/week1-sqs-queue-tags.jpg)

---

## 8. Worklog Tuần 1

| Ngày | Đầu việc đã thực hiện | Số giờ | Dịch vụ / Tài nguyên AWS | Minh chứng | Vấn đề gặp phải & Cách khắc phục |
| :--- | :--- | :---: | :--- | :--- | :--- |
| 07/12/2026 | Đọc đề bài, tài liệu hướng dẫn & rubric; nghiên cứu cơ chế SNS (Pub/Sub, Filter Policy), SQS (Queue, Visibility Timeout, DLQ, `maxReceiveCount`) và Lambda (Event Source Mapping, Concurrency ≤ 10, `LabRole`) | 2.5 | SNS, SQS, Lambda, IAM (`LabRole`) | Ghi chú nghiên cứu & mục 1 báo cáo | Phân biệt rõ vai trò SNS phân phối và SQS lưu đệm/thử lại để tránh nhầm lẫn luồng lỗi |
| 08/12/2026 | Nghiên cứu thêm DynamoDB, CloudWatch Alarm và CloudFormation; phác thảo luồng xử lý 7 bước và bảng lý do chọn dịch vụ | 2.5 | DynamoDB, CloudWatch, CloudFormation | Mục 1, mục 3 và mục 4 báo cáo | Xác định cách theo dõi DLQ qua metric và đóng gói toàn bộ tài nguyên vào 1 template CloudFormation |
| 09/12/2026 | Vẽ sơ đồ kiến trúc v1; tạo Git repo; khởi động AWS Learner Lab tại `us-east-1`, tạo thử SNS topic và SQS queue có gắn tag `Project` và `Owner`, chụp ảnh minh chứng và dọn dẹp tài nguyên test | 3.5 | SNS (`test-order-topic`), SQS (`test-order-queue`), Learner Lab (`us-east-1`) | Repo GitHub, sơ đồ kiến trúc, 2 ảnh chụp Console có Account ID/Region/ngày giờ | Ban đầu tạo nhầm 1 tag (`Key=Project`, `Value=Owner`); đã sửa thành 2 tag riêng biệt (`Project=FanOut-SNS-SQS`, `Owner=24110262`) rồi xóa tài nguyên test sau khi chụp ảnh |
| **Tổng** | | **8.5** | | | **Đạt tối thiểu 8.0 giờ/tuần** |

---

## 9. Kế hoạch tuần 2

Mục tiêu: triển khai các chức năng cốt lõi trên AWS và kiểm thử từng thành phần.

1. Chốt schema order event (`eventId`, `orderId`, `eventType`, ...) và giá trị message attribute dùng cho Filter Policy của 3 queue.
2. Tạo SNS topic `order-events`, 3 SQS queue, DLQ `order-dlq` với redrive policy, queue policy chỉ cho phép topic gửi vào, gắn tag Project/Owner.
3. Cấu hình subscription SNS → SQS kèm Filter Policy; kiểm thử lọc message (event khớp 1 queue, nhiều queue, không khớp queue nào).
4. Tạo DynamoDB table `order-processing-logs` và 3 Lambda consumer dùng `LabRole`; gắn Event Source Mapping; đặt concurrency trong giới hạn 10 và kiểm chứng hành vi.
5. Viết script publisher (CloudShell hoặc AWS CLI/Python) và kiểm thử từng thành phần; chụp bằng chứng có Account ID, Region, thời gian và lưu vào `evidence/week-2/`.
6. Commit code lên Git, cập nhật sơ đồ nếu thiết kế thay đổi, ghi worklog tuần 2, dọn dẹp tài nguyên sau mỗi buổi làm việc.
