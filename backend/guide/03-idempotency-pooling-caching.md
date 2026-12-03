# 6. Idempotency Keys: retries without duplicate orders

## 6.1 The problem

A user on a shaky Jio/Airtel connection taps **"Pay ₹999"**. The request reaches your server and the order is created, but the **response is lost** on the way back. The app shows "Network error" and the user taps again, or the app **auto-retries**. Now there are **two orders and two charges**.

```
Client ──POST /orders──> Server  (order #1 created ✓)
Client <──── X ───────── Server  (response lost in network)
Client ──POST /orders──> Server  (order #2 created ✗ DUPLICATE)
```

The client **cannot know** whether the first request succeeded. Retrying is the only sensible thing a client can do. So the **server** must make retries safe.

## 6.2 Core idea

The client generates a **unique key per logical action** (a UUID) and sends it in a header:

```
POST /api/v1/orders
Idempotency-Key: 3f2b9c1e-8a7d-4e2b-9b1a-6c5d4e3f2a10
```

The server's rule: **"If I've seen this key before, don't do the work again. Return the same response I gave the first time."**

This is exactly how **Stripe**'s API works, and Razorpay, PayPal and others use similar ideas. Payment interviewers love it.

Key points:

- The key is generated **once per user action** (when the "Pay" screen opens or the button is first tapped), and **reused** for all retries of that action.
- A new action (a new order) gets a new key.

## 6.3 The flow with all edge cases

```
Request arrives with key K
        │
        ▼
Try to INSERT record {key: K, status: 'processing', requestHash}
(atomically; unique index on key)
        │
   ┌────┴────────────────────┐
 inserted OK              duplicate key (seen before)
   │                          │
   ▼                          ▼
 do the work            look at the stored record:
 store response          ├─ status 'completed' & same requestHash -> return stored response (same status code!)
 status='completed'      ├─ status 'processing' -> 409 "request in progress, retry later"
 return response         └─ different requestHash -> 422 "key reused with different body"
   │
 work failed?
   └─ if error is retryable (5xx / timeout) -> DELETE the record so the client can retry
      if error is final (4xx validation)   -> store that error response too
```

Why check the **request hash**? A buggy client might reuse a key for a *different* order. You must not return order A's response for order B.

Why is **"processing"** a state? Two retries can arrive **at the same time**, for example when a double-tap sends them 50 ms apart. The atomic insert ensures only one proceeds.

## 6.4 Implementation: Express middleware with MongoDB

```js
// models/IdempotencyKey.js
const mongoose = require('mongoose');

const idemSchema = new mongoose.Schema({
  key:         { type: String, required: true },
  userId:      { type: String, required: true },  // keys are scoped per user
  requestHash: { type: String, required: true },
  status:      { type: String, enum: ['processing', 'completed'], default: 'processing' },
  response:    { statusCode: Number, body: mongoose.Schema.Types.Mixed },
  createdAt:   { type: Date, default: Date.now },
});

// UNIQUE index makes "check + insert" ATOMIC. Two concurrent inserts:
// exactly one wins, the other gets error 11000.
idemSchema.index({ userId: 1, key: 1 }, { unique: true });

// TTL index: MongoDB auto-deletes keys after 24h (Stripe keeps them 24h too)
idemSchema.index({ createdAt: 1 }, { expireAfterSeconds: 24 * 60 * 60 });

module.exports = mongoose.model('IdempotencyKey', idemSchema);
```

```js
// middlewares/idempotency.js
const crypto = require('node:crypto');
const IdempotencyKey = require('../models/IdempotencyKey');
const AppError = require('../utils/AppError');

function hashRequest(req) {
  // Hash method + path + body so we can detect "same key, different request".
  // (Production: use a canonical/stable JSON stringify so key order doesn't matter.)
  return crypto.createHash('sha256')
    .update(req.method + req.originalUrl + JSON.stringify(req.body))
    .digest('hex');
}

module.exports = function idempotency({ required = true } = {}) {
  return async (req, res, next) => {
    const key = req.get('Idempotency-Key');
    if (!key) {
      return required
        ? next(new AppError(400, 'IDEMPOTENCY_KEY_REQUIRED', 'Idempotency-Key header is required'))
        : next();
    }
    if (key.length > 255) return next(new AppError(400, 'BAD_IDEMPOTENCY_KEY', 'Key too long'));

    const userId = req.user.id; // set by auth middleware
    const requestHash = hashRequest(req);

    try {
      // Step 1: try to CLAIM the key atomically
      await IdempotencyKey.create({ key, userId, requestHash });
    } catch (err) {
      if (err.code !== 11000) return next(err); // real DB error

      // Step 2: key already exists. Decide what to return.
      const existing = await IdempotencyKey.findOne({ userId, key }).lean();
      if (!existing) return next(new AppError(409, 'RETRY', 'Please retry')); // expired in between
      if (existing.requestHash !== requestHash) {
        return next(new AppError(422, 'IDEMPOTENCY_KEY_MISMATCH',
          'This Idempotency-Key was used with a different request'));
      }
      if (existing.status === 'processing') {
        res.set('Retry-After', '2');
        return next(new AppError(409, 'REQUEST_IN_PROGRESS', 'Original request still processing'));
      }
      // Completed: REPLAY the original response exactly
      res.set('Idempotent-Replayed', 'true');
      return res.status(existing.response.statusCode).json(existing.response.body);
    }

    // Step 3: we own the key. Intercept res.json to SAVE the response.
    const originalJson = res.json.bind(res);
    res.json = (body) => {
      const statusCode = res.statusCode;
      const save = statusCode >= 500
        // Server errors are retryable: release the key so a retry can run again
        ? IdempotencyKey.deleteOne({ userId, key })
        // Success or final client error: store it for replays
        : IdempotencyKey.updateOne(
            { userId, key },
            { status: 'completed', response: { statusCode, body } }
          );
      // Wait for the save BEFORE replying, so a fast retry can't arrive
      // while the key still says 'processing'.
      save.catch(e => req.log?.error({ e }, 'idempotency save failed'))
          .finally(() => originalJson(body));
      return res;
    };
    next();
  };
};
```

```js
// routes
router.post('/orders', auth, idempotency(), validate({ body: createOrderSchema }), orderController.create);
```

> **Edge case**: what if the server **crashes** mid-processing? The key stays `processing` forever (until TTL). Production systems store a `lockedAt` timestamp and treat a "processing" record older than, say, 60 s as abandoned. They then re-check the real state (e.g. "does an order exist for this key?") before redoing work. For high-stakes work, store the idempotency key **on the order itself** with a unique index: `orders.idempotencyKey UNIQUE`. Then even the business record can't be duplicated.

## 6.5 Doing it with Redis (faster, common in practice)

```js
// SET key value NX EX 86400  -> set only if Not eXists, expire in 24h. ATOMIC.
const claimed = await redis.set(`idem:${userId}:${key}`, JSON.stringify({ status: 'processing', requestHash }), 'EX', 86400, 'NX');
if (claimed === null) {
  // key exists -> read it and replay / 409, like above
}
```

Trade-off: Redis is fast, but if Redis loses data (failover, eviction), you lose protection. That's why money flows also keep a **DB unique constraint** as a backup.

## 6.6 Idempotency is bigger than one header

Idempotency is a **design mindset** used everywhere:

| Place | How to make it idempotent |
|---|---|
| Queue consumers (Kafka/SQS deliver **at least once**) | Store processed `messageId`s and skip duplicates, or use a unique constraint on the effect |
| Webhooks (Razorpay/Stripe resend events) | Store `event.id` and ignore if seen |
| Payment status updates | `UPDATE ... SET status='PAID' WHERE id=$1 AND status='PENDING'`. A second run updates 0 rows |
| Cron jobs | "Send daily report for date X" gets a unique `(report_type, date)` |
| Natural idempotency | Use `PUT` with a client-generated id: `PUT /orders/{clientGeneratedUuid}` |

## 6.7 Security angle: idempotency done safely

1. **Scope keys per user** (our unique index is `{ userId, key }`). If keys were global, user B could send user A's key and **receive A's stored response**: their order, address, maybe payment details. That's a data leak.
2. **Hash-check the request** (we do). Otherwise one valid key could replay a stored success response for a *different* request.
3. **Don't store sensitive data in replay records.** Store the minimum (`{ orderId, status }`), never card data or tokens. If you must store more, encrypt it and keep a short TTL.
4. **Bound storage.** Attackers could send millions of unique keys to fill your DB/Redis. Use a key length limit, TTL, and the normal rate limits (Chapter 10).
5. **Authenticate before the idempotency middleware**, so anonymous traffic can't create records.

## 6.8 Interview follow-ups

**Q: Who generates the key, client or server?** The client, because it's the one retrying. The server can't distinguish a retry from a new request otherwise.

**Q: Why not just dedupe by (userId, amount, within 10 seconds)?** That's a heuristic. Two legitimate identical purchases would be blocked, and a slow retry after 11 s would duplicate. Use keys.

**Q: How long do you keep keys?** Long enough to cover the client's retry window. 24 hours is common. Use a TTL index or Redis expiry.

**Q: Exactly-once delivery: is it possible?** Over networks, true exactly-once *delivery* is practically impossible. We get **at-least-once delivery + idempotent processing = effectively-once**. This line impresses interviewers.

\newpage

# 7. Connection Pooling: don't open a DB connection per request

## 7.1 The problem

```js
// ❌ ANTI-PATTERN: new connection on every request
app.get('/users/:id', async (req, res) => {
  const client = new Client({ connectionString: process.env.DATABASE_URL });
  await client.connect();                 // TCP handshake + TLS + DB auth = 20-100 ms!
  const r = await client.query('SELECT * FROM users WHERE id=$1', [req.params.id]);
  await client.end();
  res.json(r.rows[0]);
});
```

Problems:

1. **Slow.** Opening a connection costs a TCP handshake, a TLS handshake and authentication. That's often slower than the query itself.
2. **The DB has a connection limit.** Postgres defaults to `max_connections = 100`, and each Postgres connection is a **separate OS process** using several MB of RAM. With 500 concurrent requests you get `FATAL: sorry, too many clients already` and an outage.
3. Under a traffic spike you **DDoS your own database**.

## 7.2 Core idea: the cab stand

Instead of buying a new car for every trip (connection per request), keep a **stand of 10 cabs** (the pool). A request takes a cab, does its trip (query), and **returns** it to the stand. If all cabs are busy, the request **waits in a queue** for a short time.

```
  Requests                Pool (max = 10)                Database
  ─────────            ┌──────────────────┐
  req1 ──borrow──────> │ conn1 (busy)     │ ──────────>
  req2 ──borrow──────> │ conn2 (busy)     │ ──────────>  Postgres
  req3 ──borrow──────> │ conn3 (idle)     │              (max_connections=100)
  ...                  │ ...              │
  req57 ─WAIT in queue │ all busy -> wait │
                       └──────────────────┘
       after query: release() -> connection goes back to the pool (NOT closed)
```

## 7.3 Pool in `pg` (PostgreSQL)

```js
// lib/db.js : create ONCE per process, reuse everywhere
const { Pool } = require('pg');

const pool = new Pool({
  connectionString: process.env.DATABASE_URL,
  max: 10,                          // max connections in THIS process's pool
  min: 2,                           // keep a couple warm (supported in recent pg versions)
  idleTimeoutMillis: 30_000,        // close connections idle for 30s
  connectionTimeoutMillis: 2_000,   // wait max 2s for a free connection, then error
                                    // (fail fast instead of hanging forever)
  statement_timeout: 5_000,         // Postgres kills any query running > 5s
  application_name: 'order-api',    // shows up in pg_stat_activity (debugging!)
});

// An idle client erroring (e.g. DB restarted) must not crash the process
pool.on('error', (err) => console.error('Idle pg client error', err));

module.exports = pool;
```

```js
// Simple queries: pool.query() borrows and releases automatically
const { rows } = await pool.query('SELECT * FROM users WHERE id = $1', [id]);

// Transactions: you MUST use one client (see Chapter 5) and ALWAYS release in finally.
// Forgetting release() = "connection leak" -> pool slowly empties -> all requests hang.
```

## 7.4 Pool in Mongoose (MongoDB)

The MongoDB driver **already pools**. Your job is to **connect once** at startup, not per request.

```js
// lib/mongo.js
const mongoose = require('mongoose');

async function connectMongo() {
  await mongoose.connect(process.env.MONGO_URI, {
    maxPoolSize: 20,                  // default is 100. Tune it, don't blindly trust it
    minPoolSize: 2,
    serverSelectionTimeoutMS: 5_000,  // fail fast if the cluster is unreachable
    socketTimeoutMS: 45_000,          // kill sockets stuck with no response
    maxIdleTimeMS: 60_000,
  });
}
module.exports = { connectMongo };
// server.js: await connectMongo(); then app.listen(...)
```

**Serverless gotcha** (Vercel, AWS Lambda): every cold start creates a new pool. Cache the connection in a module-level variable so warm invocations reuse it. With many parallel lambdas you can still exhaust the DB, which is why products like **RDS Proxy**, **PgBouncer**, or Atlas's serverless-friendly limits exist.

## 7.5 How big should the pool be? (Real follow-up question)

Bigger is **not** better. The DB has limited CPU cores and disks. 1000 connections fighting over 8 cores means lots of context switching and lock contention.

**Formula 1: total budget.**
`(pool max per instance) × (number of instances) ≤ DB max_connections − reserve for admin/migrations`

Example: Postgres `max_connections = 100`, keep 10 reserved, 6 app containers → `90 / 6 = 15` per instance at most. Remember your **workers** and **cron jobs** also hold pools.

**Formula 2: a starting point for DB-side concurrency** (from the PostgreSQL wiki / HikariCP docs):
`connections ≈ (CPU cores × 2) + effective disk spindles`. For a 4-core DB that's about 10 active connections. Small!

Then **measure**: pool wait time, DB CPU, p99 latency.

**PgBouncer**: a lightweight proxy pooler in front of Postgres. Thousands of app connections are multiplexed onto, say, 50 real DB connections (in "transaction pooling" mode). It is very common in production.

```
App x 20 pods (each pool 20 = 400 client conns)
           │
       PgBouncer (transaction mode)
           │  50 real server connections
       PostgreSQL
```

## 7.6 Symptoms of pool problems (debugging in prod)

| Symptom | Likely cause |
|---|---|
| Requests hang, then `timeout exceeded when trying to connect` | Pool exhausted: a leak (missing `release()`), slow queries, or long transactions |
| `too many clients already` | Sum of all pools > DB `max_connections` |
| Latency fine at low traffic, terrible at peaks | Pool too small, or the DB saturated |
| Random `Connection terminated unexpectedly` | DB restarts/failover, idle connections killed by firewall/LB. Set keepalive and idle timeouts |

Expose metrics: `pool.totalCount`, `pool.idleCount`, `pool.waitingCount` (for `pg`). If `waitingCount` is often > 0, investigate.

## 7.7 Pools for everything, not just DBs

- **HTTP keep-alive agents** for calling other services. Node 18+ `fetch` (undici) pools connections per origin. With `axios` you pass an `http.Agent({ keepAlive: true, maxSockets: 50 })`.
- **Redis**: one `ioredis` client per process is usually enough (it pipelines commands over one connection). Blocking commands like `BRPOP`, and BullMQ workers, need their own connection.

## 7.8 Security angle: database connections and access

**1. Never expose databases to the internet.** Thousands of MongoDB, Elasticsearch and Redis instances were wiped and held for ransom because they listened on a public IP **without authentication**. Put DBs in a private subnet, use security groups/firewalls that allow only app servers, and enable auth.

**2. Encrypt connections (TLS) and verify the certificate.**

```js
const pool = new Pool({
  connectionString: process.env.DATABASE_URL,
  ssl: {
    ca: fs.readFileSync('/etc/ssl/rds-ca.pem', 'utf8'),  // trust the DB's CA
    rejectUnauthorized: true,  // ❌ NEVER set false in production: it allows man-in-the-middle
  },
});
// MongoDB Atlas: mongodb+srv:// URIs use TLS by default
```

**3. Least-privilege DB users.** The app user should **not** be able to `DROP TABLE`, create users, or read tables it doesn't need. Then a SQL injection bug does far less damage.

```sql
CREATE ROLE app_rw LOGIN PASSWORD '...';           -- the web app
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO app_rw;
-- NO DDL rights. Migrations run as a separate "migrator" role from CI only.
CREATE ROLE analytics_ro LOGIN PASSWORD '...';     -- read-only, connects to a REPLICA
GRANT SELECT ON orders, products TO analytics_ro;  -- no access to users/passwords tables
```

**4. Credentials management.** Connection strings contain passwords. Keep them in a secrets manager, never log them (pino redact), never echo them in error messages, and rotate them. Prefer short-lived IAM-based DB auth where available (AWS RDS IAM authentication).

**5. Pool exhaustion is a DoS vector.** Slow queries (or `pg_sleep` via SQL injection) hold connections. `statement_timeout`, `connectionTimeoutMillis` and per-user rate limits keep one attacker from starving everyone.

## 7.9 Interview follow-ups

**Q: What happens when the pool is full?** New requests wait in the pool's queue up to `connectionTimeoutMillis`, then fail. Good systems fail fast and return 503 instead of hanging.

**Q: What is a connection leak?** Borrowing a connection and never releasing it, usually because an error was thrown before `release()`. Always use `try/finally`.

**Q: Why do transactions need a dedicated client but simple queries don't?** A transaction is tied to one DB session. If `BEGIN` goes on connection 1 and the `UPDATE` on connection 2, they aren't in the same transaction.

**Q: Scaling from 2 to 50 pods suddenly broke the DB, why?** Each pod has its own pool, so total connections multiplied. Use PgBouncer/RDS Proxy or reduce the per-pod pool size.

\newpage

# 8. Caching & TTLs: Redis in front of slow queries

## 8.1 The problem

Your product page API runs 6 queries and an aggregation. It takes 400 ms, and 10,000 users view the same popular product during a sale. Your DB does **the same work 10,000 times** for the same answer.

## 8.2 Core idea

A **cache** stores the result of expensive work in **fast memory** (Redis: RAM, sub-millisecond) so the next request skips the work.

```
Without cache:  Client -> API -> DB (400ms)
With cache:     Client -> API -> Redis HIT (1ms) ✓
                                  MISS -> DB (400ms) -> store in Redis -> return
```

There are cache layers everywhere: browser cache → CDN (Cloudflare/CloudFront) → API gateway → in-process memory → Redis → DB buffer cache. Backend devs mostly work with **Redis** and **HTTP cache headers**.

## 8.3 Caching patterns

**1. Cache-Aside (Lazy Loading).** This is the most common. The app manages the cache itself.

```
read:  check cache -> hit? return
                    -> miss? read DB -> write to cache with TTL -> return
write: update DB -> DELETE the cache key (invalidate)
```

**2. Read-Through.** The cache library loads from the DB on a miss (the app only talks to the cache).

**3. Write-Through.** Write to the cache and the DB together on every write. Reads are always fresh, but writes are slower.

**4. Write-Behind (Write-Back).** Write to the cache, and the DB is updated later in batches. Very fast, but **risk of data loss**. Used for counters like views and likes.

## 8.4 Cache-aside implementation (production quality)

```js
// lib/redis.js
const Redis = require('ioredis');
const redis = new Redis(process.env.REDIS_URL, {
  maxRetriesPerRequest: 2,   // don't hang forever if Redis is down
  enableOfflineQueue: false, // fail immediately when disconnected (we fall back to DB)
});
module.exports = redis;
```

```js
// lib/cache.js
const redis = require('./redis');

/**
 * Get from cache, or compute with `loader` and store it.
 * @param {string} key       e.g. "product:v1:64f1..."
 * @param {number} ttlSec    time-to-live in seconds
 * @param {Function} loader  async function that fetches from the DB
 */
async function getOrSet(key, ttlSec, loader) {
  try {
    const cached = await redis.get(key);
    if (cached !== null) return JSON.parse(cached);      // HIT
  } catch (err) {
    // Redis down? Don't fail the request: the cache is an OPTIMIZATION.
    console.warn('cache read failed, falling back to DB', err.message);
  }

  const fresh = await loader();                            // MISS -> go to DB

  // Jitter: random extra 0-10% TTL so thousands of keys don't expire at the same second
  const jitter = Math.floor(Math.random() * ttlSec * 0.1);
  redis.set(key, JSON.stringify(fresh), 'EX', ttlSec + jitter).catch(() => {});
  return fresh;
}

async function invalidate(...keys) {
  if (keys.length) await redis.del(...keys);
}

module.exports = { getOrSet, invalidate };
```

```js
// services/product.service.js
const { getOrSet, invalidate } = require('../lib/cache');
const Product = require('../models/Product');

const productKey = (id) => `product:v1:${id}`; // "v1" lets you bump the format later

exports.getProduct = (id) =>
  getOrSet(productKey(id), 300, async () => {    // 5 minutes TTL
    const p = await Product.findById(id).lean(); // .lean() = plain object, faster
    // Cache "not found" too (briefly) -> prevents "cache penetration" attacks
    return p ?? { notFound: true };
  });

exports.updateProduct = async (id, data) => {
  const updated = await Product.findByIdAndUpdate(id, data, { new: true }).lean();
  await invalidate(productKey(id));   // DELETE, don't SET (see 8.6 for why)
  return updated;
};
```

## 8.5 TTL: how long should data live?

**TTL (Time To Live)** is how long a key lives before Redis deletes it automatically.

| Data | Typical TTL | Why |
|---|---|---|
| Product details, categories | 5 to 60 min | Changes rarely; invalidate on update |
| Home feed / trending | 30 s to 5 min | OK to be slightly stale |
| User session | 15 min to 7 days (sliding) | Security vs convenience |
| OTP | 3 to 10 min | Security |
| Stock count / price at checkout | **Don't cache**, or ≤ a few sec | Must be correct |
| Rate limit counters | The window size | Chapter 10 |
| Config / feature flags | 30 to 60 s | Quick propagation |

**Rule:** the TTL is your **maximum staleness**. Ask the business: "Is it OK if users see a 5-minute-old price?" Even with invalidation, always set a TTL as a **safety net**, so a missed invalidation heals itself.

## 8.6 The hard problems (this is where seniors grill you)

> *"There are only two hard things in Computer Science: cache invalidation and naming things."* (Phil Karlton)

### a) Why delete on update instead of setting the new value?

Race condition with "update DB then SET cache":

```
A: update DB price=100
B: update DB price=200
B: SET cache price=200
A: SET cache price=100     <- cache now says 100, DB says 200. Stale until TTL!
```

Deleting is safer: the next read loads the true value. A small race still exists (a reader loads an old value just before the delete). Mitigations: short TTLs, **delayed double delete** (delete, then delete again ~500 ms later), or **CDC**-based invalidation (Debezium reading the DB change log).

### b) Cache Stampede / Thundering Herd

A hot key (iPhone sale page) expires. 5,000 requests all miss **at the same instant** and all hit the DB. The DB dies.

Fixes:

1. **Mutex / single-flight**: only one request rebuilds; the others wait or serve stale data.
2. **TTL jitter** (already in our code) so keys don't expire together.
3. **Stale-while-revalidate**: serve the old value and refresh in the background.
4. **Pre-warm** hot keys before a sale.

```js
// Single-flight using a Redis lock (simplified)
async function getWithLock(key, ttl, loader) {
  const cached = await redis.get(key);
  if (cached) return JSON.parse(cached);

  const lockKey = `lock:${key}`;
  // Only ONE instance gets the lock (NX), and it auto-expires in 10s (crash safety)
  const gotLock = await redis.set(lockKey, '1', 'EX', 10, 'NX');
  if (gotLock) {
    try {
      const fresh = await loader();
      await redis.set(key, JSON.stringify(fresh), 'EX', ttl);
      return fresh;
    } finally {
      await redis.del(lockKey);
    }
  }
  // Others: wait a bit and retry reading the cache
  await new Promise(r => setTimeout(r, 100));
  return getWithLock(key, ttl, loader); // production: cap the retries!
}
```

Inside **one** Node process you can also dedupe concurrent loads with an in-memory `Map<key, Promise>`, so 100 concurrent misses in the same pod make 1 DB call.

### c) Cache Penetration

Attackers request IDs that **don't exist** (`/products/random-id`). Every request misses the cache and hits the DB. Fixes: cache "not found" with a short TTL (we did this), validate the ID format, or use a **Bloom filter**.

### d) Cache Avalanche

**Many** keys expire together, or Redis itself goes down, and all traffic hits the DB. Fixes: jitter, Redis replication/Sentinel/Cluster, circuit breakers, and DB rate limiting.

## 8.7 Eviction: what happens when Redis is full?

Redis has `maxmemory` and an **eviction policy**:

- `noeviction`: writes fail when full. Good for queues and locks where you can't lose data.
- `allkeys-lru`: evict the **least recently used** keys. Best for pure caches.
- `volatile-lru`: LRU only among keys that have a TTL.
- `allkeys-lfu`: evict **least frequently used** keys.

**Interview gem:** don't put your **queue** (BullMQ) and your **cache** in the same Redis with `allkeys-lru`. Eviction can delete your jobs. Use separate instances or DBs with the right policies.

## 8.8 What NOT to cache

- Highly personalized data with low reuse (the hit rate will be poor)
- Data that must be strongly consistent (wallet balance during payment, stock at checkout)
- Sensitive data without thinking about it (PII, tokens). Redis is often less protected
- Huge objects (> 100s of KB). Network transfer kills the benefit

**Measure** the **hit ratio** (`hits / (hits + misses)`). Below ~80% for a hot path, reconsider the key design or TTL.

## 8.9 HTTP caching (free performance)

```js
// Public, same for everyone: CDN/browser can cache for 60s,
// and serve stale for 30s while revalidating
app.get('/api/v1/categories', async (req, res) => {
  res.set('Cache-Control', 'public, max-age=60, stale-while-revalidate=30');
  res.json(await getCategories());
});

// Private user data: never let shared caches (CDN) store it
app.get('/api/v1/me', auth, (req, res) => {
  res.set('Cache-Control', 'private, no-store');
  res.json(req.user);
});
```

## 8.10 In-memory (process) cache vs Redis

| | In-process (`Map`, `lru-cache`) | Redis |
|---|---|---|
| Speed | Nanoseconds | ~0.5 to 1 ms (network) |
| Shared across pods | ❌ each pod has its own copy | ✅ |
| Survives restart | ❌ | ✅ (if persistence is on) |
| Invalidation | Hard across pods | Easy (one place) |
| Use for | Config, tiny hot data | Most shared caching |

Many systems use **both** (L1 = memory with a short TTL, L2 = Redis).

## 8.11 Security angle: cache leaks, poisoning and Redis hardening

**1. Cross-user data leak (the most common caching security bug).** Caching a personalized response under a key that doesn't include the user:

```js
// ❌ Every user gets the FIRST user's profile (with phone, address...)
getOrSet('profile:me', 60, () => User.findById(req.user.id));

// ✅ The identity is part of the key
getOrSet(`profile:v1:${req.user.id}`, 60, () => User.findById(req.user.id).lean());
```

The same happens at the CDN layer: in December 2015 a CDN caching misconfiguration at Steam showed users *other people's* account pages during a traffic spike. Authenticated responses must say:

```js
res.set('Cache-Control', 'private, no-store');   // shared caches (CDN/proxies) must not store this
res.set('Vary', 'Authorization, Cookie');        // if anything is cached, key it by the credentials
```

**2. Web cache deception.** An attacker sends a victim the link `https://shop.in/account/profile/x.css`. A loose router still serves the profile page, and the CDN caches it because "it ends in .css" (a static file). The attacker then opens the same URL and reads the victim's cached data. Defences: strict routing (unknown paths → 404), cache only explicit static paths at the CDN, honour `Cache-Control: no-store`.

**3. Cache poisoning via unkeyed headers.** If your app builds links from `X-Forwarded-Host` and the response gets cached, one attacker request poisons the cache for everyone (links to `evil.com`). Don't reflect request headers into cacheable responses. Use configured base URLs.

**4. Redis hardening.**

- Never expose Redis publicly. An exposed Redis without auth can lead to **remote code execution** (the attacker uses `CONFIG SET dir` to write an SSH key or cron file).
- Require auth with **ACL users** (Redis 6+) and least-privilege command sets. Use TLS in transit.
- Disable or rename dangerous commands (`FLUSHALL`, `CONFIG`, `KEYS`, `DEBUG`) for app users.

```
# redis.conf / ACL file
user default off
user app on >STRONG_PASSWORD ~app:* ~sess:* ~rl:* &* +@all -@dangerous -keys -flushall -config
```

**5. Sensitive data in cache.** Caches often have weaker protection and backups. Don't cache passwords, full card or Aadhaar numbers, or raw tokens. Keep TTLs short for PII.

**6. Key injection.** If user input goes into keys (`search:${q}`), normalize and **hash** it (`search:${sha256(q)}`) to avoid collisions, huge keys and pattern tricks.

## 8.12 Interview follow-ups

**Q: How do you keep the cache and DB consistent?** Cache-aside with delete-on-write plus a TTL safety net. Accept eventual consistency for non-critical data. For critical data, don't cache, or use CDC-driven invalidation.

**Q: Redis is single-threaded. How is it so fast?** All data is in RAM, it uses simple data structures, and it has no locks because commands run one at a time. It uses I/O multiplexing (epoll). Since Redis 6, network I/O can use extra threads, but command execution is still single-threaded. That also makes every command **atomic**.

**Q: What if Redis goes down?** The app must **degrade gracefully**: fall back to the DB (with rate limiting so the DB survives). That's why our cache code catches errors. For HA, use Redis Sentinel or Cluster, or a managed service (ElastiCache, Upstash).

**Q: Redis data structures you've used?** Strings (cache, counters), Hashes (objects), Lists (simple queues), Sets (unique visitors, tags), Sorted Sets (leaderboards, sliding-window rate limits, delayed jobs), Streams (event logs), HyperLogLog (approximate unique counts), Bitmaps (daily active flags), Geo (nearby search).

\newpage
