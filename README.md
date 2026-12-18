# ia-hybrid-scraper — Usage Examples

Ready-to-use **input payloads**, **real sample outputs**, and **async-first integration examples** for the [**Internet Archive Hybrid Scraper (Catalog + OCR + Wayback Diff)**](https://console.apify.com/actors/AcWl2dC5coYVBgpEX) Actor on Apify.

This Actor queries the **Internet Archive** and the **Wayback Machine** across four modes with zero headless browser overhead and no paid proxies required by default. Each run writes one structured JSON item per result into the run's default dataset.

- **Apify Console:** <https://console.apify.com/actors/AcWl2dC5coYVBgpEX>
- **Actor ID:** `AcWl2dC5coYVBgpEX` (`sena.mp4/ia-hybrid-scraper`)
- **Scope:** This repository contains **documentation, input templates, sample outputs, and client examples only** — private Actor source code is not published here.

> *Independent tool using public Internet Archive and Wayback Machine APIs; not affiliated with or endorsed by the Internet Archive.*

## Modes

| `mode` | Purpose | Key Parameters |
| --- | --- | --- |
| `archive_search` | Searches the Internet Archive catalog (`advancedsearch.php`): identifier, title, creators, year, mediatype, description, and detail/download URLs. | `query` (advancedsearch syntax, e.g., `collection:prelinger AND mediatype:movies`), `maxItems`, `includeFiles`, `sort` |
| `archive_ocr_search` | Searches full-text/OCR inside digitized books and texts, returning matching text `snippets` with page numbers. | `query` (free text, e.g., `moon landing`), `maxItems` |
| `wayback_cdx` | Returns raw Wayback Machine CDX index rows for a URL: timestamp, original URL, HTTP status, mimetype, digest, byte length, and replay link. | `url`, `maxItems`, `matchType` (`exact`/`prefix`/`host`/`domain`), `fromDate`, `toDate`, `collapse`, `statusFilter` |
| `wayback_diff_markdown` | Fetches consecutive Wayback snapshots of a page, converts each to Markdown, and produces a **unified diff per snapshot pair**. | `url`, `maxSnapshots` (2–10), `fromDate`, `toDate`, `statusFilter` |

Notes:

- `query` is required for `archive_*` modes and ignored for `wayback_*` modes.
- `url` is required for `wayback_*` modes and ignored for `archive_*` modes.
- `proxyConfiguration` is optional and disabled by default (`{"useApifyProxy": false}`); no proxy is needed for `archive_*` or light `wayback_*` runs. Heavy/bulk `wayback_*` runs may encounter `web.archive.org` HTTP 429 rate limits on datacenter IPs and can optionally enable Apify Proxy.

## Apify Cloud Benchmarks (512 MB RAM)

Measured on Apify Cloud (512 MB RAM container, default settings):

| Mode & Input | Duration | Peak RAM | Output | Compute Units |
| --- | --- | --- | --- | --- |
| `archive_search` (`includeFiles: true`, `maxItems=5`) | 6.89s | 88.7 MB | 5 items | 0.0010 CU |
| `archive_ocr_search` (`maxItems=5`) | 25.48s | 57.3 MB | 5 items | 0.0035 CU |
| `wayback_cdx` (no proxy, `maxItems=10`, `iana.org`) | 19.84s | 54.9 MB | 10 items | 0.0028 CU |
| `wayback_diff_markdown` (no proxy, `maxSnapshots=3`, `iana.org`) | 33.90s | 55.4 MB | 2 diffs | 0.0047 CU |
| `archive_search` (empty query) | 2.01s | 53.4 MB | 0 items | 0.0003 CU |

## Async-First Execution & Spend Guardrails

> [!WARNING]
> **Avoid `run-sync` / `run-sync-get-dataset-items` in production.**
> Apify enforces a hard **300-second HTTP timeout** on synchronous runs. Large catalog queries (>10k partitions) or rate-limited `wayback_diff_markdown` / `wayback_cdx` runs can exceed 300 seconds and drop the connection before returning results.

Always use the **async-first pattern**:

1. **Start** the run via `POST /v2/acts/AcWl2dC5coYVBgpEX/runs?maxTotalChargeUsd=0.05` (passing `maxTotalChargeUsd` as an explicit spend guardrail).
2. **Poll** `GET /v2/actor-runs/{runId}` with a finite poll cap until a terminal status is reached (`SUCCEEDED`, `FAILED`, `ABORTED`, or `TIMED-OUT`).
3. **Fetch** results via `GET /v2/datasets/{defaultDatasetId}/items` using `offset` and `limit` pagination.

### Integration Examples (`examples/`)

| Example | Stack | Description |
| --- | --- | --- |
| [`examples/run_async.py`](examples/run_async.py) | Python (`httpx` + `asyncio`) | Starts a run with `maxTotalChargeUsd=0.05`, polls with a finite attempt cap and terminal status handling, and fetches paginated dataset items. |
| [`examples/run_async.sh`](examples/run_async.sh) | Bash (`curl` + `jq`) | REST/cURL workflow using `$APIFY_TOKEN`, polling `/v2/actor-runs/{runId}` and paginating `/v2/datasets/{defaultDatasetId}/items`. |
| [`examples/n8n_async_workflow.json`](examples/n8n_async_workflow.json) | n8n (`executionOrder: "v1"`) | Importable n8n workflow: Manual Trigger -> Start Actor Run -> Wait -> Poll Run Status -> Switch (`SUCCEEDED` / `FAILED`\|`ABORTED`\|`TIMED-OUT` / loop back to Wait) -> Fetch Dataset Items or Stop and Error. Uses `$env.APIFY_TOKEN` (no hardcoded secrets). |

### Running in the Apify Console

1. Open the Actor in Apify Console: <https://console.apify.com/actors/AcWl2dC5coYVBgpEX>.
2. Click **Try for free** / **Start** to open the input form.
3. Copy the contents of any file in [`inputs/`](inputs/) and paste it into the **JSON** editor.
4. Click **Start** and inspect results in the **Output** (Dataset) tab.

## Input Templates (`inputs/`)

All templates use only fields defined in the Actor's `input_schema.json`.

| File | Mode | Summary |
| --- | --- | --- |
| [`inputs/archive_search.json`](inputs/archive_search.json) | `archive_search` | Prelinger Archive films (`collection:prelinger AND mediatype:movies`), 10 items. |
| [`inputs/archive_ocr_search.json`](inputs/archive_ocr_search.json) | `archive_ocr_search` | Full-text OCR search for `moon landing`, 10 items. |
| [`inputs/wayback_cdx.json`](inputs/wayback_cdx.json) | `wayback_cdx` | Daily collapsed captures (`collapse: "timestamp:8"`) for `https://example.com`, 15 rows. |
| [`inputs/wayback_diff_markdown.json`](inputs/wayback_diff_markdown.json) | `wayback_diff_markdown` | Markdown diff across up to 3 snapshots of `https://example.com`. |

## Sample Outputs (`sample-outputs/`)

Each file is a JSON array (Apify dataset export) containing 1–2 **real** items captured from live Actor runs against the Internet Archive and Wayback Machine, formatted with `indent=2` and preserving the `charged` billing metadata field as emitted (matching `dataset_schema.json` 1:1). No data has been fabricated or edited.

| File | Items | Contents |
| --- | --- | --- |
| [`sample-outputs/archive_search.sample.json`](sample-outputs/archive_search.sample.json) | 1 | Prelinger catalog item: `identifier`, `title`, `creator`, `date`, `year`, `subject`, `mediatype`, `collection`, `language`, `description`, `size_bytes`, `is_lending_restricted`, `license_url`, `download_url`, `details_url`, `files`, `source`, `mode`, `charged`. |
| [`sample-outputs/archive_ocr_search.sample.json`](sample-outputs/archive_ocr_search.sample.json) | 1 | OCR hit for `"moon landing"`: `identifier`, `page_num`, `filename`, deduplicated `snippets`, `mode`, `charged`. |
| [`sample-outputs/wayback_cdx.sample.json`](sample-outputs/wayback_cdx.sample.json) | 2 | Two Wayback CDX index rows for `example.com`: `timestamp`, `url`, `mimetype`, `status_code`, `digest`, `length`, `wayback_url`, `mode`, `charged`. |
| [`sample-outputs/wayback_diff_markdown.sample.json`](sample-outputs/wayback_diff_markdown.sample.json) | 2 | Two consecutive snapshot pairs with `mode`, `url`, `from_timestamp`, `to_timestamp`, replay URLs, `digest_before`/`digest_after`, `changed`, `lines_added`, `lines_removed`, unified `diff`, `diff_truncated`, `markdown_chars_before`/`markdown_chars_after`, `charged`. |

> These samples come from real Internet Archive and Wayback Machine responses (not synthetic fixtures). Third-party upstream content may change or be removed over time; run the Actor to fetch current data.

## Use Cases

- **AI / RAG / Knowledge Bases:** Ingest public-domain catalog metadata (texts, films, audio) and OCR snippets as citable sources for retrieval-augmented generation pipelines.
- **Book OCR Search:** Locate passages across millions of scanned pages without downloading full files, using `snippets` to filter candidates before download.
- **MCP / Agent Workflows:** Expose the Actor as a tool via the Apify MCP Server so AI agents can query catalog metadata, OCR text, or Wayback history on demand.
- **n8n / Scheduled Automations:** Trigger the Actor asynchronously on a schedule or webhook and feed the resulting dataset into spreadsheets, CRMs, Notion, or vector databases.
- **Page Change Auditing:** Monitor institutional or policy pages and receive only the Markdown diff between snapshots with added/removed line counts.
- **Enrichment Pipelines:** Combine `archive_search` (catalog), `archive_ocr_search` (content), and `wayback_cdx` / `wayback_diff_markdown` (history) to build public-content dossiers and time series.

## Repository Structure

```text
.
├── README.md
├── examples/
│   ├── n8n_async_workflow.json
│   ├── run_async.py
│   └── run_async.sh
├── inputs/
│   ├── archive_ocr_search.json
│   ├── archive_search.json
│   ├── wayback_cdx.json
│   └── wayback_diff_markdown.json
└── sample-outputs/
    ├── archive_ocr_search.sample.json
    ├── archive_search.sample.json
    ├── wayback_cdx.sample.json
    └── wayback_diff_markdown.sample.json
```
