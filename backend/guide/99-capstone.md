# Part G: Putting It All Together

# 43. Capstone Project: "Order & Payment API"

> *"Build one API using all of these. That's your project."* Here is a concrete blueprint. Build it, deploy it, and write a strong README. This one project answers most backend interview questions **from your own experience**.

## 43.1 Features

1. **Auth**: signup/login with bcrypt, JWT access (15 min) + rotating refresh tokens with reuse detection in HttpOnly cookies, device sessions, logout/logout-all (Chapter 29). Bonus: a session-based admin panel (Chapter 28).
2. **Authorization**: permission-based RBAC, ownership-scoped queries, policies, field-level serializers, audit log, permission-matrix tests (Chapter 30).
3. **Products**: admin CRUD; public listing with **cursor pagination**, filters and **compound indexes**; product detail **cached in Redis** with TTL + invalidation.
4. **Cart → Order**: `POST /orders` with **Idempotency-Key**; stock decremented atomically (no overselling); order + outbox event in a **transaction**.
5. **Payments**: mock payment provider with random delays/failures; **timeouts + retries with backoff + jitter + circuit breaker**; `PAYMENT_PENDING` state; **webhook** endpoint with signature verification + dedup; **reconciliation job**.
6. **Queues**: BullMQ workers for emails, invoice PDFs, and **auto-cancel unpaid orders after 15 min**; DLQ handling.
7. **Rate limiting**: token bucket in Redis + Lua; strict limits on login/OTP.
8. **Observability**: Pino JSON logs with request IDs, Prometheus `/metrics`, a Grafana dashboard, OpenTelemetry traces in Jaeger.
9. **Docker**: multi-stage Dockerfile; Compose with api, worker, mongo (replica set), redis, prometheus, grafana, jaeger.
10. **Quality**: Zod validation, central error handler, integration tests (idempotency + concurrency tests), GitHub Actions CI, OpenAPI docs.
11. **Ops**: graceful shutdown, liveness/readiness probes, env validation, PM2/cluster config for VMs and a K8s Deployment + HPA (Chapter 31).
12. **Security hardening**: the Ch. 32 baseline, threat model doc (STRIDE), security regression tests (NoSQL injection, IDOR, mass assignment, prototype pollution), secure password reset + OTP + optional TOTP MFA (Ch. 34), field-level encryption for sensitive data (Ch. 35), Semgrep + gitleaks + Trivy + npm audit in CI.
13. **Top-1% extras**: AsyncLocalStorage request context, streaming CSV export, k6 load-test report, 3-5 ADRs in `docs/adr/` (Ch. 36-41).
14. **AI-ready**: a remote MCP server (`/mcp`) exposing order tools with per-user JWT auth, scopes, rate limits and audit logs, plus a support assistant using it (Ch. 42).

## 43.2 Architecture

```
                         ┌────────────── Docker Compose / K8s ───────────────┐
 React/Mobile ──HTTPS──> │ Nginx (TLS, gzip)                                 │
                         │   │                                               │
                         │   v                                               │
                         │ api (x3) ── requestId → logger → helmet/cors →    │
                         │            rateLimit → auth → validate →          │
                         │            idempotency → controller → service     │
                         │   │  │  │                                         │
                         │   │  │  └──> payment-mock (timeouts, breaker)     │
                         │   │  └─────> Redis (cache, rate limit, queues)    │
                         │   └────────> MongoDB replica set (txns, indexes)  │
                         │                     ^                             │
                         │ worker (x2) ────────┘ emails, PDFs, auto-cancel,  │
                         │                       webhook processing, outbox  │
                         │ Prometheus ─scrapes─> /metrics ; Grafana dashboards│
                         │ Jaeger <── OTel traces from api & worker          │
                         └───────────────────────────────────────────────────┘
```

## 43.3 Order flow, step by step

```
POST /api/v1/orders  (Idempotency-Key: K)
 1. requestId + logger, rate limiter (token bucket)        [Ch 10, 14]
 2. auth (JWT verify), validate body (Zod)                 [Ch 11, 3]
 3. idempotency middleware claims K (unique index)         [Ch 6]
 4. service: startSession().withTransaction:               [Ch 5]
      - for each item: Product.updateOne({_id, stock≥qty}, {$inc:-qty})  (atomic, no oversell) [Ch 17]
      - Order.create({... status:'PENDING'})
      - Outbox.create({type:'order.created', orderId})
 5. respond 201 {orderId}  -> idempotency stores the response
 6. outbox relay -> queue jobs: send email, schedule auto-cancel in 15 min   [Ch 9, 19]
 7. client calls POST /orders/:id/pay -> payment call with timeout+retry+breaker [Ch 13]
      - timeout? -> PAYMENT_PENDING, reconciliation job checks later
 8. webhook payment.captured -> verify signature -> dedupe -> queue -> mark PAID [Ch 20]
 9. auto-cancel job runs: updateOne({_id, status:'PENDING'}) -> no-op if paid
```

## 43.4 Suggested folder structure

```
order-api/
├─ src/
│  ├─ app.js  server.js  tracing.js
│  ├─ config/index.js
│  ├─ lib/ logger.js metrics.js mongo.js redis.js queues.js http.js retry.js cache.js
│  ├─ middlewares/ requestId.js accessLog.js auth.js authorize.js validate.js
│  │               rateLimiter.js idempotency.js errorHandler.js
│  ├─ models/ User.js Product.js Order.js Outbox.js IdempotencyKey.js RefreshToken.js WebhookEvent.js
│  ├─ services/ auth.service.js product.service.js order.service.js payment.service.js
│  ├─ controllers/ ...   routes/ ...
│  └─ workers/ email.worker.js order.worker.js outbox.relay.js webhook.worker.js
├─ tests/ unit/ integration/
├─ openapi.yaml
├─ Dockerfile  docker-compose.yml  .dockerignore  .env.example
├─ .github/workflows/ci.yml
└─ README.md   <- architecture diagram, decisions & trade-offs, how to run, load-test results
```

## 43.5 What to write in your README (this is what gets you interviews)

- **Architecture diagram** and the request flow.
- **Design decisions & trade-offs**: "Why cursor pagination", "Why a JWT + refresh rotation", "Why an outbox", "What happens if Redis goes down" (fail-open rate limiting, cache fallback).
- **Numbers**: "Product listing p99 went from 380 ms to 12 ms after adding a compound index + Redis cache (k6 load test, 500 VUs)." Real numbers from your own measurement beat any buzzword.
- **Failure scenarios tested**: duplicate requests, concurrent stock purchase, payment timeout, webhook replay.

\newpage

# 44. Interview Question Bank (rapid fire)

Try answering each aloud in 30 to 60 seconds. The chapter number tells you where to revise.

**Node & HTTP**

1. Explain the event loop phases and microtasks. (1)
2. How would you handle a CPU-heavy endpoint? (1, 9)
3. 401 vs 403; 400 vs 422; 502 vs 503 vs 504. (2)
4. Which HTTP methods are idempotent and why does it matter? (2, 6)
5. How do you handle async errors in Express 4? (3)

**Databases**

6. How does a B-Tree index speed up queries? What does it cost? (4)
7. Design the index for `find({userId, status}).sort({createdAt:-1})`. Explain ESR. (4)
8. How do you find out why a query is slow? (4, 14)
9. Explain ACID, with a real example of each letter. (5)
10. Isolation levels and the anomalies each prevents. Postgres' default? (5)
11. Lost update: show it and give 3 fixes. (5, 17)
12. Optimistic vs pessimistic locking. (5, 17)
13. What's a deadlock and how do you prevent it? (5)
14. What is the outbox pattern and what problem does it solve? (5, 9)
15. The N+1 problem and fixes. (18)
16. Embed vs reference in MongoDB. (18)
17. Why is OFFSET pagination slow? Implement cursor pagination. (12)
18. Replication vs sharding. Choosing a shard key. (23)
18a. State the CAP theorem correctly. Why is "pick 2 of 3" wrong? Why no CA? (23.6)
18b. CAP consistency vs ACID consistency; PACELC; the consistency spectrum. (23.6)
18c. Is MongoDB CP or AP? What happens during a primary election? (23.6)
18d. Quorums (W + R > N), split brain, read-your-writes fixes, CRDTs. Like counter vs wallet. (23.6)
19. Why should the pool size be small? What's PgBouncer? (7)
20. Scaling from 2 to 50 pods broke the DB. Why? (7)

**Reliability**

21. How do you prevent duplicate orders on retries? (6)
22. Who generates the idempotency key and how long do you store it? (6)
23. At-least-once vs exactly-once. How do you get "effectively once"? (6, 9)
24. Which errors should be retried? Why add jitter? (13)
25. Circuit breaker states. (13)
26. The payment call timed out. Was the user charged? What do you do? (13)
27. Graceful shutdown: what exactly happens during a deploy? (24)
28. Liveness vs readiness probe. (24)

**Caching & Queues**

29. Cache-aside flow. Why delete instead of update on write? (8)
30. Cache stampede, penetration, avalanche: causes and fixes. (8)
31. Redis eviction policies. Why not mix queues and cache in one Redis? (8)
32. Kafka partitions, consumer groups, ordering guarantees. (9)
33. What's a DLQ and a poison message? (9)
34. Why run cron inside a queue system instead of `setInterval`? (19)

**Security & Auth**

35. Sessions vs JWT. When would you choose each? (11)
36. How do you log out a user with JWTs? Refresh token rotation & reuse detection. (11)
37. Where do you store tokens in the browser and why? (11)
38. OAuth2 Authorization Code + PKCE flow. OAuth vs OIDC. (11)
39. IDOR / BOLA: how to prevent it. (11, 16)
40. NoSQL injection in MongoDB. (16)
41. CORS vs CSRF. (16)
42. How do you verify a webhook is genuine? (20)
43. Token bucket vs fixed window. Why Lua in Redis? (10)

**Observability & DevOps**

44. Logs vs metrics vs traces. (14)
45. Why p99 instead of average? What's high cardinality? (14)
46. How do you trace a request across services? (14)
47. Multi-stage Docker builds and layer caching. (15)
48. Exit code 137? (15)
49. Rolling vs blue-green vs canary deploys. (26)

**Deep dives: auth, authorization, multi-core**

50. Walk through a session login: what's stored where, and which cookie flags and why? (28)
51. Session fixation, idle vs absolute timeout, "logout all devices" with sessions. (28)
52. Why do Vercel + Render deployments break cookie auth, and how do you fix it? (28)
53. Why two tokens? Why is the refresh token opaque and hashed in the DB? (29)
54. Rotation, reuse detection, and the multi-tab refresh race. (29)
55. HS256 vs RS256, `kid`, JWKS and key rotation. (29)
56. Making JWT logout instant: denylist vs tokenVersion. Is it still stateless? (29)
56a. Walk through every step your server takes to validate an incoming JWT and authorize the request. (29.14)
56b. Exactly when do you return 401 vs 403 vs 404 vs 503 in auth flows? Why not 401 when Redis is down? (29.14)
56c. Explain jwt.decode vs verify, alg:none, algorithm confusion, kid/jku injection and token type confusion. (29.14)
57. Function-level vs object-level vs field-level authorization. (30)
58. Implement permission-based RBAC + ownership policies. Why deny by default? (30)
59. Multi-tenant isolation: how do you guarantee org A never sees org B's data? (30)
60. How do you use 8 cores with Node? Cluster vs PM2 vs worker threads vs containers. (31)
61. What breaks when you go from 1 to N processes? (31)
62. How many pods do you need for 3,000 req/s? (Little's Law + load testing) (31)

**Security engineering**

63. Walk through STRIDE for a refund API. (32)
64. What's in your hardened Express baseline, and why in that order? (32)
65. SQL injection via ORDER BY: how do you prevent it? (33)
66. Show NoSQL operator injection and three layers of defence. (33)
67. Explain prototype pollution with an example. (33)
68. Design an SSRF-safe URL fetcher. Why pin the IP? (33)
69. Insecure deserialization in Node: an example and the fix. (33)
70. CORS misconfigurations that lead to data theft. (33)
71. Design a secure password reset. What's Host header injection? (34)
72. OTP brute force and SMS pumping: defences. (34, 10)
73. TOTP MFA: enrollment, backup codes, and common bypasses. (34)
74. OAuth account-linking takeover: how and the fix. (34)
75. Give 3 business logic flaws in e-commerce and how to fix them. (35)
76. Hashing vs encryption vs encoding. AES-GCM and the nonce-reuse danger. (35)
77. How do you search an encrypted PAN field? (35)
78. How do you secure the npm supply chain? (35)
79. Cache-based data leaks: cross-user keys and web cache deception. (8)
80. How can attackers bypass your rate limiter? (10)

**Top 1% depth**

81. AsyncLocalStorage: what and why? (36)
82. Find and fix a memory leak in production. (36)
83. Stream a 1M-row CSV export safely (including CSV injection). (36)
84. Top-N per group, running totals, upserts, SKIP LOCKED queues in SQL. (37)
85. WAL, MVCC and VACUUM: why tables bloat. (37)
86. UUIDv4 vs UUIDv7 vs auto-increment vs Snowflake. (37)
86a. How is each ACID property implemented internally? What does synchronous_commit=off risk? (37.7)
86b. Normalize a messy table to 3NF; when do you denormalize? Surrogate vs natural keys; FK ON DELETE options. (37.8, 37.9)
86c. Join types and join algorithms; NOT IN vs NOT EXISTS. (37.10)
86d. FOR UPDATE / NOWAIT / SKIP LOCKED / advisory locks; finding blocking queries. (37.11)
86e. B-Tree vs LSM-tree; views vs materialized views; triggers and stored procedures: pros/cons. (37.6, 37.12)
86f. Replication topologies, sync vs async, physical vs logical, CDC. (37.13)
86g. Partitioning vs sharding; strategies; choosing a shard key; cross-shard problems; resharding. (37.14)
86h. 2PC vs Saga; the database scaling ladder; RPO/RTO and PITR; OLTP vs OLAP; picking a database type. (37.15-37.18)
87. What happens when you type a URL (with TLS 1.3 and HTTP/2/3)? (38)
88. Debug "slow for some users" with curl timings. (38)
89. REST vs GraphQL vs gRPC, and GraphQL-specific security issues. (39)
90. Consistent hashing: explain and code it. (39)
91. Choreography vs orchestration for sagas. CQRS: when not to use it. (39)
92. Design a URL shortener and a notification system with estimates. (40)

**AI integration: APIs vs MCP**

92a. What is an API, and what is MCP? How are they different? (42)
92b. Why do we need MCP? Why can't the AI just call our REST API? When would you NOT use MCP? (42)
92c. Explain host/client/server, JSON-RPC, tools vs resources vs prompts, and stdio vs Streamable HTTP. (42)
92d. How do you secure an MCP server? Explain prompt injection, tool poisoning, token passthrough and the lethal trifecta. (42)

**System design (mini)**

93. Design a URL shortener, a rate limiter, a notification service, or a ticket-booking system using the concepts above. (Everything!)

\newpage

# 45. Learning Roadmap (for Indian fresher backend roles)

**Weeks 1–2: Foundations**

- Node event loop, streams, async patterns; Express deeply (middleware, errors).
- HTTP, REST design, status codes. Git workflows (branch, PR, rebase basics).
- **SQL**: learn PostgreSQL properly (joins, group by, indexes, transactions). Many Indian product companies run SQL rounds even for MERN roles.

**Weeks 3–4: Data layer**

- Indexes + EXPLAIN on both Mongo and Postgres. Transactions, isolation, locking.
- Schema design, N+1, cursor pagination. Connection pooling.

**Weeks 5–6: Reliability & performance**

- Redis: caching patterns, data structures, rate limiter with Lua.
- BullMQ queues, retries, DLQ, cron. Idempotency keys. Timeouts, retries, circuit breaker.

**Weeks 7–8: Security & production**

- Auth: build BOTH the session version (Ch. 28) and the JWT access + refresh version (Ch. 29); OAuth/OIDC with Google; authorization with RBAC + policies + tenancy (Ch. 30); OWASP basics.
- Run your API with cluster/PM2, then 3 containers behind Nginx; load test each setup (Ch. 31).
- Docker + Compose, GitHub Actions CI, deploy to a cloud (AWS EC2/ECS, Render, Railway, or a free-tier VM).
- Logging, Prometheus/Grafana, OpenTelemetry.

**Weeks 9–10: Security engineering**

- Part E (Ch. 32–35) + the "Security angle" sections of each chapter.
- PortSwigger Web Security Academy: SQLi, access control, SSRF, auth, business logic, race conditions labs.
- Threat-model your capstone, fix the findings, add security tests and the CI security job.

**Weeks 11–12: Top-1% depth**

- Ch. 36–41: profiling and leaks, SQL drills (window functions, CTEs), networking and Linux, architecture patterns.
- Ch. 42: build the MCP server for your Order API and connect it to Claude Code / an assistant; threat-model it.
- Practise 4–5 system designs out loud with estimates (URL shortener, notifications, booking, rate limiter, feed).

**Weeks 13–14: Capstone + interview prep**

- Finish the Chapter 43 project. Load test it, write the README with numbers.
- DSA practice continues in parallel (most Indian companies still run DSA rounds for freshers).
- Practise system design basics: URL shortener, rate limiter, chat, booking, feed.
- Mock interviews: explain *why* for every decision in your project.

**Good resources to go deeper:**

- *Designing Data-Intensive Applications* by Martin Kleppmann (the "bible" for transactions, replication, partitioning, streams)
- PostgreSQL docs on "Concurrency Control" and "Indexes"; the MongoDB docs on "Indexing Strategies" and "Data Modeling"
- Stripe's engineering blog posts on idempotency and rate limiters
- AWS Architecture Blog: "Exponential Backoff and Jitter"
- Google SRE Book (free online): monitoring, the golden signals, SLOs
- OWASP Top 10 and the OWASP API Security Top 10
- Node.js official docs: "The Node.js Event Loop", "Don't Block the Event Loop"

## Final words

Seniors don't expect a fresher to have run Kafka at scale. They **do** expect you to:

1. Know **what problem** each tool solves,
2. Know **what goes wrong** without it, and
3. Explain the **trade-offs** honestly ("it depends on…, and here's how I'd decide").

If you can explain every decision in your capstone project with that mindset, you'll stand out from most fresher candidates. Good luck. Build it, break it, measure it, and explain it.
