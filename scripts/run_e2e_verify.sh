#!/usr/bin/env bash
# Script kiểm thử End-to-End chuẩn phục vụ chạy demo và kiểm chứng độc lập (Week 4).
# Cách dùng trên AWS CloudShell (region us-east-1):
#   bash scripts/run_e2e_verify.sh --mode filter
#   bash scripts/run_e2e_verify.sh --mode burst --count 2000 --workers 5
#   bash scripts/run_e2e_verify.sh --mode dlq
#   bash scripts/run_e2e_verify.sh --mode metrics
#   bash scripts/run_e2e_verify.sh --mode all --count 1000 --workers 5

set -euo pipefail

REGION="${AWS_REGION:-us-east-1}"
STACK_NAME="order-fanout-stack"
TABLE_NAME="order-processing-logs"
MODE="all"
BURST_COUNT=1000
WORKERS=5

while [[ $# -gt 0 ]]; do
  case "$1" in
    --mode) MODE="$2"; shift 2 ;;
    --count) BURST_COUNT="$2"; shift 2 ;;
    --workers) WORKERS="$2"; shift 2 ;;
    --region) REGION="$2"; shift 2 ;;
    --stack-name) STACK_NAME="$2"; shift 2 ;;
    *) echo "Tham số không hợp lệ: $1"; exit 1 ;;
  esac
done

wait_queues_drained() {
  echo "--> Đang chờ các SQS queue rút về 0..."
  while true; do
    local total=0
    for q in inventory payment email; do
      local url vals
      url=$(aws sqs get-queue-url --queue-name "$q" --region "$REGION" --query QueueUrl --output text)
      vals=$(aws sqs get-queue-attributes --queue-url "$url" \
        --attribute-names ApproximateNumberOfMessages ApproximateNumberOfMessagesNotVisible \
        --region "$REGION" \
        --query "Attributes.[ApproximateNumberOfMessages,ApproximateNumberOfMessagesNotVisible]" \
        --output text)
      echo -n "$q=($vals) "
      for v in $vals; do total=$((total + v)); done
    done
    echo ""
    if [[ "$total" -eq 0 ]]; then
      echo "--> Tất cả 3 consumer queue đã rút về 0!"
      break
    fi
    sleep 5
  done
}

check_stack() {
  echo "============================================================"
  echo "[0] KIỂM TRA TÀI KHOẢN & STACK CLOUDFORMATION"
  echo "============================================================"
  aws sts get-caller-identity --region "$REGION"
  date -u +"UTC Time: %Y-%m-%dT%H:%M:%SZ"
  aws cloudformation describe-stacks --stack-name "$STACK_NAME" --region "$REGION" \
    --query "Stacks[0].{Status:StackStatus,ResourcesCount:length(Outputs)}" --output table
  local iam_count
  iam_count=$(aws cloudformation list-stack-resources --stack-name "$STACK_NAME" --region "$REGION" \
    --query "length(StackResourceSummaries[?starts_with(ResourceType,'AWS::IAM::')])" --output text)
  echo "Số tài nguyên AWS::IAM::* trong stack: $iam_count (yêu cầu: 0)"
}

run_filter_test() {
  echo "============================================================"
  echo "[1] KIỂM THỬ LỌC 5 LOẠI EVENT (CÓ order_viewed)"
  echo "============================================================"
  for t in order_created order_paid order_cancelled order_shipped order_viewed; do
    python3 scripts/publisher.py --count 1 --type "$t" --log "filter-${t}.csv"
  done
  sleep 8
  wait_queues_drained
  aws dynamodb scan --table-name "$TABLE_NAME" --region "$REGION" \
    --query "Items[*].[eventType.S, consumer.S, lagMs.N, status.S]" --output table
  echo "(Kỳ vọng khi chạy trên bảng trống: đúng 8 dòng = 3 created + 2 paid + 2 cancelled + 1 shipped + 0 viewed)"
}

run_burst_test() {
  echo "============================================================"
  echo "[2] KIỂM THỬ BURST ($BURST_COUNT EVENTS, WORKERS=$WORKERS)"
  echo "============================================================"
  echo "--- Số bản ghi DynamoDB TRƯỚC burst ---"
  python3 scripts/verify_burst.py --table "$TABLE_NAME" --region "$REGION"

  local csv_file="burst-${BURST_COUNT}-$(date -u +%Y%m%dT%H%M%SZ).csv"
  echo "--- Đang bắn burst $BURST_COUNT events ---"
  python3 scripts/publisher.py --count "$BURST_COUNT" --type mix --workers "$WORKERS" --log "$csv_file"

  wait_queues_drained
  sleep 5
  echo "--- Đối chiếu kết quả SAU burst ---"
  python3 scripts/verify_burst.py --table "$TABLE_NAME" --region "$REGION" --expected-csv "$csv_file"
}

run_dlq_test() {
  echo "============================================================"
  echo "[3] KIỂM THỬ LỖI GIẢ LẬP -> RETRY (5x60s) -> DLQ -> ALARM"
  echo "============================================================"
  echo "Publish UTC time: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  python3 scripts/publisher.py --count 1 --type order_paid --simulate-failure --log dlq-test.csv
  echo ""
  echo "--> Chờ 6-7 phút để message thử lại 5 lần (mỗi lần 60s), chuyển sang order-dlq và bật order-dlq-alarm."
  echo "--> Sau 6 phút, chạy lệnh sau để xem 5 dấu thời gian receiveCount=1..5:"
  echo "    aws logs filter-log-events --log-group-name /aws/lambda/consumer-payment --filter-pattern receiveCount --region $REGION --query 'events[*].[timestamp,message]' --output text"
}

run_metrics_summary() {
  echo "============================================================"
  echo "[4] TRUY XUẤT CLOUDWATCH METRICS (30 PHÚT GẦN NHẤT)"
  echo "============================================================"
  python3 - "$REGION" <<'EOF'
import sys
from datetime import datetime, timedelta, timezone
import boto3

region = sys.argv[1]
cw = boto3.client("cloudwatch", region_name=region)
end = datetime.now(timezone.utc)
start = end - timedelta(minutes=30)

def get_stat(ns, metric, dim_name, dim_val, stat):
    res = cw.get_metric_statistics(
        Namespace=ns, MetricName=metric,
        Dimensions=[{"Name": dim_name, "Value": dim_val}],
        StartTime=start, EndTime=end, Period=60, Statistics=[stat],
    )
    pts = [p[stat] for p in res.get("Datapoints", [])]
    if not pts:
        return 0
    if stat == "Sum":
        return sum(pts)
    if stat == "Maximum":
        return max(pts)
    return sum(pts) / len(pts)

print(f"Window UTC: {start.strftime('%H:%M:%S')} -> {end.strftime('%H:%M:%S')}\n")
print("| Consumer | Max ConcurrentExecutions | Sum Throttles | Sum Invocations | Sum Errors | Avg Duration (ms) | Sum SQS Sent |")
print("| :--- | :---: | :---: | :---: | :---: | :---: | :---: |")
for c in ["inventory", "payment", "email"]:
    fn = f"consumer-{c}"
    conc = int(get_stat("AWS/Lambda", "ConcurrentExecutions", "FunctionName", fn, "Maximum"))
    throt = int(get_stat("AWS/Lambda", "Throttles", "FunctionName", fn, "Sum"))
    inv = int(get_stat("AWS/Lambda", "Invocations", "FunctionName", fn, "Sum"))
    err = int(get_stat("AWS/Lambda", "Errors", "FunctionName", fn, "Sum"))
    dur = get_stat("AWS/Lambda", "Duration", "FunctionName", fn, "Average")
    sent = int(get_stat("AWS/SQS", "NumberOfMessagesSent", "QueueName", c, "Sum"))
    print(f"| {c} | {conc} | {throt} | {inv} | {err} | {dur:.1f} | {sent} |")
EOF
}

check_stack
case "$MODE" in
  filter)  run_filter_test ;;
  burst)   run_burst_test ;;
  dlq)     run_dlq_test ;;
  metrics) run_metrics_summary ;;
  all)
    run_burst_test
    run_filter_test
    run_dlq_test
    run_metrics_summary
    ;;
  *) echo "Mode không hợp lệ: $MODE (chọn: filter | burst | dlq | metrics | all)"; exit 1 ;;
esac
