# 39. Architecture Patterns: REST vs GraphQL vs gRPC, Events, CQRS, Consistent Hashing

## 39.1 API styles compared

| | REST | GraphQL | gRPC |
|---|---|---|---|
| Transport/format | HTTP + JSON | HTTP (usually POST) + JSON | HTTP/2 + Protobuf (binary) |
| Shape of response | Fixed by the server | **Client chooses fields** | Fixed by the `.proto` contract |
| Strengths | Simple, cacheable (HTTP caching/CDN), universal | No over/under-fetching, one round trip for nested data, great for varied clients | Fast, small payloads, strict typed contracts, streaming, code generation |
| Weaknesses | Over/under-fetching, many round trips | Caching is harder, N+1 (needs DataLoader), query cost control, more complex security | Not browser-native (needs grpc-web), harder to debug by hand |
| Typical use | Public APIs, most CRUD backends | Mobile/web frontends aggregating many sources (BFF) | Internal service-to-service calls |

Many companies use **REST or GraphQL at the edge** and **gRPC or events internally**.

**GraphQL security angle** (it gets abused in specific ways):

- **Deep/expensive queries**: `user { friends { friends { friends { ... } } } }`. Enforce depth limits and query cost analysis (`graphql-depth-limit`, cost plugins).
- **Batching/aliases bypass rate limits**: 1,000 `login` mutations in one HTTP request using aliases. Rate limit per operation, not per HTTP request.
- **Introspection** reveals your whole schema. Disable it in production (or restrict it).
- **Authorization per field/resolver**, not just per endpoint (BOLA applies to every resolver).
- Use **persisted queries** (an allow-list of known queries) for mobile apps.

## 39.2 API gateway and BFF

- **API gateway** (Kong, AWS API Gateway, Envoy, NGINX): a single entry point that handles TLS, auth verification, rate limiting, routing to services, request/response transformation, and API keys/plans.
- **BFF (Backend-For-Frontend)**: a thin backend per client type (web, Android, iOS, partner) that aggregates downstream services into exactly what that UI needs. It's also the most secure place to keep OAuth tokens for web apps (Ch. 29.4).

## 39.3 Event-driven architecture

Instead of services calling each other synchronously, services **publish events** ("OrderPlaced") and others **react**.

```
               ┌──────────────> inventory-service (reserve stock)
 order-service │──────────────> notification-service (email/SMS/push)
 publishes ────┤──────────────> analytics-service (dashboards)
 OrderPlaced   │──────────────> loyalty-service (award points)
               └──────────────> fraud-service (score the order)
 order-service doesn't know or care who listens -> loose coupling, easy to add consumers
```

**Benefits:** decoupling, independent scaling, resilience (consumers can be down temporarily), audit trail. **Costs:** eventual consistency, harder debugging (needs tracing), duplicate/out-of-order events (needs idempotency and versioning), schema evolution.

**Event design tips:**

- Name events in the **past tense** (`order.placed`, `payment.captured`).
- Include `eventId`, `type`, `version`, `occurredAt`, an aggregate ID, and **only the necessary data**.
- Evolve schemas **backward-compatibly** (add optional fields; never repurpose fields). A schema registry helps at scale.
- Publish reliably with the **outbox** (Ch. 5). Consume **idempotently** (Ch. 6, 9).

**Choreography vs orchestration (sagas):**

- *Choreography*: each service reacts to events and emits new ones. Simple for 2 to 3 steps, but the flow becomes hard to see as it grows.
- *Orchestration*: a central **orchestrator** (a workflow engine like Temporal or AWS Step Functions, or your own state machine) tells each service what to do and handles compensation. Clearer for complex flows like order → payment → shipping → refunds.

## 39.4 CQRS and event sourcing (know what they are and when NOT to use them)

**CQRS (Command Query Responsibility Segregation):** use separate models for **writes** (commands, normalized, validated) and **reads** (queries, denormalized views optimized for screens). Example: orders are written to Postgres, and an event updates a denormalized "order history" document in Elasticsearch/Mongo for fast search. You've already seen a light version: caching and read replicas.

**Event sourcing:** store the **sequence of events** as the source of truth (`Deposited 500`, `Withdrew 200`) instead of the current state, and derive state by replaying them (plus snapshots). Great for audit-heavy domains (ledgers, banking), time travel and debugging. But it's complex: schema evolution, replays, eventual consistency.

**Senior answer:** "Both add significant complexity. I'd use CQRS-style read models when read and write patterns diverge a lot (search, dashboards), and event sourcing only where a full audit history is a core requirement, like a ledger."

## 39.5 Consistent hashing (sharding caches/data without mass reshuffling)

**Problem:** you distribute keys across N cache servers using `hash(key) % N`. When N changes from 4 to 5, **almost every key** maps to a different server, so the whole cache misses at once and the DB is flooded.

**Consistent hashing:** place servers on a **ring** (hash space 0 to 2³²). A key goes to the **first server clockwise** from its hash. Adding or removing a server moves only the keys in **one segment** (~1/N of them). **Virtual nodes** (each server placed many times on the ring) balance the load.

```js
// A minimal consistent-hash ring with virtual nodes
const crypto = require('node:crypto');
const h = (s) => crypto.createHash('md5').update(s).digest().readUInt32BE(0);   // 32-bit position

class HashRing {
  constructor(nodes = [], vnodes = 100) {
    this.vnodes = vnodes;
    this.ring = [];                       // sorted array of { pos, node }
    nodes.forEach((n) => this.add(n));
  }
  add(node) {
    for (let i = 0; i < this.vnodes; i++) this.ring.push({ pos: h(`${node}#${i}`), node });
    this.ring.sort((a, b) => a.pos - b.pos);
  }
  remove(node) { this.ring = this.ring.filter((v) => v.node !== node); }
  get(key) {
    const pos = h(key);
    // binary search for the first vnode with pos >= key's pos (wrap around to 0)
    let lo = 0, hi = this.ring.length;
    while (lo < hi) { const mid = (lo + hi) >> 1; if (this.ring[mid].pos < pos) lo = mid + 1; else hi = mid; }
    return this.ring[lo % this.ring.length].node;
  }
}

const ring = new HashRing(['cache-a', 'cache-b', 'cache-c']);
console.log(ring.get('user:42'));   // the same key always maps to the same node
ring.add('cache-d');                // only ~1/4 of keys move to cache-d
```

Used by: DynamoDB/Cassandra partitioning, Redis Cluster-like sharding ideas (Redis Cluster actually uses 16,384 hash slots, a related idea), CDNs and load balancers (sticky routing), and Discord's message routing.

## 39.6 Other building blocks to recognize

- **Bloom filter**: a probabilistic set. "Definitely not present" or "maybe present", using tiny memory. Used for cache-penetration protection (Ch. 8), "username taken?" pre-checks, and in DB engines.
- **HyperLogLog**: approximate unique counts (daily unique visitors) in ~12 KB (Redis `PFADD`/`PFCOUNT`).
- **Leader election / consensus** (Raft): how etcd, Kafka KRaft and Mongo replica sets pick a primary. Know the idea: majority votes, terms, and why you need an odd number of nodes (3 or 5).
- **Service discovery & service mesh**: how services find and securely talk to each other (K8s DNS, Consul, Istio with mTLS).
- **Feature flags**: decouple deploy from release (Ch. 26).

## 39.7 Interview follow-ups

**Q: When would you choose GraphQL over REST?** Multiple client types needing different data shapes, deeply nested data from many sources, and rapid frontend iteration, as long as you're ready to handle caching, N+1 (DataLoader), query cost limits and per-resolver authorization.

**Q: Explain consistent hashing.** Nodes and keys are hashed onto a ring, and a key belongs to the next node clockwise. Adding or removing a node only remaps the keys in its segment (~1/N). Virtual nodes smooth out the distribution.

**Q: What problems come with event-driven systems?** Eventual consistency, duplicates and reordering (so: idempotent consumers, versioning), harder debugging (tracing), schema evolution, and the dual-write problem (so: the outbox).

\newpage

# 40. System Design Interviews: Framework + Worked Designs

## 40.1 The framework (45 to 60 minute interview)

```
1. REQUIREMENTS (5-8 min)   functional: what must it do? (3-5 core features only)
                            non-functional: scale (DAU, RPS), latency, availability, consistency,
                            durability, security; what's OUT of scope
2. ESTIMATES (3-5 min)      QPS (avg & peak), storage/year, bandwidth, cache size
3. API (3-5 min)            the key endpoints with request/response
4. DATA MODEL (5 min)       entities, SQL vs NoSQL and WHY, keys and indexes
5. HIGH-LEVEL DESIGN (10)   boxes: clients, LB, services, DB, cache, queue, storage, CDN
6. DEEP DIVES (15)          the 2-3 hardest parts; trade-offs; failure handling
7. WRAP-UP (3-5)            bottlenecks, monitoring, security, future scaling
```

**Back-of-envelope cheat sheet:**

- 1 day ≈ 86,400 s ≈ **10⁵ s** (good enough for estimates).
- 1 million requests/day ≈ **12 RPS** average. Peak ≈ 2 to 5× the average (Indian traffic peaks: evenings, sales, IPL).
- 100 M DAU × 10 actions/day = 10⁹/day ≈ **12,000 RPS**.
- A single Postgres box handles thousands of simple QPS. One Redis node handles ~100k ops/s. One Node.js pod handles a few hundred to a few thousand RPS depending on the work.

## 40.2 Worked design 1: URL shortener (like bit.ly)

**Requirements.** Create a short link for a long URL (optional custom alias, optional expiry); redirect fast; basic click analytics. Non-functional: 100 M new links/month, 100:1 read:write ratio, redirect p99 < 50 ms, highly available; links shouldn't be guessable in sequence.

**Estimates.**

- Writes: 100 M / (30 × 10⁵ s) ≈ **40 writes/s** (peak ~200).
- Reads: 100× → **4,000 redirects/s** (peak ~20,000).
- Storage: 100 M/month × 12 × 5 years = 6 B links × ~500 bytes ≈ **3 TB**.
- Code length: base62 with 7 characters = 62⁷ ≈ **3.5 trillion** combinations. Plenty.

**API.**

```
POST /api/v1/links   { longUrl, customAlias?, expiresAt? }  -> 201 { shortUrl: "https://sho.rt/aZ3kP9q" }
GET  /:code          -> 301/302 Location: longUrl
GET  /api/v1/links/:code/stats -> { clicks, byDay, byCountry }
```

**301 vs 302?** A 301 (permanent) is cached by browsers, so less load on you but you **lose analytics** for repeat clicks. A 302 (temporary) means every click hits you, so you keep analytics. Most shorteners use 302 (or 301 with short cache headers).

**Data model.** `links(code PK, long_url, owner_id, created_at, expires_at)`. Lookups are by key only, so a key-value store (DynamoDB/Cassandra) or Postgres both work. Clicks go to an analytics store (ClickHouse/BigQuery) via events.

**Generating codes (the main deep dive):**

| Approach | How | Trade-offs |
|---|---|---|
| Hash the URL (MD5 → base62, take 7 chars) | Deterministic | Collisions must be handled (check + rehash); same URL = same code (sometimes desired) |
| Counter + base62 | A global counter (DB sequence / Redis INCR) → base62 | Unique, simple; but **sequential = guessable** (shuffle/encrypt the counter, e.g. Feistel/Hashids style) and the counter is a coordination point |
| **Pre-generated key ranges** | A Key Generation Service hands each app server a block of 10,000 unused IDs | No per-request coordination, fast; losing a block on a crash is acceptable |
| Random 7-char base62 + unique constraint | `crypto.randomInt` per char, insert, retry on conflict | Simple, unguessable; collisions are rare at this keyspace size |

```js
const ALPHABET = '0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ';
const crypto = require('node:crypto');
const randomCode = (len = 7) => Array.from({ length: len }, () => ALPHABET[crypto.randomInt(62)]).join('');

async function createLink(longUrl, ownerId) {
  validateUrl(longUrl);                      // https only, length limit, malware/phishing check (security!)
  for (let attempt = 0; attempt < 5; attempt++) {
    const code = randomCode();
    try {
      await Link.create({ _id: code, longUrl, ownerId });   // _id unique -> collision throws 11000
      return code;
    } catch (e) { if (e.code !== 11000) throw e; }
  }
  throw new Error('Could not allocate code');
}
```

**Read path (where the scale is):**

```
client -> CDN/edge (cache popular codes) -> LB -> redirect service -> Redis (code -> url, LRU)
                                                         | miss
                                                         v
                                                  DB (replicas) -> fill cache
redirect service -> async "click" event -> Kafka -> analytics consumers -> ClickHouse
                    (never slow the redirect for analytics)
```

The hot set fits in cache (top 20% of links ≈ 80% of traffic). Set cache TTLs to respect expiry.

**Security & abuse (mention it, top candidates always do):** phishing/malware links (scan with Google Safe Browsing, block-lists, report abuse), rate limits per user/IP for link creation, no open-redirect abuse of *your* domain's reputation, unguessable codes for private links, and custom alias validation (no `admin`, `api`, offensive words).

## 40.3 Worked design 2: notification service (OTP, order updates, marketing)

**Requirements.** Other services request notifications over SMS, email, push and WhatsApp (popular in India). Supports templates, user preferences (opt-outs, quiet hours), priorities (an OTP must arrive in seconds; marketing can wait), retries, provider failover, and delivery tracking. Scale: 50 M notifications/day, with peaks during sales.

**Estimates.** 50 M/day ≈ 600/s average, peaks ~5,000/s (sale campaigns).

**High-level design:**

```
 producers (order, auth, marketing)
        │  POST /notify { userId, template, data, channels?, priority, idempotencyKey }
        v
 ┌───────────────┐   validate, idempotency, render template, check preferences/DND/quiet hours
 │ notification  │──> write notification record (status=QUEUED)
 │   API         │──> enqueue by PRIORITY + CHANNEL
 └───────────────┘
        │
   ┌────┴───────────────┬─────────────────────┬────────────────────┐
   v                    v                     v                    v
 queue: otp-high     queue: sms-normal     queue: email          queue: push
   │                    │                     │                    │
 SMS workers ──> provider A (primary) ─ fail/slow ─> provider B (failover, circuit breaker)
 email workers ──> SES/SendGrid      push workers ──> FCM/APNs
        │
        └──> delivery callbacks (webhooks) -> update status -> metrics/analytics
```

**Deep dives:**

1. **Priority isolation**: OTPs get dedicated queues and workers, so a 10 M marketing blast can never delay an OTP (bulkhead pattern).
2. **Provider failover**: a per-provider circuit breaker (Ch. 13) and routing rules (cost, success rate, latency), plus retries with backoff for transient errors only.
3. **Idempotency**: producers pass an idempotency key, so the user never gets the same SMS three times when a producer retries (Ch. 6). Dedupe in workers too (at-least-once delivery).
4. **Rate limiting & compliance**: per-user caps (no more than N marketing messages/day), **TRAI DLT registration** for SMS templates/sender IDs in India, quiet hours (no marketing at night), unsubscribe handling, and DND preferences.
5. **Templates & localization**: templates with versions; Hindi/regional languages; variables escaped properly (no HTML injection in emails).
6. **Tracking**: statuses QUEUED → SENT → DELIVERED/FAILED from provider webhooks (verify signatures, Ch. 20). Metrics: delivery rate and latency per channel/provider.
7. **Security**: no OTPs in logs; OTP SMS pumping protection (Ch. 10); internal API authentication (mTLS/service tokens) so only trusted services can send.

## 40.4 Worked design 3 (short): BookMyShow-style seat booking

Key points to hit: seat hold with expiry (`UPDATE ... WHERE status='AVAILABLE' OR hold expired`), or Redis `SET seat NX PX 600000` as a fast lock with the DB as the source of truth; payment with an idempotency key; confirm via webhook; release holds on timeout (delayed job); a **virtual waiting room/queue** for blockbuster openings (admit users at a controlled rate); a read-heavy seat map served from cache with short TTLs plus real-time updates via WebSocket/SSE; and the DB partitioned by show/venue. (Concepts from Ch. 5, 6, 13, 17, 19, 22.)

## 40.5 What interviewers actually evaluate

- Did you **clarify requirements** before drawing boxes?
- Are your **numbers** roughly right, and do they drive decisions (cache size, partitioning)?
- Do you explain **trade-offs** ("I chose X over Y because…, at the cost of…")?
- Do you handle **failure** (what if Redis or the provider is down?), **consistency**, and **security**?
- Can you go **deep** on one component (e.g. code generation or the rate limiter) with real details: TTLs, indexes, the Lua script?

That last point is where everything in this guide pays off: you can go deeper than candidates who only memorized diagrams.

\newpage

# 41. Engineering Habits, Communication & a Standout Portfolio

## 41.1 Git like a professional

```bash
git switch -c feat/order-idempotency          # one branch per change
git add -p                                     # stage hunks deliberately (review your own diff!)
git commit -m "feat(orders): add idempotency keys to POST /orders"
git fetch origin && git rebase origin/main     # keep history linear; resolve conflicts locally
git push -u origin feat/order-idempotency
# open a small PR with a clear description
git commit --fixup <sha> && git rebase -i --autosquash origin/main   # tidy up before merge
git bisect start; git bisect bad; git bisect good v1.4.0             # find which commit broke it
git reflog                                     # recover "lost" commits after a bad reset
```

- **Conventional Commits** (`feat:`, `fix:`, `refactor:`, `test:`, `docs:`) make history readable and enable automated changelogs.
- **Small PRs** (under ~400 lines) get reviewed faster and better.
- A **PR description template**: what/why, how it was tested, risks and rollback, screenshots or metrics.

## 41.2 Code review: giving and receiving

What strong reviewers look at, in order:

1. **Correctness**: edge cases, error handling, concurrency, idempotency.
2. **Security**: input validation, authZ checks, secrets, injection (Part E checklist).
3. **Data**: migrations safe (expand/contract)? indexes for new queries?
4. **Operability**: logs, metrics, timeouts, feature flag/rollback plan.
5. **Tests**: do they cover the important paths and failures?
6. Readability and naming. Style is the linter's job, not the reviewer's.

Phrase comments as questions or suggestions, with reasons ("This runs a query per item. Could we batch with `$in` to avoid N+1?"). When receiving reviews, don't take it personally: respond to every comment and push follow-up commits.

## 41.3 Design docs and ADRs

Before building something non-trivial, write a 1 to 2 page **design doc**: context, goals and non-goals, the proposed design, alternatives considered, risks, rollout plan, and monitoring. Record big decisions as **ADRs (Architecture Decision Records)**:

```markdown
# ADR-007: Use cursor-based pagination for order history
Status: Accepted (2026-11-20)
Context: Offset pagination on orders (40M rows) takes >1.5s at deep pages; duplicates during scroll.
Decision: Keyset pagination on (created_at DESC, id DESC) with opaque signed cursors.
Consequences: + constant-time pages, stable scrolling. - No "jump to page N"; admin table keeps offset (small data).
```

Putting 3 to 5 ADRs in your project repo is a **rare and very strong signal** for a fresher.

## 41.4 Production mindset: on-call, runbooks, postmortems

- **Runbook**: for each alert, what it means, the dashboards to check, and the steps to mitigate ("Payment circuit open → check provider status page → switch to provider B via flag → …").
- **Postmortem (blameless)**: timeline, impact, root cause (use the "5 whys"), what went well, and action items with owners. Focus on systems, not people.
- **Mitigate first, then debug**: roll back, toggle the flag, scale up. The root cause comes after users are safe.
- **SLOs and error budgets** (Ch. 14) decide when to slow down feature work to fix reliability.

## 41.5 Using AI coding tools responsibly

AI assistants are now standard in Indian tech companies. Top engineers use them well:

- Use them for boilerplate, tests, explanations, and exploring unfamiliar APIs.
- **You own every line you commit.** Review AI output for security (injection, missing authZ, hardcoded secrets, outdated or vulnerable packages, **hallucinated package names**, which attackers register: "slopsquatting").
- Never paste secrets, customer data or proprietary code into tools your company hasn't approved.
- In interviews, you'll be judged on whether you **understand** the code and its trade-offs, which is what this guide trains.

## 41.6 Building a portfolio that gets shortlisted

**One deep project beats five tutorial clones.** Use the capstone (Ch. 43), extended with the security and top-1% chapters:

| Signal | How to show it |
|---|---|
| Real-world correctness | Idempotency, transactions, a concurrency test proving no overselling |
| Security | Threat model doc, security tests (NoSQL injection, IDOR, mass assignment), Semgrep/gitleaks in CI, a hardened baseline, a refresh-token reuse-detection demo |
| Performance | k6 load test results; "p99 went from 380 ms to 12 ms after X", with flamegraph screenshots |
| Operability | Grafana dashboard screenshot, alerts, runbook, graceful shutdown, health checks |
| Engineering maturity | ADRs, conventional commits, CI badges, OpenAPI docs, a clean README with an architecture diagram |
| Deployment | Live URL on a real domain (Docker on a VM/ECS/Render) with HTTPS |

**Resume bullet formula** (achievement + how + metric):

- ❌ "Made an e-commerce website using MERN stack."
- ✅ "Built an order & payment API (Node.js, MongoDB, Redis, BullMQ) with idempotency keys, atomic stock reservation and refresh-token rotation; cut product-listing p99 latency from 380 ms to 12 ms via compound indexes and Redis caching (k6, 500 VUs)."

**How to talk about your project (STAR + depth):** be ready for "Why Redis and not in-memory?", "What happens if the worker crashes mid-job?", "How do you know there's no race condition?", "How would this change at 100× traffic?" Every chapter's interview follow-ups prepare you for exactly these.

**Extra signals that put you in the top 1%:**

- **Open source**: fix a doc, a bug or a test in a library you used (Express, Mongoose, BullMQ, Zod). Even one merged PR stands out.
- **Write**: 3 to 5 blog posts explaining what you built and learned ("How I made checkout idempotent", "Hunting a memory leak in Node"). Teaching proves understanding.
- **Security practice** (since you're into security): PortSwigger Web Security Academy labs (free), OWASP Juice Shop, HackTheBox/TryHackMe; responsible disclosures on bug bounty platforms (HackerOne, Bugcrowd, and Indian programs on platforms like Intigriti or company VDPs). A backend developer with genuine AppSec skills is rare and valued, especially in fintech.
- **DSA**: still needed for most Indian fresher interviews. Keep consistent practice (arrays, hashing, two pointers, sliding window, trees, graphs, heaps, DP basics).
- **Communication**: explain trade-offs clearly and admit what you don't know ("I haven't used Kafka in production, but here's how I'd reason about it…").

## 41.7 Final checklist: are you in the top 1%?

- [ ] I can explain the event loop, use all CPU cores, and profile CPU and memory issues.
- [ ] I write SQL with joins, window functions and upserts, and read EXPLAIN plans.
- [ ] I design indexes using ESR and verify them with explain.
- [ ] I can prevent double payments (transactions, idempotency, constraints, state machines).
- [ ] I've implemented sessions **and** JWT access + refresh with rotation, and full authorization.
- [ ] I can cache safely (stampede, invalidation, no cross-user leaks).
- [ ] I've used a queue with retries, DLQ and idempotent consumers, and I know the outbox pattern.
- [ ] I apply timeouts, retries with jitter and circuit breakers to every external call.
- [ ] My services have structured logs, metrics, traces, health checks and graceful shutdown.
- [ ] I ship hardened Docker images through CI with security scans.
- [ ] I can find and fix the OWASP Top 10 / API Top 10 issues in Node code, and I threat-model my features.
- [ ] I can do a structured system design with estimates and trade-offs.
- [ ] I have one deep, deployed, documented project with tests, metrics and ADRs, and I can defend every decision in it.

\newpage
