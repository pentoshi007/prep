# Part A: Foundations

# 1. How Node.js Really Works

## 1.1 The problem

A fresher writes this:

```js
app.get('/report', (req, res) => {
  // Reads a 500 MB file synchronously and does heavy math
  const data = fs.readFileSync('big.csv', 'utf8');
  const result = heavyCalculation(data); // takes 3 seconds of CPU
  res.json(result);
});
```

In local testing it works fine. In production, **every other user's request freezes for 3 seconds** while this one runs. Login, health checks, everything stops. To see why, you need to understand the event loop.

## 1.2 Core idea: one chef, many orders

Node.js runs your JavaScript on **one main thread**. Think of a restaurant with **one chef** (the main thread) and many **helpers** (the operating system and libuv's thread pool).

- The chef takes an order: "fetch a user from the DB".
- The chef **does not wait** at the DB. They hand the job to a helper and move on to the next order.
- When the helper finishes, they put a note in a queue: "the DB result is ready".
- When the chef is free, they pick up the note and run your callback / resume your `await`.

This is why Node handles **thousands of concurrent I/O requests** with one thread. But if the chef spends 3 seconds **chopping onions** (CPU work), nobody else gets served.

## 1.3 The event loop (simplified but accurate)

```
   ┌───────────────────────────┐
┌─>│          timers           │  setTimeout / setInterval callbacks
│  └─────────────┬─────────────┘
│  ┌─────────────┴─────────────┐
│  │     pending callbacks     │  some system-level I/O callbacks
│  └─────────────┬─────────────┘
│  ┌─────────────┴─────────────┐
│  │           poll            │  wait for new I/O (network, files), run their callbacks
│  └─────────────┬─────────────┘
│  ┌─────────────┴─────────────┐
│  │           check           │  setImmediate callbacks
│  └─────────────┬─────────────┘
│  ┌─────────────┴─────────────┐
└──┤      close callbacks      │  socket.on('close')
   └───────────────────────────┘

 Between EVERY callback: process.nextTick queue, then the Promise microtask queue
 are drained completely.
```

Key facts that interviewers love:

- **Microtasks** (`Promise.then`, `await` continuations) and `process.nextTick` run **before** the loop moves on. If you loop promises forever, you starve I/O.
- `fs`, `dns.lookup`, `crypto.pbkdf2`, `bcrypt` (native), and `zlib` use the **libuv thread pool** (4 threads by default, set with `UV_THREADPOOL_SIZE`). Network sockets don't use it. They use OS async mechanisms (epoll/kqueue).
- If you hash 100 passwords at once with bcrypt, only 4 run in parallel. The rest wait. This is a real production bottleneck on login-heavy endpoints.

Quick test:

```js
console.log('1 sync');
setTimeout(() => console.log('5 timeout'), 0);
setImmediate(() => console.log('6 immediate'));
Promise.resolve().then(() => console.log('3 promise'));
process.nextTick(() => console.log('2 nextTick'));
console.log('1b sync');
// Output: 1 sync, 1b sync, 2 nextTick, 3 promise, then timeout/immediate
// (timeout vs immediate order from main module is NOT guaranteed;
//  inside an I/O callback, setImmediate always runs first)
```

## 1.4 Fixing CPU-heavy work

Options, from simplest to most scalable:

1. **Use async APIs.** Use `fs.promises.readFile` or streams instead of `readFileSync`.
2. **Stream instead of loading everything** into memory.
3. **Worker threads** for CPU work inside the same process.
4. **Move it to a background job/queue** (Chapter 9 and 19). This is the most common real-world answer.
5. **Cluster / multiple containers** to use all CPU cores.

Worker thread example:

```js
// heavy-worker.js : runs on a separate thread, has its own event loop
const { parentPort, workerData } = require('node:worker_threads');

function heavyCalculation(n) {
  let sum = 0;
  for (let i = 0; i < n; i++) sum += Math.sqrt(i); // pure CPU work
  return sum;
}

// Send the result back to the main thread
parentPort.postMessage(heavyCalculation(workerData.n));
```

```js
// app.js
const express = require('express');
const { Worker } = require('node:worker_threads');
const app = express();

function runWorker(n) {
  // Wrap the worker in a Promise so we can await it
  return new Promise((resolve, reject) => {
    const worker = new Worker('./heavy-worker.js', { workerData: { n } });
    worker.once('message', resolve); // result arrives here
    worker.once('error', reject);    // crash inside worker
  });
}

app.get('/report', async (req, res, next) => {
  try {
    const result = await runWorker(1e9); // main thread stays FREE meanwhile
    res.json({ result });
  } catch (err) {
    next(err);
  }
});
```

> In real projects you'd use a **worker pool** (e.g. `piscina`) instead of creating a new Worker for every request, because starting a thread costs time and memory.

## 1.5 Using all CPU cores

One Node process uses one core for JS. A machine with 8 cores needs 8 processes. (**Full implementation with cluster, PM2, worker-thread pools, containers and autoscaling: Chapter 31.**) In the **Docker/Kubernetes world** we usually run **one process per container** and let the orchestrator run many containers. On a plain VM, people use **PM2** in cluster mode (`pm2 start app.js -i max`).

## 1.6 Streams: handling big data without big memory

```js
// Sending a 2 GB file WITHOUT loading it into RAM
const fs = require('node:fs');
const { pipeline } = require('node:stream/promises');

app.get('/download', async (req, res, next) => {
  try {
    res.setHeader('Content-Type', 'text/csv');
    // pipeline handles backpressure (pauses reading if the client is slow)
    // and cleans up properly on errors
    await pipeline(fs.createReadStream('./big.csv'), res);
  } catch (err) {
    next(err);
  }
});
```

**Backpressure**: if the client downloads slowly, the stream pauses reading from disk so memory doesn't explode. `pipeline` does this for you.

## 1.7 Security angle: event-loop DoS (one request can freeze everyone)

Because JavaScript runs on one thread, **a single malicious request that burns CPU blocks every user on that process**. Attackers don't need a botnet. They need one slow input.

**1. ReDoS (Regular expression Denial of Service).** Some regexes take *exponential* time on crafted input because of backtracking.

```js
// ❌ Vulnerable: nested quantifier (\w+\s?)* -> catastrophic backtracking
const NAME_RE = /^(\w+\s?)*$/;
console.time('regex');
NAME_RE.test('a'.repeat(30) + '!');   // takes SECONDS; each extra char roughly doubles it
console.timeEnd('regex');
```

Fixes: avoid nested quantifiers (`(a+)+`, `(\w+\s?)*`), **limit input length before matching**, use a linear-time engine (`re2` package), and lint with `eslint-plugin-regexp` / `safe-regex`.

```js
// ✅ Bound length first, then use a simple regex (or Zod's built-ins)
const nameSchema = z.string().max(80).regex(/^[A-Za-z ]+$/);
```

**2. Huge or deeply nested bodies.** A 50 MB JSON body makes `JSON.parse` block for seconds. Always set limits:

```js
app.use(express.json({ limit: '100kb' }));                     // per-route bigger limits if really needed
app.use(express.urlencoded({ extended: false, limit: '100kb' }));
```

**3. User-controlled loop sizes.** `?count=100000000`, `?limit=1e9`, "generate N coupons". Validate numeric bounds with Zod (`z.coerce.number().int().min(1).max(100)`).

**4. Slow clients (Slowloris).** An attacker opens thousands of connections and sends headers one byte at a time. Node has protections. Know and set them:

```js
const server = app.listen(3000);
server.headersTimeout = 20_000;   // max time to receive all request headers
server.requestTimeout = 30_000;   // max time to receive the entire request (Node 18+ default: 300s)
server.maxHeadersCount = 100;
// Also put a reverse proxy (Nginx/ALB/Cloudflare) in front: it buffers slow clients for you.
```

**5. Expensive operations per request.** A bcrypt cost of 15 on every login, or synchronous crypto (`crypto.pbkdf2Sync`) in handlers. Use async APIs and rate limit expensive endpoints (Chapter 10).

## 1.8 Interview follow-ups

**Q: Node is single-threaded, so how does it handle 10,000 connections?**
JS runs on one thread, but I/O is non-blocking. The OS and libuv do the waiting. The main thread only runs short callbacks. The concurrency comes from *not waiting*, not from parallel threads.

**Q: Is Node good for CPU-heavy tasks?**
Not on the main thread. Use worker threads, a separate service (often in Go, Java or Python), or push the work to a queue with workers.

**Q: What is the difference between `process.nextTick` and `setImmediate`?**
`nextTick` runs right after the current operation, before any I/O and before promises. `setImmediate` runs in the "check" phase of the next loop iteration. Recursive `nextTick` can starve I/O.

**Q: How do you detect event-loop blocking in production?**
Measure **event loop lag** (`perf_hooks.monitorEventLoopDelay()`), expose it as a metric, and alert on it. Use `clinic.js` or `--cpu-prof` to find the hot function.

\newpage

# 2. HTTP & REST API Design

## 2.1 The problem

Bad API design causes real bugs:

- Returning `200 OK` with `{ error: "not found" }`. Clients and monitoring think it succeeded.
- Using `GET /deleteUser?id=5`. A browser prefetch or crawler deletes users.
- Breaking a field name. Every old mobile app version crashes.

## 2.2 HTTP methods and their guarantees

| Method | Use for | Safe? (no side effects) | Idempotent? (same result if repeated) |
|---|---|---|---|
| GET | Read | Yes | Yes |
| POST | Create / trigger action | No | **No** (that's why we need idempotency keys, Ch. 6) |
| PUT | Replace whole resource | No | Yes |
| PATCH | Partial update | No | Not guaranteed |
| DELETE | Delete | No | Yes (deleting twice leaves the same state) |

**Idempotent** means: doing it 1 time or 10 times leaves the server in the **same state**. `PUT /users/5 {name:"A"}` ten times gives name "A". `POST /orders` ten times gives **ten orders**. Remember this table. It is the foundation for retries and idempotency.

## 2.3 Status codes that matter

| Code | Meaning | When to use |
|---|---|---|
| 200 | OK | Successful GET/PUT/PATCH |
| 201 | Created | POST created something (add a `Location` header) |
| 202 | Accepted | Work queued, will finish later (async jobs) |
| 204 | No Content | Successful DELETE, nothing to return |
| 400 | Bad Request | Malformed input / validation failed |
| 401 | Unauthorized | **Not logged in** / bad or expired token |
| 403 | Forbidden | Logged in, but **not allowed** |
| 404 | Not Found | Resource doesn't exist (or you hide it for security) |
| 409 | Conflict | Duplicate email, version conflict, idempotency key reused with a different body |
| 422 | Unprocessable Entity | Valid JSON but breaks business rules (some teams use 400 for this) |
| 429 | Too Many Requests | Rate limited (send a `Retry-After` header) |
| 500 | Internal Server Error | Bug on our side |
| 502 | Bad Gateway | Upstream service returned garbage |
| 503 | Service Unavailable | Overloaded / maintenance / shutting down |
| 504 | Gateway Timeout | Upstream took too long |

A classic follow-up: **401 vs 403?** 401 means "who are you?" 403 means "I know who you are, and you can't do this."

## 2.4 Resource naming

```
GET    /api/v1/orders              list orders (paginated)
POST   /api/v1/orders              create order
GET    /api/v1/orders/:id          get one
PATCH  /api/v1/orders/:id          update part
DELETE /api/v1/orders/:id          delete
GET    /api/v1/users/:id/orders    orders of a user (nested resource)
POST   /api/v1/orders/:id/cancel   action that isn't plain CRUD (acceptable in practice)
```

Rules: use plural nouns, lowercase, hyphens (`/order-items`), no verbs in the path except for actions, and filter with query params (`?status=paid&sort=-createdAt`).

## 2.5 A consistent response and error format

Pick one format and use it everywhere. Many companies follow something similar to **RFC 9457 (Problem Details)**:

```json
// Success
{ "data": { "id": "ord_123", "status": "paid" } }

// List
{ "data": [ ... ], "pagination": { "nextCursor": "eyJpZCI6...", "hasMore": true } }

// Error
{
  "error": {
    "code": "VALIDATION_FAILED",        // stable, machine-readable
    "message": "Email is invalid",      // human-readable
    "details": [{ "field": "email", "issue": "invalid_format" }],
    "requestId": "b7f3c1e2-..."         // so support can find logs
  }
}
```

The `code` field matters: frontends should check `code`, never parse `message` text.

## 2.6 API versioning

Mobile apps can't be force-updated, so old versions keep calling your API for months.

- **URL versioning**: `/api/v1/...`, `/api/v2/...`. This is the most common and easiest to route.
- **Header versioning**: `Accept: application/vnd.myapp.v2+json` (used by GitHub) or a date-based header (used by Stripe).
- **Rule**: adding fields is safe. Removing or renaming fields, or changing types, is a **breaking change** and needs a new version.

## 2.7 Other HTTP concepts seniors ask about

- **Headers**: `Content-Type`, `Authorization`, `Cache-Control`, `ETag`, `Retry-After`, `X-Request-Id`.
- **ETag / conditional requests**: the server sends `ETag: "abc"`. The client sends `If-None-Match: "abc"`. If nothing changed, the server replies **304 Not Modified** with no body, which saves bandwidth. Express sets weak ETags automatically for `res.send`.
- **Keep-alive**: HTTP/1.1 reuses TCP connections. Creating a new TCP + TLS connection costs several round trips.
- **CORS**: a **browser** security rule. It is not a server firewall. Postman and curl ignore it. Details in Chapter 16.
- **HTTP/2**: many requests share one connection (multiplexing). Usually terminated at the load balancer.

## 2.8 Security angle: HTTP-level weaknesses

**1. Query-string objects and NoSQL injection.** Express 4's default "extended" query parser (`qs`) turns `?email[$ne]=x` into `{ email: { $ne: 'x' } }`, which can flow straight into a Mongo filter.

```js
// GET /users?email[$ne]=nobody  ->  req.query.email = { $ne: 'nobody' }  (Express 4 default)
User.find({ email: req.query.email });   // ❌ returns ALL users

app.set('query parser', 'simple');       // ✅ no nested objects (Express 5 default is already 'simple')
// ...and still validate types with Zod: email must be a string
```

**2. HTTP Parameter Pollution (HPP).** `?role=user&role=admin` gives an **array** `['user','admin']`. Code that expects a string may crash (`req.query.role.toLowerCase is not a function`, which is a DoS) or bypass checks (`if (role !== 'admin')` passes for an array). Validate with a schema that requires `z.string()`.

**3. State changes on GET.** Links, image tags, crawlers and prefetchers trigger GETs. `GET /account/delete` can be triggered by an `<img src>` on any site (a CSRF that even SameSite=Lax allows, because it's a top-level GET). Only use POST/PUT/PATCH/DELETE for changes.

**4. Method override.** `method-override` middleware lets `X-HTTP-Method-Override: DELETE` turn a POST into a DELETE, which can bypass WAF/proxy rules written for methods. Don't enable it unless needed.

**5. Information leakage in responses.** `X-Powered-By: Express`, stack traces, framework error pages, and detailed DB errors help attackers fingerprint you. Use `app.disable('x-powered-by')`, `helmet()`, and the generic 500 messages from Chapter 3.

**6. Content-Type confusion.** Always send JSON with `Content-Type: application/json` and `X-Content-Type-Options: nosniff` (helmet does this), so a browser never interprets your API response as HTML/JS.

**7. Host header trust.** Never build absolute URLs (password reset links, redirects) from `req.headers.host`. An attacker can send `Host: evil.com` (see Chapter 34). Use a configured `APP_BASE_URL`.

## 2.9 Interview follow-ups

**Q: PUT vs PATCH?** PUT replaces the whole resource and is idempotent. PATCH changes some fields. It *can* be non-idempotent (e.g. `{ "op": "increment" }`).

**Q: Is POST ever idempotent?** Not by default. You make it idempotent with an **Idempotency-Key** (Chapter 6).

**Q: How would you design an endpoint that takes 2 minutes?** Return `202 Accepted` with a job id (`/jobs/:id`). The client polls, or you push the result with a webhook, SSE or WebSocket. Do the work in a queue worker.

\newpage

# 3. Project Structure, Validation & Centralized Error Handling

## 3.1 Why structure matters

In interviews you might be asked to *"walk me through your project's architecture"*. "Everything is in `routes/`" is a red flag. Real codebases separate **layers**:

```
src/
  config/          env loading & validation (one place to read process.env)
  routes/          URL -> controller mapping only
  controllers/     HTTP layer: read req, call service, send res
  services/        BUSINESS LOGIC (no req/res here! reusable, testable)
  repositories/    DB access (queries) - optional but common
  models/          Mongoose schemas / SQL table definitions
  middlewares/     auth, rateLimit, validate, errorHandler, requestId
  jobs/            queue producers & workers
  lib/             db pool, redis client, logger, http client
  utils/           small helpers (AppError, asyncHandler)
  app.js           builds the express app (no listen -> easy to test)
  server.js        starts HTTP server, graceful shutdown
tests/
Dockerfile
docker-compose.yml
```

**Why separate `app.js` and `server.js`?** Tests import `app` and use Supertest without opening a real port.

**Why have a service layer?** The same "create order" logic may be called from an HTTP route, a queue worker and a CLI script. If the logic is inside the controller, you'd copy-paste it.

## 3.2 Validation with Zod

Never trust input. Validate **shape, types, ranges and lengths** at the edge.

```js
// src/middlewares/validate.js
const { ZodError } = require('zod');
const AppError = require('../utils/AppError');

// Factory: validate({ body: schemaA, query: schemaB, params: schemaC })
const validate = (schemas) => (req, res, next) => {
  try {
    // parse() throws if invalid, and returns a CLEAN copy:
    // unknown keys are stripped (by default), strings coerced if configured
    if (schemas.body) req.body = schemas.body.parse(req.body);
    // Express 5 makes req.query a getter, so store the validated copy separately
    if (schemas.query) req.validatedQuery = schemas.query.parse(req.query);
    if (schemas.params) req.params = schemas.params.parse(req.params);
    next();
  } catch (err) {
    if (err instanceof ZodError) {
      // Convert Zod's error into our standard error format
      return next(new AppError(400, 'VALIDATION_FAILED', 'Invalid input',
        err.issues.map(i => ({ field: i.path.join('.'), issue: i.message }))));
    }
    next(err);
  }
};
module.exports = validate;
```

```js
// src/routes/order.routes.js
const { z } = require('zod');
const router = require('express').Router();
const validate = require('../middlewares/validate');
const controller = require('../controllers/order.controller');

const createOrderSchema = z.object({
  items: z.array(z.object({
    productId: z.string().length(24),            // Mongo ObjectId length
    qty: z.number().int().min(1).max(50),        // stop qty: 999999
  })).min(1).max(100),                            // stop 1 million items
  couponCode: z.string().trim().max(20).optional(),
}).strict(); // .strict() rejects unknown fields like { "isAdmin": true }

router.post('/', validate({ body: createOrderSchema }), controller.create);
module.exports = router;
```

Why `.strict()` or stripping unknown keys? It prevents **mass assignment**: a user sends `{ "role": "admin" }` and your code does `User.create(req.body)`.

## 3.3 Centralized error handling

```js
// src/utils/AppError.js
// "Operational" errors = expected problems (bad input, not found).
// Anything else (TypeError, DB crash) = programmer/infra error -> 500.
class AppError extends Error {
  constructor(statusCode, code, message, details) {
    super(message);
    this.statusCode = statusCode;
    this.code = code;
    this.details = details;
    this.isOperational = true;
  }
}
module.exports = AppError;
```

```js
// src/middlewares/errorHandler.js
const logger = require('../lib/logger');

// Express recognizes an error handler by its FOUR arguments
module.exports = (err, req, res, next) => {
  // Mongoose duplicate key error -> 409 instead of 500
  if (err.code === 11000) {
    err = { statusCode: 409, code: 'DUPLICATE', message: 'Resource already exists', isOperational: true };
  }

  const status = err.statusCode || 500;

  // Log full details for 5xx (bugs), short info for 4xx (client mistakes)
  if (status >= 500) req.log?.error({ err }, 'Unhandled error');
  else req.log?.warn({ code: err.code }, err.message);

  res.status(status).json({
    error: {
      code: err.code || 'INTERNAL_ERROR',
      // NEVER leak stack traces or SQL errors to clients in production
      message: err.isOperational ? err.message : 'Something went wrong',
      details: err.details,
      requestId: req.id,
    },
  });
};
```

**Async errors**: Express 4 does **not** catch rejected promises in async handlers. The request just hangs. Either use Express 5 (which catches them) or wrap handlers:

```js
// src/utils/asyncHandler.js
// Wraps an async route so any thrown error goes to next(err)
module.exports = (fn) => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);
```

**Process-level safety net**:

```js
process.on('unhandledRejection', (reason) => {
  logger.fatal({ reason }, 'Unhandled rejection');
  // Many teams crash on purpose: state may be corrupted.
  // Docker/K8s restarts the container automatically.
  process.exit(1);
});
process.on('uncaughtException', (err) => {
  logger.fatal({ err }, 'Uncaught exception');
  process.exit(1);
});
```

**Why crash instead of continuing?** After an unknown exception, memory, open transactions or locks may be in a broken state. A clean restart is safer. This is the "let it crash" philosophy, and it only works because you run multiple instances behind a load balancer.

## 3.4 Interview follow-ups

**Q: Where should validation happen: frontend or backend?** Both. Frontend validation is for UX. Backend validation is for **security and correctness**, because anyone can call your API with curl.

**Q: Difference between operational and programmer errors?** Operational errors are expected runtime problems (invalid input, timeout, not found). You handle them and return 4xx/503. Programmer errors are bugs (undefined is not a function). Log them, return 500, fix the code.

\newpage
