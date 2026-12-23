"""Publisher: sinh order event và gửi lên SNS topic order-events.

Ví dụ (chạy trong AWS CloudShell, region us-east-1):
    python3 scripts/publisher.py --count 1 --type order_created
    python3 scripts/publisher.py --count 200 --type mix
    python3 scripts/publisher.py --count 2000 --type mix --workers 5
    python3 scripts/publisher.py --count 1 --type order_paid --simulate-failure
"""
import argparse
import csv
import json
import os
import random
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

import boto3
from botocore.config import Config

TOPIC_NAME = "order-events"
REGION = os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION") or "us-east-1"
BATCH_SIZE = 10      # SNS publish_batch nhận tối đa 10 message mỗi lần gọi
MAX_RETRIES = 3      # số lần thử lại cho các message gửi lỗi

# Các loại event và queue kỳ vọng nhận 
ROUTES = {
    "order_created": ["inventory", "payment", "email"],
    "order_paid": ["payment", "email"],
    "order_cancelled": ["inventory", "email"],
    "order_shipped": ["email"],
    "order_viewed": [],  # không khớp filter nào, dùng để test
}
# Tỉ lệ khi chọn --type mix
MIX_WEIGHTS = {
    "order_created": 40,
    "order_paid": 30,
    "order_cancelled": 20,
    "order_shipped": 10,
}
QUEUES = ["inventory", "payment", "email"]


def find_topic_arn(sns, topic_arn_arg):
    """Lấy ARN theo thứ tự: tham số -> biến môi trường TOPIC_ARN -> tìm theo tên topic."""
    if topic_arn_arg:
        return topic_arn_arg
    if os.environ.get("TOPIC_ARN"):
        return os.environ["TOPIC_ARN"]
    paginator = sns.get_paginator("list_topics")
    for page in paginator.paginate():
        for topic in page["Topics"]:
            if topic["TopicArn"].split(":")[-1] == TOPIC_NAME:
                return topic["TopicArn"]
    sys.exit(f"Không tìm thấy topic '{TOPIC_NAME}'. Hãy truyền --topic-arn.")


def make_event(event_type, simulate_failure):
    """Tạo 1 order event theo schema."""
    event = {
        "eventId": str(uuid.uuid4()),
        "orderId": f"ORD{random.randint(1000, 9999)}",
        "eventType": event_type,
        "items": [{"sku": f"SKU{random.randint(1, 5):02d}", "quantity": random.randint(1, 3)}],
        "amount": random.randint(50, 500) * 1000,
        "customerEmail": "khach@example.com",
        "createdAt": datetime.now(timezone.utc).isoformat(),
    }
    if simulate_failure:
        event["simulateFailure"] = True
    return event


def to_entry(index, event):
    """Chuyển event thành 1 entry của publish_batch (eventType nằm trong message attributes để lọc)."""
    return {
        "Id": str(index),
        "Message": json.dumps(event),
        "MessageAttributes": {
            "eventType": {"DataType": "String", "StringValue": event["eventType"]}
        },
    }


def publish_batch_with_retry(sns, topic_arn, entries):
    """Gửi 1 nhóm entry; thử lại các entry lỗi. Trả về (ids thành công, số entry cuối cùng vẫn lỗi)."""
    pending = entries
    succeeded = set()
    for _ in range(MAX_RETRIES):
        response = sns.publish_batch(TopicArn=topic_arn, PublishBatchRequestEntries=pending)
        succeeded.update(item["Id"] for item in response.get("Successful", []))
        failed_ids = {item["Id"] for item in response.get("Failed", [])}
        if not failed_ids:
            return succeeded, 0
        pending = [entry for entry in pending if entry["Id"] in failed_ids]
        time.sleep(0.5)
    return succeeded, len(pending)


def main():
    parser = argparse.ArgumentParser(description="Publish order events lên SNS topic order-events")
    parser.add_argument("--count", type=int, default=10, help="số event cần gửi")
    parser.add_argument("--type", default="mix", choices=list(ROUTES) + ["mix"],
                        help="eventType cần gửi, hoặc 'mix' để trộn theo tỉ lệ mặc định")
    parser.add_argument("--simulate-failure", action="store_true",
                        help="gắn simulateFailure=true vào event (consumer payment sẽ cố tình lỗi)")
    parser.add_argument("--workers", type=int, default=1,
                        help="số luồng gửi song song (mặc định 1; tăng lên 5 khi burst lớn)")
    parser.add_argument("--topic-arn", help="ARN của topic (mặc định tự tìm theo tên order-events)")
    parser.add_argument("--log", help="đường dẫn file CSV ghi các event đã gửi")
    args = parser.parse_args()
    if args.count < 1:
        sys.exit("--count phải >= 1")
    if args.workers < 1:
        sys.exit("--workers phải >= 1")

    sns = boto3.client(
        "sns",
        region_name=REGION,
        config=Config(max_pool_connections=max(10, args.workers * 2)),
    )
    topic_arn = find_topic_arn(sns, args.topic_arn)

    # Sinh danh sách event
    if args.type == "mix":
        types = random.choices(list(MIX_WEIGHTS), weights=list(MIX_WEIGHTS.values()), k=args.count)
    else:
        types = [args.type] * args.count
    events = [make_event(t, args.simulate_failure) for t in types]
    entries_by_id = {str(i): to_entry(i, e) for i, e in enumerate(events)}
    events_by_id = {str(i): e for i, e in enumerate(events)}

    # Chia thành các batch tối đa 10 message
    ids = list(entries_by_id)
    chunks = [ids[pos:pos + BATCH_SIZE] for pos in range(0, len(ids), BATCH_SIZE)]

    start = time.perf_counter()
    published, failed_total = [], 0

    if args.workers == 1:
        for chunk_ids in chunks:
            ok_ids, failed = publish_batch_with_retry(sns, topic_arn, [entries_by_id[i] for i in chunk_ids])
            published.extend(events_by_id[i] for i in chunk_ids if i in ok_ids)
            failed_total += failed
    else:
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = {
                pool.submit(publish_batch_with_retry, sns, topic_arn, [entries_by_id[i] for i in chunk_ids]): chunk_ids
                for chunk_ids in chunks
            }
            for fut in as_completed(futures):
                chunk_ids = futures[fut]
                ok_ids, failed = fut.result()
                published.extend(events_by_id[i] for i in chunk_ids if i in ok_ids)
                failed_total += failed

    elapsed = time.perf_counter() - start

    # Ghi log các event đã gửi thành công (để đối chiếu với DynamoDB sau burst test)
    log_path = args.log or f"publish-log-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.csv"
    with open(log_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["eventId", "eventType"])
        for e in published:
            writer.writerow([e["eventId"], e["eventType"]])

    # Tính số bản ghi kỳ vọng ở từng queue theo ROUTES
    expected = {q: 0 for q in QUEUES}
    for e in published:
        for q in ROUTES[e["eventType"]]:
            expected[q] += 1

    print(f"Topic: {topic_arn}")
    print(f"Đã gửi thành công: {len(published)}/{args.count} event (workers={args.workers}, lỗi cuối cùng: {failed_total})")
    print(f"Thời gian: {elapsed:.2f} giây, tốc độ: {len(published) / elapsed:.1f} message/giây")
    print("Số bản ghi kỳ vọng trong DynamoDB:")
    for q in QUEUES:
        print(f"  {q}: {expected[q]}")
    print(f"  tổng: {sum(expected.values())}")
    print(f"Đã ghi log: {log_path}")


if __name__ == "__main__":
    main()
