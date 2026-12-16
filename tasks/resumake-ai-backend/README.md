# ResuMake AI — Intelligent ATS Resume & Job-Tailoring Backend

> **FlyRank Internship · Backend Track Capstone — Your 10x Solution**  
> **Author:** Deepak R  
> **Repository:** [https://github.com/deepak007679/resumake-ai-backend](https://github.com/deepak007679/resumake-ai-backend)  
> **Overview Document:** [`My 10x Solution - Deepak R.md`](./My%2010x%20Solution%20-%20Deepak%20R.md)  

---

## The 10x Problem & Claim

* **The Problem:** Job seekers spend 45 to 60 minutes manually tailoring a resume for each job description to satisfy keyword filters in Applicant Tracking Systems (ATS). Because it is so exhausting, candidates either blast generic resumes that suffer 75%+ automated rejection rates or burn out applying to only 2-3 positions a week.
* **The 10x Claim:** **ResuMake AI turns a 45-minute manual resume tailoring and formatting chore into a 30-second automated operation.** It extracts essential competencies, evaluates ATS alignment, suggests high-impact bullet point rewrites, and compiles a clean, ATS-compliant PDF resume report.
* **Explicit Non-Goal:** ResuMake AI will **not** scrape protected job sites (LinkedIn/Indeed) or automate job applications. The system accepts clean job description text directly and focuses purely on high-precision backend intelligence, ATS gap analysis, and document compilation.

---

## The Concept Rule (6 Implemented Concepts)

| # | Concept | Where & How It Lives in the Code |
|---|---|---|
| 1 | **API Endpoints** | RESTful HTTP API in [`app/routers/`](app/routers/) with Pydantic validation, typed request/response schemas, and honest HTTP status codes (`200`, `201`, `204`, `400`, `401`, `404`, `422`). |
| 2 | **Database** | Relational persistence in [`app/db/`](app/db/) using SQLAlchemy ORM + SQLite (`resumake.db`). All user accounts, base resumes, job postings, tailored variants, and audit logs persist across restarts. |
| 3 | **Authentication** | Bearer JWT authentication in [`app/auth/`](app/auth/) with salted PBKDF2-SHA256 password hashing. Protected endpoints require valid tokens; users can only access their own data. |
| 4 | **Background Jobs** | Offloads heavy operations in [`app/services/background_worker.py`](app/services/background_worker.py) via FastAPI `BackgroundTasks` for asynchronous PDF builds and bulk ATS audit jobs. |
| 5 | **Reporting (PDF)** | ATS-parseable PDF compiler in [`app/services/pdf_report.py`](app/services/pdf_report.py) using ReportLab with clean typography, clear section hierarchy, and zero parsing barriers. |
| 6 | **LLM Integration** | Narrow AI rewriter in [`app/services/llm_tailor.py`](app/services/llm_tailor.py) that optimizes bullets with active metrics, incorporates missing skills, and writes token usage and costs to the `llm_cost_logs` table. |
| *Bonus* | **Caching Logic** | TTL-based in-memory cache in [`app/services/cache.py`](app/services/cache.py) that caches parsed job keyword tokens and precomputed ATS score breakdowns. |

---

## System Architecture

```
resumake-ai-backend/
├── app/
│   ├── auth/                # Security, JWT tokens, bcrypt/PBKDF2, current_user dependencies
│   ├── db/                  # SQLAlchemy models & SQLite database session management
│   ├── schemas/             # Pydantic v2 validation models for auth, resumes, jobs, tailoring
│   ├── services/            # ATS scorer, LLM rewriter, ReportLab PDF compiler, TTL cache, async worker
│   ├── routers/             # API routes: /api/auth, /api/resumes, /api/jobs, /api/tailor, /api/export
│   ├── config.py            # Environment settings ($0 stack guarantee)
│   └── main.py              # FastAPI app setup, CORS, route registration, healthchecks
├── scripts/
│   └── seed_demo.py         # 2-second seed script populating demo user, resume, and job
├── tests/                   # Deterministic pytest suite covering all 6 concepts
├── My 10x Solution - Deepak R.md # Submission overview document
└── requirements.txt
```

---

## Quickstart ($0 Stack, No Credit Card Required)

### 1. Setup Environment
```bash
# Clone the repository
git clone https://github.com/deepak007679/resumake-ai-backend.git
cd resumake-ai-backend

# Install dependencies
pip install -r requirements.txt
```

### 2. Seed Demo Data (Takes 2 Seconds)
```bash
python scripts/seed_demo.py
```
*Seeds user `alex@developer.com` (password: `DemoPassword123!`), a complete Master Resume, a Senior Backend Engineer target job, and executes an initial tailoring pass.*

### 3. Run the Server
```bash
uvicorn app.main:app --reload --port 8000
```
*Open interactive API documentation in your browser:*  
👉 **Swagger UI:** [http://localhost:8000/docs](http://localhost:8000/docs)

### 4. Run the Test Suite
```bash
pytest
```

---

## 5-Minute Demo Path

1. **Open Swagger UI:** Go to `http://localhost:8000/docs`.
2. **Authenticate:**
   * Click **Authorize** (top right).
   * Or run `POST /api/auth/login` with:
     ```json
     {
       "email": "alex@developer.com",
       "password": "DemoPassword123!"
     }
     ```
   * Paste the received `access_token` into Swagger's Authorize dialog (`Bearer <token>`).
3. **Inspect the Master Resume:**
   * Execute `GET /api/resumes/`. Notice Alex's base resume with technical competencies and project bullets.
4. **Inspect Target Job:**
   * Execute `GET /api/jobs/1` to see the "Senior Python Backend Engineer" requirements.
5. **Run ATS Gap Analysis:**
   * Execute `POST /api/tailor/analyze`:
     ```json
     {
       "resume_id": 1,
       "job_id": 1
     }
     ```
   * Inspect the returned breakdown: overall score, matched keywords, and missing critical skills. Run it a second time to see `"cached": true`.
6. **Generate 10x Tailored Resume:**
   * Execute `POST /api/tailor/generate`:
     ```json
     {
       "resume_id": 1,
       "job_id": 1
     }
     ```
   * Observe the boosted ATS score, the diff log, and the token cost entry recorded.
7. **Download ATS-Ready PDF Report:**
   * Open or curl `GET /api/export/1/pdf` to download the compiled resume PDF.
