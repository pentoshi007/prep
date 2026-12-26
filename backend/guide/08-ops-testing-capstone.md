# 24. Graceful Shutdown, Health Checks & Configuration

## 24.1 Graceful shutdown

During every deploy, Kubernetes/ECS/Docker sends **SIGTERM** to old containers, waits (default 30 s in K8s), then sends **SIGKILL**. If you just die on SIGTERM, in-flight requests get errors, transactions abort and jobs are half-done. **Every deploy causes errors.**

```js
// server.js
const app = require('./app');
const mongoose = require('mongoose');
const logger = require('./lib/logger');
const redis = require('./lib/redis');
const { connectMongo } = require('./lib/mongo');

let shuttingDown = false;
const isShuttingDown = () => shuttingDown;   // used by the readiness probe below

async function start() {
  await connectMongo();
  const server = app.listen(process.env.PORT || 3000, () => logger.info('listening'));

  // Keep-alive timeout should be LONGER than the load balancer's idle timeout
  // (AWS ALB default: 60s), otherwise the LB may reuse a socket we just closed -> random 502s
  server.keepAliveTimeout = 65_000;
  server.headersTimeout = 66_000;

  async function shutdown(signal) {
    if (shuttingDown) return;
    shuttingDown = true;
    logger.info({ signal }, 'shutting down gracefully');

    // 1. Readiness now fails (see below) -> LB stops sending NEW traffic.
    //    Give the LB a few seconds to notice.
    await new Promise((r) => setTimeout(r, 5000));

    // 2. Stop accepting new connections; wait for in-flight requests to finish
    server.close(async (err) => {
      // 3. Close resources AFTER requests are done
      await mongoose.connection.close();
      await redis.quit();
      logger.info('shutdown complete');
      process.exit(err ? 1 : 0);
    });
    server.closeIdleConnections?.();  // Node 18.2+: drop idle keep-alive sockets now

    // 4. Safety net: force exit if something hangs
    setTimeout(() => { logger.error('forced exit'); process.exit(1); }, 20_000).unref();
  }

  process.on('SIGTERM', () => shutdown('SIGTERM'));
  process.on('SIGINT', () => shutdown('SIGINT'));   // Ctrl+C locally
}
start();
```

## 24.2 Health checks: liveness vs readiness

| Probe | Question | If it fails | Should check dependencies? |
|---|---|---|---|
| **Liveness** `/health/live` | Is the process alive (not deadlocked)? | **Restart** the container | **No.** If the DB is down, restarting all pods doesn't help and causes restart storms |
| **Readiness** `/health/ready` | Can it serve traffic right now? | **Remove from the LB** (no restart) | **Yes**: DB/Redis reachable, warm-up done, not shutting down |

```js
// routes/health.js (registered BEFORE auth & rate limiters)
app.get('/health/live', (req, res) => res.status(200).json({ status: 'ok' }));

app.get('/health/ready', async (req, res) => {
  if (isShuttingDown()) return res.status(503).json({ status: 'shutting_down' });
  try {
    await Promise.all([
      mongoose.connection.db.admin().ping(),
      redis.ping(),
    ]);
    res.json({ status: 'ready' });
  } catch (err) {
    res.status(503).json({ status: 'not_ready' });
  }
});
```

## 24.3 Configuration: 12-Factor style

Config that differs between environments (DB URLs, keys, feature flags) comes from **environment variables**, and it's validated **at startup** so the app **fails fast** with a clear error instead of crashing later at 2 AM.

```js
// config/index.js : the ONLY file that reads process.env
require('dotenv').config();   // loads .env in development only (prod injects real env vars)
const { z } = require('zod');

const schema = z.object({
  NODE_ENV: z.enum(['development', 'test', 'production']).default('development'),
  PORT: z.coerce.number().default(3000),
  MONGO_URI: z.string().url(),
  REDIS_URL: z.string().url(),
  JWT_ACCESS_SECRET: z.string().min(32, 'JWT secret must be at least 32 chars'),
  LOG_LEVEL: z.enum(['debug', 'info', 'warn', 'error']).default('info'),
});

const parsed = schema.safeParse(process.env);
if (!parsed.success) {
  console.error('❌ Invalid environment configuration:', parsed.error.flatten().fieldErrors);
  process.exit(1);   // FAIL FAST at boot
}
module.exports = Object.freeze(parsed.data);
```

Commit a `.env.example` with dummy values so teammates know what's needed.

## 24.4 Security angle: configuration & operational endpoints

- **Fail closed on missing secrets.** The Zod config check above stops the app from booting with an empty `JWT_SECRET` (which some libraries would happily accept).
- **No debug endpoints in production**: `/debug/env`, `/admin/eval`, verbose `/health` responses with versions, hostnames and dependency details. Attackers scan for these. Keep health responses minimal.
- **Different secrets per environment.** A leaked staging key must not unlock production.
- **Don't print config at startup** (logs would contain secrets).
- **Feature flags & admin toggles** are security-sensitive. Restrict who can change them and audit changes.


\newpage

# 25. Testing Backend Code

## 25.1 The testing pyramid

```
          /\        E2E (few): full flow via real HTTP, real services. Slow, brittle
         /  \
        /----\      Integration (some): API + real DB (in Docker/testcontainers)
       /      \     -> MOST VALUABLE for backend APIs
      /--------\    Unit (many): pure functions/services with mocked dependencies. Fast
```

## 25.2 Unit test (pure business logic)

```js
// services/pricing.js
function calculateTotal(items, coupon) {
  const subtotal = items.reduce((s, i) => s + i.unitPrice * i.qty, 0);
  const discount = coupon?.percent ? Math.floor(subtotal * coupon.percent / 100) : 0;
  return Math.max(0, subtotal - Math.min(discount, coupon?.maxDiscount ?? Infinity));
}
module.exports = { calculateTotal };

// tests/pricing.test.js
const { calculateTotal } = require('../src/services/pricing');

describe('calculateTotal', () => {
  test('sums items without coupon', () => {
    expect(calculateTotal([{ unitPrice: 1000, qty: 2 }])).toBe(2000);
  });
  test('caps discount at maxDiscount', () => {
    expect(calculateTotal([{ unitPrice: 100000, qty: 1 }], { percent: 50, maxDiscount: 10000 })).toBe(90000);
  });
  test('never negative', () => {
    expect(calculateTotal([{ unitPrice: 100, qty: 1 }], { percent: 200 })).toBe(0);
  });
});
```

## 25.3 Integration test with Supertest + a real MongoDB

```js
// tests/orders.int.test.js
const request = require('supertest');
const mongoose = require('mongoose');
const { MongoMemoryReplSet } = require('mongodb-memory-server'); // real mongod in memory, replica set for transactions
const app = require('../src/app');  // app.js exports the app WITHOUT listen()

let replSet;
beforeAll(async () => {
  replSet = await MongoMemoryReplSet.create({ replSet: { count: 1 } });
  await mongoose.connect(replSet.getUri());
});
afterEach(async () => {
  // Clean state between tests -> tests don't depend on each other
  const collections = await mongoose.connection.db.collections();
  await Promise.all(collections.map((c) => c.deleteMany({})));
});
afterAll(async () => {
  await mongoose.disconnect();
  await replSet.stop();
});

describe('POST /api/v1/orders', () => {
  test('creates an order once, even when retried with the same Idempotency-Key', async () => {
    const token = await loginTestUser(); // helper that seeds a user and returns a JWT
    const body = { items: [{ productId: await seedProduct({ stock: 5 }), qty: 1 }] };

    const first = await request(app).post('/api/v1/orders')
      .set('Authorization', `Bearer ${token}`)
      .set('Idempotency-Key', 'test-key-1')
      .send(body);
    const retry = await request(app).post('/api/v1/orders')
      .set('Authorization', `Bearer ${token}`)
      .set('Idempotency-Key', 'test-key-1')
      .send(body);

    expect(first.status).toBe(201);
    expect(retry.status).toBe(201);
    expect(retry.body.data.id).toBe(first.body.data.id);   // same order replayed
    expect(await Order.countDocuments()).toBe(1);           // NOT 2
  });

  test('rejects invalid quantity with 400', async () => {
    const token = await loginTestUser();
    const res = await request(app).post('/api/v1/orders')
      .set('Authorization', `Bearer ${token}`)
      .set('Idempotency-Key', 'k2')
      .send({ items: [{ productId: 'x'.repeat(24), qty: 0 }] });
    expect(res.status).toBe(400);
    expect(res.body.error.code).toBe('VALIDATION_FAILED');
  });

  test('does not oversell under concurrency', async () => {
    const token = await loginTestUser();
    const productId = await seedProduct({ stock: 3 });
    // 10 parallel orders for a product with stock 3
    const results = await Promise.all(Array.from({ length: 10 }, (_, i) =>
      request(app).post('/api/v1/orders')
        .set('Authorization', `Bearer ${token}`)
        .set('Idempotency-Key', `race-${i}`)
        .send({ items: [{ productId, qty: 1 }] })));
    expect(results.filter(r => r.status === 201)).toHaveLength(3);
    expect((await Product.findById(productId)).stock).toBe(0);
  });
});
```

That **concurrency test** is the kind of thing that makes an interviewer go "oh, nice" when they see your GitHub.

**What to mock:** external services (payment gateway, email, SMS) using `nock` or a fake implementation. **Don't mock your own DB** in integration tests. Real DB behaviour (indexes, unique constraints, transactions) is exactly what you want to test.

**Load testing**: `k6` or `autocannon` to find your p99 latency and breaking point before users do.

\newpage

# 26. CI/CD & Deployment Basics

**CI (Continuous Integration)**: on every push/PR, automatically lint, test and build. **CD (Continuous Delivery/Deployment)**: automatically deploy a passing build to staging/production.

```yaml
# .github/workflows/ci.yml
name: CI
on:
  pull_request:
  push:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    services:
      redis:
        image: redis:7
        ports: ["6379:6379"]
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: 20, cache: npm }
      - run: npm ci
      - run: npm run lint
      - run: npm test -- --coverage
        env:
          REDIS_URL: redis://localhost:6379
          JWT_ACCESS_SECRET: test-secret-that-is-at-least-32-characters
      - run: npm audit --audit-level=high

  docker:
    needs: test
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Build image tagged with commit SHA
        run: docker build -t ghcr.io/${{ github.repository }}:${{ github.sha }} .
      # then: push to the registry, deploy to staging, run smoke tests, promote to prod
```

**Deployment strategies:**

- **Rolling**: replace pods a few at a time (the Kubernetes default). Needs graceful shutdown + readiness probes.
- **Blue-Green**: run the new version (green) alongside the old (blue), then switch traffic at once. Instant rollback.
- **Canary**: send 5% of traffic to the new version, watch metrics, then increase. Catches bugs with a small blast radius.
- **Feature flags**: deploy code "off" and turn it on for some users. Separates *deploy* from *release*.

**Rollbacks** must be easy: immutable image tags (git SHA) and backward-compatible DB migrations (expand/contract, Chapter 18).

\newpage

# 27. API Documentation (OpenAPI / Swagger)

Teams (frontend, mobile, partners) need a **contract**. **OpenAPI** (formerly Swagger) is the standard YAML/JSON format describing endpoints, schemas, auth and errors. Tools generate interactive docs (Swagger UI, Redoc), client SDKs and mock servers.

```yaml
# openapi.yaml (excerpt)
openapi: 3.0.3
info: { title: Order API, version: 1.0.0 }
paths:
  /api/v1/orders:
    post:
      summary: Create an order
      security: [{ bearerAuth: [] }]
      parameters:
        - in: header
          name: Idempotency-Key
          required: true
          schema: { type: string, maxLength: 255 }
      requestBody:
        required: true
        content:
          application/json:
            schema: { $ref: '#/components/schemas/CreateOrder' }
      responses:
        '201': { description: Created }
        '400': { description: Validation failed }
        '409': { description: Request with this key in progress }
        '429': { description: Rate limited }
components:
  securitySchemes:
    bearerAuth: { type: http, scheme: bearer, bearerFormat: JWT }
```

```js
const swaggerUi = require('swagger-ui-express');
const YAML = require('yaml');
const fs = require('node:fs');
const spec = YAML.parse(fs.readFileSync('./openapi.yaml', 'utf8'));
app.use('/docs', swaggerUi.serve, swaggerUi.setup(spec));
```

Tip: libraries like `zod-to-openapi` generate the spec from your Zod schemas, so the docs never drift from the validation.

\newpage

