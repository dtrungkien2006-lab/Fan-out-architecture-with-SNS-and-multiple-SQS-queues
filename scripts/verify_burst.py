import argparse
import csv
import math
import os
from datetime import datetime

import boto3

TABLE_NAME = "order-processing-logs"
REGION = os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION") or "us-east-1"
CONSUMERS = ["inventory", "payment", "email"]
ROUTES = {
    "order_created": ["inventory", "payment", "email"],
    "order_paid": ["payment", "email"],
    "order_cancelled": ["inventory", "email"],
    "order_shipped": ["email"],
    "order_viewed": [],
}


def scan_all_items(table_name, region):
    """Quét toàn bộ bảng DynamoDB (hỗ trợ phân trang khi dữ liệu > 1 MB)."""
    table = boto3.resource("dynamodb", region_name=region).Table(table_name)
    items = []
    kwargs = {
        "ProjectionExpression": "eventId, consumer, eventType, sentTimestamp, lagMs, processedAt",
    }
    while True:
        resp = table.scan(**kwargs)
        items.extend(resp.get("Items", []))
        if "LastEvaluatedKey" not in resp:
            break
        kwargs["ExclusiveStartKey"] = resp["LastEvaluatedKey"]
    return items


def load_expected_from_csv(csv_path):
    """Đọc file publish-log-*.csv và tính tập (eventId, consumer) kỳ vọng."""
    expected_pairs = set()
    expected_counts = {c: 0 for c in CONSUMERS}
    total_events = 0
    with open(csv_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            total_events += 1
            eid = row["eventId"]
            etype = row["eventType"]
            for c in ROUTES.get(etype, []):
                expected_pairs.add((eid, c))
                expected_counts[c] += 1
    return total_events, expected_counts, expected_pairs


def percentile(sorted_vals, p):
    """Tính phân vị thứ p (ví dụ p=95) trên danh sách đã sắp xếp."""
    if not sorted_vals:
        return 0
    idx = math.ceil((p / 100.0) * len(sorted_vals)) - 1
    idx = max(0, min(idx, len(sorted_vals) - 1))
    return sorted_vals[idx]


def parse_iso_to_ms(iso_str):
    return int(datetime.fromisoformat(iso_str).timestamp() * 1000)


def main():
    parser = argparse.ArgumentParser(description="Đếm bản ghi và tính lag/throughput từng consumer từ DynamoDB")
    parser.add_argument("--table", default=TABLE_NAME, help="Tên bảng DynamoDB (mặc định: order-processing-logs)")
    parser.add_argument("--region", default=REGION, help="AWS Region (mặc định: us-east-1)")
    parser.add_argument("--expected-csv", help="Đường dẫn file publish-log-*.csv để đối chiếu mất message")
    args = parser.parse_args()

    items = scan_all_items(args.table, args.region)
    by_consumer = {c: [] for c in CONSUMERS}
    actual_pairs = set()
    for it in items:
        c = it.get("consumer")
        if c in by_consumer:
            by_consumer[c].append(it)
            actual_pairs.add((it.get("eventId"), c))

    print(f"Bảng DynamoDB: {args.table} ({args.region})")
    print(f"Tổng số bản ghi hiện có: {len(items)}")
    for c in CONSUMERS:
        print(f"  - {c}: {len(by_consumer[c])}")

    if not items:
        print("Bảng đang trống (0 bản ghi) -> Sẵn sàng cho burst test!")
        return

    # Đối chiếu với file CSV nếu có
    expected_counts = None
    if args.expected_csv:
        total_events, expected_counts, expected_pairs = load_expected_from_csv(args.expected_csv)
        missing = expected_pairs - actual_pairs
        extra = actual_pairs - expected_pairs
        loss_pct = (len(missing) / len(expected_pairs) * 100.0) if expected_pairs else 0.0
        print(f"\nĐối chiếu với {args.expected_csv} ({total_events} events đã publish):")
        print(f"  - Kỳ vọng tổng: {len(expected_pairs)} bản ghi")
        print(f"  - Thực tế tổng: {len(actual_pairs)} bản ghi")
        print(f"  - Thiếu (message loss): {len(missing)} ({loss_pct:.2f}%)")
        if extra:
            print(f"  - Dư (từ lần chạy trước): {len(extra)}")

    # Tính lag (min, avg, p95, max) và throughput xử lý của từng consumer
    print("\n### Bảng kết quả Burst Test (sẵn sàng dán vào báo cáo Markdown)\n")
    if expected_counts is not None:
        print("| Consumer | Kỳ vọng | Thực tế | Lag min (ms) | Lag avg (ms) | Lag p95 (ms) | Lag max (ms) | Thời gian xử lý (s) | Throughput (msg/s) |")
        print("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
    else:
        print("| Consumer | Bản ghi | Lag min (ms) | Lag avg (ms) | Lag p95 (ms) | Lag max (ms) | Thời gian xử lý (s) | Throughput (msg/s) |")
        print("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")

    all_lags = []
    min_sent_all, max_proc_all = None, None
    for c in CONSUMERS:
        rows = by_consumer[c]
        lags = sorted(int(r["lagMs"]) for r in rows if "lagMs" in r)
        all_lags.extend(lags)
        sent_list = [int(r["sentTimestamp"]) for r in rows if "sentTimestamp" in r]
        proc_list = [parse_iso_to_ms(r["processedAt"]) for r in rows if "processedAt" in r]

        if sent_list and proc_list:
            min_s, max_p = min(sent_list), max(proc_list)
            min_sent_all = min_s if min_sent_all is None else min(min_sent_all, min_s)
            max_proc_all = max_p if max_proc_all is None else max(max_proc_all, max_p)
            span_s = max(0.001, (max_p - min_s) / 1000.0)
            tput = len(rows) / span_s
        else:
            span_s, tput = 0.0, 0.0

        lag_min = lags[0] if lags else 0
        lag_avg = (sum(lags) / len(lags)) if lags else 0.0
        lag_p95 = percentile(lags, 95)
        lag_max = lags[-1] if lags else 0

        if expected_counts is not None:
            print(f"| {c} | {expected_counts[c]} | {len(rows)} | {lag_min} | {lag_avg:.1f} | {lag_p95} | {lag_max} | {span_s:.2f} | {tput:.1f} |")
        else:
            print(f"| {c} | {len(rows)} | {lag_min} | {lag_avg:.1f} | {lag_p95} | {lag_max} | {span_s:.2f} | {tput:.1f} |")

    if all_lags and min_sent_all is not None and max_proc_all is not None:
        all_lags.sort()
        total_span = max(0.001, (max_proc_all - min_sent_all) / 1000.0)
        total_tput = len(items) / total_span
        if expected_counts is not None:
            print(f"| **Tổng** | **{sum(expected_counts.values())}** | **{len(items)}** | **{all_lags[0]}** | **{sum(all_lags)/len(all_lags):.1f}** | **{percentile(all_lags, 95)}** | **{all_lags[-1]}** | **{total_span:.2f}** | **{total_tput:.1f}** |")
        else:
            print(f"| **Tổng** | **{len(items)}** | **{all_lags[0]}** | **{sum(all_lags)/len(all_lags):.1f}** | **{percentile(all_lags, 95)}** | **{all_lags[-1]}** | **{total_span:.2f}** | **{total_tput:.1f}** |")


if __name__ == "__main__":
    main()
