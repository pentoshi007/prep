# Part F: Becoming a Top 1% Fresher Backend Engineer

Most fresher resumes in India show the same projects: a MERN e-commerce app, a chat app, a blog, often built from the same tutorials. Interviewers at good product companies look for **signals that you understand systems**, not just frameworks. This part covers the skills that create those signals:

1. Deeper **Node.js internals & performance debugging** (Ch. 36)
2. Strong **SQL and databases in depth**: ACID internals, normalization, locking, replication, partitioning/sharding, 2PC, backups, database types (Ch. 37)
3. **Networking & Linux** fundamentals for debugging production (Ch. 38)
4. **Architecture patterns** and when to use them (Ch. 39)
5. A **system design** framework with worked examples (Ch. 40)
6. **Engineering habits**, communication and a standout portfolio (Ch. 41)
7. **APIs vs MCP**: connecting backends to AI applications, and securing it (Ch. 42)

# 36. Advanced Node.js: Context, Memory Leaks, Profiling, Streams, Cancellation

## 36.1 AsyncLocalStorage: request context without passing `req` everywhere

**Problem:** you want every log line (even deep inside services and repositories) to include the `requestId` and `userId`, but you don't want to pass `req` through 10 function layers.

`AsyncLocalStorage` (built into Node) stores a value that **follows the async call chain**, like thread-local storage, but for async flows.

```js
// lib/context.js
const { AsyncLocalStorage } = require('node:async_hooks');
const als = new AsyncLocalStorage();

// Middleware: everything that happens during this request (awaits, callbacks, timers) sees this store
function contextMiddleware(req, res, next) {
  als.run({ requestId: req.id, userId: null }, () => next());
}
const getContext = () => als.getStore() ?? {};
const setUser = (userId) => { const s = als.getStore(); if (s) s.userId = userId; };

module.exports = { contextMiddleware, getContext, setUser };
```

```js
// lib/logger.js : pino "mixin" adds context fields to EVERY log line automatically
const pino = require('pino');
const { getContext } = require('./context');
const logger = pino({ mixin: () => getContext() });
module.exports = logger;

// Deep inside any service, with no req parameter:
logger.info({ orderId }, 'order created');
// -> {"requestId":"b7f3...","userId":"64f1...","orderId":"...","msg":"order created"}
```

Also used for: propagating tenant IDs, DB transactions/sessions, trace context (OpenTelemetry uses it internally).

## 36.2 Memory leaks: the patterns and how to hunt them

**Symptoms:** memory (RSS/heap) grows steadily for hours, GC runs more often, latency rises, then the container gets OOM-killed (exit code 137) and restarts. The graph looks like a **sawtooth climbing upward**.

**The usual suspects:**

```js
// 1) Unbounded in-memory cache: grows forever with unique keys
const cache = {};
app.get('/user/:id', async (req, res) => {
  cache[req.params.id] ??= await User.findById(req.params.id);   // ❌ never evicted
  res.json(cache[req.params.id]);
});
// ✅ Use lru-cache with max size + TTL, or Redis

// 2) Event listeners added per request and never removed
app.get('/stream', (req, res) => {
  const onPrice = (p) => res.write(JSON.stringify(p));
  priceEmitter.on('price', onPrice);            // ❌ never removed -> every past request is kept alive
  // ✅ req.on('close', () => priceEmitter.off('price', onPrice));
});
// Node warns: "MaxListenersExceededWarning: Possible EventEmitter memory leak detected" -> don't ignore it!

// 3) Timers that capture big objects and are never cleared
setInterval(() => doSomething(bigObject), 1000);   // keep the handle; clearInterval on shutdown/cleanup

// 4) Closures holding references to large data (e.g. a request body kept by a long-lived callback)

// 5) Global arrays used as "temporary" storage (const pending = []; push without remove)

// 6) Promises that never resolve (e.g. waiting for an event that never comes) + their captured scope
```

**How to hunt a leak (a real workflow):**

```bash
# 1. Reproduce under load locally
node --inspect server.js
npx autocannon -c 50 -d 120 http://localhost:3000/suspect-endpoint

# 2. Open chrome://inspect -> Memory tab -> take Heap Snapshot #1
# 3. Run load for a few minutes -> Heap Snapshot #2 -> load again -> Snapshot #3
# 4. Compare snapshots ("Comparison" view): which constructor's count keeps growing?
#    Look at "Retainers" to see WHO keeps the objects alive (e.g. an EventEmitter listener array).

# In production (carefully; it pauses the process and the file can be big):
kill -USR2 <pid>   # with node --heapsnapshot-signal=SIGUSR2 server.js
# Or from code: require('node:v8').writeHeapSnapshot()
```

Monitor `process.memoryUsage()` (`heapUsed`, `rss`, `external`) as metrics (prom-client's default metrics include them) and alert on steady growth.

## 36.3 CPU profiling: finding the slow function

```bash
# Built-in V8 profiler: writes a .cpuprofile you can open in Chrome DevTools (Performance tab)
node --cpu-prof --cpu-prof-dir=./profiles server.js
# ... run load, then stop the server -> open the profile, sort by "Self time"

# Flamegraphs with Clinic.js (by NearForm)
npx clinic doctor -- node server.js      # diagnoses: event loop blocked? I/O? GC?
npx clinic flame  -- node server.js      # flamegraph: wide bars = where CPU time goes
npx clinic bubbleprof -- node server.js  # async flow / waiting time
```

**Typical findings in real apps:** a huge `JSON.stringify` of a populated document, sync crypto, a regex in a hot loop, `moment.js` parsing in loops, logging large objects at info level, Mongoose hydration (fix: `.lean()`), or a validation library compiling schemas on every request (compile once at startup).

## 36.4 Streams for big data: export 1 million rows without dying

**Problem:** "Export all orders as CSV". The naive version loads 1M documents into memory (gigabytes), so the process crashes or blocks.

```js
const { pipeline } = require('node:stream/promises');
const { Transform } = require('node:stream');

app.get('/admin/orders/export.csv', authenticate(), requireAnyPermission('order:export'), async (req, res, next) => {
  res.setHeader('Content-Type', 'text/csv; charset=utf-8');
  res.setHeader('Content-Disposition', 'attachment; filename="orders.csv"');

  // A Mongo CURSOR streams documents in batches instead of loading them all
  const cursor = Order.find({ orgId: req.tenant.orgId })
    .select('_id status totalPaise createdAt').sort({ _id: 1 }).lean().cursor({ batchSize: 1000 });

  let headerWritten = false;
  const toCsv = new Transform({
    objectMode: true,                        // input: objects, output: strings
    transform(doc, _enc, callback) {
      let out = '';
      if (!headerWritten) { out += 'id,status,total_inr,created_at\n'; headerWritten = true; }
      // Escape CSV properly. Prefix =,+,-,@ to stop CSV/formula injection in Excel (a security issue!)
      const safe = (v) => {
        let s = String(v ?? '');
        if (/^[=+\-@]/.test(s)) s = `'${s}`;
        return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
      };
      out += [doc._id, doc.status, (doc.totalPaise / 100).toFixed(2), doc.createdAt.toISOString()].map(safe).join(',') + '\n';
      callback(null, out);
    },
  });

  try {
    // pipeline = backpressure (if the client downloads slowly, we read from Mongo slowly)
    // + cleanup (if the client disconnects, the cursor is closed)
    await pipeline(cursor, toCsv, res);
  } catch (err) {
    if (!res.headersSent) return next(err);
    res.destroy(err);                        // headers already sent: abort the stream
  }
});
```

Memory stays flat no matter how many rows. (For really large exports, run this in a **background job** that streams to S3 and emails a presigned link.)

## 36.5 Cancellation: stop work when the client goes away

If a user closes the tab during a slow search, your server keeps querying the DB and calling APIs for a response nobody will read. Under load, that wasted work matters.

```js
app.get('/search', async (req, res, next) => {
  const controller = new AbortController();
  // The client disconnected before we finished -> abort downstream work
  res.on('close', () => { if (!res.writableEnded) controller.abort(); });

  try {
    const signal = AbortSignal.any([controller.signal, AbortSignal.timeout(5000)]); // Node 20+
    const [products, ads] = await Promise.all([
      fetch(`${SEARCH_URL}?q=${encodeURIComponent(req.query.q)}`, { signal }).then((r) => r.json()),
      fetch(`${ADS_URL}?q=${encodeURIComponent(req.query.q)}`, { signal }).then((r) => r.json()),
    ]);
    res.json({ products, ads });
  } catch (err) {
    if (err.name === 'AbortError' && controller.signal.aborted) return;   // client left, nothing to send
    next(err);
  }
});
```

## 36.6 TypeScript for backends (most good teams expect it)

The value of TypeScript is **types at the boundaries**: request bodies, DB rows, events and API responses. With Zod you define the schema once and get both runtime validation and static types:

```ts
import { z } from 'zod';

export const CreateOrder = z.object({
  items: z.array(z.object({ productId: z.string().length(24), qty: z.number().int().min(1).max(10) })).min(1),
});
export type CreateOrder = z.infer<typeof CreateOrder>;   // static type derived from the runtime schema

export async function createOrder(userId: string, input: CreateOrder): Promise<{ orderId: string }> {
  // input.items[0].qty is typed as number; typos are caught at compile time
  return { orderId: '...' };
}
```

Use `"strict": true` in `tsconfig.json`. Avoid `any`. Type your env config (Ch. 24) and your event payloads (Ch. 9).

## 36.7 Interview follow-ups

**Q: How would you find a memory leak in a Node service?** Confirm it with metrics (steady heap growth across GCs). Reproduce under load, take heap snapshots at intervals, compare them to find growing object types, and inspect the retainers to find the reference holding them (listeners, caches, closures, timers). Fix it and verify with a soak test.

**Q: What is AsyncLocalStorage used for?** Propagating per-request context (request ID, user, tenant, transaction) across async boundaries without passing parameters. It powers logging correlation and tracing.

**Q: How do you export millions of rows from an API?** Stream with a DB cursor through a Transform into the response using `pipeline` (backpressure + cleanup), or run it as a background job writing to S3 with a presigned download link.

\newpage

# 37. Databases In Depth: SQL, ACID Internals, Locking, Replication, Sharding & More

Many Indian product companies (and almost all fintechs) run a **SQL round** even for MERN roles. Being fluent here instantly separates you.

## 37.1 Sample schema

```sql
CREATE TABLE users (
  id          BIGSERIAL PRIMARY KEY,
  email       TEXT NOT NULL UNIQUE,
  city        TEXT,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE orders (
  id          BIGSERIAL PRIMARY KEY,
  user_id     BIGINT NOT NULL REFERENCES users(id),
  status      TEXT NOT NULL CHECK (status IN ('PENDING','PAID','CANCELLED','REFUNDED')),
  total_paise BIGINT NOT NULL CHECK (total_paise >= 0),
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_orders_user_created ON orders (user_id, created_at DESC);
```

## 37.2 Queries you must be able to write without help

```sql
-- 1) JOIN + GROUP BY + HAVING: users with more than 5 paid orders, and their total spend
SELECT u.id, u.email, COUNT(*) AS paid_orders, SUM(o.total_paise) / 100.0 AS spend_inr
FROM users u
JOIN orders o ON o.user_id = u.id AND o.status = 'PAID'
GROUP BY u.id, u.email
HAVING COUNT(*) > 5
ORDER BY spend_inr DESC;

-- 2) LEFT JOIN to find "missing" rows: users who never ordered
SELECT u.id, u.email
FROM users u
LEFT JOIN orders o ON o.user_id = u.id
WHERE o.id IS NULL;                         -- (NOT EXISTS is often clearer and equally fast)

-- 3) Window function: each user's LATEST order (the classic "top-N per group")
SELECT * FROM (
  SELECT o.*, ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY created_at DESC) AS rn
  FROM orders o
) t
WHERE rn = 1;
-- Postgres shortcut: SELECT DISTINCT ON (user_id) * FROM orders ORDER BY user_id, created_at DESC;

-- 4) Running total and day-over-day change (analytics dashboards)
WITH daily AS (
  SELECT date_trunc('day', created_at) AS day, SUM(total_paise) AS revenue
  FROM orders WHERE status = 'PAID'
  GROUP BY 1
)
SELECT day, revenue,
       SUM(revenue) OVER (ORDER BY day) AS cumulative,
       revenue - LAG(revenue) OVER (ORDER BY day) AS change_vs_prev_day
FROM daily ORDER BY day;

-- 5) Nth highest value (a classic interview question): 2nd highest order total
SELECT DISTINCT total_paise FROM orders ORDER BY total_paise DESC OFFSET 1 LIMIT 1;
-- or with DENSE_RANK() to handle ties explicitly

-- 6) Find duplicates
SELECT email, COUNT(*) FROM users GROUP BY email HAVING COUNT(*) > 1;

-- 7) UPSERT: insert or update atomically (idempotent writes, counters)
INSERT INTO product_views (product_id, day, views) VALUES ($1, current_date, 1)
ON CONFLICT (product_id, day) DO UPDATE SET views = product_views.views + 1;

-- 8) Conditional aggregation: a pivot in one pass
SELECT user_id,
       COUNT(*) FILTER (WHERE status = 'PAID')      AS paid,
       COUNT(*) FILTER (WHERE status = 'CANCELLED') AS cancelled
FROM orders GROUP BY user_id;

-- 9) Recursive CTE: category tree (Electronics > Phones > Android)
WITH RECURSIVE tree AS (
  SELECT id, name, parent_id, 1 AS depth FROM categories WHERE parent_id IS NULL
  UNION ALL
  SELECT c.id, c.name, c.parent_id, t.depth + 1 FROM categories c JOIN tree t ON c.parent_id = t.id
)
SELECT * FROM tree ORDER BY depth;

-- 10) Job queue pattern in Postgres: workers grab jobs without blocking each other
UPDATE jobs SET status = 'RUNNING', locked_at = now()
WHERE id = (
  SELECT id FROM jobs WHERE status = 'QUEUED' ORDER BY id
  FOR UPDATE SKIP LOCKED LIMIT 1           -- skip rows other workers have locked
)
RETURNING *;
```

**Know the logical order of execution** (explains many "why doesn't this work?" questions):
`FROM/JOIN → WHERE → GROUP BY → HAVING → SELECT (window functions here) → DISTINCT → ORDER BY → LIMIT/OFFSET`. That's why you can't use a SELECT alias in WHERE, and why you filter window results in an outer query.

## 37.3 Database internals worth knowing

**Write-Ahead Log (WAL).** Before changing data pages, Postgres appends the change to the WAL on disk. On a crash, it replays the WAL. That's how **durability** works with fast commits (sequential appends instead of random page writes). The WAL also powers **replication** (replicas replay the stream) and **CDC** (Debezium reads it to publish change events to Kafka).

**MVCC and VACUUM.** An `UPDATE` in Postgres writes a **new row version** and marks the old one dead (for other transactions' snapshots). Dead tuples must be cleaned up by **VACUUM** (autovacuum). Consequences: heavy-update tables can **bloat**, long-running transactions prevent cleanup (another reason to keep transactions short), and `COUNT(*)` must check visibility (which is why it's slow on big tables).

**Query planner statistics.** The planner estimates row counts from statistics (`ANALYZE`). Stale stats cause bad plans (e.g. a nested loop over millions of rows). `EXPLAIN (ANALYZE, BUFFERS)` shows estimated vs actual rows. A big mismatch points to stale stats.

**Partitioning.** Split a huge table (events, logs, orders by month) into partitions. Queries with the partition key scan only the relevant partitions, and dropping old data becomes `DROP TABLE orders_2023_01` (instant) instead of a massive `DELETE`.

```sql
CREATE TABLE events (id BIGINT, created_at TIMESTAMPTZ NOT NULL, payload JSONB)
PARTITION BY RANGE (created_at);
CREATE TABLE events_2026_12 PARTITION OF events
  FOR VALUES FROM ('2026-12-01') TO ('2027-01-01');
```

**PgBouncer gotcha:** in *transaction pooling* mode, session state doesn't persist between transactions (`SET`, advisory locks, session-level prepared statements in older setups, `LISTEN/NOTIFY`). Know this before turning it on.

## 37.4 MongoDB depth: aggregation, concerns, schema validation

```js
// Aggregation pipeline: top 5 cities by paid revenue in the last 30 days
const result = await Order.aggregate([
  { $match: { status: 'PAID', createdAt: { $gte: new Date(Date.now() - 30 * 864e5) } } }, // filter FIRST (uses indexes)
  { $lookup: { from: 'users', localField: 'userId', foreignField: '_id', as: 'user',
               pipeline: [{ $project: { city: 1 } }] } },                                 // join only the needed field
  { $unwind: '$user' },
  { $group: { _id: '$user.city', revenuePaise: { $sum: '$totalPaise' }, orders: { $sum: 1 } } },
  { $sort: { revenuePaise: -1 } },
  { $limit: 5 },
  { $project: { _id: 0, city: '$_id', revenueInr: { $divide: ['$revenuePaise', 100] }, orders: 1 } },
]);
```

- **Write concern** `w: 'majority'`: the write is acknowledged only when a majority of replicas have it, so it survives a primary failover. `w: 1` is faster but can roll back.
- **Read concern** `majority`: read only majority-committed data. `readPreference: 'secondary'` reads from replicas (possibly stale).
- **Schema validation in MongoDB itself** (`$jsonSchema` validator on the collection) is defence in depth beyond Mongoose.
- Know the **16 MB document limit**, the **ESR rule** (Ch. 4), and when `$lookup` is a smell (if you always join, consider embedding or SQL).

## 37.5 Choosing IDs (a surprisingly deep question)

| ID type | Pros | Cons |
|---|---|---|
| Auto-increment (BIGSERIAL) | Small, fast, ordered | Leaks counts, guessable (Ch. 12), hard across shards |
| UUIDv4 | Globally unique, unguessable | Random, so B-Tree insert locality is poor (Ch. 4); 16 bytes |
| **UUIDv7 / ULID** | Time-ordered (good index locality) + unique + not sequentially guessable | Reveals creation time |
| Mongo ObjectId | Time-ordered, generated client-side | Reveals creation time; 12 bytes |
| Snowflake (Twitter/Discord) | 64-bit, time-ordered, sortable, generated by many nodes | Needs worker-ID coordination |

A common pattern: an internal BIGINT primary key + a public random/UUIDv7 ID exposed in URLs.

## 37.6 How a database executes your query (lifecycle) + storage engines

When your Node app runs `pool.query('SELECT ... WHERE user_id = $1', [42])`, this happens inside PostgreSQL (MySQL and MongoDB are similar in spirit):

```
 1. CONNECTION      a backend process/thread handles your session (one per connection -> why pools matter, Ch. 7)
 2. PARSE           SQL text -> syntax tree   (syntax errors here)
 3. ANALYZE/REWRITE resolve table/column names, permissions, expand views
 4. PLAN/OPTIMIZE   the planner estimates the cost of many possible plans using STATISTICS
                    (row counts, value distributions) and picks the cheapest:
                    Seq Scan vs Index Scan? Nested Loop vs Hash Join? Join order?
 5. EXECUTE         the executor runs the plan, reading PAGES (8 KB blocks in Postgres)
                    from the BUFFER POOL (RAM cache); on a miss it reads from disk
 6. RETURN          rows stream back over the connection
 (writes also: append to the WAL -> modify pages in memory -> flush WAL on COMMIT -> pages written to disk later)
```

Why this matters in practice:

- **Prepared statements** (parameterized queries) let the DB reuse parsing/planning work, and they prevent SQL injection (Ch. 33).
- **Stale statistics → bad plans.** After a big data load, run `ANALYZE` (autovacuum usually does this).
- **Buffer pool hit ratio**: if your hot data and indexes don't fit in RAM, every query hits disk and gets 10–100× slower. Often the "fix" for a slow DB is more RAM or less data (archiving).

### Storage engines: B-Tree vs LSM-Tree

| | **B-Tree** (in-place updates) | **LSM-Tree** (Log-Structured Merge) |
|---|---|---|
| Used by | PostgreSQL, MySQL InnoDB, MongoDB WiredTiger (B-Tree-based), SQL Server | Cassandra, ScyllaDB, RocksDB, LevelDB, HBase, the storage under many time-series DBs |
| Write path | Find the page and update it in place (plus the WAL) | Append to an in-memory table (memtable) + log; flush sorted files (SSTables) to disk; merge them in the background (**compaction**) |
| Reads | Fast and predictable: walk one tree | May check several files (Bloom filters help) |
| Writes | Random I/O, slower at very high write rates | Sequential I/O, **very high write throughput** |
| Best for | Read-heavy OLTP, transactions, mixed workloads | Write-heavy workloads: event logs, metrics, IoT, messaging, feeds |

Interview one-liner: *"B-Trees optimize reads and in-place updates. LSM-trees turn random writes into sequential appends plus background compaction, so they excel at write-heavy workloads at the cost of read and space amplification."*

## 37.7 ACID in depth: how databases actually implement each letter

Chapter 5 explained *what* ACID means. Top candidates also explain **how** it's implemented, because that's where the follow-up questions go.

| Property | Implemented by | What can weaken it |
|---|---|---|
| **Atomicity** | **WAL / undo information**: on crash or `ROLLBACK`, incomplete changes are discarded or undone. In Postgres, MVCC simply never makes an aborted transaction's row versions visible | Doing multi-step work **outside** a transaction; multiple services (no cross-service atomicity, so you need sagas/outbox) |
| **Consistency** | **Constraints** (PK, FK, UNIQUE, CHECK, NOT NULL), triggers, plus *your* application logic in transactions | Missing constraints ("the app validates it"); NoSQL without schema validation; denormalized copies |
| **Isolation** | **MVCC snapshots** + **locks** (row locks, predicate locks for SERIALIZABLE, gap locks in MySQL) | Low isolation levels (Read Committed anomalies); read-then-write patterns in app code (Ch. 5.5) |
| **Durability** | **WAL flushed with `fsync` on commit**, plus replication | `synchronous_commit = off` (fast, but recent commits can be lost on a crash); disks/cloud volumes that lie about fsync; async replicas promoted after the primary died (Ch. 23.6) |

**The durability knobs you should know:**

```sql
-- PostgreSQL
SHOW synchronous_commit;      -- 'on' (default): COMMIT waits until the WAL is flushed to disk
SET synchronous_commit = off; -- per transaction: faster, may lose the last ~few hundred ms of commits on crash
                              -- (never corrupts data; OK for analytics events, not for payments)
```

```js
// MongoDB: durability = write concern + journaling
await Payment.create([{ ... }], {
  writeConcern: { w: 'majority', j: true },   // j:true -> written to the on-disk journal; majority -> on most replicas
});
```

**Group commit:** flushing the WAL for every single commit would be slow, so databases batch many transactions' commit records into one `fsync`. That's how Postgres can do thousands of durable commits per second on one disk.

**ACID vs BASE:** NoSQL systems were historically described as **BASE**: **B**asically **A**vailable, **S**oft state, **E**ventually consistent. That's the AP side of Ch. 23.6. Modern systems blur this: MongoDB has multi-document ACID transactions, and DynamoDB has transactions.

## 37.8 Keys, constraints and data types done right

### Primary keys: surrogate vs natural

- **Natural key**: a real-world identifier (email, PAN, phone). The problem: they **change** (people change phone numbers), can be reused, and are PII.
- **Surrogate key**: a meaningless generated ID (BIGSERIAL, UUIDv7). This is the standard choice. Enforce real-world uniqueness separately with a **UNIQUE** constraint.
- **Composite key**: multiple columns, e.g. `PRIMARY KEY (order_id, line_no)`, or join tables `PRIMARY KEY (user_id, role_id)`.

### Foreign keys and delete behaviour

```sql
CREATE TABLE order_items (
  order_id   BIGINT NOT NULL REFERENCES orders(id) ON DELETE CASCADE,   -- items die with the order
  product_id BIGINT NOT NULL REFERENCES products(id) ON DELETE RESTRICT, -- can't delete a product that was sold
  qty        INT    NOT NULL CHECK (qty > 0),
  unit_price_paise BIGINT NOT NULL CHECK (unit_price_paise >= 0),
  PRIMARY KEY (order_id, product_id)
);
CREATE INDEX ON order_items (product_id);   -- Postgres does NOT auto-index FK columns: add it yourself
```

| `ON DELETE` | Meaning | Use when |
|---|---|---|
| `RESTRICT` / `NO ACTION` (default) | Block the delete if children exist | Historical/financial references |
| `CASCADE` | Delete the children too | Children have no meaning alone (order items) |
| `SET NULL` | Clear the reference | Optional relationships (an "assigned agent" who left) |

**FKs in MongoDB?** There are none. Referential integrity is the application's job, which is one reason relational data with strong integrity needs usually lives in SQL. Mongo can still enforce document shape with `$jsonSchema` validators (Ch. 37.4).

**FKs at very large scale?** Some big companies drop FKs on sharded tables (cross-shard FKs are impossible, and they add write overhead) and enforce integrity in the app. Mention this as a trade-off, not a default.

### Data types: common mistakes and correct choices

| Data | ✅ Use | ❌ Avoid | Why |
|---|---|---|---|
| Money | `BIGINT` paise or `NUMERIC(12,2)` | `FLOAT`/`DOUBLE`, JS floats | Floating-point rounding errors (`0.1 + 0.2`) |
| Timestamps | `TIMESTAMPTZ`, stored in **UTC**, converted to IST in the UI | `TIMESTAMP` without zone, strings | DST/zone bugs, servers in different zones, sorting strings |
| Status | `TEXT` + `CHECK` constraint, or a lookup table | Free text | Typos (`"PAYED"`), and adding enum values can be awkward |
| Phone numbers | `TEXT` in E.164 (`+919876543210`) | Integers | Leading zeros, the `+`, length |
| Flexible attributes | `JSONB` (Postgres) for truly variable data, with GIN indexes | JSON for everything | Lose constraints, types and query planner statistics |
| IDs | `BIGINT` / `UUID` (UUIDv7) | `INT` (overflows at ~2.1 billion) | Real outages have happened when INT IDs ran out |
| Booleans/flags | `BOOLEAN NOT NULL DEFAULT false` | Nullable booleans | Three-valued logic (`NULL`) surprises |

**Standard columns on most tables:** `id`, `created_at TIMESTAMPTZ NOT NULL DEFAULT now()`, `updated_at` (maintained by the app or a trigger), and for business data `created_by` / `updated_by` (audit).

**Soft delete** (`deleted_at TIMESTAMPTZ NULL`): keeps history and allows undo, but **every query must filter it** (use partial indexes `WHERE deleted_at IS NULL`, or views), unique constraints need care (`UNIQUE (email) WHERE deleted_at IS NULL`), and privacy laws may require **real** deletion (DPDP erasure, Ch. 35.4).

## 37.9 Normalization (1NF → BCNF) with one worked example

**Starting point: one big "orders" spreadsheet table.**

| order_id | customer_name | customer_city | products | product_prices | order_date |
|---|---|---|---|---|---|
| 1 | Asha | Pune | "Pen, Notebook" | "10, 50" | 2026-12-01 |
| 2 | Asha | Pune | "Pen" | "10" | 2026-12-02 |

Problems (**anomalies**):

- **Update anomaly**: Asha moves to Mumbai, and you must update many rows (miss one and the data contradicts itself).
- **Insert anomaly**: you can't add a customer who hasn't ordered yet.
- **Delete anomaly**: deleting Asha's only order deletes the customer's details too.

**1NF: atomic values, no repeating groups.** `products = "Pen, Notebook"` breaks 1NF. Split it into rows: one row per (order, product).

**2NF: no partial dependency on part of a composite key.** With key `(order_id, product_id)`, the column `order_date` depends only on `order_id`, and `product_price` depends only on `product_id`. Move them to their own tables.

**3NF: no transitive dependency (non-key → non-key).** `customer_city` depends on `customer_id`, which depends on `order_id`. Move customer data to a `customers` table.

**BCNF (Boyce–Codd): every determinant is a candidate key.** It's a stricter 3NF that matters in rare cases with overlapping candidate keys.

**Result:**

```
customers(id PK, name, city)
orders(id PK, customer_id FK, order_date)
products(id PK, name, current_price)
order_items(order_id FK, product_id FK, qty, unit_price_at_purchase, PK(order_id, product_id))
```

Note `unit_price_at_purchase`: that's **not** a normalization violation. It's a **different fact** (the price at that moment), needed for invoices (Ch. 18.3).

**When to denormalize (on purpose):** read-heavy screens (store `orders.total_paise`, `posts.comment_count`), reporting tables, search documents, MongoDB documents shaped for the screen. Always have a plan for keeping copies correct (same transaction, triggers, events, periodic reconciliation).

Interview line: *"Normalize for correctness and to avoid anomalies, then denormalize deliberately for measured read performance, owning the cost of keeping the copies in sync."*

## 37.10 Joins: types and the algorithms behind them

```
 INNER JOIN       rows that match on both sides
 LEFT  JOIN       all left rows + matching right rows (NULL if none)   <- "users with or without orders"
 RIGHT JOIN       mirror of LEFT (rarely used; rewrite as LEFT)
 FULL OUTER JOIN  all rows from both sides, NULLs where no match        <- reconciliation reports
 CROSS JOIN       every combination (cartesian product)                 <- usually a bug, sometimes calendars/grids
 SELF JOIN        a table joined to itself                              <- employee -> manager
 SEMI JOIN        EXISTS (...): "rows that have a match", no duplicates
 ANTI JOIN        NOT EXISTS (...): "rows with no match"                <- safer than NOT IN (which breaks with NULLs)
```

**How the database executes a join** (you'll see these in `EXPLAIN`):

| Algorithm | How | Good when |
|---|---|---|
| **Nested Loop** | For each row on the left, look up matches on the right (ideally via an index) | One side is small, and the inner side has an index on the join column |
| **Hash Join** | Build a hash table on the smaller input, probe it with the larger | Large unsorted inputs, equality joins, enough memory (`work_mem`) |
| **Merge Join** | Both inputs sorted on the key; walk them together | Inputs already sorted (from indexes), large ranges |

Practical rules: **index foreign key columns** (or nested loops become full scans), join on columns of the **same type**, filter early, and select only the columns you need.

**The `NOT IN` + NULL trap:**

```sql
-- If ANY orders.user_id is NULL, this returns ZERO rows (NULL comparisons are "unknown")
SELECT * FROM users WHERE id NOT IN (SELECT user_id FROM orders);
-- ✅ Use NOT EXISTS (an anti join): correct and usually faster
SELECT * FROM users u WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.user_id = u.id);
```

## 37.11 Locking deep dive

**Lock kinds (conceptual):**

- **Shared (S)** locks: many readers together. **Exclusive (X)** locks: one writer, no one else.
- **Row-level** locks (normal for OLTP) vs **table-level** locks (DDL like `ALTER TABLE` takes strong table locks, which is why migrations can freeze production).
- In Postgres, **plain SELECTs take no row locks** (thanks to MVCC, readers don't block writers and writers don't block readers).

**Explicit row locking options (Postgres/MySQL 8):**

```sql
SELECT * FROM seats WHERE id = $1 FOR UPDATE;              -- lock for modification; others WAIT
SELECT * FROM seats WHERE id = $1 FOR UPDATE NOWAIT;       -- don't wait: error immediately if locked (good for UX: "seat busy")
SELECT * FROM jobs  WHERE status='QUEUED' LIMIT 10
       FOR UPDATE SKIP LOCKED;                              -- skip locked rows: perfect for job queues / worker pools
SELECT * FROM accounts WHERE id = $1 FOR SHARE;            -- others can read-lock too, but not modify
```

**Advisory locks (Postgres):** application-defined locks on any number you choose. Great for "only one worker runs this job" without a lock table:

```js
// Only one instance at a time runs the nightly settlement (Ch. 17/19 alternative to Redis locks)
async function withAdvisoryLock(lockKey, fn) {
  const client = await pool.connect();
  try {
    const { rows } = await client.query('SELECT pg_try_advisory_lock($1) AS ok', [lockKey]);
    if (!rows[0].ok) return { skipped: true };                 // someone else holds it
    try { return { result: await fn(client) }; }
    finally { await client.query('SELECT pg_advisory_unlock($1)', [lockKey]); }
  } finally {
    client.release();   // session-level lock: held until unlocked or the connection closes
  }
}
await withAdvisoryLock(424242, runSettlement);
```

(With PgBouncer in transaction mode, use the transaction-scoped variant `pg_try_advisory_xact_lock` inside a transaction instead, Ch. 37.3.)

**MySQL InnoDB specifics** worth knowing: under its default REPEATABLE READ, InnoDB uses **gap locks / next-key locks** to prevent phantoms, so a range `UPDATE` can lock *gaps* between rows and block inserts. This surprises people coming from Postgres.

**Deadlocks:** the DB detects the cycle and kills one transaction (Postgres `40P01`, MySQL `1213`). Prevent them by locking in a consistent order (Ch. 5.6), keeping transactions short, and retrying.

**Seeing locks in production (Postgres):**

```sql
-- Who is blocked, and by whom?
SELECT blocked.pid  AS blocked_pid,  blocked.query  AS blocked_query,
       blocking.pid AS blocking_pid, blocking.query AS blocking_query,
       now() - blocked.query_start AS waiting_for
FROM pg_stat_activity blocked
JOIN pg_stat_activity blocking ON blocking.pid = ANY(pg_blocking_pids(blocked.pid));

-- Long-running transactions (they block VACUUM and hold locks)
SELECT pid, now() - xact_start AS age, state, query FROM pg_stat_activity
WHERE xact_start IS NOT NULL ORDER BY age DESC LIMIT 10;
```

**Safe DDL on big tables:** set `lock_timeout` so a migration gives up instead of queueing behind a long query (while queued, it blocks *everyone*), and use `CREATE INDEX CONCURRENTLY` (Ch. 4.8) plus the expand/contract approach (Ch. 18.6).

```sql
SET lock_timeout = '3s';
ALTER TABLE orders ADD COLUMN coupon_code TEXT;   -- adding a nullable column is metadata-only (fast) in Postgres
```

## 37.12 Views, materialized views, triggers and stored procedures

| Feature | What | Good for | Watch out |
|---|---|---|---|
| **View** | A saved query, computed on each use | Hiding complexity, column-level security, soft-delete filtering | No performance gain by itself |
| **Materialized view** | A saved query **result**, refreshed on demand | Expensive dashboards/aggregations (daily revenue per city) | Stale until `REFRESH MATERIALIZED VIEW CONCURRENTLY` (needs a unique index) |
| **Trigger** | Code that runs automatically on INSERT/UPDATE/DELETE | `updated_at` maintenance, audit tables, enforcing complex invariants | "Invisible" logic, harder debugging and testing, can slow writes |
| **Stored procedure/function** | Logic running inside the DB | Bulk data operations close to the data, atomic multi-step ops | Business logic split between app and DB, harder versioning/testing, vendor lock-in |

Modern backend teams keep **business logic in the application** (testable, versioned, observable) and use triggers/procedures sparingly for data-integrity and audit tasks. Some fintech/legacy enterprise systems use stored procedures heavily, so you should be able to read them.

```sql
-- A common, harmless trigger: keep updated_at correct
CREATE FUNCTION set_updated_at() RETURNS trigger AS $$
BEGIN NEW.updated_at = now(); RETURN NEW; END; $$ LANGUAGE plpgsql;

CREATE TRIGGER orders_updated_at BEFORE UPDATE ON orders
FOR EACH ROW EXECUTE FUNCTION set_updated_at();
```

## 37.13 Replication deep dive

**Topologies:**

```
 SINGLE-LEADER (most common: Postgres, MySQL, MongoDB replica set)
   writes -> [Leader] --replicates--> [Follower 1] [Follower 2]   reads can go to followers

 MULTI-LEADER (multi-region writes, offline-first apps, collaborative editing)
   [Leader Mumbai] <==== replicate both ways ====> [Leader Singapore]
   -> write CONFLICTS are possible -> need resolution (LWW, CRDTs, app merge: Ch. 23.6.10)

 LEADERLESS (Dynamo-style: Cassandra, ScyllaDB, Riak)
   client writes to N replicas, waits for W acks; reads from R replicas (quorums: Ch. 23.6.8)
   + read repair / anti-entropy to fix stale replicas
```

**Synchronous vs asynchronous replication:**

| Mode | Commit returns when… | Pros | Cons |
|---|---|---|---|
| **Asynchronous** (default in most DBs) | The leader has it | Fast; leader unaffected by slow replicas | Failover can **lose** recent commits; replica lag → stale reads |
| **Synchronous** | At least one replica also has it | No data loss on failover (RPO = 0) | Higher write latency; writes stall if sync replicas are down |
| **Semi-sync / quorum** (`ANY 1 (a,b)`, Mongo `w: majority`) | Some/most replicas have it | A balance of the two | Still adds latency |

**Physical vs logical replication:**

- **Physical** (Postgres streaming replication): ships WAL bytes. The replica is an exact block-level copy, same major version, the whole cluster. Used for HA and read replicas.
- **Logical**: ships row-level changes (INSERT/UPDATE/DELETE) per table. It can replicate selected tables, works across versions (zero-downtime major upgrades), and feeds other systems.
- **CDC (Change Data Capture)**: tools like **Debezium** read the WAL/binlog/oplog and publish every change to **Kafka**. This keeps search indexes, caches, analytics and other services in sync **without dual writes** (Ch. 5.8, 39.3). MongoDB has built-in **change streams**:

```js
// MongoDB change streams: react to DB changes (needs a replica set)
const stream = Order.watch([{ $match: { operationType: { $in: ['insert', 'update'] } } }],
                           { fullDocument: 'updateLookup' });
stream.on('change', async (change) => {
  await searchIndex.upsertOrder(change.fullDocument);   // keep Elasticsearch in sync
  // Persist change._id (the resume token) so after a restart you continue with resumeAfter
});
```

**Failover:** detect the leader failure (heartbeats/timeouts), elect or choose the most up-to-date follower, repoint clients, and **fence the old leader** so it can't keep accepting writes (split brain, Ch. 23.6.11). Managed services (RDS Multi-AZ, Aurora, Atlas) automate this in seconds to a minute. Your app must **retry** on transient connection errors during that window (Ch. 13), and idempotency keys make those retries safe.

**Replication lag problems and fixes** (also in Ch. 23.6.9): read-your-writes (route to the primary after writes), monotonic reads (pin a user to one replica), and monitoring lag (`pg_stat_replication`, Mongo `rs.printSecondaryReplicationInfo()`), with alerts.

## 37.14 Partitioning & sharding deep dive

**Vocabulary first (interviewers check this):**

- **Vertical partitioning**: split **columns** into different tables (move a rarely used `profile_bio TEXT` out of the hot `users` table), or split **features** into different databases (orders DB, users DB = functional partitioning).
- **Horizontal partitioning**: split **rows** across partitions by a key. Within **one** database server, it's called **partitioning** (Postgres declarative partitioning, Ch. 37.3).
- **Sharding** = horizontal partitioning across **multiple database servers**. Each shard holds a subset of rows and is usually itself a replica set.

```
                           Router / application shard map
                         /            |              \
             Shard 1 (users 0-33%)  Shard 2 (34-66%)  Shard 3 (67-100%)
             primary + replicas     primary + replicas primary + replicas
```

**Sharding strategies:**

| Strategy | How | Pros | Cons |
|---|---|---|---|
| **Range** | `user_id 1–1M → shard 1`, `1M–2M → shard 2`; or by date | Range queries stay on one shard; easy to understand | **Hotspots**: new IDs/dates all land on the latest shard |
| **Hash** | `shard = hash(user_id) % N` (or consistent hashing / hash slots) | Even spread of data and load | Range queries hit all shards; changing N moves data (consistent hashing reduces this, Ch. 39.5) |
| **Directory / lookup** | A lookup table: `tenant_id → shard` | Flexible: move big tenants to their own shard | The directory is a critical dependency (cache it, replicate it) |
| **Geo** | By region (`IN` users → Mumbai shard) | Latency, data residency laws | Uneven load; users who move |

**Choosing a shard key (the most important decision):**

1. **High cardinality**: many distinct values (`user_id`, yes; `country`, no).
2. **Even distribution** of data **and traffic** (avoid "celebrity" hot keys).
3. **Matches the most common queries**: "get my orders" should hit **one** shard (shard orders by `user_id`, not `order_id`).
4. **Keeps related data together** (all of a tenant's data on one shard means local joins and transactions).
5. **Rarely changes**: changing a row's shard key means moving it between shards.

**What gets hard after sharding (say these in interviews):**

- **Cross-shard queries**: "top 10 products across all users" must **scatter-gather** to every shard and merge, which is slow. Pre-aggregate in an analytics store instead.
- **Cross-shard transactions**: need 2PC (37.15) or sagas, and are complex and slow. Design so a transaction stays within one shard.
- **Unique constraints across shards**: e.g. globally unique emails. Use a separate global lookup table/service.
- **Global IDs**: auto-increment per shard collides. Use UUIDv7/Snowflake IDs (Ch. 37.5).
- **Resharding**: moving data while live (double writes, backfill, cutover), which is why you plan capacity, use many logical shards on fewer physical servers, or use systems that rebalance automatically.
- **Hot shards**: a viral creator or a huge tenant. Split them further, give big tenants dedicated shards, or add caching.
- **Operations multiply**: N times the backups, migrations, monitoring and failovers.

**MongoDB sharded cluster architecture:**

```
 app ──> mongos (query routers, stateless) ──> config servers (replica set: chunk -> shard map)
                     │
        ┌────────────┼────────────┐
     shard A       shard B      shard C      (each shard = a replica set)
 Data is split into CHUNKS by shard key ranges (or hashed ranges); the BALANCER moves chunks
 between shards to even out data. Queries WITH the shard key -> targeted to one shard;
 queries WITHOUT it -> broadcast to all shards (scatter-gather).
```

```js
// mongosh: shard the orders collection by hashed userId (even distribution)
sh.enableSharding('shop');
sh.shardCollection('shop.orders', { userId: 'hashed' });
// Or a compound range key for locality + spread: { userId: 1, createdAt: 1 }
```

**SQL sharding options:** **Citus** (Postgres extension: distributed tables by a distribution column), **Vitess** (MySQL, originally built at YouTube and used by Slack, GitHub and others), or **application-level sharding**. Distributed SQL databases (CockroachDB, YugabyteDB, TiDB, Spanner) shard and rebalance automatically behind a normal SQL interface.

**Application-level shard routing in Node.js (directory + hash):**

```js
// lib/shards.js : each shard has its own connection pool
const { Pool } = require('pg');
const crypto = require('node:crypto');

const SHARDS = [
  new Pool({ connectionString: process.env.SHARD0_URL, max: 10 }),
  new Pool({ connectionString: process.env.SHARD1_URL, max: 10 }),
  new Pool({ connectionString: process.env.SHARD2_URL, max: 10 }),
  new Pool({ connectionString: process.env.SHARD3_URL, max: 10 }),
];
// Many LOGICAL shards mapped onto few physical ones: resharding = remapping logical shards, not rehashing every row
const LOGICAL_SHARDS = 1024;
const logicalToPhysical = (logical) => logical % SHARDS.length;   // in real systems: a config table/directory

function shardFor(userId) {
  const h = crypto.createHash('md5').update(String(userId)).digest().readUInt32BE(0);
  return SHARDS[logicalToPhysical(h % LOGICAL_SHARDS)];
}

// Single-shard query: fast (the common case, by design)
async function getOrdersForUser(userId) {
  return (await shardFor(userId).query(
    'SELECT id, status, total_paise FROM orders WHERE user_id = $1 ORDER BY created_at DESC LIMIT 20', [userId]
  )).rows;
}

// Scatter-gather: query every shard in parallel, then merge (slow, avoid in hot paths)
async function countOrdersToday() {
  const results = await Promise.all(SHARDS.map((p) =>
    p.query(`SELECT count(*)::int AS c FROM orders WHERE created_at >= date_trunc('day', now())`)));
  return results.reduce((sum, r) => sum + r.rows[0].c, 0);
}
module.exports = { shardFor, getOrdersForUser, countOrdersToday };
```

**When to shard: as late as possible.** Sharding is a one-way door with big operational costs. Before it: indexes and query fixes, caching, read replicas, vertical scaling (one large Postgres box handles a lot), partitioning, archiving old data, and splitting by feature (separate DBs per domain).

## 37.15 Distributed transactions: Two-Phase Commit (2PC) vs Sagas

**2PC** gives atomic commit across multiple databases/shards using a **coordinator**:

```
 Phase 1 (PREPARE):  coordinator -> each participant: "can you commit?"
                     participants write everything durably, LOCK the rows, answer YES/NO
 Phase 2 (COMMIT):   all YES -> coordinator: "COMMIT" to everyone
                     any NO  -> coordinator: "ABORT" to everyone
```

Problems:

- **Blocking**: if the coordinator crashes after participants voted YES, they're stuck **holding locks** until it recovers ("in-doubt" transactions).
- **Latency**: multiple round trips, plus locks held across the network.
- **Availability**: the slowest or least available participant limits everyone.
- Many modern services (Kafka, most SaaS APIs, payment gateways) **can't participate** in 2PC at all.

Postgres supports it (`PREPARE TRANSACTION` / `COMMIT PREPARED`) and distributed databases use refined versions internally (consensus-based commit), but **microservices generally use Sagas instead** (Ch. 5.8, 39.3): a sequence of local transactions with **compensating actions**, built on the outbox pattern and idempotent consumers. The trade-off: no isolation between steps (other requests can see intermediate states like `PAYMENT_PENDING`), so you design explicit states.

| | 2PC | Saga |
|---|---|---|
| Consistency | Atomic (all-or-nothing) | Eventual, with compensations |
| Isolation | Yes (locks held) | No (intermediate states visible) |
| Availability/latency | Worse (blocking, locks) | Better |
| Works with external APIs | No | Yes |
| Typical use | Inside one distributed DB, between shards | Across microservices and third parties (orders → payment → shipping) |

## 37.16 The database scaling ladder (the order seniors expect)

```
 1. Measure: slow query log, pg_stat_statements / Mongo profiler, EXPLAIN (Ch. 4, 14)
 2. Fix queries & indexes, remove N+1, add projections, paginate with cursors (Ch. 4, 12, 18)
 3. Connection pooling / PgBouncer (Ch. 7)
 4. Cache hot reads (Redis, CDN) (Ch. 8)
 5. Vertical scaling: bigger instance, more RAM (hot set in memory), faster disks (IOPS)
 6. Read replicas for read-heavy traffic (+ read-your-writes handling) (Ch. 23.6, 37.13)
 7. Move slow/async work to queues; precompute aggregates; materialized views (Ch. 9, 37.12)
 8. Partition big tables (time-based), archive cold data
 9. Split by domain: separate databases per service/feature (functional partitioning)
10. Shard (or adopt distributed SQL) for write throughput/data size beyond one primary (37.14)
```

Saying *"I'd only shard after exhausting steps 1–9, because sharding adds permanent complexity"* is the mature answer.

## 37.17 Backups, point-in-time recovery and disaster recovery

- **RPO (Recovery Point Objective)**: how much data you can afford to **lose** (e.g. ≤ 5 minutes).
- **RTO (Recovery Time Objective)**: how long you can afford to be **down** (e.g. ≤ 1 hour).

| Technique | What | RPO |
|---|---|---|
| Logical backups (`pg_dump`, `mongodump`) | A portable export of the data | The time since the last dump (hours) |
| Physical backups + **WAL archiving** | A base backup plus a continuous log | Minutes or less |
| **Point-in-Time Recovery (PITR)** | Restore the base backup, then replay WAL/oplog **up to a timestamp** ("just before someone ran `DELETE` without `WHERE` at 14:32") | Seconds to minutes |
| Replicas | Live copies for failover | ~0, but **replicas copy mistakes too**: a bad DELETE replicates instantly, so replicas are NOT backups |
| Cross-region backup copies | Survive a region outage/ransomware | Depends |

Rules: **automate** backups, **encrypt** them, keep copies in another account/region (ransomware), and **regularly test restores**. An untested backup is just a hope. Managed DBs (RDS, Atlas) provide automated snapshots + PITR. Know how to use them **before** the incident.

## 37.18 Types of databases and when to use each

| Type | Examples | Data model | Use for |
|---|---|---|---|
| **Relational (SQL)** | PostgreSQL, MySQL, SQL Server, Oracle | Tables, rows, joins, constraints, ACID | Default choice: transactions, relationships, money, most business apps |
| **Document** | MongoDB, Couchbase, Firestore | JSON-like documents | Flexible/nested data read as a unit: catalogs, profiles, content |
| **Key-value** | Redis, DynamoDB, etcd | key → value | Caching, sessions, counters, high-scale simple lookups |
| **Wide-column** | Cassandra, ScyllaDB, HBase, Bigtable | Rows with dynamic columns, partition + clustering keys | Massive write-heavy time-ordered data: messages, events, IoT |
| **Graph** | Neo4j, Amazon Neptune | Nodes + edges | Relationships as the core query: social graphs, recommendations, fraud rings |
| **Time-series** | TimescaleDB, InfluxDB, Prometheus | Timestamped measurements | Metrics, monitoring, sensor data, stock ticks |
| **Search** | Elasticsearch, OpenSearch, Meilisearch | Inverted index | Full-text search, filters/facets, log search |
| **Columnar / analytical (OLAP)** | ClickHouse, BigQuery, Redshift, Snowflake, DuckDB | Column-oriented storage | Analytics over billions of rows, dashboards |
| **Vector** | pgvector, Pinecone, Weaviate, Qdrant, Milvus | Embedding vectors + similarity search | Semantic search, RAG for AI features, recommendations |

**OLTP vs OLAP:**

| | OLTP (transactions) | OLAP (analytics) |
|---|---|---|
| Queries | Many small reads/writes by key ("get order 123") | Few huge scans/aggregations ("revenue by city per month") |
| Storage | Row-oriented (whole row together) | **Column-oriented** (each column stored together, highly compressed, reads only needed columns) |
| Examples | Postgres, MySQL, MongoDB | ClickHouse, BigQuery, Redshift, Snowflake |
| Rule | Don't run heavy analytics on your production OLTP primary | Feed it via CDC/ETL/ELT pipelines (Kafka → warehouse) |

**Polyglot persistence** (using several kinds) is normal: Postgres for orders/payments, Redis for cache/sessions, Elasticsearch for search, ClickHouse for analytics, S3 for files, and pgvector for AI search. Each copy is kept in sync with events/CDC.

## 37.19 ORMs vs query builders vs raw SQL

| Approach | Node examples | Pros | Cons |
|---|---|---|---|
| **ORM** | Prisma, TypeORM, Sequelize, MikroORM; **Mongoose** (an ODM for MongoDB) | Fast development, models/relations, migrations, type safety (Prisma) | Hides queries (N+1, `SELECT *`), complex queries get awkward, performance surprises |
| **Query builder** | Knex, Kysely, Drizzle | SQL-like control with composability and types (Kysely/Drizzle) | You still need to know SQL well |
| **Raw SQL** | `pg`, `mysql2` | Full power and performance; nothing hidden | More boilerplate; you handle mapping; injection risk if you build strings (always parameterize) |

**Practical stance:** use an ORM/query builder for everyday CRUD, **log and inspect the SQL it generates** (e.g. Prisma query logging, Mongoose `set('debug', true)` in dev), use raw parameterized SQL for complex reports and hot paths, and never let the tool stop you from understanding indexes, transactions and query plans. That's what this whole chapter is about.

## 37.20 Interview follow-ups (databases)

**Q: Write a query for each user's most recent order.** `ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY created_at DESC)` filtered to `rn = 1` (or `DISTINCT ON` in Postgres), with an index on `(user_id, created_at DESC)`.

**Q: WHERE vs HAVING?** WHERE filters rows before grouping. HAVING filters groups after aggregation.

**Q: Why is my table getting bigger even though I delete rows?** MVCC dead tuples. VACUUM marks the space reusable but doesn't shrink the file, and long transactions block cleanup. Check autovacuum and bloat. Partitioning + `DROP` is better for bulk-deleting old data.

**Q: How does a DB guarantee durability?** Write-ahead logging: commit = the WAL record is flushed (fsync) to disk. Data pages are written later, and recovery replays the WAL. Replication with synchronous/majority acknowledgement protects against losing the machine itself.

**Q: Explain how each ACID property is implemented.** Atomicity: WAL/undo + MVCC visibility. Consistency: constraints + transactional application logic. Isolation: MVCC snapshots + locks (predicate locks for SERIALIZABLE). Durability: WAL fsync on commit, group commit, replication.

**Q: Explain 1NF, 2NF and 3NF with an example. When do you denormalize?** Atomic values; no partial dependency on part of a composite key; no transitive dependency. Denormalize deliberately for measured read performance, with a sync strategy.

**Q: Surrogate vs natural keys?** Use a surrogate primary key (stable, meaningless) and enforce natural uniqueness with UNIQUE constraints, because natural keys change and are often PII.

**Q: NOT IN vs NOT EXISTS?** `NOT IN` returns nothing if the subquery contains NULL. `NOT EXISTS` is a correct anti-join and usually performs well.

**Q: Nested loop vs hash join vs merge join?** Nested loop: small outer side + an index on the inner side. Hash join: large equality joins with memory for the hash table. Merge join: both inputs sorted on the join key.

**Q: What does `FOR UPDATE SKIP LOCKED` do and where is it used?** It locks the selected rows and skips rows already locked by others, so many workers can pull different jobs from a table queue without blocking each other.

**Q: B-Tree vs LSM-tree?** B-Tree: in-place updates, predictable fast reads, the classic OLTP engine. LSM: append + compaction, very high write throughput, more read/space amplification. Used in Cassandra/RocksDB.

**Q: Sync vs async replication? Physical vs logical?** Sync waits for replica acks (no data loss, higher latency). Async is faster but can lose recent writes on failover. Physical ships WAL blocks (exact copy). Logical ships row changes (selective, cross-version, feeds CDC).

**Q: Partitioning vs sharding?** Partitioning splits a table into pieces within one database server. Sharding distributes those pieces across multiple servers. Vertical partitioning splits columns/features.

**Q: How do you choose a shard key? What goes wrong with a bad one?** High cardinality, even data and traffic distribution, aligned with the main query pattern, keeps related data together, immutable. A bad key creates hot shards, scatter-gather queries and painful resharding.

**Q: How would you handle a globally unique email in a sharded system?** A separate global uniqueness table/service keyed by normalized email (or a lookup DB), written in the signup flow with a unique constraint, or route users by email hash so uniqueness is shard-local.

**Q: 2PC vs Saga?** 2PC is atomic but blocking and lock-heavy, and needs all participants to support it. Sagas use local transactions + compensations: eventually consistent, available, and they work across microservices and external APIs.

**Q: How would you scale a database that's at 90% CPU?** Follow the ladder: find the top queries (pg_stat_statements), fix indexes/N+1, pool connections, cache, scale vertically, add read replicas, offload async work, partition/archive, split by domain, and shard only as a last resort.

**Q: What are RPO and RTO? Are replicas backups?** RPO = acceptable data loss, RTO = acceptable downtime. Replicas are not backups: they replicate mistakes and deletions immediately. You need PITR-capable backups, tested restores and off-site copies.

**Q: OLTP vs OLAP? Why not run analytics on the main DB?** OLTP handles many small transactional operations on row stores. OLAP handles big scans and aggregations on columnar stores. Heavy analytics on the primary steals CPU/IO and hurts user-facing latency, so stream the data to a warehouse.

**Q: When would you pick MongoDB vs PostgreSQL?** Postgres for relational data, strong integrity, complex queries and transactions (money). MongoDB for document-shaped data read as a unit, flexible schemas, and built-in horizontal sharding. Many systems use both. The deciding factor is data shape and access patterns, not hype.

\newpage

# 38. Networking & Linux Fundamentals for Backend Engineers

## 38.1 "What happens when you type a URL and press Enter?" (the backend version)

```
1. URL parsing        https://api.myshop.in/v1/products?q=phone
2. DNS resolution     browser cache -> OS cache -> resolver (ISP / 1.1.1.1 / 8.8.8.8)
                      -> root -> .in TLD -> myshop.in authoritative NS -> A/AAAA record
                      (often a CDN/LB IP; a TTL controls how long it's cached)
3. TCP handshake      SYN -> SYN-ACK -> ACK                         (1 round trip)
4. TLS 1.3 handshake  ClientHello (+key share) -> ServerHello, certificate, Finished
                      the client verifies the cert chain + hostname   (1 round trip; 0-RTT on resumption)
5. HTTP request       GET /v1/products?q=phone, Host header, cookies/Authorization
                      HTTP/2: multiplexed streams over this one connection
6. Edge               CDN (cache? WAF? rate limit?) -> Load balancer (TLS termination)
7. Your app           reverse proxy -> Node -> middleware -> handler -> Redis/DB -> response
8. Response           status, headers (Cache-Control, Set-Cookie), body (gzip/br compressed)
9. Connection reuse   keep-alive: the next requests skip steps 3-4
```

**Latency numbers worth memorizing (orders of magnitude):**

| Operation | Time |
|---|---|
| L1 cache reference | ~1 ns |
| Main memory reference | ~100 ns |
| Redis GET (same data center) | ~0.2 to 1 ms |
| SSD random read | ~0.1 ms |
| Simple indexed DB query | ~1 to 5 ms |
| Round trip within an AWS region (between AZs) | ~1 to 2 ms |
| Mumbai ↔ Singapore round trip | ~60 to 70 ms |
| Mumbai ↔ US East round trip | ~200 ms+ |
| TCP + TLS setup to a far region | 2 to 3 round trips = 400 to 600 ms |

Takeaways: avoid chatty cross-region calls, reuse connections, put servers near users (ap-south-1 Mumbai for Indian users), and cache.

## 38.2 TCP vs UDP; HTTP/1.1 vs 2 vs 3

- **TCP**: reliable, ordered, connection-based (HTTP/1.1, HTTP/2, databases). **UDP**: no guarantees, low latency (DNS, video calls, gaming, QUIC).
- **HTTP/1.1**: one request at a time per connection (browsers open ~6 connections per host). Head-of-line blocking.
- **HTTP/2**: multiplexing many streams over one TCP connection, header compression. TCP-level head-of-line blocking remains (one lost packet stalls all streams).
- **HTTP/3**: runs over **QUIC (UDP)**. Streams are independent, the handshake is faster, and connections migrate (Wi-Fi ↔ mobile data), which is great for Indian mobile networks.

Usually the CDN/LB speaks HTTP/2 or 3 to clients and HTTP/1.1 keep-alive to your Node app.

## 38.3 TLS essentials

- Certificates prove that a server owns a domain (signed by a CA: Let's Encrypt, DigiCert, ACM). The client checks the chain, expiry and hostname.
- **TLS termination** usually happens at the LB. Traffic inside the VPC may be plain HTTP or re-encrypted (zero-trust networks encrypt everything).
- **mTLS** (mutual TLS): the client also presents a certificate. Used for service-to-service auth (service meshes like Istio/Linkerd) and for bank/partner integrations (common in Indian fintech integrations).
- Certificate expiry is a classic outage cause. Automate renewal (certbot, ACM) and monitor expiry.

## 38.4 The Linux debugging toolkit

```bash
# --- Is the process alive, and what is it using? ---
ps aux | grep node                 # processes
top / htop                         # CPU, memory, load average (per core!)
free -m                            # memory
df -h                              # disk full? (a classic: logs filled the disk)
du -sh /var/log/* | sort -h        # what's using the space

# --- Network ---
ss -tlnp                           # which ports are listening, by which process
ss -tanp | grep :5432 | wc -l      # how many connections to Postgres? (pool leak?)
curl -v https://api.myshop.in/health        # full request/response with TLS details
curl -w "dns:%{time_namelookup} connect:%{time_connect} tls:%{time_appconnect} ttfb:%{time_starttransfer} total:%{time_total}\n" -o /dev/null -s https://api.myshop.in/v1/products
dig api.myshop.in +short           # DNS resolution
nc -zv db.internal 5432            # can I reach this port? (security group/firewall check)
traceroute / mtr api.myshop.in     # where packets are delayed or dropped

# --- Files & logs ---
lsof -p <pid> | wc -l              # open file descriptors (FD leak? "EMFILE: too many open files")
ulimit -n                          # FD limit
tail -f /var/log/app.log | jq .    # follow JSON logs, pretty-printed
journalctl -u myapp -f             # systemd service logs
grep -c "ECONNRESET" app.log       # quick counts

# --- Containers ---
docker stats; docker logs -f <c>; kubectl logs -f <pod>; kubectl describe pod <pod>
kubectl top pods                   # CPU/memory per pod
```

The `curl -w` timing line tells you immediately whether slowness is DNS, connection, TLS or server processing (TTFB): a 30-second diagnosis that impresses in interviews.

## 38.5 Cloud basics (AWS vocabulary most Indian companies use)

| Need | AWS service | Notes |
|---|---|---|
| Compute | EC2, ECS/Fargate, EKS, Lambda | Containers on ECS/EKS are common at scale |
| Load balancing | ALB (L7), NLB (L4) | Health checks, TLS via ACM |
| Databases | RDS/Aurora (Postgres/MySQL), DocumentDB/Atlas (Mongo), DynamoDB | Multi-AZ for HA |
| Cache | ElastiCache (Redis/Valkey) | |
| Queues/streams | SQS, SNS, MSK (Kafka), Kinesis, EventBridge | |
| Storage/CDN | S3, CloudFront | Presigned URLs, private buckets |
| Networking | VPC, subnets (public/private), security groups, NAT gateway | DBs in private subnets |
| Security | IAM (roles, least privilege), KMS, Secrets Manager, WAF, Shield, GuardDuty | Never use root keys |
| Observability | CloudWatch, X-Ray | Or Grafana/Datadog |

**Cost awareness** (it separates mature engineers): NAT gateway data charges, cross-AZ traffic, over-provisioned RDS, unbounded log ingestion, forgotten resources. Tag resources and set **billing alerts**, even on personal accounts.

## 38.6 Interview follow-ups

**Q: An API is slow only for some users in another region. How do you investigate?** Compare `curl -w` timings (DNS/connect/TLS/TTFB), check CDN coverage and the region's latency, check whether TTFB is the server (traces) or the network (RTT), and consider a CDN, edge caching or a regional deployment.

**Q: "Too many open files": what does it mean?** The process hit its file descriptor limit (sockets count as FDs). Usually a connection/file leak, or a too-low `ulimit -n`. Check with `lsof`/`ss` and fix the leak.

**Q: Why is HTTP/3 good for mobile users?** QUIC over UDP avoids TCP head-of-line blocking, has faster handshakes, and supports connection migration across network changes.

\newpage
