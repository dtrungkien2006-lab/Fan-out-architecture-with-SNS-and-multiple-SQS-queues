# Order event schema và Filter Policy

Tài liệu này ghi lại thiết kế đã chốt cho tuần 2: cấu trúc order event, giá trị message attribute dùng để lọc, và Filter Policy của 3 queue.

## 1. Order event (body của message, dạng JSON)

| Trường | Kiểu | Bắt buộc | Mô tả |
| --- | --- | :---: | --- |
| `eventId` | String (UUID) | ✔ | Mã duy nhất của mỗi event; là Partition Key của bảng DynamoDB |
| `orderId` | String | ✔ | Mã đơn hàng (ví dụ `ORD1234`) |
| `eventType` | String | ✔ | Loại event (xem mục 2) |
| `items` | Array | ✔ | Danh sách `{sku, quantity}` |
| `amount` | Number | ✔ | Giá trị đơn hàng |
| `customerEmail` | String | ✔ | Email khách hàng |
| `createdAt` | String (ISO 8601) | ✔ | Thời điểm tạo event |
| `simulateFailure` | Boolean | | Nếu `true`, consumer `payment` cố tình báo lỗi (dùng để test retry/DLQ) |

Ví dụ:

```json
{
  "eventId": "3f0c1b5e-0d2a-4c7e-9a43-1d6f5c0b7a11",
  "orderId": "ORD1234",
  "eventType": "order_created",
  "items": [{"sku": "SKU01", "quantity": 2}],
  "amount": 250000,
  "customerEmail": "khach@example.com",
  "createdAt": "2026-12-16T10:00:00+00:00"
}
```

## 2. Message attribute dùng để lọc

Chỉ dùng một attribute: `eventType` (DataType `String`). Nội dung body không tham gia lọc. Filter Policy áp dụng trên message attributes (scope `MessageAttributes`).

| `eventType` | Ý nghĩa | inventory | payment | email | Số queue nhận |
| --- | --- | :---: | :---: | :---: | :---: |
| `order_created` | Đơn mới tạo | ✔ | ✔ | ✔ | 3 |
| `order_paid` | Đã thanh toán | | ✔ | ✔ | 2 |
| `order_cancelled` | Đơn bị hủy | ✔ | | ✔ | 2 |
| `order_shipped` | Đã giao vận | | | ✔ | 1 |
| giá trị khác (ví dụ `order_viewed`) | Dùng để test | | | | 0 |

## 3. Filter Policy của từng subscription

- **inventory:** `{"eventType": ["order_created", "order_cancelled"]}`
- **payment:** `{"eventType": ["order_created", "order_paid"]}`
- **email:** `{"eventType": ["order_created", "order_paid", "order_cancelled", "order_shipped"]}`

Các giá trị này sẽ là tham số `FilterPolicy` của từng queue trong template CloudFormation (tuần 3).

## 4. Cấu hình liên quan

- Subscription bật **Raw message delivery**: body của message trong SQS chính là JSON của event, không bọc thêm lớp JSON của SNS.
- Khóa của bảng DynamoDB `order-processing-logs`: Partition Key `eventId`, Sort Key `consumer` (`inventory` | `payment` | `email`). Ghi có điều kiện `attribute_not_exists(eventId)` để không xử lý trùng.
