# Part B: The 12 Core Topics

# 4. Indexes: why one query takes 2 ms and another 2 s

## 4.1 The problem

Your `orders` collection has 5 million documents. This query:

```js
Order.find({ userId: '64f...', status: 'paid' }).sort({ createdAt: -1 }).limit(20);
```

takes **2.3 seconds**. Your API times out under load and the DB CPU sits at 100%. You add **one index** and it drops to **3 ms**. That is the most common performance fix in the real world.

## 4.2 Core idea: the book index

Without an index, finding "Transactions" in a 1000-page book means reading **every page**. That is a **full table scan** (in Mongo: `COLLSCAN`). With the index at the back of the book, you jump straight to the page number.

A database index is a **separate, sorted data structure** that stores `(column value -> location of row)`. Because it's sorted, the DB can binary-search it.

## 4.3 How it works inside: the B-Tree

Both PostgreSQL and MongoDB use **B-Trees** (B+Tree variants) for default indexes.

```
                       [ 50 | 100 ]                 <- root node
                /           |            \
        [10|20|30]     [60|70|80]     [120|150|200]  <- internal nodes
         /  |  \  \      ...              ...
       leaf pages:  (10 -> row ptr) (11 -> row ptr) ... sorted, linked
```

- It is **balanced**: every lookup takes the same few steps. Even 100 million rows need only about 3 to 4 levels, so a lookup takes **O(log n)** steps.
- Leaves are **sorted and linked**, so **range queries** (`createdAt > X`) and **sorting** are cheap. The DB walks the leaves in order.

**Cost of an index:**

1. **Extra storage.** Indexes can be bigger than the data.
2. **Slower writes.** Every INSERT/UPDATE/DELETE must also update every index on that table. A table with 15 indexes has slow inserts.
3. **RAM.** Indexes are fast when they fit in memory (Mongo's WiredTiger cache, Postgres shared_buffers).

So the rule is: **index for your queries, not for your columns.**

## 4.4 Types of indexes

| Type | Example | Use |
|---|---|---|
| Single field | `{ email: 1 }` | Lookup by one field |
| **Compound** | `{ userId: 1, status: 1, createdAt: -1 }` | Multi-field filter + sort |
| Unique | `{ email: 1 }, { unique: true }` | Enforce no duplicates (also a correctness tool!) |
| Partial | index only where `status = 'active'` | Smaller, faster index |
| TTL (Mongo) | `{ createdAt: 1 }, { expireAfterSeconds: 3600 }` | Auto-delete old docs (sessions, OTPs) |
| Text / Full-text | `{ title: 'text' }` | Basic search (real search usually uses Elasticsearch/OpenSearch) |
| Hash | `{ userId: 'hashed' }` | Equality only; used for sharding |
| Geospatial | `{ location: '2dsphere' }` | "Restaurants near me" (Swiggy/Zomato style) |
| Multikey (Mongo) | index on an array field | Automatically created when the field is an array |
| GIN (Postgres) | JSONB, arrays, full-text | Searching inside JSON |

## 4.5 Compound indexes and the ESR rule (most asked!)

A compound index `{ a: 1, b: 1, c: 1 }` is sorted by `a`, then by `b` within the same `a`, and so on, like a phone book sorted by (last name, first name).

**Leftmost prefix rule**: this index can serve queries on `a`, on `a + b`, and on `a + b + c`. It **cannot** efficiently serve a query only on `b` or only on `c`, just like a phone book can't find everyone named "Rahul" quickly.

**ESR rule** (MongoDB's official guideline, and it applies to SQL too). Order the fields in a compound index as:

1. **E**quality fields first (`userId = X`, `status = 'paid'`)
2. **S**ort fields next (`createdAt DESC`)
3. **R**ange fields last (`amount > 500`, `createdAt > date`)

```js
// Query: orders of a user with status paid, newest first, amount > 500
Order.find({ userId, status: 'paid', amount: { $gt: 500 } }).sort({ createdAt: -1 });

// Best index by ESR:
orderSchema.index({ userId: 1, status: 1, createdAt: -1, amount: 1 });
//                   E           E          S               R
```

Why does the range go last? If the range is in the middle, the index entries matching the range are not sorted by `createdAt`. The DB must then do an **in-memory sort** (`SORT` stage in Mongo), which is slow and has memory limits.

## 4.6 Reading the query plan (EXPLAIN): the real skill

Seniors don't guess. They **measure**.

**MongoDB:**

```js
const plan = await Order.find({ userId, status: 'paid' })
  .sort({ createdAt: -1 })
  .limit(20)
  .explain('executionStats');

console.log(plan.queryPlanner.winningPlan);   // IXSCAN good, COLLSCAN bad
console.log(plan.executionStats.totalDocsExamined); // docs read
console.log(plan.executionStats.nReturned);         // docs returned
console.log(plan.executionStats.executionTimeMillis);
```

The golden ratio: **docsExamined / nReturned ≈ 1**. If you return 20 docs but examined 4,000,000, your index is missing or wrong.

**PostgreSQL:**

```sql
EXPLAIN ANALYZE
SELECT * FROM orders
WHERE user_id = 42 AND status = 'paid'
ORDER BY created_at DESC LIMIT 20;

-- BAD:  Seq Scan on orders  (actual time=0.03..2100.5 rows=20)
-- GOOD: Index Scan using idx_orders_user_status_created on orders (actual time=0.02..0.09)
```

Words to know: `Seq Scan` (full scan), `Index Scan`, `Index Only Scan` (answered entirely from the index, best), `Bitmap Heap Scan` (combines indexes), `Sort` (in-memory sort, often a sign of a missing index).

## 4.7 Covered queries / Index-only scans

If the index contains **every field the query needs**, the DB never touches the main table.

```js
// Index: { email: 1, name: 1 }
// Query only needs email and name -> covered, never reads the document
User.find({ email: 'a@b.com' }, { name: 1, email: 1, _id: 0 });
```

In Postgres you can add extra columns with `INCLUDE`:
`CREATE INDEX ON orders (user_id, created_at) INCLUDE (status, amount);`

## 4.8 Defining indexes in Mongoose (with production cautions)

```js
const orderSchema = new mongoose.Schema({
  userId:    { type: mongoose.Schema.Types.ObjectId, ref: 'User', required: true },
  status:    { type: String, enum: ['pending', 'paid', 'failed', 'refunded'] },
  amount:    { type: Number, required: true },   // store paise (integer), not rupees float!
  createdAt: { type: Date, default: Date.now },
});

// Compound index for "my orders" page (ESR)
orderSchema.index({ userId: 1, status: 1, createdAt: -1 });

// Partial index: we only ever look up PENDING orders by createdAt (for cleanup jobs)
orderSchema.index(
  { createdAt: 1 },
  { partialFilterExpression: { status: 'pending' } }
);

// Mongoose auto-creates indexes on app start (autoIndex). On huge collections,
// building an index can be heavy. In production, turn it off and create
// indexes via migrations / scripts at a controlled time:
mongoose.set('autoIndex', process.env.NODE_ENV !== 'production');
```

In Postgres, always use `CREATE INDEX CONCURRENTLY` on live tables. A plain `CREATE INDEX` **locks writes** to the table for the whole build, which can be minutes. That is an outage.

## 4.9 When indexes DON'T help (gotchas)

1. **Low selectivity**: an index on `gender` or `isActive` (2 values) barely helps. The DB may ignore it.
2. **Functions on the column**: `WHERE LOWER(email) = 'x'` can't use an index on `email`. Store emails lowercase, or create an expression index `CREATE INDEX ON users (LOWER(email))`.
3. **Leading wildcard**: `LIKE '%kumar'` or the regex `/kumar/` can't use a B-Tree. `/^kumar/` (prefix) can.
4. **Type mismatch**: comparing a string column to a number may skip the index.
5. **`$ne`, `$nin`, `NOT IN`** are generally not selective.
6. **Too many indexes**: write-heavy tables (logs, events) suffer.
7. **Wrong order in a compound index**: see ESR.

## 4.10 Best practices

- Look at your **actual slow queries**: Mongo profiler (`db.setProfilingLevel(1, { slowms: 100 })`), Atlas Performance Advisor, Postgres `pg_stat_statements`.
- Every query in a hot path should use an index. Check with `explain`.
- Use **unique indexes** for business rules (one account per email, one payment per order). They protect you even when your app code has race conditions (Chapter 17).
- Remove unused indexes (`$indexStats` in Mongo, `pg_stat_user_indexes` in Postgres).
- Paginate with indexed fields (Chapter 12).

## 4.11 Security angle: indexes, search and query-shape attacks

**1. Slow queries as a DoS weapon.** If users can filter or sort on any field (`?sort=description`), an attacker picks unindexed fields to force full collection scans and in-memory sorts, over and over, until the DB CPU hits 100%.

```js
// ✅ Whitelist filterable/sortable fields (each backed by an index) + a server-side time cap
const SORTABLE = { newest: { createdAt: -1, _id: -1 }, price_asc: { pricePaise: 1, _id: 1 } };
const sort = SORTABLE[req.validatedQuery.sort] ?? SORTABLE.newest;
const items = await Product.find(filter).sort(sort).limit(limit).maxTimeMS(2000).lean();
```

**2. Regex injection in search.** `Product.find({ name: { $regex: req.query.q } })` lets users send `.*.*.*.*.*!` patterns (ReDoS inside MongoDB) or match everything. Escape user input, anchor to a prefix when possible, and limit its length:

```js
const escapeRegex = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const q = z.string().trim().min(2).max(50).parse(req.query.q);
Product.find({ nameLower: { $regex: '^' + escapeRegex(q.toLowerCase()) } }); // prefix = can use an index
// Real full-text search: Atlas Search / Elasticsearch / Postgres tsvector, not unbounded regex
```

**3. Unique indexes are security controls.** "One account per email", "one coupon redemption per user", "one payment per order". Enforce these at the DB level so race-condition attacks (Chapter 17) can't create duplicates. Also **normalize before storing**: `Admin@Site.com` vs `admin@site.com` vs Unicode look-alikes can create two "same" accounts. Lowercase and trim emails, and apply Unicode normalization (`str.normalize('NFKC')`) to usernames.

**4. Indexing sensitive data.** If you encrypt fields like phone/PAN (Chapter 35), you can't index the ciphertext for lookups. Use a **blind index** (an HMAC of the normalized value) instead.

## 4.12 Interview follow-ups

**Q: Why not index every column?** Writes get slower, storage and RAM grow, and the planner gets more choices. Each index has a cost on every write.

**Q: What is a clustered index?** The table's rows are physically stored in the index order. MySQL InnoDB clusters by primary key. Postgres tables are heaps (not clustered by default). MongoDB has optional clustered collections.

**Q: Why is a UUIDv4 primary key bad for write performance?** Random values insert at random places in the B-Tree, which causes page splits and poor cache locality. Time-ordered IDs (auto-increment, UUIDv7, ULID, Mongo ObjectId) append at the "right edge".

**Q: The query uses an index but is still slow, why?** Possible reasons: low selectivity, examining many keys (bad compound order), in-memory sort, fetching huge documents, the index not fitting in RAM, lock contention, or the network transferring too much data. Look at `explain`.

**Q: B-Tree vs Hash index?** Hash indexes give O(1) equality but no range or sort. B-Trees support equality, range, prefix and sort, which is why they're the default.

\newpage

# 5. Transactions & Isolation: avoid double payments

## 5.1 The problem

A wallet transfer: deduct ₹500 from A and add ₹500 to B.

```js
await Wallet.updateOne({ userId: A }, { $inc: { balance: -500 } });
// 💥 server crashes here (deploy, OOM, network)
await Wallet.updateOne({ userId: B }, { $inc: { balance: 500 } });
```

₹500 vanished. Or two requests read balance = 500 at the same time, both pass the "enough balance?" check, and both deduct. The balance becomes **-500**. That is a **double spend**.

## 5.2 ACID in simple words

| Letter | Meaning | Simple version |
|---|---|---|
| **A**tomicity | All or nothing | Both updates happen, or neither does |
| **C**onsistency | Rules hold before and after | Constraints (balance ≥ 0, FK, unique) are never broken |
| **I**solation | Concurrent transactions don't mess each other up | Each transaction behaves *as if* it's alone (to some degree) |
| **D**urability | Committed = saved | Survives a crash (written to the WAL/journal on disk) |

## 5.3 Transactions in PostgreSQL with `pg`

```js
// lib/db.js : a POOL (Chapter 7), not a single client
const { Pool } = require('pg');
const pool = new Pool({ connectionString: process.env.DATABASE_URL, max: 10 });

// Reusable helper: runs `work` inside a transaction on ONE connection
async function withTransaction(work) {
  const client = await pool.connect();   // borrow a connection from the pool
  try {
    await client.query('BEGIN');
    const result = await work(client);   // all queries MUST use this same client
    await client.query('COMMIT');
    return result;
  } catch (err) {
    await client.query('ROLLBACK');      // undo everything
    throw err;
  } finally {
    client.release();                     // ALWAYS return it to the pool
  }
}
module.exports = { pool, withTransaction };
```

```js
// services/wallet.service.js
const { withTransaction } = require('../lib/db');
const AppError = require('../utils/AppError');

async function transfer(fromId, toId, amountPaise) {
  return withTransaction(async (client) => {
    // Lock BOTH rows in a FIXED ORDER (smallest id first) to avoid deadlocks
    const [first, second] = fromId < toId ? [fromId, toId] : [toId, fromId];
    await client.query(
      'SELECT id FROM wallets WHERE user_id IN ($1, $2) ORDER BY user_id FOR UPDATE',
      [first, second]
    );
    // FOR UPDATE = "I'm going to change these rows; other transactions
    // trying to lock them must WAIT until I commit/rollback."

    // Conditional update: deduct only if enough balance.
    // Doing the check INSIDE the UPDATE makes it atomic.
    const debit = await client.query(
      `UPDATE wallets SET balance = balance - $1
       WHERE user_id = $2 AND balance >= $1
       RETURNING balance`,
      [amountPaise, fromId]
    );
    if (debit.rowCount === 0) throw new AppError(422, 'INSUFFICIENT_BALANCE', 'Not enough balance');

    await client.query('UPDATE wallets SET balance = balance + $1 WHERE user_id = $2', [amountPaise, toId]);

    // Ledger entries: real fintech never just changes a balance number.
    // Every movement is recorded (double-entry bookkeeping).
    await client.query(
      `INSERT INTO ledger (from_user, to_user, amount, created_at) VALUES ($1, $2, $3, now())`,
      [fromId, toId, amountPaise]
    );
    return { newBalance: debit.rows[0].balance };
  });
}
```

Also add a DB-level safety net: `ALTER TABLE wallets ADD CONSTRAINT balance_non_negative CHECK (balance >= 0);`

## 5.4 Transactions in MongoDB with Mongoose

MongoDB supports multi-document ACID transactions (since 4.0), but **only on a replica set or sharded cluster**. A standalone `mongod` won't work. Locally, run a single-node replica set.

```js
const mongoose = require('mongoose');

async function transfer(fromId, toId, amount) {
  const session = await mongoose.startSession();
  try {
    // withTransaction auto-RETRIES on transient errors (e.g. write conflicts)
    // and commits for you. That means the callback may run MORE THAN ONCE,
    // so it must not do non-DB side effects (like sending emails) inside.
    await session.withTransaction(async () => {
      const debit = await Wallet.updateOne(
        { userId: fromId, balance: { $gte: amount } },   // condition inside the write
        { $inc: { balance: -amount } },
        { session }                                      // pass the session to EVERY op!
      );
      if (debit.modifiedCount === 0) throw new AppError(422, 'INSUFFICIENT_BALANCE', 'Not enough balance');

      await Wallet.updateOne({ userId: toId }, { $inc: { balance: amount } }, { session });
      await Ledger.create([{ from: fromId, to: toId, amount }], { session }); // create() needs an array with session
    }, {
      readConcern: { level: 'snapshot' },
      writeConcern: { w: 'majority' },   // durable on a majority of replicas
    });
  } finally {
    await session.endSession();
  }
}
```

**Important Mongo insight**: a **single-document** update is already atomic. If you design your schema so one operation touches one document (e.g. embed order items in the order), you often don't need a transaction at all. Use `$inc` with a condition. This is faster.

```js
// Atomic stock decrement without a transaction, and no overselling:
const res = await Product.updateOne(
  { _id: productId, stock: { $gte: qty } },  // only if enough stock
  { $inc: { stock: -qty } }
);
if (res.modifiedCount === 0) throw new AppError(409, 'OUT_OF_STOCK', 'Out of stock');
```

## 5.5 Isolation: the heart of the follow-up questions

When transactions run **at the same time**, weird things can happen. These are the **read phenomena**:

| Anomaly | What happens | Example |
|---|---|---|
| **Dirty read** | You read data another transaction hasn't committed (and it might roll back) | You see balance 0 that never actually happened |
| **Non-repeatable read** | You read the same row twice and get different values | Price was ₹100, re-read shows ₹120 in the same transaction |
| **Phantom read** | You re-run a query and **new rows** appear | "Count bookings for seat 5" returns 0, then 1 |
| **Lost update** | Two transactions read-modify-write; one overwrites the other | Both read stock=10, both write 9. One sale is lost |
| **Write skew** | Two transactions read the same data, each updates *different* rows, and together they break a rule | Two doctors both go off-call because each saw "the other is on call" |

**Isolation levels (SQL standard):**

| Level | Dirty read | Non-repeatable | Phantom | Notes |
|---|---|---|---|---|
| Read Uncommitted | possible | possible | possible | Postgres treats it as Read Committed |
| **Read Committed** | ✗ | possible | possible | **Postgres default** |
| **Repeatable Read** | ✗ | ✗ | possible (standard) / ✗ in Postgres | **MySQL InnoDB default** |
| **Serializable** | ✗ | ✗ | ✗ | Behaves like transactions ran one by one. May abort with serialization errors |

How do databases implement this? With **MVCC (Multi-Version Concurrency Control)**. Each row has versions. Readers see a **snapshot** and don't block writers, and writers don't block readers. In Read Committed, each *statement* gets a fresh snapshot. In Repeatable Read, the whole *transaction* uses one snapshot.

### The lost update problem, shown

```
Time  Txn A (Read Committed)            Txn B
 1    SELECT stock -> 10
 2                                        SELECT stock -> 10
 3    UPDATE stock = 9  (10 - 1 in JS)
 4    COMMIT
 5                                        UPDATE stock = 9   <- should be 8!
 6                                        COMMIT
```

The bug is computing the new value **in JavaScript** from a stale read. Fixes, from most to least preferred for simple cases:

1. **Atomic update in the DB**: `UPDATE products SET stock = stock - 1 WHERE id=$1 AND stock >= 1`. In Mongo: `$inc` with a condition.
2. **Pessimistic lock**: `SELECT ... FOR UPDATE` and then update. Others wait.
3. **Optimistic lock**: a version column. `UPDATE ... SET stock=9, version=version+1 WHERE id=$1 AND version=$2`. If 0 rows were updated, someone else changed it, so retry. (Mongoose has `optimisticConcurrency: true`.)
4. **Higher isolation**: Repeatable Read / Serializable, and **retry** on serialization failure (Postgres error code `40001`).

### Setting isolation in Postgres

```js
await client.query('BEGIN ISOLATION LEVEL SERIALIZABLE');
// ... queries ...
// If Postgres detects a conflict it throws error code '40001'
// (serialization_failure). The CORRECT handling is to RETRY the whole transaction.
```

```js
// Same as withTransaction from 5.3, but lets you choose the isolation level
async function withTransactionIso(level, work) {
  const client = await pool.connect();
  try {
    await client.query(`BEGIN ISOLATION LEVEL ${level}`); // level comes from OUR code, never from user input
    const result = await work(client);
    await client.query('COMMIT');
    return result;
  } catch (err) {
    await client.query('ROLLBACK');
    throw err;
  } finally {
    client.release();
  }
}

async function withSerializableRetry(work, maxRetries = 3) {
  for (let attempt = 1; ; attempt++) {
    try {
      return await withTransactionIso('SERIALIZABLE', work);
    } catch (err) {
      const retryable = err.code === '40001' || err.code === '40P01'; // serialization / deadlock
      if (!retryable || attempt >= maxRetries) throw err;
      await new Promise(r => setTimeout(r, 20 * attempt + Math.random() * 30)); // small jittered wait
    }
  }
}
```

## 5.6 Deadlocks

```
Txn A locks row 1, wants row 2
Txn B locks row 2, wants row 1   -> both wait forever -> DB kills one (error 40P01)
```

Prevention: **always lock in the same order** (we sorted the user ids in the transfer example), keep transactions **short**, and retry on deadlock errors.

## 5.7 Transaction best practices (the real-world list)

1. **Keep transactions short.** Never call an external API (payment gateway, email) **inside** a DB transaction. It holds locks and a pool connection for seconds. Under load the whole app stalls.
2. **Store money as integers** (paise), or as `NUMERIC/DECIMAL` in SQL. Never as floats: `0.1 + 0.2 !== 0.3`.
3. Put **conditions inside the write** (`WHERE balance >= x`) rather than "read, check in JS, then write".
4. Use **DB constraints** (`UNIQUE`, `CHECK`, `FOREIGN KEY`) as the last line of defence.
5. Be ready to **retry** on serialization failures and deadlocks.
6. Use a **ledger** (append-only records of every movement) for money. Never just mutate balances.

## 5.8 What about operations across services? (Saga & Outbox)

You can't have a DB transaction across *Order Service DB* + *Payment Gateway* + *Inventory Service*. Real systems use:

**Saga pattern**: a sequence of local transactions. If a step fails, run **compensating actions**.

```
1. Order created (PENDING)
2. Reserve inventory        --fail--> cancel order
3. Charge payment           --fail--> release inventory, cancel order
4. Mark order CONFIRMED
```

**Transactional Outbox pattern** (very common follow-up). Problem: you save an order to the DB and then publish an `OrderCreated` event to Kafka. If the app crashes between the two, the DB has the order but no event was sent. Or the event was sent and the DB commit failed.

Solution: in the **same DB transaction**, insert the order **and** a row in an `outbox` table. A separate relay process reads the outbox and publishes to Kafka, then marks the row as sent. Delivery becomes **at-least-once**, so consumers must be idempotent (Chapter 6).

```js
await withTransaction(async (client) => {
  const { rows } = await client.query(
    'INSERT INTO orders (user_id, amount, status) VALUES ($1,$2,$3) RETURNING id',
    [userId, amount, 'PENDING']
  );
  await client.query(
    'INSERT INTO outbox (topic, payload) VALUES ($1, $2)',
    ['order.created', JSON.stringify({ orderId: rows[0].id, userId, amount })]
  );
});
// A relay worker polls: SELECT * FROM outbox WHERE sent_at IS NULL
//   ORDER BY id LIMIT 100 FOR UPDATE SKIP LOCKED
// publishes each to Kafka, then sets sent_at = now().
```

## 5.9 Security angle: race-condition exploits and money bugs

**1. Limit-overrun attacks.** Security researchers (and bug bounty hunters) send **20 to 100 identical requests in the same millisecond** (Burp Suite's Turbo Intruder "single-packet attack"). Any check-then-act code (gift card redemption, wallet withdrawal, referral bonus, "free trial once", OTP attempt counters) gets bypassed. This has paid real bounties at large companies.

Defence = everything in this chapter: **atomic conditional updates, row locks, unique constraints, serializable transactions**, plus a concurrency test (Chapter 25) that fires parallel requests.

**2. Negative and absurd amounts.** `POST /transfer { "amount": -50000 }`. If the server only checks `balance >= amount`, a negative transfer **adds** money to the attacker and removes it from the victim.

```js
const transferSchema = z.object({
  toUserId: z.string().length(24),
  amountPaise: z.number().int().positive().max(10_000_000),   // ₹1,00,000 cap per transfer
}).strict();
if (toUserId === req.user.id) throw new AppError(422, 'SELF_TRANSFER', 'Cannot transfer to yourself');
```

```sql
-- DB-level guards: even buggy code can't break these
ALTER TABLE wallets ADD CONSTRAINT balance_non_negative CHECK (balance >= 0);
ALTER TABLE ledger  ADD CONSTRAINT amount_positive CHECK (amount > 0);
```

**3. Floating-point rounding abuse.** With floats, attackers make many tiny transactions where rounding works in their favour ("salami attacks"). Use integer paise or `NUMERIC`, and define the rounding rules explicitly.

**4. Never trust the client for money.** Prices, totals, discounts and currency come from the **server's** DB, never from the request body (Chapter 35).

## 5.10 Interview follow-ups

**Q: How do you prevent double payment?** Use a combination of: (1) an **idempotency key** so retries return the first result, (2) a **unique constraint** on `(order_id)` in the payments table, (3) the order status transition done atomically, e.g. `UPDATE orders SET status='PAID' WHERE id=$1 AND status='PENDING'`, and (4) checking the payment gateway's status before retrying a charge.

**Q: What's the default isolation level of Postgres and MySQL?** Postgres: Read Committed. MySQL InnoDB: Repeatable Read.

**Q: Optimistic vs pessimistic locking, when to use which?** Use optimistic when conflicts are rare (profile edits). There's no waiting, just retry on conflict. Use pessimistic when conflicts are frequent or costly (seat booking, wallet debit). Lock and make others wait.

**Q: Does MongoDB support transactions?** Yes, multi-document ACID since 4.0 (replica sets) and 4.2 (sharded). There's a performance cost and a 60-second default lifetime, so prefer single-document atomic designs when possible.

**Q: What is write skew, and which level prevents it?** Two transactions read overlapping data and update different rows, which together violates an invariant. Only **Serializable** prevents it in general (or explicit locking with `FOR UPDATE` on the rows you read).

\newpage
