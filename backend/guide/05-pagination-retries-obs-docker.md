# 12. Pagination: cursor-based, not OFFSET 100000

## 12.1 The problem

```js
// Page 5000 of orders, 20 per page
Order.find().sort({ createdAt: -1 }).skip(99980).limit(20);
// SQL: SELECT * FROM orders ORDER BY created_at DESC OFFSET 99980 LIMIT 20;
```

Page 1 takes 3 ms. Page 5000 takes **1.8 s**. Why? `OFFSET`/`skip` doesn't "jump". The database must **walk through and discard** 99,980 rows before returning 20. The cost grows linearly with the page number.

The second problem is **inconsistent results**. While a user scrolls, new orders get inserted at the top. Every row shifts down by one, so the user sees a **duplicate** item on the next page. If something is deleted, they **miss** an item.

```
Page 1 (offset 0):  [A B C D E]
--- new item Z inserted at top ---
Page 2 (offset 5):  [E F G H I]   <- E shown again!
```

## 12.2 Core idea: cursor (keyset) pagination

Instead of "skip N rows", say **"give me 20 rows after the last one I saw"**, using an indexed column:

```sql
-- First page
SELECT * FROM orders WHERE user_id = 42
ORDER BY created_at DESC, id DESC LIMIT 20;

-- Next page: last row seen had created_at = '2026-11-01 10:00', id = 9876
SELECT * FROM orders WHERE user_id = 42
  AND (created_at, id) < ('2026-11-01 10:00', 9876)   -- row-value comparison
ORDER BY created_at DESC, id DESC LIMIT 20;
```

With an index on `(user_id, created_at DESC, id DESC)`, the DB **seeks directly** to the position in the B-Tree, so **page 1 and page 5000 cost the same**.

**Why add `id` as a tie-breaker?** Two orders can have the *same* `created_at`. Without a unique tie-breaker, rows at the page boundary can be skipped or duplicated. The sort key must be **unique and stable**.

## 12.3 Implementation in Express + MongoDB

```js
// utils/cursor.js : opaque cursors (clients shouldn't depend on their internals)
const encodeCursor = (obj) => Buffer.from(JSON.stringify(obj)).toString('base64url');
const decodeCursor = (str) => {
  try { return JSON.parse(Buffer.from(str, 'base64url').toString('utf8')); }
  catch { return null; }   // tampered/garbage cursor
};
module.exports = { encodeCursor, decodeCursor };
```

```js
// controllers/order.controller.js
const mongoose = require('mongoose');
const { encodeCursor, decodeCursor } = require('../utils/cursor');

// Index needed: orderSchema.index({ userId: 1, createdAt: -1, _id: -1 });

exports.listMyOrders = async (req, res) => {
  const limit = Math.min(Number(req.query.limit) || 20, 100); // CAP the page size!
  const filter = { userId: req.user.id };

  if (req.query.cursor) {
    const c = decodeCursor(req.query.cursor);
    if (!c?.createdAt || !c?.id) throw new AppError(400, 'BAD_CURSOR', 'Invalid cursor');
    const createdAt = new Date(c.createdAt);
    const id = new mongoose.Types.ObjectId(c.id);
    // "After" the last item in DESC order = older createdAt,
    // OR same createdAt with smaller _id (tie-breaker)
    filter.$or = [
      { createdAt: { $lt: createdAt } },
      { createdAt, _id: { $lt: id } },
    ];
  }

  // Fetch ONE extra row to know whether another page exists (no COUNT query needed)
  const rows = await Order.find(filter)
    .sort({ createdAt: -1, _id: -1 })
    .limit(limit + 1)
    .select('status amount createdAt')    // send only what the UI needs
    .lean();

  const hasMore = rows.length > limit;
  const items = hasMore ? rows.slice(0, limit) : rows;
  const last = items[items.length - 1];

  res.json({
    data: items,
    pagination: {
      hasMore,
      nextCursor: hasMore ? encodeCursor({ createdAt: last.createdAt, id: last._id }) : null,
    },
  });
};
```

The client calls `GET /orders?limit=20`, then `GET /orders?limit=20&cursor=eyJjcmVhdGVk...` until `hasMore` is false. This fits **infinite scroll** (Instagram, Twitter/X, Swiggy order history) perfectly.

## 12.4 Offset vs cursor: when to use which

| | Offset (`?page=7`) | Cursor (`?cursor=xyz`) |
|---|---|---|
| Jump to page 50 | ✅ | ❌ (only next/prev) |
| Performance at deep pages | ❌ degrades linearly | ✅ constant |
| Stable with inserts/deletes | ❌ duplicates/misses | ✅ |
| Total count / page numbers | ✅ (needs COUNT) | Usually not shown |
| Best for | Small datasets, admin tables with page numbers | Feeds, infinite scroll, APIs, large tables, sync/export jobs |

**Offset is fine** for small, bounded datasets (an admin table of 2,000 rows). Real APIs (Stripe uses `starting_after`, Slack, GitHub, Facebook Graph) use cursors.

## 12.5 Other pagination details seniors ask about

- **`COUNT(*)` is expensive** on big tables. Show "1000+" or use estimates (`pg_class.reltuples`, Mongo `estimatedDocumentCount()`).
- **Always cap `limit`** (e.g. max 100). Otherwise `?limit=1000000` is a DoS.
- **Sorting by a user-chosen column** needs an index for each allowed sort. Whitelist the sortable fields.
- **Batch processing** (a cron job over 10 million users): also use keyset iteration (`_id > lastId LIMIT 1000`), never skip/offset.

```js
// Processing ALL users in batches safely (e.g. a nightly job)
let lastId = null;
while (true) {
  const q = lastId ? { _id: { $gt: lastId } } : {};
  const batch = await User.find(q).sort({ _id: 1 }).limit(1000).lean();
  if (batch.length === 0) break;
  await processBatch(batch);
  lastId = batch[batch.length - 1]._id;
}
```

## 12.6 Security angle: pagination, scraping and enumeration

**1. Unbounded limits = DoS.** Always cap `limit` (we did: max 100).

**2. Cursor tampering.** Our cursor is just base64 JSON, so anyone can decode and edit it. That's fine **only if the cursor contains nothing security-relevant**. The `userId` filter comes from the session, never from the cursor. If cursors carry filters, **sign them**:

```js
const crypto = require('node:crypto');
const SECRET = process.env.CURSOR_SECRET;

function signCursor(obj) {
  const body = Buffer.from(JSON.stringify(obj)).toString('base64url');
  const sig = crypto.createHmac('sha256', SECRET).update(body).digest('base64url');
  return `${body}.${sig}`;
}
function verifyCursor(token) {
  const [body, sig] = String(token).split('.');
  if (!body || !sig) return null;
  const expected = crypto.createHmac('sha256', SECRET).update(body).digest('base64url');
  if (sig.length !== expected.length || !crypto.timingSafeEqual(Buffer.from(sig), Buffer.from(expected))) return null;
  return JSON.parse(Buffer.from(body, 'base64url').toString());
}
```

**3. Enumeration via sequential IDs.** `/invoices/1001`, `/invoices/1002`... Sequential public IDs make scraping trivial (combined with any IDOR, it's a full data dump), and they **leak business metrics**: order #50213 today and #50913 tomorrow means ~700 orders/day. Use non-guessable public IDs (UUIDv7/ULID/random) **in addition to** proper authorization checks.

**4. Scraping.** Public listing APIs get scraped by competitors. Use rate limits per IP/user, bot detection, and keep sensitive fields off list endpoints.

## 12.7 Interview follow-ups

**Q: Why is OFFSET slow?** The DB must produce and discard all skipped rows. It can't jump to row N in a B-Tree without counting through it.

**Q: How do you go to the "previous page" with cursors?** Reverse the comparison and sort with the first item's cursor, then reverse the results. Or keep a cursor stack in the client.

**Q: What if the sort column isn't unique?** Add a unique tie-breaker (the id) to both the ORDER BY and the cursor.

\newpage

# 13. Timeouts & Retries: with backoff and jitter

## 13.1 The problem

Your order API calls the payment service. One day the payment service gets slow: it doesn't fail, it just takes **60 seconds** to answer. What happens to *you*?

```
Every incoming request waits 60s on payment ->
  open connections pile up -> memory grows -> DB pool connections held ->
  event loop busy with thousands of pending sockets ->
  YOUR service becomes slow -> services calling YOU pile up too ->
  CASCADING FAILURE: the whole system is down because ONE dependency was slow.
```

**A slow dependency is more dangerous than a dead one.** A dead one fails fast. A slow one silently consumes all your resources.

## 13.2 Timeouts: never wait forever

**Rule #1: every network call needs a timeout.** By default, many clients wait a very long time or forever. Node's `fetch` has no overall timeout by default.

Types of timeouts:

- **Connect timeout**: how long to establish TCP/TLS (short, e.g. 1 to 3 s).
- **Request/read timeout**: how long to wait for the response.
- **Overall deadline**: the total time budget, including retries.

```js
// lib/http.js : fetch with timeout via AbortSignal (Node 18+)
async function fetchWithTimeout(url, options = {}, timeoutMs = 3000) {
  const res = await fetch(url, {
    ...options,
    signal: AbortSignal.timeout(timeoutMs),  // auto-aborts after timeoutMs
  });
  return res;
  // On timeout, fetch throws a DOMException named 'TimeoutError'
}
```

```js
// axios equivalent
const axios = require('axios');
const http = require('node:http');
const https = require('node:https');

const paymentClient = axios.create({
  baseURL: process.env.PAYMENT_URL,
  timeout: 3000,  // overall response timeout in ms
  httpAgent: new http.Agent({ keepAlive: true, maxSockets: 50 }),   // connection pooling!
  httpsAgent: new https.Agent({ keepAlive: true, maxSockets: 50 }),
});
```

**DB timeouts too**: Postgres `statement_timeout`, Mongo `maxTimeMS` on queries:
`Order.find(q).maxTimeMS(2000)`.

**How do you choose a timeout?** Base it on the dependency's **p99 latency** with some margin. If payment's p99 is 800 ms, a 2 to 3 s timeout is reasonable. Also, the **caller's timeout must be bigger than the callee's**. If the load balancer times out at 30 s but your app waits 60 s on a DB call, the work continues after the client has already given up (wasted work).

**Deadline propagation**: if a request has a 5 s total budget and 4 s are already used, the next downstream call should get at most 1 s. gRPC does this automatically; with HTTP you can pass a header like `X-Request-Deadline`.

## 13.3 Retries: but only the right ones

Many failures are **transient**: a network blip, a pod restarting, a 503 during deploy. Retrying fixes them.

**Retry ONLY when:**

1. The error is **transient**: network errors, timeouts, `429`, `502`, `503`, `504`.
2. The operation is **idempotent**: GET, PUT, DELETE, or POST **with an Idempotency-Key** (Chapter 6).

**NEVER retry:**

- `400`, `401`, `403`, `404`, `422`: retrying a bad request gives the same result.
- A non-idempotent POST without a key. You may charge twice.

## 13.4 Exponential backoff + jitter

If 10,000 clients fail at the same moment and all retry after exactly 1 second, they create a **synchronized spike** that knocks the server down again (a **retry storm**).

- **Exponential backoff**: wait `base × 2^attempt` (100 ms, 200 ms, 400 ms, 800 ms...) with a **max cap**.
- **Jitter**: add randomness so clients spread out.

```
No jitter:           |||||        |||||        |||||      (synchronized waves)
Full jitter:         | |  || |  ||  | | |  |  || |        (spread out evenly)
```

AWS's well-known recommendation is **"Full Jitter"**: `sleep = random(0, min(cap, base × 2^attempt))`.

```js
// lib/retry.js
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

/**
 * Retry an async function with exponential backoff + full jitter.
 * @param {Function} fn           async () => result
 * @param {object}   opts
 * @param {number}   opts.retries     max retries (not counting the first try)
 * @param {number}   opts.baseMs      first backoff
 * @param {number}   opts.maxMs       cap on a single wait
 * @param {Function} opts.isRetryable (err) => boolean
 */
async function retry(fn, { retries = 3, baseMs = 100, maxMs = 5000, isRetryable = () => true } = {}) {
  for (let attempt = 0; ; attempt++) {
    try {
      return await fn();
    } catch (err) {
      if (attempt >= retries || !isRetryable(err)) throw err;

      // Respect the server's Retry-After header if it sent one (429/503)
      const retryAfterSec = Number(err.response?.headers?.['retry-after']);
      const exp = Math.min(maxMs, baseMs * 2 ** attempt);
      const delay = Number.isFinite(retryAfterSec) && retryAfterSec > 0
        ? retryAfterSec * 1000
        : Math.random() * exp;                    // FULL JITTER

      console.warn(`retry #${attempt + 1} in ${Math.round(delay)}ms: ${err.message}`);
      await sleep(delay);
    }
  }
}

// Classify errors: what's worth retrying?
function isTransient(err) {
  if (err.name === 'TimeoutError' || err.code === 'ECONNABORTED') return true; // timeouts
  if (['ECONNRESET', 'ECONNREFUSED', 'ETIMEDOUT', 'EAI_AGAIN'].includes(err.code)) return true;
  const status = err.response?.status;
  return [429, 502, 503, 504].includes(status);
}

module.exports = { retry, isTransient };
```

```js
// Usage: charging via the payment provider, safely
const { retry, isTransient } = require('../lib/retry');

async function chargePayment(order) {
  const idempotencyKey = `charge:${order.id}`;   // SAME key across retries = no double charge
  return retry(
    () => paymentClient.post('/charges',
      { amount: order.amount, currency: 'INR', orderId: order.id },
      { headers: { 'Idempotency-Key': idempotencyKey } }),
    { retries: 3, baseMs: 200, isRetryable: isTransient }
  );
}
```

## 13.5 Retry amplification (a senior-level insight)

```
Client (3 retries) -> API Gateway (3 retries) -> Service A (3 retries) -> Service B
One failing request at B can become 4 x 4 x 4 = 64 calls!
```

Rules: **retry at one layer only** (usually the one closest to the failure, or the edge), use a **retry budget** (e.g. retries may add at most 10% extra load), and never retry when the downstream is clearly overloaded.

## 13.6 Circuit breaker: stop calling a dying service

When a dependency is down, retrying every request just wastes time and hammers it further. A **circuit breaker** works like your home's electrical fuse:

```
           failures exceed threshold (e.g. 50% in 10s)
 CLOSED ───────────────────────────────────────────> OPEN
 (calls go through,                                  (calls FAIL IMMEDIATELY,
  failures counted)                                    no network call; return fallback)
   ^                                                    │
   │ test call succeeds                                 │ after cool-down (e.g. 30s)
   │                                                    v
   └──────────────────────────────────────────── HALF-OPEN
                       test call fails -> back to OPEN   (let ONE test call through)
```

```js
// Using the popular "opossum" library
const CircuitBreaker = require('opossum');

const breaker = new CircuitBreaker(
  (order) => chargePayment(order),     // the protected call
  {
    timeout: 3000,                     // a call taking > 3s counts as failure
    errorThresholdPercentage: 50,      // open when ≥50% of calls fail...
    volumeThreshold: 10,               // ...but only after at least 10 calls (avoid noise)
    resetTimeout: 30000,               // try again (half-open) after 30s
  }
);

// Fallback when the circuit is open or the call fails
breaker.fallback(() => { throw new AppError(503, 'PAYMENT_UNAVAILABLE', 'Payments are temporarily unavailable, try again shortly'); });
breaker.on('open', () => logger.error('Payment circuit OPEN'));
breaker.on('close', () => logger.info('Payment circuit closed'));

// In the route
const result = await breaker.fire(order);
```

**Related resilience patterns:**

- **Bulkhead**: isolate resources per dependency (separate connection pools/concurrency limits) so a slow recommendation service can't eat the capacity the checkout needs. Named after ship compartments.
- **Fallbacks / graceful degradation**: if the recommendations service is down, show "popular items" from cache instead of failing the homepage.
- **Load shedding**: when overloaded, reject some requests early (503) to protect the rest.

## 13.7 The payment timeout dilemma (great interview story)

You call the payment gateway, and it **times out**. Did the charge happen? **You don't know!** Options:

1. **Don't blindly retry the charge** without an idempotency key.
2. Mark the order **`PAYMENT_PENDING`**, not "failed".
3. **Reconcile**: query the gateway's "get payment status" API (by your order id), and/or rely on its **webhook** (Chapter 20) to tell you the final status.
4. A background **reconciliation job** periodically checks all stuck `PAYMENT_PENDING` orders.

This is how Razorpay/Stripe integrations are built in real companies.

## 13.8 Security angle: timeouts against abuse

1. **Inbound timeouts** (Chapter 1's Slowloris section): `headersTimeout`, `requestTimeout`, plus proxy timeouts.
2. **Outbound calls to attacker-controlled URLs** (webhook URLs customers register, "import from URL" features): an attacker points you at a server that **never responds** or streams **gigabytes**. Always set a timeout **and** a maximum response size:

```js
const res = await axios.get(url, {
  timeout: 5000,
  maxContentLength: 5 * 1024 * 1024,   // 5 MB max response body
  maxRedirects: 0,                      // redirects can bypass SSRF checks (Chapter 33)
  responseType: 'arraybuffer',
});
```

3. **Retry amplification as DoS.** If an attacker can make your service fail, aggressive retries multiply the load on your dependencies. Use retry budgets and circuit breakers.
4. **Denial of wallet.** On serverless/autoscaling platforms, slow or expensive requests turn into a **cloud bill attack**. Timeouts, rate limits and autoscaling maximums cap the cost.

## 13.9 Interview follow-ups

**Q: Why jitter?** It de-synchronizes retries from many clients, preventing thundering-herd retry storms.

**Q: Which errors do you retry?** Transient ones (network errors, timeouts, 429/502/503/504) and only for idempotent operations. Never 4xx validation/auth errors.

**Q: Timeout vs circuit breaker?** A timeout limits how long *one* call waits. A circuit breaker stops making calls *at all* for a while after repeated failures, which fails fast and gives the dependency time to recover.

**Q: What if the timeout fires but the server actually completed the work?** That's why retries need idempotency, and why you need reconciliation for critical operations.

\newpage

# 14. Logs, Metrics, Traces: debug prod without guessing

## 14.1 The problem

A customer says: "My payment failed at 3:42 PM." You have 12 pods, 4 services and millions of log lines. With `console.log("error here")` you have **no idea** which request, which user, which pod, or which downstream call failed.

**Observability** = being able to answer *"what is happening and why?"* from the outside, using the three pillars:

| Pillar | Question it answers | Example |
|---|---|---|
| **Logs** | *What exactly happened* in this request? | `{"level":"error","requestId":"abc","userId":"u1","msg":"payment declined","code":"CARD_EXPIRED"}` |
| **Metrics** | *How much / how often / how fast*, as numbers over time? | p99 latency = 850 ms, error rate = 2.3%, queue depth = 12,000 |
| **Traces** | *Where did the time go* across services for one request? | API 1200 ms = DB 40 ms + payment 1100 ms + cache 2 ms |

Usual flow when something breaks: **Metrics alert you** ("error rate > 5%") → **traces show where** (the payment service is slow) → **logs show why** ("TLS handshake timeout to bank X").

## 14.2 Structured logging with Pino

**Structured** = JSON, not free text. Machines (ELK/Loki/Datadog/CloudWatch) can then filter `userId = "u1" AND level = "error"`.

```js
// lib/logger.js
const pino = require('pino');

const logger = pino({
  level: process.env.LOG_LEVEL || 'info',  // trace < debug < info < warn < error < fatal
  base: { service: 'order-api', env: process.env.NODE_ENV, version: process.env.APP_VERSION },
  // REDACT secrets & PII: never log passwords, tokens, card numbers, OTPs
  redact: {
    paths: ['req.headers.authorization', 'req.headers.cookie', '*.password', '*.otp', '*.cardNumber'],
    censor: '[REDACTED]',
  },
  timestamp: pino.stdTimeFunctions.isoTime,
});
module.exports = logger;
// In dev, pipe output through "pino-pretty" for readable logs:  node server.js | npx pino-pretty
```

Why Pino over Winston or console.log? It's very fast (low overhead, async-friendly), and JSON by default. `console.log` in a hot path writes synchronously in some environments, which can block.

### Request ID / correlation ID: the most important logging practice

```js
// middlewares/requestId.js
const crypto = require('node:crypto');
const logger = require('../lib/logger');

module.exports = (req, res, next) => {
  // Reuse an incoming id (from the LB/gateway/upstream service) or create one
  req.id = req.get('X-Request-Id') || crypto.randomUUID();
  res.set('X-Request-Id', req.id);         // client/support can quote it
  // Child logger: EVERY log line from this request automatically includes these fields
  req.log = logger.child({ requestId: req.id });
  next();
};
```

```js
// middlewares/accessLog.js : one line per request with timing
module.exports = (req, res, next) => {
  const start = process.hrtime.bigint();
  res.on('finish', () => {
    const ms = Number(process.hrtime.bigint() - start) / 1e6;
    req.log.info({
      method: req.method,
      route: req.route?.path,       // "/orders/:id", not the raw URL with ids
      status: res.statusCode,
      durationMs: Math.round(ms),
      userId: req.user?.id,
    }, 'request completed');
  });
  next();
};
// (pino-http does all this for you in production code)
```

Pass the request ID to **downstream calls** (`X-Request-Id` header) and into **queue job data**, so one ID follows the whole journey across services and workers.

**Log levels in practice:**

- `error`: something failed that needs attention (with an `err` object so the stack is logged)
- `warn`: unexpected but handled (retry happened, fallback used)
- `info`: important business events (order created, payment succeeded)
- `debug`: detailed dev info. Off in production by default
- Don't log every loop iteration. Logs cost money: **Datadog/CloudWatch bills scale with volume**.

**Where do logs go?** In containers, **log to stdout**. Don't write files from the app. The platform (Docker, Kubernetes, ECS) collects stdout and ships it to ELK/Loki/CloudWatch/Datadog. (This is a "12-Factor App" principle.)

## 14.3 Metrics with Prometheus

Metrics are **numbers aggregated over time**, cheap to store and perfect for **dashboards and alerts**.

Metric types:

- **Counter**: only goes up (total requests, total errors). Rate = per-second increase.
- **Gauge**: goes up and down (active connections, queue depth, memory).
- **Histogram**: distribution of values in buckets (request duration), from which you compute **percentiles**.

**Why percentiles, not averages?** If 99 requests take 10 ms and 1 takes 10 s, the average is ~110 ms (looks fine), but **1% of users wait 10 seconds**. Track **p50, p95, p99**. That 1% often includes your biggest customers (they have the most data).

**The 4 Golden Signals** (from Google's SRE book): **Latency, Traffic, Errors, Saturation**. The **RED method** for services: **R**ate, **E**rrors, **D**uration.

```js
// lib/metrics.js
const client = require('prom-client');

client.collectDefaultMetrics(); // CPU, memory, event loop lag, GC, active handles: FREE

const httpDuration = new client.Histogram({
  name: 'http_request_duration_seconds',
  help: 'HTTP request duration',
  labelNames: ['method', 'route', 'status'],
  buckets: [0.01, 0.05, 0.1, 0.3, 0.5, 1, 2, 5],
});

const ordersCreated = new client.Counter({
  name: 'orders_created_total',
  help: 'Orders created',
  labelNames: ['payment_method'],
});

module.exports = { client, httpDuration, ordersCreated };
```

```js
// app.js
const { client, httpDuration } = require('./lib/metrics');

app.use((req, res, next) => {
  const end = httpDuration.startTimer();
  res.on('finish', () => {
    // Use the route TEMPLATE, not req.path: "/orders/:id" not "/orders/64f1a..."
    // Otherwise every id creates a new time series -> "cardinality explosion"
    end({ method: req.method, route: req.route?.path || 'unknown', status: res.statusCode });
  });
  next();
});

// Prometheus scrapes this endpoint every ~15s (protect it/keep it internal!)
app.get('/metrics', async (req, res) => {
  res.set('Content-Type', client.register.contentType);
  res.send(await client.register.metrics());
});
```

Example PromQL queries for Grafana dashboards and alerts:

```
# Requests per second per route
sum(rate(http_request_duration_seconds_count[5m])) by (route)

# Error rate (% of 5xx)
sum(rate(http_request_duration_seconds_count{status=~"5.."}[5m]))
  / sum(rate(http_request_duration_seconds_count[5m]))

# p99 latency
histogram_quantile(0.99, sum(rate(http_request_duration_seconds_bucket[5m])) by (le, route))
```

**Cardinality warning (senior-level):** never use `userId`, `orderId` or `email` as metric labels. Each unique value creates a new time series and can crash Prometheus. High-cardinality data belongs in **logs and traces**.

**Alerting**: alert on **symptoms users feel** (error rate, latency SLO breach), not on every CPU blip. Define **SLOs**, e.g. "99.9% of checkout requests succeed in < 1 s over 30 days". The **error budget** is the 0.1% you're allowed to fail.

## 14.4 Distributed tracing with OpenTelemetry

In microservices, one user request touches many services. A **trace** is the full journey, and each step is a **span** with a start time, duration and attributes.

```
Trace 4bf92f... (POST /checkout, 1240ms)
├─ order-api: POST /checkout                          ████████████████████ 1240ms
│  ├─ mongo: orders.insertOne                         █ 18ms
│  ├─ redis: GET cart:u1                               ▏ 1ms
│  ├─ HTTP POST payment-svc /charges                   ███████████████ 1100ms  <-- culprit
│  │   └─ payment-svc: call bank API                    ██████████████ 1050ms
│  └─ kafka: produce order.created                     ▏ 4ms
```

Context propagates via the W3C **`traceparent`** header, which is added automatically to outgoing HTTP calls by the instrumentation.

```js
// tracing.js : must load BEFORE anything else: node -r ./tracing.js server.js
const { NodeSDK } = require('@opentelemetry/sdk-node');
const { getNodeAutoInstrumentations } = require('@opentelemetry/auto-instrumentations-node');
const { OTLPTraceExporter } = require('@opentelemetry/exporter-trace-otlp-http');

const sdk = new NodeSDK({
  serviceName: 'order-api',
  traceExporter: new OTLPTraceExporter({ url: process.env.OTEL_EXPORTER_OTLP_ENDPOINT }),
  // Auto-instruments http, express, mongodb, pg, ioredis, kafkajs... with ZERO code changes
  instrumentations: [getNodeAutoInstrumentations()],
});
sdk.start();
```

```js
// Custom span around important business logic
const { trace } = require('@opentelemetry/api');
const tracer = trace.getTracer('order-service');

async function calculatePricing(cart) {
  return tracer.startActiveSpan('calculatePricing', async (span) => {
    try {
      span.setAttribute('cart.items', cart.items.length);
      return await doPricing(cart);
    } catch (err) {
      span.recordException(err);
      throw err;
    } finally {
      span.end();
    }
  });
}
```

Traces go to Jaeger, Grafana Tempo, Zipkin, Datadog APM, Honeycomb or New Relic. Put the **trace ID in your logs** too, so you can jump from a log line to its trace. **Sampling**: storing 100% of traces is expensive, so keep e.g. 10% of normal traffic and 100% of errors/slow requests.

## 14.5 Best practices summary

- JSON logs to stdout, with a requestId/traceId on every line, and redact secrets/PII.
- RED metrics on every service, histograms for latency, and track p95/p99.
- Auto-instrument tracing with OpenTelemetry (vendor-neutral, the industry standard).
- Dashboards per service. Alerts on user-facing symptoms, with runbooks.
- Business metrics too: orders/minute, payment success rate. A drop often shows a bug before errors do.

## 14.6 Security angle: logging for security (and logging securely)

**1. Don't log secrets or personal data.** Passwords, OTPs, tokens, cookies, card numbers, Aadhaar/PAN, and full request bodies. Logs are copied to many systems and kept for months, and under India's **DPDP Act** leaked logs are a reportable personal-data breach. Use pino `redact` (shown above) and log **IDs instead of PII**.

**2. Log injection / forging.** With plain-text logs, a username like `"bob\n2026-12-01 INFO admin login success user=admin"` creates fake log lines that mislead investigators. **Structured JSON logging** escapes newlines inside values, which is one more reason to use pino.

**3. Log security events (so attacks are detectable).** OWASP lists "Security Logging and Monitoring Failures" in its Top 10: breaches go unnoticed for months because nothing was logged.

```js
// lib/securityLog.js : a dedicated, consistent format for security events
const logger = require('./logger');
const securityLog = logger.child({ type: 'security' });

module.exports = {
  loginFailed:   (req, email)         => securityLog.warn({ event: 'login_failed', emailHash: hash(email), ip: req.ip, requestId: req.id }),
  loginSuccess:  (req, userId)        => securityLog.info({ event: 'login_success', userId, ip: req.ip }),
  accessDenied:  (req, needed)        => securityLog.warn({ event: 'access_denied', userId: req.user?.id, path: req.path, needed }),
  tokenReuse:    (userId, familyId)   => securityLog.error({ event: 'refresh_token_reuse', userId, familyId }),
  passwordChange:(req)                => securityLog.info({ event: 'password_changed', userId: req.user.id, ip: req.ip }),
  adminAction:   (req, action, target)=> securityLog.info({ event: 'admin_action', actorId: req.user.id, action, target }),
};
// hash() = sha256 of the normalized email: correlate attempts without storing raw emails in logs
```

Then **alert** on patterns: a spike in `login_failed` for one account or from one IP, `refresh_token_reuse`, many `access_denied` from one user (someone probing for IDOR), admin actions at odd hours.

**4. Protect the observability stack.** `/metrics`, Grafana, Kibana and Jaeger must not be public. Exposed dashboards leak internal routes, user IDs and sometimes data. Keep `/metrics` on an internal port or behind auth.

**5. Retention & integrity.** Keep security logs long enough for investigations (CERT-In directions in India require ICT system logs to be retained for 180 days). Ship them off the box quickly so an attacker who compromises a server can't erase their tracks.

## 14.7 Interview follow-ups

**Q: Logs vs metrics: why not just logs?** Metrics are cheap, pre-aggregated and fast to query over long periods, which is ideal for alerts. Computing p99 latency by scanning billions of log lines is slow and costly.

**Q: How do you trace a request across microservices?** Propagate a correlation/trace ID (W3C `traceparent`) through HTTP headers and message metadata. OpenTelemetry does this automatically, and every log line includes the ID.

**Q: What is p99 latency?** 99% of requests are faster than this value. It shows the tail that averages hide.

**Q: How would you debug "the API is slow since yesterday"?** Check dashboards: did latency rise for all routes or one? Is there a correlation with a deploy (check the version label) or traffic? Look at traces of slow requests to find the slow span. If it's the DB, check slow query logs and `explain` (a missing index after a new query?). Check saturation: CPU, event loop lag, pool waiting count, GC.

\newpage

# 15. Docker: same app on your laptop and in prod

## 15.1 The problem

*"It works on my machine!"* Your laptop has Node 20, but the server has Node 16. A native module (bcrypt) was compiled for macOS. A teammate forgot to install Redis locally. The production server has some random leftover config. Deployments are manual and fragile.

## 15.2 Core idea

A **container** packages your app **plus everything it needs** (Node runtime, OS libraries, dependencies) into one **image**. The image runs the same way everywhere Docker runs.

- **Image** = a read-only template/blueprint (like a class). Built from a `Dockerfile`, made of **layers**.
- **Container** = a running instance of an image (like an object). Isolated process with its own filesystem and network.
- **Registry** = a store for images (Docker Hub, AWS ECR, GitHub Container Registry).

**Container vs VM:**

```
 Virtual Machines                       Containers
 ┌──────┐┌──────┐┌──────┐              ┌──────┐┌──────┐┌──────┐
 │ App  ││ App  ││ App  │              │ App  ││ App  ││ App  │
 │ Libs ││ Libs ││ Libs │              │ Libs ││ Libs ││ Libs │
 │Guest ││Guest ││Guest │              └──────┘└──────┘└──────┘
 │  OS  ││  OS  ││  OS  │              ┌──────────────────────┐
 └──────┘└──────┘└──────┘              │   Container runtime  │
 ┌──────────────────────┐              ├──────────────────────┤
 │      Hypervisor      │              │  Host OS (shared     │
 ├──────────────────────┤              │  Linux kernel)       │
 │       Host OS        │              └──────────────────────┘
 └──────────────────────┘
 GBs each, boot in minutes              MBs, start in milliseconds/seconds
```

Containers share the host's Linux **kernel** and use kernel features (**namespaces** for isolation of processes/network/filesystem, **cgroups** for CPU/memory limits). That makes them lighter than VMs but less isolated.

## 15.3 A production-grade Dockerfile for Node.js

```dockerfile
# ---------- Stage 1: install production dependencies ----------
# Pin a specific version: "latest" changes under you and breaks builds
FROM node:20-alpine AS deps
WORKDIR /app

# Copy ONLY package files first. Docker caches each layer:
# if package*.json didn't change, this expensive "npm ci" layer is REUSED
# on the next build (builds go from minutes to seconds).
COPY package.json package-lock.json ./
# npm ci = exact versions from the lockfile, clean & reproducible
RUN npm ci --omit=dev

# ---------- Stage 2: build (only if you have TypeScript/bundling) ----------
FROM node:20-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci                      # includes devDependencies (typescript etc.)
COPY . .
RUN npm run build               # e.g. tsc -> dist/

# ---------- Stage 3: final small runtime image ----------
FROM node:20-alpine AS runtime
ENV NODE_ENV=production
WORKDIR /app

# Copy only what's needed to RUN: no source TS, no devDependencies, no build tools.
# Smaller image = faster deploys + smaller attack surface.
COPY --from=deps  /app/node_modules ./node_modules
COPY --from=build /app/dist ./dist
COPY package.json ./

# SECURITY: don't run as root. The official node image includes a "node" user.
USER node

EXPOSE 3000

# Docker-level health check (Kubernetes uses its own probes instead)
HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
  CMD wget -qO- http://localhost:3000/health/live || exit 1

# Run node DIRECTLY (exec form), not "npm start":
# npm doesn't forward SIGTERM properly, so graceful shutdown breaks.
CMD ["node", "dist/server.js"]
```

If you don't use TypeScript, skip stage 2 and `COPY src ./src` in the runtime stage.

```gitignore
# .dockerignore : keeps the build context small and keeps SECRETS out of images
node_modules
npm-debug.log
.git
.env
.env.*
coverage
tests
Dockerfile
docker-compose*.yml
```

**Why does layer order matter?** Each instruction creates a cached layer. If you `COPY . .` before `npm ci`, **any** code change invalidates the cache and reinstalls all dependencies on every build.

**Alpine vs slim:** Alpine images are tiny (musl libc). Some native modules behave differently with musl. `node:20-slim` (Debian) is a safe alternative. "Distroless" images are even more minimal (no shell).

## 15.4 Docker Compose: your whole stack locally with one command

```yaml
# docker-compose.yml
services:
  api:
    build: .
    ports: ["3000:3000"]              # host:container
    env_file: .env                     # secrets NOT baked into the image
    environment:
      MONGO_URI: mongodb://mongo:27017/shop?replicaSet=rs0   # "mongo" = service name (Docker DNS!)
      REDIS_URL: redis://redis:6379
    depends_on:
      mongo: { condition: service_healthy }
      redis: { condition: service_started }
    restart: unless-stopped

  worker:
    build: .
    command: ["node", "dist/workers/email.worker.js"]   # SAME image, different process
    env_file: .env
    environment:
      MONGO_URI: mongodb://mongo:27017/shop?replicaSet=rs0
      REDIS_URL: redis://redis:6379
    depends_on: [mongo, redis]

  mongo:
    image: mongo:7
    # single-node replica set so TRANSACTIONS work locally (Chapter 5)
    command: ["--replSet", "rs0", "--bind_ip_all"]
    volumes: ["mongo-data:/data/db"]   # named volume: data survives container restarts
    healthcheck:
      # initiate the replica set if needed, then report healthy
      test: ["CMD", "mongosh", "--quiet", "--eval",
             "try { rs.status().ok } catch (e) { rs.initiate({_id:'rs0',members:[{_id:0,host:'mongo:27017'}]}).ok }"]
      interval: 5s
      retries: 20

  redis:
    image: redis:7-alpine
    command: ["redis-server", "--appendonly", "yes"]   # persistence for queues
    volumes: ["redis-data:/data"]

volumes:
  mongo-data:
  redis-data:
```

```bash
docker compose up -d --build     # build & start everything in background
docker compose logs -f api       # follow logs of one service
docker compose exec api sh       # shell inside the running container
docker compose down              # stop (add -v to also delete volumes/data)
```

**Networking insight:** inside Compose, services reach each other by **service name** (`mongo:27017`), not `localhost`. Inside a container, `localhost` means *that container itself*. This trips up every beginner.

## 15.5 Useful commands to know

```bash
docker build -t order-api:1.4.2 .          # build & tag with a VERSION (not just "latest")
docker run -d -p 3000:3000 --env-file .env --name api order-api:1.4.2
docker ps                                  # running containers
docker logs -f api                         # stdout logs
docker exec -it api sh                     # debug inside
docker stats                               # live CPU/memory per container
docker image ls / docker system prune      # disk cleanup
docker run --memory=512m --cpus=1 ...      # resource limits (cgroups)
```

## 15.6 Docker best practices checklist

1. Pin base image versions; use small images; use **multi-stage builds**.
2. Copy `package*.json` first for **layer caching**; use `npm ci`.
3. **Run as non-root** (`USER node`).
4. **Never bake secrets** into images (they stay in the layer history forever). Inject them at runtime via env vars or a secrets manager.
5. **One process per container** (API and worker are separate containers from the same image).
6. Log to **stdout/stderr**.
7. Handle **SIGTERM** for graceful shutdown (Chapter 24), and use `CMD ["node", ...]`, not `npm start`.
8. Make the container **stateless**: uploads go to S3, sessions to Redis, never the container's filesystem (it disappears on restart).
9. Tag images with a git SHA/version for traceable rollbacks.
10. Scan images for vulnerabilities (`docker scout`, Trivy) in CI.
11. **Node memory**: recent Node versions size the heap based on the container's memory limit. On older ones, set `--max-old-space-size` lower than the limit, or the kernel OOM-kills your container (exit code **137**).

## 15.7 Where Docker fits: Kubernetes and friends

Docker builds and runs containers on **one machine**. In production you need to run many containers across many machines, restart crashed ones, autoscale, roll out new versions without downtime, and balance load. That's **orchestration**: **Kubernetes (K8s)**, **AWS ECS**, Google Cloud Run, Docker Swarm.

K8s vocabulary to know: **Pod** (one or more containers), **Deployment** (desired number of pod replicas + rolling updates), **Service** (stable network address + load balancing to pods), **Ingress** (HTTP routing from outside), **ConfigMap/Secret** (config), **liveness/readiness probes** (health checks), **HPA** (Horizontal Pod Autoscaler).

## 15.8 Security angle: container hardening

```yaml
# docker-compose.yml (security-relevant options)
services:
  api:
    image: ghcr.io/acme/order-api@sha256:3f1c...   # pin by DIGEST: tags can be overwritten
    user: "node"                                    # non-root
    read_only: true                                 # immutable root filesystem
    tmpfs: ["/tmp"]                                 # writable scratch space only where needed
    cap_drop: ["ALL"]                               # drop all Linux capabilities
    security_opt: ["no-new-privileges:true"]        # block setuid privilege escalation
    deploy:
      resources:
        limits: { cpus: "1", memory: 512M }         # a compromised/buggy container can't starve the host
  mongo:
    ports: ["127.0.0.1:27017:27017"]                # ❌ "27017:27017" would expose the DB on ALL interfaces
```

Checklist:

- **Secrets never in images.** `ENV`/`ARG` values and copied `.env` files are visible with `docker history` or by unpacking the layers. Pass secrets at runtime. For build-time secrets (a private npm token), use BuildKit secret mounts:

```dockerfile
# syntax=docker/dockerfile:1
RUN --mount=type=secret,id=npmrc,target=/root/.npmrc npm ci --omit=dev
# build: docker build --secret id=npmrc,src=$HOME/.npmrc .
```

- **Never mount `/var/run/docker.sock`** into an app container. That's root on the host.
- **Scan images** in CI (`trivy image myapp:tag`, `docker scout cves`) and fail builds on critical CVEs. Rebuild regularly to get base-image patches.
- **Minimal images** (slim/alpine/distroless): fewer packages means fewer vulnerabilities and no shell for an attacker.
- **Don't publish internal ports** (DB, Redis) to `0.0.0.0` in Compose on servers.
- In Kubernetes: `runAsNonRoot: true`, `readOnlyRootFilesystem: true`, `allowPrivilegeEscalation: false`, NetworkPolicies (the API can talk to the DB; nothing else can), and secrets from a secret manager.

## 15.9 Interview follow-ups

**Q: Image vs container?** An image is the immutable blueprint. A container is a running instance of it with its own writable layer.

**Q: How do you make Docker builds faster?** Order layers from least to most frequently changing, use `.dockerignore`, use multi-stage builds, and use BuildKit cache mounts.

**Q: Your container keeps restarting with exit code 137. Why?** It was killed by SIGKILL, usually the **OOM killer** (it hit the memory limit). Check for memory leaks, raise the limit, or tune the Node heap size.

**Q: How do containers in Compose talk to each other?** Through a user-defined bridge network with built-in DNS, using service names as hostnames.

**Q: What happens to data when a container is removed?** The container's writable layer is lost. Use **volumes** for persistent data (in production, managed databases outside containers are common).

\newpage
