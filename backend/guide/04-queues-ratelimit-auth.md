# 9. Message Queues: Kafka / SQS / BullMQ for async work

## 9.1 The problem

When a user places an order, your API:

1. Saves the order (50 ms)
2. Sends a confirmation email (800 ms, sometimes the email provider is slow or down)
3. Generates a PDF invoice (1.5 s CPU)
4. Notifies the warehouse service (300 ms)
5. Updates analytics (200 ms)

Doing everything **synchronously** means the user waits **~3 seconds**, and if the email provider is down, **the order API fails**, even though the order itself was fine. During a Diwali sale with 50× traffic, everything collapses together.

## 9.2 Core idea: the restaurant order slip

The waiter (API) doesn't cook. They write a slip (**message**), put it on the counter (**queue**), and immediately return to take the next order. Cooks (**workers/consumers**) pick up slips at their own pace.

```
              produce (fast)                     consume (at own pace)
 API ──────> [ msg | msg | msg | msg ] ──────> Worker 1 (email)
 "order        QUEUE / TOPIC                ──> Worker 2 (email)
  placed"      (durable, buffered)          ──> Worker 3 (pdf)
   │
   └─ responds 201 to the user in ~60ms
```

**Benefits:**

- **Lower latency**: the user gets a response right away.
- **Decoupling**: the API doesn't care whether the email service is up. Messages wait in the queue.
- **Load levelling**: a spike of 10,000 orders/min becomes a steady stream workers can handle.
- **Retries**: failed jobs are retried automatically.
- **Scalability**: add more workers when the queue grows.

## 9.3 Queue vs Pub/Sub vs Log (important distinction)

| Model | Behaviour | Examples |
|---|---|---|
| **Work queue** (point-to-point) | Each message is processed by **one** worker; deleted after ack | AWS SQS, RabbitMQ queues, BullMQ |
| **Pub/Sub** | Each message is delivered to **every subscriber** | AWS SNS, Redis Pub/Sub, Google Pub/Sub |
| **Distributed log** (streaming) | Messages are **stored for days**; each **consumer group** reads at its own offset; can **replay** | Apache Kafka, AWS Kinesis, Redis Streams |

**Kafka mental model:**

```
Topic "order.created" with 3 partitions (ordered logs):

 Partition 0: [m0][m3][m6][m9] ...
 Partition 1: [m1][m4][m7] ...
 Partition 2: [m2][m5][m8] ...
                  ↑ each consumer group keeps its own "offset" (bookmark)

 Consumer group "email-service":     C1 <- P0, C2 <- P1, C3 <- P2
 Consumer group "analytics-service": A1 <- P0,P1,P2   (independently reads ALL messages)
```

- A message's **key** (e.g. `orderId`) decides its partition, so all events of one order go to the same partition, **in order**.
- Ordering is guaranteed **only within a partition**, not across a topic.
- Max parallel consumers in a group = number of partitions.

**When to choose what:**

- **BullMQ (Redis)**: background jobs in a Node monolith (emails, PDFs, image resize), with delays, retries, cron, priorities. The most practical for MERN devs.
- **SQS**: simple, managed, practically unlimited scale on AWS; no servers to run.
- **RabbitMQ**: flexible routing (exchanges), traditional enterprise messaging.
- **Kafka**: high-throughput event streaming between many microservices, event sourcing, analytics pipelines, replay. Used by Swiggy, Flipkart, Uber, LinkedIn.

## 9.4 Delivery guarantees (the most asked follow-up)

| Guarantee | Meaning | How it happens |
|---|---|---|
| At-most-once | May be lost, never duplicated | Ack before processing |
| **At-least-once** | Never lost, **may be duplicated** | Ack *after* processing; a crash before ack causes redelivery |
| Exactly-once | Each processed once | Very hard; Kafka has it *within Kafka* (transactions); end-to-end you emulate it with idempotency |

Most real systems use **at-least-once + idempotent consumers**. So your consumer **must** handle the same message twice without double effects (Chapter 6).

## 9.5 BullMQ: complete example

```js
// lib/queues.js
const { Queue } = require('bullmq');
const IORedis = require('ioredis');

// BullMQ requires maxRetriesPerRequest: null on its connection
const connection = new IORedis(process.env.REDIS_URL, { maxRetriesPerRequest: null });

const emailQueue = new Queue('emails', {
  connection,
  defaultJobOptions: {
    attempts: 5,                                   // retry up to 5 times
    backoff: { type: 'exponential', delay: 2000 }, // 2s, 4s, 8s, 16s...
    removeOnComplete: { age: 3600, count: 1000 },  // don't fill Redis with old jobs
    removeOnFail: { age: 7 * 24 * 3600 },          // keep failures 7 days to debug
  },
});

module.exports = { emailQueue, connection };
```

```js
// services/order.service.js (PRODUCER)
const { emailQueue } = require('../lib/queues');

async function createOrder(userId, input) {
  const order = await Order.create({ userId, ...input, status: 'PENDING' });

  // Enqueue and return immediately. jobId = dedup key -> adding the same
  // jobId twice is ignored by BullMQ (idempotent enqueue!)
  await emailQueue.add(
    'order-confirmation',
    { orderId: order._id.toString(), userId },   // send IDs, not whole objects
    { jobId: `order-confirmation:${order._id}` }
  );
  return order;
}
```

```js
// workers/email.worker.js (CONSUMER, runs as a SEPARATE process/container)
const { Worker } = require('bullmq');
const { connection } = require('../lib/queues');

const worker = new Worker('emails', async (job) => {
  // job.data = { orderId, userId }
  const order = await Order.findById(job.data.orderId).lean();
  if (!order) return; // deleted meanwhile, nothing to do (don't throw: no retry needed)

  // Idempotency: was this email already sent? (we might be a retry)
  if (order.confirmationEmailSentAt) return;

  await emailProvider.send({ to: order.email, template: 'order_confirmed', data: order });

  await Order.updateOne(
    { _id: order._id, confirmationEmailSentAt: null },  // conditional, so safe on duplicates
    { $set: { confirmationEmailSentAt: new Date() } }
  );
  // Returning normally = ACK (success). Throwing = failure, so BullMQ retries with backoff.
}, {
  connection,
  concurrency: 10,                         // process 10 jobs in parallel per worker process
  limiter: { max: 50, duration: 1000 },    // max 50 jobs/sec, to respect the provider's rate limit
});

worker.on('failed', (job, err) => {
  console.error(`Job ${job.id} failed (attempt ${job.attemptsMade}):`, err.message);
});

// Graceful shutdown: finish current jobs before exiting
process.on('SIGTERM', async () => { await worker.close(); process.exit(0); });
```

Why read the order from the DB instead of passing it in the job? Data in the queue can be **stale** by the time the job runs, and big payloads bloat Redis. Pass IDs and fetch fresh data.

## 9.6 Kafka with kafkajs (producer + consumer)

```js
// kafka.js
const { Kafka } = require('kafkajs');
const kafka = new Kafka({ clientId: 'order-api', brokers: process.env.KAFKA_BROKERS.split(',') });

// PRODUCER
const producer = kafka.producer({ idempotent: true }); // broker dedupes producer retries
await producer.connect();

async function publishOrderCreated(order) {
  await producer.send({
    topic: 'order.created',
    messages: [{
      key: order.id,                         // same key -> same partition -> ordered per order
      value: JSON.stringify({
        eventId: crypto.randomUUID(),        // unique id so consumers can dedupe
        type: 'order.created',
        occurredAt: new Date().toISOString(),
        data: { orderId: order.id, userId: order.userId, amount: order.amount },
      }),
    }],
  });
}
```

```js
// CONSUMER (inventory-service)
const consumer = kafka.consumer({ groupId: 'inventory-service' });
await consumer.connect();
await consumer.subscribe({ topic: 'order.created', fromBeginning: false });

await consumer.run({
  // By default kafkajs auto-commits offsets after eachMessage resolves.
  // If we crash mid-processing, the message is re-delivered -> at-least-once.
  eachMessage: async ({ message }) => {
    const event = JSON.parse(message.value.toString());

    // Dedupe: insert eventId into processed_events with a UNIQUE constraint.
    // If the insert fails with a duplicate error -> already processed -> skip.
    const isNew = await markEventProcessed(event.eventId);
    if (!isNew) return;

    await reserveStock(event.data.orderId);
  },
});
```

## 9.7 Failure handling: retries, DLQ, poison messages

- **Retry with backoff**: transient errors (network, a 503 from the provider).
- **Poison message**: a message that **always** fails (bad data, a bug). Infinite retries would block the queue or waste resources.
- **Dead Letter Queue (DLQ)**: after N failed attempts, move the message to a separate queue for humans to inspect, fix and **redrive**. SQS has native DLQs (`maxReceiveCount`). In BullMQ, failed jobs stay in the "failed" set. In Kafka you publish to an `order.created.DLQ` topic yourself.

```
main queue ──fail x5──> DLQ ──(alert!)──> engineer inspects ──> fix ──> redrive to main queue
```

- **Visibility timeout (SQS)**: when a consumer receives a message, it becomes invisible for N seconds. If it isn't deleted (acked) within that time, it reappears for another consumer. Set it **longer than your processing time**, or you'll get duplicates.

## 9.8 Monitoring queues

The key metric is **queue depth/lag**: how many messages are waiting (Kafka: **consumer lag**). If it keeps growing, consumers can't keep up. Add workers (up to the partition count in Kafka) or optimize the processing. Alert on lag, DLQ size and job failure rate. **Bull Board** gives a UI for BullMQ.

## 9.9 Security angle: queues and messages

1. **Messages are untrusted input.** Another service (or a compromised producer, or a bug) can publish garbage. **Validate in the consumer** exactly like an HTTP body:

```js
const OrderCreated = z.object({
  eventId: z.string().uuid(),
  type: z.literal('order.created'),
  data: z.object({ orderId: z.string(), userId: z.string(), amount: z.number().int().positive() }),
});

eachMessage: async ({ message }) => {
  if (message.value.length > 64 * 1024) return sendToDlq(message, 'too_large');
  const parsed = OrderCreated.safeParse(JSON.parse(message.value.toString()));
  if (!parsed.success) return sendToDlq(message, 'schema_invalid');  // don't retry forever
  await handle(parsed.data);
}
```

2. **No secrets or unnecessary PII in payloads.** Messages sit in Redis/Kafka for days, in dashboards and in DLQs. Send IDs, not passwords, tokens, OTPs or full addresses.
3. **Never use unsafe deserialization.** `node-serialize`, `eval`, or `funcster` on message content leads to remote code execution. JSON only.
4. **Protect the admin UIs.** Bull Board, Kafka UI and RabbitMQ management are often found **exposed without login**. Put them behind admin auth and on an internal network.

```js
const { createBullBoard } = require('@bull-board/api');
const { BullMQAdapter } = require('@bull-board/api/bullMQAdapter');
const { ExpressAdapter } = require('@bull-board/express');
const serverAdapter = new ExpressAdapter().setBasePath('/admin/queues');
createBullBoard({ queues: [new BullMQAdapter(emailQueue)], serverAdapter });
app.use('/admin/queues', authenticate(), requireAnyPermission('ops:queues'), serverAdapter.getRouter());
```

5. **Broker security.** Kafka: TLS + SASL (SCRAM/IAM) + topic-level ACLs (the email service can read `order.created` but can't write `payment.captured`). SQS: least-privilege IAM policies + server-side encryption. Redis: see Chapter 8.
6. **Authenticity across trust boundaries.** If messages cross organizations or untrusted networks, sign them (HMAC) like webhooks (Chapter 20).

## 9.10 Interview follow-ups

**Q: How do you guarantee ordering?** Kafka: same key → same partition → ordered, with one consumer per partition. SQS: use **FIFO queues** with a `MessageGroupId`. In general, ordering limits parallelism, so order only where needed (per order, per user).

**Q: The DB write succeeded but publishing to Kafka failed. What now?** Use the **Transactional Outbox** (Chapter 5.8). Never "write DB, then publish" without it in critical flows.

**Q: Kafka vs RabbitMQ?** Kafka is a durable, replayable, partitioned **log** built for high throughput and multiple independent consumer groups. RabbitMQ is a **broker** with smart routing; messages are deleted after consumption, and it's great for task queues and complex routing.

**Q: How do you scale consumers?** Kafka: add consumers up to the partition count, and add partitions if needed. SQS/BullMQ: just add more workers (competing consumers).

**Q: What is backpressure?** When consumers are slower than producers. Queues absorb bursts, but you need lag monitoring, autoscaling of workers, and possibly producer rate limiting.

\newpage

# 10. Rate Limiting: token bucket, protect your APIs

## 10.1 The problem

- An attacker tries **10,000 passwords per minute** on `/login` (brute force / credential stuffing).
- A buggy client retries in a **tight loop** and floods your API.
- One big customer's script consumes all capacity, and other users get errors.
- Someone scrapes your entire product catalogue.
- An OTP endpoint gets abused → your SMS bill becomes ₹5 lakh overnight (this really happens to Indian startups).

## 10.2 Core idea

**Limit how many requests a client (by user ID, API key or IP) can make in a time window.** Excess requests get **`429 Too Many Requests`** with a `Retry-After` header.

## 10.3 The algorithms (know all 4 with trade-offs)

### a) Fixed Window Counter

Count requests in fixed windows (e.g. 12:00:00 to 12:00:59). Reset at the boundary.

```
limit = 100/min
 window 12:00 ─────────────── | window 12:01 ───────────────
          ........ 100 reqs at 12:00:59 | 100 reqs at 12:01:00 ........
                     └─── 200 requests in 2 seconds! (boundary burst problem)
```

Simple (one Redis `INCR` plus `EXPIRE`), but it allows a 2× burst at the edges.

### b) Sliding Window Log

Store the timestamp of every request (Redis sorted set). Count those in the last 60 s. **Accurate** but uses memory per request.

### c) Sliding Window Counter

Approximation: `current_window_count + previous_window_count × overlap%`. Cheap and accurate enough. Used by Cloudflare.

### d) Token Bucket (the one in the post)

```
     refill: 10 tokens/sec (steady rate)
          │
          ▼
    ┌───────────┐
    │ 🪙🪙🪙🪙🪙  │  capacity = 20 tokens (max burst)
    │ 🪙🪙🪙      │
    └─────┬─────┘
          │ each request takes 1 token
          ▼
   tokens left? -> allow      no tokens? -> 429
```

- The bucket holds at most **capacity** tokens (this allows **short bursts**).
- Tokens refill at a **steady rate**.
- Each request consumes one token (or more for expensive endpoints).
- Used by **AWS API Gateway** and **Stripe**, and it's the classic interview answer.

**Leaky Bucket** is a cousin: requests enter a queue that drains at a constant rate. Output is perfectly smooth (good for traffic shaping, e.g. calling an SMS provider that allows exactly 50/sec).

## 10.4 Why Redis? (Distributed rate limiting)

If you have **5 app instances** and each keeps counters in memory, a user gets 5× the limit, because the load balancer spreads their requests. Counters must live in a **shared store**: Redis. And the "read tokens → compute → write tokens" sequence must be **atomic**, or concurrent requests race. Solution: a **Lua script**, which Redis runs atomically.

## 10.5 Token bucket in Redis + Express (production style)

```js
// middlewares/rateLimiter.js
const redis = require('../lib/redis');

// Lua runs ATOMICALLY inside Redis: no race conditions between instances
const TOKEN_BUCKET_LUA = `
local key        = KEYS[1]
local capacity   = tonumber(ARGV[1])   -- max tokens (burst size)
local refillRate = tonumber(ARGV[2])   -- tokens per second
local now        = tonumber(ARGV[3])   -- current time in ms
local cost       = tonumber(ARGV[4])   -- tokens this request needs

-- Read current state (tokens, last refill time)
local data = redis.call('HMGET', key, 'tokens', 'ts')
local tokens = tonumber(data[1])
local ts     = tonumber(data[2])

if tokens == nil then          -- first request: full bucket
  tokens = capacity
  ts = now
end

-- Refill based on elapsed time (no background timer needed!)
local elapsed = math.max(0, now - ts) / 1000
tokens = math.min(capacity, tokens + elapsed * refillRate)

local allowed = 0
if tokens >= cost then
  tokens = tokens - cost
  allowed = 1
end

redis.call('HSET', key, 'tokens', tokens, 'ts', now)
-- Expire idle buckets: time to refill completely, plus a margin
redis.call('PEXPIRE', key, math.ceil(capacity / refillRate * 1000) + 1000)

-- If not allowed, how many ms until enough tokens exist?
local retryAfterMs = 0
if allowed == 0 then
  retryAfterMs = math.ceil((cost - tokens) / refillRate * 1000)
end
return { allowed, math.floor(tokens), retryAfterMs }
`;

redis.defineCommand('tokenBucket', { numberOfKeys: 1, lua: TOKEN_BUCKET_LUA });

/**
 * @param {object} opts
 * @param {string} opts.name       limiter name (e.g. 'api', 'login')
 * @param {number} opts.capacity   burst size
 * @param {number} opts.refillPerSec
 * @param {(req)=>string} opts.keyFn  who are we limiting? user id / API key / IP
 */
function rateLimiter({ name, capacity, refillPerSec, keyFn, cost = 1 }) {
  return async (req, res, next) => {
    const id = keyFn(req);
    const key = `rl:${name}:${id}`;
    try {
      const [allowed, remaining, retryAfterMs] =
        await redis.tokenBucket(key, capacity, refillPerSec, Date.now(), cost);

      // Standard-ish headers so clients can behave nicely
      res.set('RateLimit-Limit', String(capacity));
      res.set('RateLimit-Remaining', String(remaining));

      if (allowed === 1) return next();

      res.set('Retry-After', String(Math.ceil(retryAfterMs / 1000)));
      return res.status(429).json({
        error: { code: 'RATE_LIMITED', message: 'Too many requests, slow down', requestId: req.id },
      });
    } catch (err) {
      // Redis down: FAIL OPEN (allow) for general APIs so the site stays up,
      // but consider FAIL CLOSED for sensitive endpoints like login/OTP.
      req.log?.warn({ err }, 'rate limiter unavailable, failing open');
      return next();
    }
  };
}
module.exports = rateLimiter;
```

Note: the Lua script uses the app's `Date.now()`. In a fleet, server clocks can differ slightly. A stricter version calls `redis.call('TIME')` inside the script so every instance uses Redis's clock.

```js
// app.js : different limits for different risk levels
const rateLimiter = require('./middlewares/rateLimiter');

// General API: 20 burst, 10 req/s steady, per user (or per IP if logged out)
app.use('/api', rateLimiter({
  name: 'api', capacity: 20, refillPerSec: 10,
  keyFn: (req) => req.user?.id ?? req.ip,
}));

// Login: VERY strict, keyed by IP AND by the target account
// (stops one IP trying many accounts AND many IPs attacking one account)
app.post('/api/v1/auth/login',
  rateLimiter({ name: 'login-ip', capacity: 10, refillPerSec: 10 / 60, keyFn: (req) => req.ip }),
  rateLimiter({ name: 'login-acct', capacity: 5, refillPerSec: 5 / 900,
                keyFn: (req) => String(req.body?.email || '').toLowerCase() }),
  authController.login);

// OTP: 3 per 10 minutes per phone number -> protects your SMS bill
app.post('/api/v1/auth/otp',
  rateLimiter({ name: 'otp', capacity: 3, refillPerSec: 3 / 600, keyFn: (req) => String(req.body?.phone || '') }),
  authController.sendOtp);
```

**Behind a load balancer**, `req.ip` is the **load balancer's IP** unless you configure `app.set('trust proxy', 1)` (trust exactly one proxy hop). Never blindly trust `X-Forwarded-For` from the internet: clients can spoof it.

For simpler needs, the `express-rate-limit` + `rate-limit-redis` packages give you a fixed/sliding window quickly. Knowing how to build it yourself is what impresses interviewers.

## 10.6 Where to rate limit (layers)

```
Cloudflare / WAF  -> blocks DDoS, bad bots (network level)
API Gateway / Nginx (limit_req) -> coarse per-IP limits
Your app (Redis)  -> fine-grained: per user, per plan, per endpoint, per cost
Outgoing calls    -> limit YOUR calls to third parties (SMS, payment APIs)
```

## 10.7 Best practices

- Key by **user ID / API key** for authenticated traffic and by **IP** for anonymous traffic. Many users behind one office/college NAT share an IP, so per-IP limits must be generous.
- **Different limits per plan** (free: 100/min, pro: 1000/min). That's how SaaS APIs monetize.
- **Cost-based limiting**: an expensive search costs 5 tokens, a simple GET costs 1.
- Return `429` + `Retry-After`, and well-behaved clients back off (Chapter 13).
- Decide **fail-open vs fail-closed** consciously.
- Log and alert on 429 spikes. It's either an attack or a bad client release.

## 10.8 Security angle: how attackers bypass rate limits (and how to stop them)

**1. Spoofed `X-Forwarded-For`.** With `app.set('trust proxy', true)` (trust everything), Express takes the client IP from the **leftmost** `X-Forwarded-For` value, which the attacker controls. They send a random IP per request and get unlimited attempts.

```js
app.set('trust proxy', 1);              // ✅ trust exactly ONE hop (your load balancer)
// or a list of your proxy CIDRs: app.set('trust proxy', ['10.0.0.0/8'])
```

**2. IPv6 rotation.** One attacker easily gets a /64 block = 18 quintillion addresses. Bucket IPv6 clients by their **/64 prefix**:

```js
const net = require('node:net');
function clientKey(ip) {
  if (net.isIPv6(ip) && !ip.startsWith('::ffff:')) {
    // naive /64: first 4 hextets (use a proper library like ipaddr.js in production)
    return ip.split(':').slice(0, 4).join(':') + '::/64';
  }
  return ip.replace('::ffff:', '');
}
```

**3. Identifier variants.** Per-account limits keyed by the raw email can be bypassed with `Victim@Mail.com`, ` victim@mail.com`, or (for Gmail) `v.i.c.t.i.m@gmail.com` / `victim+1@gmail.com`. **Normalize** before keying (trim + lowercase at minimum; for abuse/OTP limits also strip `+tags` and Gmail dots).

**4. Distributed attacks (botnets, residential proxies).** Per-IP limits don't stop 10,000 IPs making 2 requests each. Add **per-account** and **global** limits on sensitive endpoints, CAPTCHA after failures, device fingerprinting, breached-password checks (Chapter 34), and a WAF/bot management layer (Cloudflare, AWS WAF).

**5. OTP brute force.** A 6-digit OTP has 1,000,000 combinations. Without limits, it's brute-forced in minutes. Limit **attempts per OTP** (e.g. 5, then the OTP is invalidated), not just requests per minute (Chapter 34).

**6. Endpoint aliasing.** Limits configured at the proxy for `/api/login` may miss `/api/login/`, `/API/LOGIN` (Express routing is case-insensitive by default) or `/api/v1/../login`. Apply limits **in the app** on the route itself, or normalize paths at the edge.

**7. SMS/Email pumping fraud (very relevant in India).** Bots trigger OTP SMS to premium/international numbers and the attacker earns a revenue share. Your SMS bill explodes. Defences: per-number + per-IP + global OTP limits, allow only expected country codes, CAPTCHA, and alerting on SMS spend.

## 10.9 Interview follow-ups

**Q: Token bucket vs leaky bucket?** Token bucket allows bursts up to capacity while enforcing an average rate. Leaky bucket smooths output to a constant rate (it queues or drops the excess).

**Q: Why use Lua in Redis?** Read-modify-write must be atomic across many app instances. Redis executes a Lua script as a single atomic operation. (Alternatives: `MULTI/EXEC` transactions, or algorithms that use only atomic `INCR`.)

**Q: How would you rate limit across multiple data centers?** Either local limits per region (simpler, approximately correct), or a global store with eventual sync. Exactness across regions costs latency, so most systems accept approximate limits.

**Q: 429 vs 503?** 429: *you* (this client) are sending too much. 503: *we* (the server) are overloaded or unavailable for everyone.

\newpage

# 11. Auth: Sessions vs JWT vs OAuth2

> This chapter is the **overview**. Complete production implementations are in **Chapter 28 (sessions)**, **Chapter 29 (JWT access + refresh; section 29.14 walks through validating a request step by step)** and **Chapter 30 (authorization)**.

## 11.1 Two separate questions

- **Authentication (AuthN)**: *who are you?* (login)
- **Authorization (AuthZ)**: *what are you allowed to do?* (roles, permissions, ownership)

A huge number of real security bugs are **authorization** bugs. A logged-in user changes `/orders/123` to `/orders/124` and sees someone else's order. This is called **IDOR (Insecure Direct Object Reference)**, and it's the #1 item in OWASP's API Security Top 10 ("Broken Object Level Authorization").

## 11.2 Password storage (prerequisite)

Never store plain passwords. Never use MD5/SHA-256 for passwords (they're too **fast**, so attackers can try billions per second on GPUs). Use a **slow, salted** hash: **bcrypt**, **scrypt** or **Argon2id**.

```js
const bcrypt = require('bcrypt');

// Signup: cost factor 12 = 2^12 rounds, ~200-300ms on a typical server (tune it)
const passwordHash = await bcrypt.hash(plainPassword, 12);
// bcrypt generates a random SALT and stores it inside the hash string itself
// -> same password for two users gives different hashes -> rainbow tables useless

// Login
const ok = await bcrypt.compare(plainPassword, user.passwordHash);
```

Also: return the **same error** for "user not found" and "wrong password" ("Invalid email or password") so attackers can't discover which emails are registered (**user enumeration**).

## 11.3 Option 1: Session-based auth (stateful)

```
1. POST /login (email, password)
2. Server verifies, creates session {userId, role} in a store (Redis), id = random 128-bit
3. Response: Set-Cookie: sid=abc123; HttpOnly; Secure; SameSite=Lax
4. Browser automatically sends the cookie with every request
5. Server looks up "abc123" in Redis -> knows the user
6. Logout: delete the session from Redis -> instantly invalid everywhere
```

```js
const session = require('express-session');
const { RedisStore } = require('connect-redis');   // v7+ export style
const redis = require('./lib/redis');

app.set('trust proxy', 1); // needed so "secure" cookies work behind a TLS-terminating LB
app.use(session({
  store: new RedisStore({ client: redis, prefix: 'sess:' }), // shared across all instances
  secret: process.env.SESSION_SECRET,  // signs the cookie so it can't be tampered with
  name: 'sid',                         // don't use the default name "connect.sid" (fingerprinting)
  resave: false,
  saveUninitialized: false,            // don't create sessions for anonymous visitors
  rolling: true,                       // sliding expiration: active users stay logged in
  cookie: {
    httpOnly: true,     // JavaScript CAN'T read it -> XSS can't steal it
    secure: true,       // only sent over HTTPS
    sameSite: 'lax',    // not sent on cross-site POSTs -> big CSRF protection
    maxAge: 1000 * 60 * 60 * 24 * 7, // 7 days
  },
}));

app.post('/login', async (req, res, next) => {
  const user = await verifyCredentials(req.body.email, req.body.password);
  if (!user) return res.status(401).json({ error: { code: 'INVALID_CREDENTIALS' } });
  // Regenerate the session id at login -> prevents SESSION FIXATION attacks
  req.session.regenerate((err) => {
    if (err) return next(err);
    req.session.userId = user.id;
    req.session.role = user.role;
    res.json({ ok: true });
  });
});

app.post('/logout', (req, res) => {
  req.session.destroy(() => res.clearCookie('sid').json({ ok: true }));
});
```

**Pros:** easy revocation (logout everywhere, ban a user instantly), small cookie, and the server has full control.
**Cons:** a store lookup on every request (Redis is fast, so usually fine); cookies are awkward for non-browser/mobile clients and cross-domain setups; needs CSRF thinking.

## 11.4 Option 2: JWT (stateless tokens)

A **JWT** (JSON Web Token) is a **signed** JSON. It is **not encrypted**: anyone can base64-decode and read it. The signature only proves **it wasn't modified** and **we issued it**.

```
header.payload.signature

eyJhbGciOiJIUzI1NiJ9 . eyJzdWIiOiI2NGYxIiwicm9sZSI6InVzZXIiLCJleHAiOjE3MDAwMDA5MDB9 . Xk3...
{ "alg":"HS256" }        { "sub":"64f1", "role":"user", "exp":1700000900 }         HMAC(header.payload, secret)
```

The server verifies the signature with its secret/public key, **with no DB lookup**. That's the selling point: **stateless**, which scales easily and works for mobile and microservices.

**The big JWT problem: you can't easily revoke it.** If a token is valid for 7 days and gets stolen, the thief has 7 days of access. Logout doesn't truly invalidate it.

**Industry solution: short-lived access token + long-lived refresh token with rotation.**

```
Login ─> access token (JWT, 15 min)  +  refresh token (random, 7-30 days, stored hashed in DB)

Every API call:  Authorization: Bearer <access token>   (verified without DB)

Access expired (401) ─> POST /auth/refresh with the refresh token
   server: is the refresh token valid & not revoked? 
        -> issue NEW access token + NEW refresh token (ROTATION)
        -> invalidate the old refresh token
   if an OLD (already-used) refresh token is presented again
        -> it was stolen! revoke the whole token family, force re-login (REUSE DETECTION)

Logout ─> revoke the refresh token in the DB. The access token dies within ≤15 min.
```

```js
// services/token.service.js
const jwt = require('jsonwebtoken');
const crypto = require('node:crypto');
const RefreshToken = require('../models/RefreshToken'); // { tokenHash, userId, familyId, expiresAt, revokedAt, replacedBy }

const ACCESS_TTL = '15m';
const REFRESH_TTL_MS = 30 * 24 * 3600 * 1000;

function signAccessToken(user) {
  return jwt.sign(
    { sub: user.id, role: user.role },     // keep payloads SMALL, no sensitive data
    process.env.JWT_ACCESS_SECRET,
    { expiresIn: ACCESS_TTL, issuer: 'order-api', audience: 'order-app' }
  );
}

const sha256 = (s) => crypto.createHash('sha256').update(s).digest('hex');

async function issueRefreshToken(userId, familyId = crypto.randomUUID()) {
  const token = crypto.randomBytes(48).toString('base64url'); // opaque random string
  await RefreshToken.create({
    tokenHash: sha256(token),     // store a HASH: a DB leak doesn't leak usable tokens
    userId, familyId,
    expiresAt: new Date(Date.now() + REFRESH_TTL_MS),
  });
  return token;
}

async function rotateRefreshToken(presentedToken) {
  const record = await RefreshToken.findOne({ tokenHash: sha256(presentedToken) });
  if (!record || record.expiresAt < new Date()) throw new AppError(401, 'INVALID_REFRESH', 'Login again');

  if (record.revokedAt) {
    // REUSE DETECTED: this token was already rotated -> someone stole it.
    await RefreshToken.updateMany({ familyId: record.familyId }, { revokedAt: new Date() });
    throw new AppError(401, 'TOKEN_REUSE', 'Session compromised, login again');
  }

  // Atomically revoke the old one (the condition prevents two parallel refreshes both succeeding)
  const res = await RefreshToken.updateOne(
    { _id: record._id, revokedAt: null },
    { revokedAt: new Date() }
  );
  if (res.modifiedCount === 0) throw new AppError(401, 'TOKEN_REUSE', 'Login again');

  const user = await User.findById(record.userId).lean();
  return {
    accessToken: signAccessToken(user),
    refreshToken: await issueRefreshToken(user._id.toString(), record.familyId), // same family
  };
}
module.exports = { signAccessToken, issueRefreshToken, rotateRefreshToken };
```

```js
// middlewares/auth.js : verifies the access token on each request
const jwt = require('jsonwebtoken');
const AppError = require('../utils/AppError');

module.exports = function auth(req, res, next) {
  const header = req.get('Authorization') || '';
  const [scheme, token] = header.split(' ');
  if (scheme !== 'Bearer' || !token) return next(new AppError(401, 'UNAUTHENTICATED', 'Login required'));

  try {
    const payload = jwt.verify(token, process.env.JWT_ACCESS_SECRET, {
      algorithms: ['HS256'],   // PIN the algorithm! Blocks "alg: none" and alg-confusion attacks
      issuer: 'order-api',
      audience: 'order-app',
    });
    req.user = { id: payload.sub, role: payload.role };
    next();
  } catch (err) {
    // TokenExpiredError -> client should call /refresh
    const code = err.name === 'TokenExpiredError' ? 'TOKEN_EXPIRED' : 'INVALID_TOKEN';
    next(new AppError(401, code, 'Invalid or expired token'));
  }
};
```

**Where should the browser store tokens?**

| Storage | XSS risk | CSRF risk | Verdict |
|---|---|---|---|
| `localStorage` | ❌ Any injected script can read it | ✅ none | Common in tutorials, risky |
| Memory (JS variable) | Lower (lost on refresh) | ✅ none | Good for the access token |
| **HttpOnly Secure cookie** | ✅ JS can't read it | Needs `SameSite` / CSRF token | **Recommended for the refresh token** |

A common, solid web pattern: **access token in memory**, **refresh token in an HttpOnly, Secure, SameSite=Strict cookie** scoped to `path=/api/v1/auth/refresh`. Mobile apps store tokens in the **Keychain/Keystore**.

**HS256 vs RS256:** HS256 uses one shared secret (everyone who verifies can also *sign*). RS256/ES256 use a private key to sign and a public key to verify. That's better for microservices: only the auth service can issue tokens, and others verify using the public keys published at a **JWKS** endpoint.

## 11.5 Option 3: OAuth 2.0 & OpenID Connect

**OAuth 2.0** is a framework for **delegated authorization**: "let App X access my Google Drive *without* giving it my Google password". **OpenID Connect (OIDC)** adds **authentication** on top (an `id_token` that says who the user is). "Login with Google" is OIDC.

**Roles:** Resource Owner (user), Client (your app), Authorization Server (Google), Resource Server (Google APIs).

**Authorization Code flow with PKCE** (the recommended flow for web and mobile today):

```
 User          Your App (client)            Google (Auth Server)
  │ click "Login with Google"
  │──────────────>│
  │               │ generate code_verifier (random) + code_challenge = SHA256(verifier)
  │               │ generate state (random, anti-CSRF), store both in session
  │<──redirect────│ to https://accounts.google.com/o/oauth2/v2/auth?
  │                  client_id=..&redirect_uri=..&scope=openid email profile
  │                  &response_type=code&state=xyz&code_challenge=..&code_challenge_method=S256
  │──────────────────────────────────────────>│ user logs in & consents
  │<───────redirect to redirect_uri?code=AUTH_CODE&state=xyz─────│
  │──────────────>│ verify state matches!
  │               │ POST token endpoint (BACK-CHANNEL, server to server):
  │               │   code + code_verifier + client_secret
  │               │──────────────────────────>│ verifies challenge
  │               │<── access_token, id_token (JWT), refresh_token
  │               │ verify id_token signature (Google's JWKS), aud, iss, exp
  │               │ find-or-create user by Google "sub" (NOT by email alone)
  │<──your own session/JWT──│
```

Why not just get the token in the URL directly? The old **Implicit flow** exposed tokens in browser URLs and history. It's deprecated. The **code** is useless without the `code_verifier`/secret, so an intercepted code can't be used. That's what PKCE protects.

Other flows: **Client Credentials** (service-to-service, no user, e.g. your backend calling a partner API) and **Device Code** (smart TVs). The **Password grant** is deprecated.

In practice, use libraries (`passport-google-oauth20`, `openid-client`) or managed auth (Auth0, Clerk, Firebase Auth, Cognito, Keycloak).

## 11.6 Authorization: RBAC and ownership checks

```js
// middlewares/authorize.js : Role-Based Access Control
const authorize = (...allowedRoles) => (req, res, next) => {
  if (!allowedRoles.includes(req.user.role)) {
    return next(new AppError(403, 'FORBIDDEN', 'You do not have permission'));
  }
  next();
};

router.delete('/products/:id', auth, authorize('admin'), productController.remove);
```

```js
// OWNERSHIP check: prevents IDOR. Put the owner IN THE QUERY.
exports.getOrder = async (req, res) => {
  const order = await Order.findOne({ _id: req.params.id, userId: req.user.id }).lean();
  // Return 404 (not 403) so attackers can't even learn the order exists
  if (!order) throw new AppError(404, 'NOT_FOUND', 'Order not found');
  res.json({ data: order });
};
```

Beyond RBAC there's **ABAC** (attribute-based: "managers can approve expenses < ₹50k in their own department") and policy engines (OPA, Casbin).

## 11.7 Sessions vs JWT: the comparison table

| | Sessions | JWT (access + refresh) |
|---|---|---|
| State | Server-side store | Stateless access token |
| Revocation | Instant | Delayed (≤ access TTL) unless you keep a denylist |
| Scaling | Needs a shared store (Redis) | Easy, any instance verifies |
| Microservices | Each service needs store access | Verify with the public key (JWKS) |
| Mobile clients | Possible but clunky | Natural |
| Size per request | Small cookie | Larger header |
| Typical use | Classic web apps, admin panels, banking | SPAs + mobile + microservices |

**The honest senior answer:** "For a single web app on one domain, sessions with HttpOnly cookies are simpler and more secure by default. JWTs shine when multiple services or mobile clients must verify identity without a central lookup. And in practice you still keep *some* state (refresh tokens) for revocation."

## 11.8 Security angle: top authentication attacks (map)

| Attack | Defence | Where |
|---|---|---|
| Credential stuffing / brute force | Rate limits per IP+account, lockout/CAPTCHA, breached-password check, MFA | Ch. 10, 28, 34 |
| User enumeration | Same error and same timing for unknown users; generic reset/signup messages | Ch. 28, 34 |
| Session fixation / hijacking | Regenerate IDs, HttpOnly + Secure + SameSite, short idle timeouts | Ch. 28 |
| Token theft (XSS) | No tokens in localStorage, CSP, HttpOnly refresh cookies, rotation + reuse detection | Ch. 29 |
| JWT forgery | Pinned algorithms, strong keys, `iss`/`aud` checks | Ch. 29 |
| CSRF | SameSite, Origin checks, CSRF tokens | Ch. 28 |
| Password reset abuse | Hashed single-use tokens, expiry, no Host-header links | Ch. 34 |
| OAuth account takeover | `state` + PKCE, exact redirect URIs, `email_verified`, safe account linking | Ch. 34 |
| MFA bypass | Enforce MFA on every login path (including refresh/reset), rate limit codes | Ch. 34 |

## 11.9 Interview follow-ups

**Q: How do you log out a user with JWT?** Revoke the refresh token and let the access token expire (it's short). For instant revocation, keep a denylist of `jti`s in Redis until their `exp`, or a per-user `tokenVersion` checked on each request (which reintroduces a lookup).

**Q: Is JWT encrypted?** No, it's signed. Don't put secrets or PII in it. (JWE exists for encryption, but it's rarely needed.)

**Q: What is CSRF and when do you need protection?** CSRF tricks a logged-in browser into sending a request with its cookies to your site. It matters when you authenticate via **cookies**. Defences: `SameSite` cookies, CSRF tokens, checking the `Origin` header. Bearer tokens in headers aren't sent automatically, so they aren't vulnerable to CSRF (but are more exposed to XSS if stored in JS-accessible storage).

**Q: OAuth vs OIDC?** OAuth = authorization (access to resources, via access tokens). OIDC = an identity layer on OAuth (an id_token that proves who logged in).

**Q: Why use bcrypt and not SHA-256?** SHA is fast by design, so brute force is cheap. bcrypt/Argon2 are deliberately slow and salted, and Argon2 is also memory-hard (it resists GPUs/ASICs).

\newpage
