# QA Lead Assignment – API, Postman & Playwright Automation

Automation for the public [JSONPlaceholder](https://jsonplaceholder.typicode.com) API and the
[Rahul Shetty Academy practice page](https://rahulshettyacademy.com/AutomationPractice/), plus a
QA leadership write-up.

| Task | What | Where |
|---|---|---|
| 1 | `requests` script: fetch posts, validate status and keys, save first 5 | [`scripts/fetch_posts.py`](scripts/fetch_posts.py) → [`output/first_5_posts.json`](output/first_5_posts.json) |
| 2 | Pytest suite: response time, schema (pydantic **and** jsonschema), parameterized endpoints | [`tests/api/`](tests/api), [`api/`](api) |
| 3 | Postman collection: GET / POST / DELETE with test scripts | [`postman/`](postman) |
| 4 | Pytest + Playwright UI tests (Page Object Model) | [`tests/ui/`](tests/ui) |
| 5 | Strategy & leadership answers | [`docs/TASK5_STRATEGY_AND_LEADERSHIP.md`](docs/TASK5_STRATEGY_AND_LEADERSHIP.md) |

## Project structure

```
.
├── api/
│   ├── client.py            # ApiClient: requests.Session, base URL, timeout, retries, logging
│   └── schemas.py           # Pydantic models (Post, Comment, User, Album, Todo) + JSON Schema
├── scripts/
│   └── fetch_posts.py       # Task 1 (CLI, exit codes 0/1/2)
├── output/
│   └── first_5_posts.json   # Task 1 output
├── tests/
│   ├── api/                 # Task 2 – live API tests
│   │   ├── conftest.py      #   session-scoped client & data fixtures, SLA fixture
│   │   ├── test_posts.py    #   status, response time, schema, 404s, filters, POST, DELETE
│   │   └── test_endpoints.py#   parameterized matrix: /posts /comments /users /albums /todos
│   ├── unit/
│   │   └── test_fetch_posts.py  # offline tests of Task 1 error handling (mocked HTTP)
│   └── ui/                  # Task 4 – Playwright
│       ├── conftest.py      #   page-object fixture, screenshot-on-failure hook
│       ├── pages/practice_page.py
│       └── test_practice_page.py
├── postman/
│   ├── JSONPlaceholder.postman_collection.json
│   └── JSONPlaceholder.postman_environment.json
├── docs/TASK5_STRATEGY_AND_LEADERSHIP.md
├── .github/workflows/ci.yml # runs everything on every push
├── pytest.ini
└── requirements.txt
```

## Setup

Requires Python 3.10+ (and Node 18+ only for running Postman from the CLI).

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m playwright install chromium
```

## Running

### Task 1 – script
```bash
python -m scripts.fetch_posts
# options: --count 5 --output output/first_5_posts.json
```
Exit codes: `0` success · `1` validation failure (wrong status, missing keys, bad JSON, invalid `--count`) · `2` network error/timeout or unwritable output file.

### Tasks 2 & 4 – Pytest
```bash
pytest -v                       # everything (API + unit + UI)
pytest -v -m api                # API suite only
pytest -v -m unit               # offline unit tests only
pytest -v -m ui                 # Playwright only
pytest -v -m smoke              # quick critical-path subset
pytest tests/ui -v --headed --slowmo 300          # watch the browser
pytest tests/ui -v --browser firefox --browser webkit  # cross-browser
```
Every run writes **`reports/report.html`** (self-contained HTML report) and **`reports/junit.xml`** (for CI).
Failed UI tests save a screenshot to `reports/screenshots/`.

Configuration through environment variables:

| Variable | Default | Purpose |
|---|---|---|
| `API_BASE_URL` | `https://jsonplaceholder.typicode.com` | point the API suite at another environment |
| `MAX_RESPONSE_TIME` | `2` | response-time SLA in seconds |
| `PRACTICE_URL` | practice page URL | point UI tests at another environment |

### Task 3 – Postman
**In Postman:** *Import* → select both files in `postman/` → select the *JSONPlaceholder – public* environment → *Run collection*.

**From the CLI (Newman):**
```bash
npx newman run postman/JSONPlaceholder.postman_collection.json \
  -e postman/JSONPlaceholder.postman_environment.json
```

## What's covered

### Task 1 – `scripts/fetch_posts.py`
- `GET /posts` through a shared `ApiClient` (session reuse, 10 s timeout, retry with back-off on 429/5xx for idempotent methods only).
- Validates status `200`, that the body is a JSON array, and that **every** post has `userId`, `id`, `title`, `body`. All bad records are collected and reported together instead of stopping at the first one.
- Writes the first 5 posts to `output/first_5_posts.json`, creating the folder if it doesn't exist.
- Error handling for timeouts, connection errors, non-200 responses, invalid JSON and wrong payload types, each covered by an offline unit test.

### Task 2 – API suite (`tests/api`)
- **Response time < 2 s**, using wall-clock time of the call including any retries (`response.total_elapsed`), so retries cannot hide a slow endpoint, with a configurable SLA.
- **Schema validation, two ways:** strict Pydantic models (`extra="forbid"`, strict types, email pattern, nested `User.address.geo`/`company`) and a Draft 2020-12 JSON Schema for `/posts`.
- **Parameterized matrix** over `/posts`, `/comments`, `/users`, `/albums`, `/todos`: status, SLA, record count and schema per endpoint, with readable test IDs (`test_endpoint_status_time_and_schema[users]`).
- Further checks: single resources, 404s for invalid IDs, query filtering, nested routes (`/posts/1/comments`), POST echo, DELETE.
- **Fixtures:** session-scoped `api_client` (one connection pool) and `all_posts` (fetched once, reused by several tests).

### Task 3 – Postman
| Request | Tests |
|---|---|
| `GET /posts` | status 200 · 100 items · every item has the 4 keys · JSON Schema · unique IDs · stores `postId` for chaining |
| `POST /posts` | pre-request script generates unique title/body · status 201 · response title/body/userId equal the request · numeric `id` |
| `DELETE /posts/{{postId}}` | status is 200 **or** 204 · body empty/`{}` |
| `GET /posts/99999` (negative) | status 404 · body `{}` |
| *Collection-level* | response time < `{{maxResponseTimeMs}}` and JSON `Content-Type` on every request |

> JSONPlaceholder simulates writes: a POST returns `id: 101` but doesn't persist it. That's why DELETE targets an existing ID captured from `GET /posts`.

### Task 4 – Playwright (`tests/ui`)
Page Object Model with locators kept in one place, web-first `expect` assertions (auto-waiting, no `sleep`), and screenshots on failure.

| Element | Test |
|---|---|
| Radio buttons | parameterized: selecting one deselects the others |
| Autocomplete | type `ind` with real key events → choose **India** from the jQuery UI menu |
| Static dropdown | parameterized `select_option` by value, asserting value and label |
| Checkboxes | check all, uncheck one, assert checked count |
| Alert / Confirm | `page.once("dialog")`: assert the exact alert text; dismiss the confirm |
| Show / hide | element visibility toggles |
| Web table | course rows present; price lookup by course name |
| Fixed-header table | **data integrity:** sum of the Amount column equals the "Total Amount Collected" label |
| Mouse hover | hidden menu becomes visible on hover |
| New tab | `context.expect_page()` captures the `target=_blank` tab |
| iFrame | frame attached and accessible through `frame_locator` |

## Design decisions
- **One HTTP client** for the script and the tests, so timeouts, retries and logging behave the same everywhere.
- **No retries on POST**, so a retry can never create duplicate records.
- **Markers** (`api`, `unit`, `ui`, `smoke`) let CI run fast offline checks on every commit and the network suites separately.
- **Strict schemas**: an unexpected new field fails the test, because that is a contract change someone should review.
- **CI** (GitHub Actions): offline unit tests gate the pipeline; the live API suite + Task 1 script, the Playwright suite (non-blocking, third-party site) and Newman run as separate jobs with timeouts, and HTML/JUnit/Newman reports are uploaded as artifacts.
