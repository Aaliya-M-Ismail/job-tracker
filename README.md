# Job Listings Aggregator & Tracker

A full-stack web application designed to collect, deduplicate, store, filter, and track job postings from multiple sources using **Scrapy**, **Selenium**, **MongoDB**, **Flask**, and a responsive modern **Vanilla JS Frontend**.

---

## 🏗 System Architecture

```
                                  +---------------------------------------+
                                  |  RealPython Fake Jobs Target Website |
                                  +---------------------------------------+
                                           |                     |
                              Static HTML  |                     |  Dynamic JS Rendering
                                           v                     v
                                  +-----------------+   +------------------+
                                  | Scrapy Crawler  |   | Selenium Scraper |
                                  | (fake_jobs)     |   | (Headless Chrome)|
                                  +-----------------+   +------------------+
                                           |                     |
                                           +----------+----------+
                                                      |
                                                      v
                                        +---------------------------+
                                        | Scrapy & Selenium Pipeline|
                                        | (Whitespace Clean & Upsert)|
                                        +---------------------------+
                                                      |
                                                      v
                                        +---------------------------+
                                        |    MongoDB (job_tracker)  |
                                        | - Unique Index: job_url   |
                                        | - Index: location, date   |
                                        +---------------------------+
                                                      ^
                                                      | PyMongo Queries
                                                      v
                                        +---------------------------+
                                        |   Flask REST API Server   |
                                        | GET /jobs (Filter & Search)|
                                        | GET /jobs/<id> (Detail)   |
                                        | POST /jobs/refresh        |
                                        +---------------------------+
                                                      ^
                                                      | JSON / Fetch API
                                                      v
                                        +---------------------------+
                                        |   Vanilla JS Web UI       |
                                        | (Glassmorphism Frontend)  |
                                        +---------------------------+
```

---

## 💡 Architectural Decisions & Trade-offs

1. **Why MongoDB?**
   - Job postings are inherently semi-structured. Attributes can vary by site or job role (e.g. some include salary ranges, remote status, tags, while others do not).
   - MongoDB's dynamic schema allows effortless addition of new fields without running database migrations.
   - High-throughput write performance suited for rapid crawler insertion.

2. **Deduplication Strategy (`job_url` Unique Key)**
   - Job listings across various job boards often repeat or get re-crawled during schedule updates.
   - By creating a database-level unique index on `job_url` (`db.jobs.create_index([("job_url", 1)], unique=True)`), we enforce zero duplication even if multiple spiders run concurrently.
   - `update_one(..., upsert=True)` updates existing postings with fresh descriptions while inserting newly discovered ones.

3. **Scrapy vs. Selenium Dual Scraper Strategy**
   - **Scrapy**: High-performance asynchronous networking engine used for standard static HTML pagination and mass crawling.
   - **Selenium**: Headless browser automation layer used specifically for client-side JavaScript rendering, dynamic DOM interaction, or infinite-scroll pagination.

---

## 🛠 Project Setup & Installation

### Prerequisites
- **Python**: Version 3.10+
- **MongoDB**: Running locally on `mongodb://localhost:27017`
- **Google Chrome / Edge**: Installed for headless Selenium WebDriver execution

### 1. Create Virtual Environment & Install Dependencies
```bash
# Clone or navigate to project directory
cd "Job Tracker"

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows PowerShell:
.\venv\Scripts\Activate.ps1
# On Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Initialize Database Indexes
```bash
python database.py
```

---

## 🚀 Running the Application

### Option A: Run Flask Web Server & UI
```bash
python app.py
```
Open your browser and navigate to: **`http://127.0.0.1:5000`**

### Option B: Run Scrapy Crawler Directly
```bash
cd scrapy_project
python -m scrapy crawl fake_jobs
```

### Option C: Run Selenium Scraper Standalone
```bash
python selenium_scraper.py
```

---

## 🧪 Running Unit Tests

The test suite covers API endpoints, input validation, scraper parsing, and MongoDB upsert deduplication logic using `pytest` and `mongomock`.

```bash
pytest -v
```

---

## 📡 REST API Documentation

### 1. `GET /jobs`
Returns filtered list of job postings.

**Query Parameters:**
- `keyword` *(string, optional)*: Case-insensitive search across title, company, and description.
- `location` *(string, optional)*: Filter by job location.
- `date_after` *(string, optional)*: Filter jobs posted on or after `YYYY-MM-DD`.

**Response (200 OK):**
```json
{
  "count": 100,
  "jobs": [
    {
      "id": "60d5ec49f1d2c80015f8e9a1",
      "title": "Senior Python Developer",
      "company": "Payne, Roberts and Davis",
      "location": "Stewartbury, AA",
      "date_posted": "2021-04-08",
      "job_url": "https://realpython.github.io/fake-jobs/jobs/senior-python-developer-0.html",
      "description": "Full job description...",
      "source": "Scrapy",
      "scraped_at": "2026-08-19T12:56:30.123456+00:00"
    }
  ]
}
```

### 2. `GET /jobs/<job_id>`
Fetches details for a single job by MongoDB ObjectId string.

**Response (200 OK):** Returns single job object.
**Error Responses:**
- `400 Bad Request`: `{"error": "Invalid job ID format. Must be a 24-character hex string."}`
- `404 Not Found`: `{"error": "Job listing not found"}`

### 3. `POST /jobs/refresh`
Triggers both Scrapy and Selenium scrapers to update the database.

**Response (200 OK):**
```json
{
  "status": "success",
  "message": "Job scrapers executed successfully.",
  "selenium_processed": 100,
  "total_jobs_in_db": 100,
  "timestamp": "2026-08-19T12:58:00.000000"
}
```

---

## 🔮 What I'd Improve with More Time

1. **Celery / Redis Async Task Queue**: Move `POST /jobs/refresh` background scraper triggers into an asynchronous task queue (e.g. Celery + Redis) to avoid HTTP request timeouts during large crawls.
2. **Proxy Rotation & User-Agent Middleware**: Add Tor/rotating proxy middleware and dynamic User-Agent headers to bypass anti-scraping protections on enterprise sites (e.g. LinkedIn, Indeed).
3. **Automated Cron / Scheduler**: Set up recurring cron jobs or APScheduler tasks to fetch fresh listings every 6 hours automatically.
4. **User Application Status Tracker**: Allow users to save jobs to personal lists and track status (`Applied`, `Interviewing`, `Offer`, `Rejected`).
