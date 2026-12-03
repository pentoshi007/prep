# Real-World Backend Engineering

A 46-chapter guide (~340 pages) for MERN developers preparing for backend roles in India: production backend concepts explained simply, with Node.js + Express code, security angles, and interview follow-ups.

- **Read it:** [`Real-World-Backend-Engineering.pdf`](Real-World-Backend-Engineering.pdf) or [`Real-World-Backend-Engineering.md`](Real-World-Backend-Engineering.md)
- **Source chapters:** [`guide/`](guide/) (edit these, then rebuild)
- **Rebuild:** `python3 backend/build/build.py` (needs pandoc, Node.js and Playwright with Chromium)

## Contents (by part)

- **A. Foundations:** Node.js event loop, HTTP & REST design, project structure, validation, error handling
- **B. Core topics:** indexes, transactions & isolation, idempotency keys, connection pooling, caching & TTLs, message queues, rate limiting, auth, pagination, timeouts & retries, logs/metrics/traces, Docker
- **C. Often-missed topics:** security (OWASP), race conditions & locking, database design & N+1, background jobs, webhooks, file uploads, real-time, scaling & CAP theorem, graceful shutdown, testing, CI/CD, API docs
- **D. Deep dives:** session auth, JWT access + refresh tokens (incl. end-to-end request validation), authorization, multi-core Node & scaling
- **E. Security engineering:** threat modeling, common vulnerabilities (vulnerable code → exploit → fix), account security, business logic flaws, crypto, DevSecOps
- **F. Top 1% fresher:** advanced Node, databases in depth (ACID internals, locking, replication, sharding, 2PC), networking & Linux, architecture patterns, system design, engineering habits, APIs vs MCP
- **G. Putting it together:** capstone project, interview question bank, learning roadmap
- **H. Final revision:** the 8 interview areas (HTTP & REST, APIs & auth, databases & SQL, transactions & locks, caching, async & queues, scaling & reliability, security & testing), with 51 must-know questions answered with code and traps
