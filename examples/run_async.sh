#!/usr/bin/env bash
# Async-first REST/cURL runner for sena.mp4/ia-hybrid-scraper (AcWl2dC5coYVBgpEX).
#
# WARNING: Do NOT use `/run-sync` or `/run-sync-get-dataset-items` in production.
# Apify enforces a hard 300-second HTTP timeout on synchronous runs, which will
# fail on large queries (>10k partitions) or rate-limited Wayback diffs.
# Always use start -> poll -> paginated dataset fetch.
#
# Requirements: curl, jq, and APIFY_TOKEN exported in your environment.

set -euo pipefail

if [[ -z "${APIFY_TOKEN:-}" ]]; then
  echo "Error: APIFY_TOKEN environment variable is required." >&2
  exit 1
fi

ACTOR_ID="AcWl2dC5coYVBgpEX"
BASE_URL="https://api.apify.com/v2"
MAX_TOTAL_CHARGE_USD="0.05"
POLL_INTERVAL_SECONDS=5
MAX_POLL_ATTEMPTS=60
PAGE_LIMIT=100

INPUT_PAYLOAD='{
  "mode": "archive_search",
  "query": "collection:prelinger AND mediatype:movies",
  "maxItems": 10,
  "includeFiles": false
}'

echo "Starting async run (maxTotalChargeUsd=${MAX_TOTAL_CHARGE_USD})..."
START_RESPONSE=$(curl -sS --fail-with-body --max-time 30 -X POST \
  "${BASE_URL}/acts/${ACTOR_ID}/runs?maxTotalChargeUsd=${MAX_TOTAL_CHARGE_USD}" \
  -H "Authorization: Bearer ${APIFY_TOKEN}" \
  -H "Content-Type: application/json" \
  -d "${INPUT_PAYLOAD}")

RUN_ID=$(echo "${START_RESPONSE}" | jq -r '.data.id')
DATASET_ID=$(echo "${START_RESPONSE}" | jq -r '.data.defaultDatasetId')
echo "Run started: runId=${RUN_ID}, defaultDatasetId=${DATASET_ID}"

STATUS=""
for ((attempt = 1; attempt <= MAX_POLL_ATTEMPTS; attempt++)); do
  RUN_RESPONSE=$(curl -sS --fail-with-body --max-time 30 \
    --retry 3 --retry-delay 2 --retry-all-errors \
    "${BASE_URL}/actor-runs/${RUN_ID}" \
    -H "Authorization: Bearer ${APIFY_TOKEN}")

  STATUS=$(echo "${RUN_RESPONSE}" | jq -r '.data.status')
  echo "[poll ${attempt}/${MAX_POLL_ATTEMPTS}] runId=${RUN_ID} status=${STATUS}"

  case "${STATUS}" in
    SUCCEEDED|FAILED|ABORTED|TIMED-OUT)
      break
      ;;
    *)
      sleep "${POLL_INTERVAL_SECONDS}"
      ;;
  esac
done

if [[ "${STATUS}" != "SUCCEEDED" ]]; then
  echo "Run did not succeed (final status=${STATUS})." >&2
  exit 1
fi

echo "Fetching dataset items with offset/limit pagination..."
HEADER_FILE=$(mktemp)
trap 'rm -f "${HEADER_FILE}"' EXIT

OFFSET=0
TOTAL=0
while true; do
  ITEMS_PAGE=$(curl -sS --fail-with-body --max-time 30 \
    --retry 3 --retry-delay 2 --retry-all-errors \
    -D "${HEADER_FILE}" \
    "${BASE_URL}/datasets/${DATASET_ID}/items?offset=${OFFSET}&limit=${PAGE_LIMIT}&clean=true" \
    -H "Authorization: Bearer ${APIFY_TOKEN}")

  TOTAL_HEADER=$(awk -F': ' 'tolower($1)=="x-apify-pagination-total" {gsub(/\r/, "", $2); print $2}' "${HEADER_FILE}" | tail -n 1)
  if [[ -n "${TOTAL_HEADER}" ]]; then
    TOTAL="${TOTAL_HEADER}"
  fi

  COUNT=$(echo "${ITEMS_PAGE}" | jq 'length')
  echo "Fetched ${COUNT} items at offset=${OFFSET} (total=${TOTAL})"

  if [[ "${COUNT}" -eq 0 ]]; then
    break
  fi

  echo "${ITEMS_PAGE}" | jq '.'

  OFFSET=$((OFFSET + PAGE_LIMIT))
  if [[ "${OFFSET}" -ge "${TOTAL}" ]]; then
    break
  fi
done
