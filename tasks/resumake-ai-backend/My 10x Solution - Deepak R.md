# My 10x Solution - Deepak R

**Project Name:** ResuMake AI — Intelligent ATS Resume & Job-Tailoring Backend  
**Track:** Backend Track Capstone  
**Author:** Deepak R (Ramaiah University of Applied Sciences / FlyRank Backend Intern)  
**Public Repository:** [https://github.com/deepak007679/resumake-ai-backend](https://github.com/deepak007679/resumake-ai-backend)  

---

## 1. What is the problem you are solving?

When applying for competitive tech roles, job seekers face a hidden barrier: Applicant Tracking Systems (ATS). Corporate hiring pipelines use automated screening software to scan resumes for specific keywords, hard skills, and experience patterns found in the job description before any human recruiter ever sees them. Over 75% of qualified applicants are silently filtered out simply because their resume lacks exact phrasing or keyword density required by the ATS algorithms.

To stand a realistic chance, an applicant must tailor their resume for every single application. Doing this manually is exhausting: a candidate must read the job description line by line, extract relevant tech keywords, rewrite their project bullets with matching action verbs, recalculate phrasing to preserve clean formatting, and re-export the document as an ATS-parsable PDF. This process takes **45 to 60 minutes per application**.

Faced with this friction, candidates fall into two traps:
1. **The Spray-and-Pray Trap:** Blasting hundreds of identical, generic resumes that get filtered out by ATS algorithms.
2. **The Burnout Trap:** Spending hours manually tailoring just 2–3 applications a day, severely limiting their opportunities.

**Who has this problem?**  
Every intern, new graduate, and software engineer actively applying to internships and junior developer jobs.

**The 10x Claim:**  
**ResuMake AI turns a 45-minute manual resume tailoring and formatting chore into a 30-second automated operation.** It extracts essential job requirements, computes an instant ATS match score, suggests tailored high-impact bullets, and produces a recruiter-grade, ATS-parsable PDF report—delivering a 10x acceleration in application turnaround time with measurable keyword precision.

**Explicit Non-Goal:**  
ResuMake AI is **not** an automated bot that scrapes LinkedIn or auto-submits applications to job portals. Candidates provide clean job description text directly; the system strictly focuses on backend intelligence, ATS gap analysis, bullet rewriting, and PDF generation.

---

## 2. How did you implement your solution?

### System Architecture & Plain-Language Explanation
ResuMake AI is built as a high-performance, asynchronous REST backend using **Python 3**, **FastAPI**, and **SQLAlchemy**. 

The workflow is straightforward:
1. A candidate registers and logs in to get a secure JWT access token.
2. They save their master resume (contact details, work experience, education, skills, and projects) into the persistent SQLite database.
3. When they want to apply for a role, they post the target job description. The system tokenizes both the resume and the job posting, extracting required technical competencies, action verbs, and tooling.
4. An **in-memory caching layer** checks if identical job postings have already been analyzed to save computation time.
5. A deterministic **ATS scoring engine** evaluates keyword match percentage, hard-skill coverage, and experience alignment.
6. A narrow **LLM integration** analyzes missing qualifications, generates tailored bullet point suggestions that incorporate missing keywords truthfully, and logs token usage and costs.
7. An **asynchronous background worker** compiles the tailored resume into an ATS-friendly, single-column **PDF document** that can be directly downloaded and submitted.

### The 5+ Program Concepts Implemented

We implemented **6 core concepts** (exceeding the 5 required):

| # | Program Concept | Implementation Details & Where It Lives in the Code |
|---|---|---|
| 1 | **API Endpoints** | REST API in `app/routers/` (`auth.py`, `resumes.py`, `jobs.py`, `tailor.py`, `export.py`) with strict Pydantic v2 schemas and standard status codes (`200 OK`, `201 Created`, `204 No Content`, `400 Bad Request`, `401 Unauthorized`, `404 Not Found`, `422 Unprocessable`). |
| 2 | **Database** | Persistent relational database using SQLAlchemy ORM (`app/db/session.py`, `app/db/models.py`) with SQLite (`resumake.db`). All data (Users, Base Resumes, Job Postings, Tailored Resumes, and Audit Logs) survives server restarts. |
| 3 | **Authentication** | Secure JWT authentication with bearer tokens (`app/auth/security.py`, `app/auth/deps.py`) using bcrypt password hashing. Protected endpoints require valid tokens; users can only access their own resumes. |
| 4 | **Background Jobs** | Async job processing via FastAPI `BackgroundTasks` in `app/services/background_worker.py` to compile PDFs and run batch ATS audits off the HTTP request-response cycle. |
| 5 | **Reporting (PDF)** | ATS-compliant PDF resume compiler (`app/services/pdf_report.py`) built with ReportLab, featuring clean typography, clear section hierarchy, zero-margin-clipping, and downloadable endpoints. |
| 6 | **LLM Integration** | Narrow AI tailoring job behind `app/services/llm_tailor.py` with structured bullet point rewriting, ATS keyword optimization, and an audit table (`LLMCostLog`) tracking prompt tokens, completion tokens, and cost. |
| *Bonus* | **Caching Logic** | TTL-based in-memory cache (`app/services/cache.py`) that stores parsed job keyword distributions and precomputed ATS match scores, avoiding redundant computations. |

*Swaps:* None needed. We implemented all 6 core concepts natively in the primary stack without needing substitutions.

---

## 3. Steps to Run

The system requires **$0**, uses no external paid services or credit cards, and starts on a clean machine with just standard Python:

### Step 1: Clone the repository
```bash
git clone https://github.com/deepak007679/resumake-ai-backend.git
cd resumake-ai-backend
```

### Step 2: Install dependencies
```bash
pip install -r requirements.txt
```

### Step 3: Run the 5-second database seed
```bash
python scripts/seed_demo.py
```
*Creates the database, sets up demo user `alex@developer.com` (password: `DemoPassword123!`), seeds a realistic Software Engineer base resume, and adds a Senior Backend Engineer target job.*

### Step 4: Launch the API Server
```bash
uvicorn app.main:app --reload --port 8000
```
Open interactive API documentation in your browser:  
👉 **Swagger UI:** `http://localhost:8000/docs`

### Step 5: Run the Automated Test Suite
```bash
pytest
```
*Executes full test coverage verifying authentication, resume CRUD, ATS calculation, caching, LLM cost logging, and PDF generation.*

---

## 4. 5-Minute Demo Path

1. Open `http://localhost:8000/docs`.
2. Click **Authorize** (top right) and log in with:
   - `username`: `alex@developer.com`
   - `password`: `DemoPassword123!`
3. Execute `GET /api/resumes/` to view Alex's existing master resume.
4. Execute `POST /api/tailor/analyze` with `resume_id: 1` and `job_id: 1` to receive the instant ATS match score (e.g., 68%), extracted matching keywords, and missing critical skills.
5. Execute `POST /api/tailor/generate` to trigger the narrow LLM rewriter, returning optimized bullet points and creating a persistent tailored resume along with an LLM token cost entry.
6. Execute `GET /api/export/{tailored_resume_id}/pdf` to download the final ATS-ready PDF resume.
