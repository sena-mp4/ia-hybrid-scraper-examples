"""Async-first Apify runner for sena.mp4/ia-hybrid-scraper (AcWl2dC5coYVBgpEX).

Demonstrates the recommended start -> poll -> paginated dataset fetch pattern
with an explicit spend guardrail (maxTotalChargeUsd=0.05) and a finite poll cap.

WARNING: Avoid synchronous endpoints (`/run-sync` or `/run-sync-get-dataset-items`)
in production. Apify enforces a hard 300-second HTTP timeout on sync runs, which
will drop connections on large queries (>10k partitions) or rate-limited
`wayback_diff_markdown` / `wayback_cdx` runs. Always start runs asynchronously
and poll `/v2/actor-runs/{runId}` until a terminal status is reached.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
from typing import Any

import httpx

ACTOR_ID = "AcWl2dC5coYVBgpEX"  # sena.mp4~ia-hybrid-scraper
BASE_URL = "https://api.apify.com/v2"

MAX_TOTAL_CHARGE_USD = 0.05
POLL_INTERVAL_SECONDS = 5
MAX_POLL_ATTEMPTS = 60  # 60 * 5s = 5 minutes max wait
PAGE_LIMIT = 100
MAX_HTTP_RETRIES = 3
RETRY_BASE_DELAY_SECONDS = 1.0

TERMINAL_STATUSES = {"SUCCEEDED", "FAILED", "ABORTED", "TIMED-OUT"}

DEFAULT_INPUT: dict[str, Any] = {
    "mode": "archive_search",
    "query": "collection:prelinger AND mediatype:movies",
    "maxItems": 10,
    "includeFiles": False,
}


def _retry_delay(resp: httpx.Response | None, attempt: int, base_delay: float) -> float:
    """Compute retry delay, honoring Retry-After when numeric."""
    if resp is not None:
        retry_after = resp.headers.get("Retry-After")
        if retry_after is not None:
            try:
                return max(float(retry_after), 0.0)
            except ValueError:
                pass
    return base_delay * (2**attempt)


async def request_with_retry(
    client: httpx.AsyncClient,
    method: str,
    url: str,
    max_retries: int = MAX_HTTP_RETRIES,
    base_delay: float = RETRY_BASE_DELAY_SECONDS,
    **kwargs: Any,
) -> httpx.Response:
    """Execute an HTTP request, retrying on 429, 5xx, timeouts, and request errors."""
    for attempt in range(max_retries + 1):
        try:
            resp = await client.request(method, url, **kwargs)
        except (httpx.TimeoutException, httpx.RequestError):
            if attempt >= max_retries:
                raise
            await asyncio.sleep(_retry_delay(None, attempt, base_delay))
            continue

        if resp.status_code == 429 or 500 <= resp.status_code < 600:
            if attempt < max_retries:
                await asyncio.sleep(_retry_delay(resp, attempt, base_delay))
                continue

        resp.raise_for_status()
        return resp

    raise RuntimeError("Unreachable retry loop exit")


async def start_run(
    client: httpx.AsyncClient,
    actor_input: dict[str, Any],
    max_total_charge_usd: float = MAX_TOTAL_CHARGE_USD,
) -> dict[str, Any]:
    """Start an asynchronous Actor run with a spend cap."""
    resp = await request_with_retry(
        client,
        "POST",
        f"{BASE_URL}/acts/{ACTOR_ID}/runs",
        params={"maxTotalChargeUsd": max_total_charge_usd},
        json=actor_input,
    )
    return resp.json()["data"]


async def poll_run(
    client: httpx.AsyncClient,
    run_id: str,
    poll_interval: int = POLL_INTERVAL_SECONDS,
    max_attempts: int = MAX_POLL_ATTEMPTS,
) -> dict[str, Any]:
    """Poll run status until a terminal state or finite poll cap is reached."""
    for attempt in range(1, max_attempts + 1):
        resp = await request_with_retry(client, "GET", f"{BASE_URL}/actor-runs/{run_id}")
        run_data = resp.json()["data"]
        status = run_data["status"]
        print(f"[poll {attempt}/{max_attempts}] runId={run_id} status={status}")

        if status in TERMINAL_STATUSES:
            return run_data

        await asyncio.sleep(poll_interval)

    raise TimeoutError(
        f"Run {run_id} did not reach a terminal status after {max_attempts} polls."
    )


async def fetch_dataset_items(
    client: httpx.AsyncClient,
    dataset_id: str,
    page_limit: int = PAGE_LIMIT,
) -> list[dict[str, Any]]:
    """Fetch all dataset items using X-Apify-Pagination-Total offset pagination."""
    items: list[dict[str, Any]] = []
    offset = 0

    while True:
        resp = await request_with_retry(
            client,
            "GET",
            f"{BASE_URL}/datasets/{dataset_id}/items",
            params={"offset": offset, "limit": page_limit, "clean": "true"},
        )
        total = int(resp.headers.get("X-Apify-Pagination-Total", 0))
        batch = resp.json()
        if not batch:
            break

        items.extend(batch)
        offset += page_limit
        if offset >= total:
            break

    return items


async def main() -> int:
    token = os.environ.get("APIFY_TOKEN")
    if not token:
        print("Error: APIFY_TOKEN environment variable is required.", file=sys.stderr)
        return 1

    headers = {"Authorization": f"Bearer {token}"}
    try:
        async with httpx.AsyncClient(headers=headers, timeout=30.0) as client:
            run_data = await start_run(client, DEFAULT_INPUT)
            run_id = run_data["id"]
            print(f"Started run: {run_id} (maxTotalChargeUsd={MAX_TOTAL_CHARGE_USD})")

            final_run = await poll_run(client, run_id)
            status = final_run["status"]

            if status != "SUCCEEDED":
                print(
                    f"Run ended with non-success status={status}: "
                    f"{final_run.get('statusMessage', 'no statusMessage')}",
                    file=sys.stderr,
                )
                return 1

            dataset_id = final_run["defaultDatasetId"]
            items = await fetch_dataset_items(client, dataset_id)
            print(f"Fetched {len(items)} items from dataset {dataset_id}.")
            print(json.dumps(items[:2], indent=2, ensure_ascii=False))
            return 0
    except (httpx.HTTPError, TimeoutError, KeyError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
