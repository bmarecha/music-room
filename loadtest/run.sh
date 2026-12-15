#!/bin/sh
set -e
COMPOSE=${COMPOSE:-docker compose}
STEPS=${STEPS:-"25 50 100 200 400"}
DURATION=${DURATION:-60s}
RESULTS=loadtest/results
mkdir -p "$RESULTS"
SUMMARY="$RESULTS/summary.md"

{
  echo "# Load test - $(date '+%Y-%m-%d %H:%M')"
  echo
  echo "## Machine"
  echo
  echo "- Host: $(uname -srm)"
  echo "- Docker: $(docker info --format '{{.NCPU}} CPU, {{.MemTotal}} bytes RAM, {{.OperatingSystem}}')"
  echo
  echo "## Results ($DURATION per step, 1 to 3 s between actions per user)"
  echo
  echo "| Users | Req/s | Median ms | p95 ms | p99 ms | Failures / requests |"
  echo "|---|---|---|---|---|---|"
} > "$SUMMARY"

AUTH_RATE_LIMIT_ATTEMPTS=1000000 $COMPOSE up -d backend
sleep 5
for USERS in $STEPS; do
  $COMPOSE --profile loadtest run --rm loadtest \
    -f /mnt/locust/locustfile.py --host http://backend:8000 --headless \
    -u "$USERS" -r 10 -t "$DURATION" --only-summary \
    --csv "/mnt/locust/results/users_$USERS" \
    --html "/mnt/locust/results/users_$USERS.html"
  $COMPOSE --profile loadtest run --rm --entrypoint python loadtest \
    /mnt/locust/summarize.py "$USERS" "/mnt/locust/results/users_${USERS}_stats.csv" >> "$SUMMARY"
done
$COMPOSE up -d backend
cat "$SUMMARY"
