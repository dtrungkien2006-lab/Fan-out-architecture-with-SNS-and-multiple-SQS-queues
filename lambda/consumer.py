"""Lambda consumer dùng chung cho 3 queue: inventory, payment, email.

Mỗi function chỉ khác nhau ở biến môi trường CONSUMER.
Luồng: SQS -> (Event Source Mapping) -> lambda_handler -> ghi kết quả vào DynamoDB.
"""
import json
import logging
import os
from datetime import datetime, timezone

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Cấu hình lấy từ biến môi trường của function
CONSUMER = os.environ["CONSUMER"]  # inventory | payment | email
TABLE_NAME = os.environ.get("TABLE_NAME", "order-processing-logs")

table = boto3.resource("dynamodb").Table(TABLE_NAME)


# --- Nghiệp vụ mô phỏng của từng consumer (có thể thay bằng nghiệp vụ thật sau này) ---
def handle_inventory(evt):
    parts = [f"{i.get('sku')} x {i.get('quantity')}" for i in evt.get("items", [])]
    return "Deduct stock: " + ", ".join(parts)


def handle_payment(evt):
    return f"Process payment: amount={evt.get('amount')}"


def handle_email(evt):
    return f"Send email to {evt.get('customerEmail')} about {evt.get('eventType')}"


HANDLERS = {
    "inventory": handle_inventory,
    "payment": handle_payment,
    "email": handle_email,
}

if CONSUMER not in HANDLERS:
    raise ValueError(f"CONSUMER must be one of {list(HANDLERS)}, got '{CONSUMER}'")


def process_record(record):
    """Xử lý 1 message SQS; ném exception nếu thất bại."""
    evt = json.loads(record["body"])  # raw message delivery: body chính là JSON của event
    event_id = evt["eventId"]

    # Giả lập lỗi để test retry/DLQ: chỉ consumer payment, khi event có simulateFailure = true
    if CONSUMER == "payment" and evt.get("simulateFailure") is True:
        raise RuntimeError(f"Simulated failure for event {event_id}")

    result = HANDLERS[CONSUMER](evt)
    logger.info("[%s] eventId=%s orderId=%s -> %s", CONSUMER, event_id, evt.get("orderId"), result)

    try:
        table.put_item(
            Item={
                "eventId": event_id,        # Partition key
                "consumer": CONSUMER,       # Sort key
                "orderId": evt.get("orderId"),
                "eventType": evt.get("eventType"),
                "status": "PROCESSED",
                "processedAt": datetime.now(timezone.utc).isoformat(),
                "messageId": record["messageId"],
                "result": result,
            },
            # Chỉ ghi nếu chưa có bản ghi cùng (eventId, consumer) -> chống xử lý trùng
            ConditionExpression="attribute_not_exists(eventId)",
        )
    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            logger.info("[%s] duplicate eventId=%s ignored", CONSUMER, event_id)
        else:
            raise


def lambda_handler(event, context):
    """Xử lý 1 batch; chỉ trả về các message lỗi (partial batch response)."""
    failures = []
    for record in event["Records"]:
        try:
            process_record(record)
        except Exception as e:  # noqa: BLE001
            logger.error("[%s] failed messageId=%s: %s", CONSUMER, record["messageId"], e)
            failures.append({"itemIdentifier": record["messageId"]})
    return {"batchItemFailures": failures}
