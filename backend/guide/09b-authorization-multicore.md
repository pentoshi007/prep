# 30. Authorization: Complete Real-World Implementation

## 30.1 The problem

Authentication tells you **who** the user is. Authorization decides **what they can do**. Most serious API breaches are authorization failures, not broken logins:

- A user changes `/api/orders/1001` to `/api/orders/1002` and sees another customer's address and phone number (**BOLA/IDOR**, OWASP API #1).
- A normal user calls `DELETE /api/admin/users/5` because the button was hidden in the UI but the **API never checked** (**Broken Function Level Authorization**, OWASP API #5).
- A seller edits the **price of another seller's product**.
- A support agent sees full card or Aadhaar data they don't need (**excessive data exposure**).
- In a SaaS product, company A's admin sees company B's invoices (**tenant isolation failure**).

**Golden rule: the frontend hides buttons for UX; the backend enforces rules for security.** Every request must be checked on the server.

## 30.2 Authorization models

| Model | Idea | Example | Used by |
|---|---|---|---|
| **Ownership** | You can act on what you own | "Users see only their own orders" | Every app |
| **RBAC** (Role-Based) | Roles map to permissions; users get roles | `admin`, `seller`, `support`, `user` | Most business apps |
| **Permission-based RBAC** | Code checks **permissions**, not role names | `order:refund`, `product:update:any` | Mature apps (easy to add roles later) |
| **ABAC** (Attribute-Based) | Rules on attributes of user, resource, environment | "Managers approve expenses < ₹50,000 in **their own** department during business hours" | Banks, enterprise, AWS IAM policies |
| **ReBAC** (Relationship-Based) | Access follows relationships in a graph | "Editors of a folder can edit all docs inside" | Google Drive (Google Zanzibar), GitHub orgs/teams; tools: OpenFGA, SpiceDB |
| **ACL** | Per-resource list of who can do what | Sharing a doc with specific emails | File sharing |

Real systems **combine** them: RBAC for "what kind of actions" + ownership/ABAC for "on which records" + tenant scoping for "inside which organization".

## 30.3 Layer 1: Permission-based RBAC

**Why check permissions instead of role names?** If code says `if (role === 'admin')` in 80 places and the business adds a "support-lead" role that can refund but not delete, you must edit 80 places. With permissions, you just edit the role→permission map.

Naming convention: `resource:action[:scope]`, where scope = `own` (only your records) or `any` (all records).

```js
// src/auth/permissions.js
// Single source of truth. Frontend can fetch the user's permissions to show/hide UI.
const P = Object.freeze({
  ORDER_READ_OWN:      'order:read:own',
  ORDER_READ_ANY:      'order:read:any',
  ORDER_CREATE:        'order:create',
  ORDER_CANCEL_OWN:    'order:cancel:own',
  ORDER_REFUND:        'order:refund',
  PRODUCT_CREATE:      'product:create',
  PRODUCT_UPDATE_OWN:  'product:update:own',   // sellers: their own products
  PRODUCT_UPDATE_ANY:  'product:update:any',   // admins: any product
  PRODUCT_DELETE_ANY:  'product:delete:any',
  USER_READ_ANY:       'user:read:any',
  USER_BAN:            'user:ban',
  USER_PII_READ:       'user:pii:read',        // full phone/address (field-level)
  ROLE_ASSIGN:         'role:assign',
});

const ROLE_PERMISSIONS = Object.freeze({
  user:    [P.ORDER_READ_OWN, P.ORDER_CREATE, P.ORDER_CANCEL_OWN],
  seller:  [P.ORDER_READ_OWN, P.ORDER_CREATE, P.PRODUCT_CREATE, P.PRODUCT_UPDATE_OWN],
  support: [P.ORDER_READ_ANY, P.ORDER_REFUND, P.USER_READ_ANY],
  admin:   Object.values(P),                    // everything
});

// Users can have MULTIPLE roles (e.g. a seller who also buys)
function permissionsFor(roles = []) {
  const set = new Set();
  for (const r of roles) for (const p of ROLE_PERMISSIONS[r] || []) set.add(p);
  return set;
}

module.exports = { P, ROLE_PERMISSIONS, permissionsFor };
```

```js
// src/middlewares/requirePermission.js
const AppError = require('../utils/AppError');
const { permissionsFor } = require('../auth/permissions');

// Attach the computed permission set once per request (after authentication)
function loadPermissions(req, res, next) {
  // req.user.roles comes from the session (Ch. 28) or the access token / DB (Ch. 29)
  req.user.permissions = permissionsFor(req.user.roles || [req.user.role]);
  next();
}

// requireAnyPermission('order:read:own', 'order:read:any')
const requireAnyPermission = (...perms) => (req, res, next) => {
  const has = perms.some((p) => req.user?.permissions?.has(p));
  if (!has) {
    // Log it: repeated 403s from one user = someone probing your API
    req.log?.warn({ userId: req.user?.id, needed: perms, path: req.path }, 'authorization denied');
    return next(new AppError(403, 'FORBIDDEN', 'You do not have permission to do this'));
  }
  next();
};

module.exports = { loadPermissions, requireAnyPermission };
```

```js
// Routes: FUNCTION-LEVEL checks (can this kind of user call this endpoint at all?)
const { P } = require('../auth/permissions');
const { requireAnyPermission } = require('../middlewares/requirePermission');

router.post('/orders/:id/refund', requireAnyPermission(P.ORDER_REFUND), orders.refund);
router.post('/users/:id/ban', requireAnyPermission(P.USER_BAN), users.ban);
router.patch('/products/:id',
  requireAnyPermission(P.PRODUCT_UPDATE_OWN, P.PRODUCT_UPDATE_ANY),  // object check comes next
  products.update);
```

Note that `PATCH /products/:id` passes for sellers **and** admins. Function-level checks are not enough. We still must check **which product**. That's layer 2.

## 30.4 Layer 2: Object-level authorization (ownership & policies)

### Pattern A: scope the query (best for reads and lists)

Put the rule **inside the database query**. A record the user can't access simply doesn't exist for them, so there's no chance of forgetting a check after fetching.

```js
// src/auth/scopes.js : returns a Mongo filter limiting what this user can see
const { P } = require('./permissions');

function orderScope(user) {
  if (user.permissions.has(P.ORDER_READ_ANY)) return {};          // support/admin: all orders
  if (user.permissions.has(P.ORDER_READ_OWN)) return { userId: user.id };
  return { _id: null };                                            // matches nothing
}
module.exports = { orderScope };
```

```js
// controllers/order.controller.js
exports.getOrder = async (req, res) => {
  const order = await Order.findOne({ _id: req.params.id, ...orderScope(req.user) }).lean();
  // 404 (not 403): don't reveal that order 1002 exists
  if (!order) throw new AppError(404, 'NOT_FOUND', 'Order not found');
  res.json({ data: serializeOrder(order, req.user) });
};

exports.listOrders = async (req, res) => {
  const filter = { ...orderScope(req.user) };   // the SAME scope protects lists, exports, search, counts
  if (req.validatedQuery?.status) filter.status = req.validatedQuery.status;
  const items = await Order.find(filter).sort({ createdAt: -1, _id: -1 }).limit(20).lean();
  res.json({ data: items.map((o) => serializeOrder(o, req.user)) });
};
```

### Pattern B: policy functions (best for writes with complex rules)

A **policy** is a pure function: `can(user, action, resource) → true/false`. It keeps business rules in one testable place instead of scattered `if`s.

```js
// src/auth/policies.js
const { P } = require('./permissions');

const policies = {
  product: {
    update: (user, product) =>
      user.permissions.has(P.PRODUCT_UPDATE_ANY) ||
      (user.permissions.has(P.PRODUCT_UPDATE_OWN) && String(product.sellerId) === String(user.id)),

    delete: (user) => user.permissions.has(P.PRODUCT_DELETE_ANY),
  },

  order: {
    // ABAC-style rule: own order + status + time window
    cancel: (user, order) =>
      user.permissions.has(P.ORDER_CANCEL_OWN) &&
      String(order.userId) === String(user.id) &&
      ['PENDING', 'PAID'].includes(order.status) &&
      Date.now() - new Date(order.createdAt).getTime() < 24 * 3600 * 1000,  // within 24h

    // Refund limits by role: support up to ₹10,000; admin unlimited
    refund: (user, order, { amountPaise }) =>
      user.permissions.has(P.ORDER_REFUND) &&
      order.status === 'PAID' &&
      amountPaise <= order.totalPaise &&
      (user.roles?.includes('admin') || amountPaise <= 10_000_00),
  },
};

function can(user, action, resourceType, resource, context = {}) {
  const rule = policies[resourceType]?.[action];
  if (!rule) return false;                       // DENY BY DEFAULT: unknown action = no
  return Boolean(rule(user, resource, context));
}

module.exports = { can };
```

```js
// A reusable middleware: load the resource, then authorize it
const { can } = require('../auth/policies');

const authorizeResource = ({ model, type, action, idParam = 'id', context = () => ({}) }) =>
  async (req, res, next) => {
    try {
      const resource = await model.findById(req.params[idParam]);
      if (!resource) throw new AppError(404, 'NOT_FOUND', `${type} not found`);
      if (!can(req.user, action, type, resource, context(req))) {
        // For "private" resources, many APIs return 404 here too (hides existence)
        throw new AppError(403, 'FORBIDDEN', `Not allowed to ${action} this ${type}`);
      }
      req.resource = resource;     // the handler reuses it -> no second DB fetch
      next();
    } catch (err) { next(err); }
  };

router.patch('/products/:id',
  requireAnyPermission(P.PRODUCT_UPDATE_OWN, P.PRODUCT_UPDATE_ANY),
  authorizeResource({ model: Product, type: 'product', action: 'update' }),
  products.update);

router.post('/orders/:id/refund',
  requireAnyPermission(P.ORDER_REFUND),
  authorizeResource({ model: Order, type: 'order', action: 'refund',
                      context: (req) => ({ amountPaise: req.body.amountPaise }) }),
  orders.refund);
```

**TOCTOU warning (Time-Of-Check to Time-Of-Use):** between the policy check and the update, the order status could change (paid → refunded by another agent). For state-dependent rules, **repeat the critical condition inside the write**:

```js
// Refund handler: the policy said OK, but enforce the state atomically too
const res2 = await Order.updateOne(
  { _id: req.resource._id, status: 'PAID' },            // still PAID?
  { $set: { status: 'REFUND_PENDING', refundedBy: req.user.id } }
);
if (res2.modifiedCount === 0) throw new AppError(409, 'STATE_CHANGED', 'Order state changed, reload');
```

**Libraries:** **CASL** (`@casl/ability`) is popular in Node. It expresses the same rules declaratively and can even convert them to Mongo queries (`accessibleBy`). Policy engines like **OPA (Open Policy Agent)**, **Cerbos** and **Casbin** externalize rules in microservices.

## 30.5 Layer 3: Field-level authorization (what data is returned and accepted)

Different roles should see different **fields** of the same record. Never send everything and let the frontend "hide" it.

```js
// src/serializers/order.serializer.js
const { P } = require('../auth/permissions');

const maskPhone = (p) => (p ? p.replace(/^(\d{2})\d+(\d{2})$/, '$1******$2') : p); // 98******21

function serializeOrder(order, viewer) {
  const base = {
    id: order._id,
    status: order.status,
    items: order.items,
    totalPaise: order.totalPaise,
    createdAt: order.createdAt,
  };
  const isOwner = String(order.userId) === String(viewer.id);

  if (isOwner) {
    return { ...base, shippingAddress: order.shippingAddress, phone: order.phone };
  }
  if (viewer.permissions.has(P.USER_PII_READ)) {
    return { ...base, shippingAddress: order.shippingAddress, phone: order.phone,
             internalNotes: order.internalNotes };
  }
  // Support agent without PII permission: masked data only
  return { ...base, city: order.shippingAddress?.city, phone: maskPhone(order.phone),
           internalNotes: order.internalNotes };
}
module.exports = { serializeOrder };
```

**Writes too:** which fields can each role change? (A seller can change `price` and `description`, but not `isFeatured` or `commissionRate`.)

```js
const UPDATABLE_FIELDS = {
  seller: ['title', 'description', 'pricePaise', 'stock'],
  admin:  ['title', 'description', 'pricePaise', 'stock', 'isFeatured', 'commissionRate', 'sellerId'],
};

function pickAllowed(body, roles) {
  const allowed = new Set(roles.flatMap((r) => UPDATABLE_FIELDS[r] || []));
  const forbidden = Object.keys(body).filter((k) => !allowed.has(k));
  if (forbidden.length) throw new AppError(403, 'FIELD_FORBIDDEN', `Cannot modify: ${forbidden.join(', ')}`);
  return body;
}
// products.update: await Product.updateOne({ _id }, { $set: pickAllowed(validatedBody, req.user.roles) })
```

## 30.6 Multi-tenancy (SaaS): organization-level isolation

In B2B SaaS (Zoho, Freshworks, Razorpay dashboard, any "workspace" product), users belong to **organizations**, and **data must never cross organizations**. A user may belong to several orgs with a **different role in each**.

```
User ──< Membership (userId, orgId, role) >── Organization
                                                  │
              every business document has orgId ──┘   (invoices, customers, projects...)
```

```js
// src/models/Membership.js
const membershipSchema = new mongoose.Schema({
  userId: { type: ObjectId, ref: 'User', required: true },
  orgId:  { type: ObjectId, ref: 'Organization', required: true },
  role:   { type: String, enum: ['owner', 'admin', 'member', 'viewer'], required: true },
});
membershipSchema.index({ userId: 1, orgId: 1 }, { unique: true });
```

```js
// src/middlewares/tenant.js
// The client says which org it's working in (header or URL: /orgs/:orgId/...).
// We NEVER trust that blindly: verify membership, then derive the role FOR THIS ORG.
const ORG_ROLE_PERMISSIONS = {
  owner:  ['invoice:*', 'member:*', 'billing:*'],
  admin:  ['invoice:*', 'member:invite'],
  member: ['invoice:read', 'invoice:create'],
  viewer: ['invoice:read'],
};

const hasOrgPerm = (role, perm) => (ORG_ROLE_PERMISSIONS[role] || []).some(
  (p) => p === perm || (p.endsWith(':*') && perm.startsWith(p.slice(0, -1)))  // wildcard support
);

async function resolveTenant(req, res, next) {
  try {
    const orgId = req.params.orgId || req.get('X-Org-Id');
    if (!mongoose.isValidObjectId(orgId)) throw new AppError(400, 'BAD_ORG', 'Invalid organization');
    const membership = await Membership.findOne({ userId: req.user.id, orgId }).lean();
    if (!membership) throw new AppError(404, 'NOT_FOUND', 'Organization not found'); // don't leak existence
    req.tenant = { orgId: membership.orgId, role: membership.role };
    next();
  } catch (err) { next(err); }
}

const requireOrgPermission = (perm) => (req, res, next) =>
  hasOrgPerm(req.tenant.role, perm) ? next() : next(new AppError(403, 'FORBIDDEN', 'Not allowed in this organization'));

module.exports = { resolveTenant, requireOrgPermission };
```

```js
// Routes
router.use('/orgs/:orgId', authenticate(), resolveTenant);
router.get('/orgs/:orgId/invoices', requireOrgPermission('invoice:read'), invoices.list);
router.post('/orgs/:orgId/invoices', requireOrgPermission('invoice:create'), invoices.create);

// Repository: orgId is a REQUIRED argument, so you physically can't query without it
const invoiceRepo = {
  list: (orgId, filter = {}) => Invoice.find({ ...filter, orgId }).lean(),
  findById: (orgId, id) => Invoice.findOne({ _id: id, orgId }).lean(),
  create: (orgId, data) => Invoice.create({ ...data, orgId }),   // orgId from req.tenant, NEVER from body
};
```

**Defence-in-depth for tenancy:**

- Make `orgId` the **first field of compound indexes** (`{ orgId: 1, createdAt: -1 }`). Good for performance *and* it forces you to think in tenant scope.
- In **PostgreSQL**, use **Row-Level Security (RLS)**: the DB itself filters by `current_setting('app.org_id')`, so even a buggy query can't leak.
- Write **automated tests** that create two orgs and assert org A can never read org B's data via **every** endpoint.
- Isolation levels: shared tables with an `orgId` column (most common), schema-per-tenant, or database-per-tenant (big enterprise customers, data residency).

## 30.7 Dynamic roles from the database (admin-configurable)

Hardcoded maps are fine to start. Later the business wants "create custom roles in the admin panel". Store roles in the DB and **cache** them:

```js
// Role: { name: 'support-lead', permissions: ['order:read:any', 'order:refund'] }
async function getRolePermissions(roleName) {
  const key = `role_perms:${roleName}`;
  const cached = await redis.get(key);
  if (cached) return JSON.parse(cached);
  const role = await Role.findOne({ name: roleName }).lean();
  const perms = role?.permissions ?? [];
  await redis.set(key, JSON.stringify(perms), 'EX', 300);
  return perms;
}
// When an admin edits a role: update the DB, then DEL role_perms:<name>.
// For users whose ROLE assignment changed: bump tokenVersion (JWT) or update sessions,
// so stale roles inside tokens don't linger (Chapter 29.10).
```

**Where do permissions live in a JWT system?**

| Option | Pros | Cons |
|---|---|---|
| Put **roles** in the token, map to permissions in code | No lookup; small token | Stale for up to 15 min after a change |
| Put **all permissions** in the token | No lookup at all | Big tokens; stale; leaks your permission model |
| Token has only `sub`; look up permissions per request (cached) | Always fresh, instant changes | Redis/DB lookup per request |

Common practice: roles in the token for normal actions, and a **fresh server-side check** for high-risk actions (refunds, payouts, role assignment).

## 30.8 Admin safety features seniors expect

```js
// 1) AUDIT LOG: who did what, to what, when, from where. Append-only.
async function audit(req, action, target, details = {}) {
  await AuditLog.create({
    actorId: req.user.id,
    actorRoles: req.user.roles,
    action,                    // 'order.refund', 'user.ban', 'role.assign'
    targetType: target.type,
    targetId: target.id,
    details,                   // amount, old/new values (never secrets)
    ip: req.ip,
    requestId: req.id,
    at: new Date(),
  });
}
// usage in a handler: await audit(req, 'order.refund', { type: 'order', id: order._id }, { amountPaise });

// 2) PRIVILEGE ESCALATION guard: you can't grant permissions you don't have,
//    and can't modify your own role
function assertCanAssignRole(actor, targetUserId, newRole) {
  if (String(actor.id) === String(targetUserId)) throw new AppError(403, 'SELF_ROLE_CHANGE', 'Cannot change your own role');
  const needed = permissionsFor([newRole]);
  for (const p of needed) {
    if (!actor.permissions.has(p)) throw new AppError(403, 'ESCALATION', 'Cannot grant permissions you do not have');
  }
}

// 3) STEP-UP AUTH for dangerous actions: require a recent password/OTP re-check
const requireRecentAuth = (maxAgeMs = 5 * 60 * 1000) => (req, res, next) => {
  const authAt = req.session?.reauthAt || req.auth?.reauth_at * 1000 || 0;
  if (Date.now() - authAt > maxAgeMs) {
    return next(new AppError(403, 'REAUTH_REQUIRED', 'Please confirm your password to continue'));
  }
  next();
};
router.post('/payouts/bank-account', authenticate(), requireRecentAuth(), payouts.changeBankAccount);
```

Also: **impersonation** ("login as user" for support) must be logged and visibly marked, with the original admin's ID kept in the session/token (`act` claim). Prefer **least privilege** (support gets read-only by default) and **four-eyes approval** for very sensitive actions (big refunds need a second approver).

## 30.9 Testing authorization (permission matrix)

Authorization bugs are invisible in normal testing because you test as the "right" user. Test **negative cases systematically**:

```js
// tests/authz.matrix.test.js
const cases = [
  // [role,     method,   path builder,                          expected]
  ['user',    'get',    (d) => `/api/v1/orders/${d.ownOrder}`,     200],
  ['user',    'get',    (d) => `/api/v1/orders/${d.otherOrder}`,   404],  // IDOR check
  ['support', 'get',    (d) => `/api/v1/orders/${d.otherOrder}`,   200],
  ['user',    'post',   (d) => `/api/v1/orders/${d.ownOrder}/refund`, 403],
  ['support', 'post',   (d) => `/api/v1/orders/${d.ownOrder}/refund`, 200],
  ['seller',  'patch',  (d) => `/api/v1/products/${d.otherSellersProduct}`, 403],
  ['seller',  'patch',  (d) => `/api/v1/products/${d.ownProduct}`,  200],
  [null,      'get',    (d) => `/api/v1/orders/${d.ownOrder}`,     401],  // anonymous
];

describe.each(cases)('%s %s', (role, method, pathFn, expected) => {
  test(`returns ${expected}`, async () => {
    const data = await seedScenario();                  // creates users, orders, products
    let req = request(app)[method](pathFn(data));
    if (role) req = req.set('Authorization', `Bearer ${await tokenFor(role, data)}`);
    const res = await req.send(method === 'post' ? { amountPaise: 100 } : { title: 'x' });
    expect(res.status).toBe(expected);
  });
});
```

## 30.10 Authorization checklist

1. **Deny by default.** No rule = no access.
2. Authenticate globally, then authorize **every** route (function level) **and** every record (object level).
3. Scope queries by owner/tenant. Return **404** for things the user shouldn't know exist.
4. Never take `userId`, `orgId`, `role`, `sellerId` or `price` from the request body for authorization decisions. Take them from the authenticated identity and the DB.
5. Field-level filtering on both output (serializers) and input (allowed fields per role).
6. Re-check state inside writes (TOCTOU).
7. Audit-log privileged actions. Step-up auth for dangerous ones.
8. Keep role changes effective quickly (token version bump / short TTL).
9. Automated negative tests (permission matrix, cross-tenant tests).

## 30.11 Interview follow-ups

**Q: How do you prevent IDOR?** Scope every query with the authenticated user's identity (`{ _id, userId: req.user.id }`) or a policy check after loading. Don't rely on unguessable IDs (UUIDs make guessing harder, but they leak via URLs, logs and shared links, so they're not authorization). Return 404 and test it.

**Q: RBAC vs ABAC?** RBAC grants by role and is simple and auditable, but it gets coarse (role explosion). ABAC evaluates attributes (owner, department, amount, time, status), which is fine-grained but more complex. Typically RBAC handles permissions and ABAC-style policies handle resource conditions.

**Q: 401 vs 403 vs 404 in authorization?** 401: not authenticated. 403: authenticated but not allowed (for actions/resources whose existence isn't secret). 404: hide the existence of resources the user can't access.

**Q: How do you implement multi-tenancy safely?** Verify membership per request, derive the org role from the membership, require `orgId` in every repository call, index by `orgId`, and add DB-level RLS where possible. Run cross-tenant tests.

**Q: A user's role was removed. Their JWT still says admin. What do you do?** Bump their `tokenVersion` (checked via a Redis cache) so the access token is rejected, force a refresh that reads the new role, and re-check permissions server-side for sensitive actions.

\newpage

# 31. Using Multiple CPU Cores & Scaling Node.js

## 31.1 The problem

You deploy your Express API on an 8-core server. Under load testing:

- `htop` shows **one core at 100%** and **seven cores idle**.
- p99 latency climbs, and requests start timing out at ~1,500 req/s.
- You paid for 8 cores and you're using one.

Or, in Kubernetes, someone gives each pod `cpu: 4` and sees no improvement over `cpu: 1`.

## 31.2 What is actually single-threaded?

```
One Node.js process
┌─────────────────────────────────────────────────────────────────────┐
│ MAIN THREAD (ONE):  your JavaScript, Express middleware, JSON.parse, │
│                     route handlers, the event loop                   │  <- the bottleneck for CPU work
│                                                                      │
│ libuv THREAD POOL (4 by default): fs, dns.lookup, crypto.pbkdf2,     │
│                     zlib, bcrypt (native addon)                       │
│ V8 HELPER THREADS:  garbage collection, JIT compilation              │
│ OS KERNEL:          network I/O (epoll/kqueue), no threads needed     │
└─────────────────────────────────────────────────────────────────────┘
```

So **"Node is single-threaded" means: your JavaScript runs on one thread per process.** One process can only use about **one core** for JS. To use 8 cores you need **8 JS threads**: either 8 processes or worker threads.

**First, diagnose. Which kind of load do you have?**

| Symptom | Bound by | Fix |
|---|---|---|
| CPU ~100% on one core, high event-loop lag | **CPU** (your JS) | More processes (cluster/PM2/containers); move heavy work to worker threads/queues; optimize code |
| CPU low, latency high, waiting on DB/APIs | **I/O** (dependencies) | Indexes, caching, pool sizing, timeouts. More cores won't help |
| Memory grows until a crash | Memory leak / big payloads | Heap snapshots, streaming |
| Latency spikes only on login | libuv pool saturated by bcrypt | `UV_THREADPOOL_SIZE`, more processes, rate limits |

```js
// Measure event-loop lag: the single most useful Node health metric
const { monitorEventLoopDelay } = require('node:perf_hooks');
const h = monitorEventLoopDelay({ resolution: 20 });
h.enable();
setInterval(() => {
  // p99 lag > 100ms means the main thread is too busy (CPU-bound or blocking code)
  console.log({ p50: h.percentile(50) / 1e6, p99: h.percentile(99) / 1e6, max: h.max / 1e6 }); // ms
  h.reset();
}, 10_000).unref();
// prom-client's collectDefaultMetrics() exports this automatically (nodejs_eventloop_lag_*).
```

## 31.3 The options at a glance

```
                       ┌─────────────────────────────────────────────┐
 Scale ACROSS cores    │ 1. cluster module (built-in)                 │  N processes, one port
 (same machine)        │ 2. PM2 cluster mode (cluster + management)   │
                       │ 3. Multiple containers on the same node      │
                       ├─────────────────────────────────────────────┤
 Offload CPU work      │ 4. worker_threads / Piscina pool             │  threads inside one process
 inside a process      │ 5. child_process (spawn ffmpeg, python...)   │
                       ├─────────────────────────────────────────────┤
 Scale ACROSS machines │ 6. Load balancer + many instances/pods       │  horizontal scaling
                       │ 7. Queues + separate worker fleets           │  (Chapters 9, 19, 23)
                       └─────────────────────────────────────────────┘
```

## 31.4 Option 1: The cluster module (built-in)

The **primary** process forks **N worker processes**. All workers share the **same port**. The primary accepts connections and distributes them round-robin to workers (the default on Linux).

```
                     :3000
                       │
              ┌────────┴────────┐
              │ PRIMARY process │  (doesn't run your Express app; it only manages workers)
              └─┬─────┬─────┬───┘
         ┌──────┘     │     └──────┐
     Worker 1     Worker 2     Worker N     <- each a FULL copy of your app (own memory,
     (Express)    (Express)    (Express)       own event loop, own DB pool!)
```

```js
// src/cluster.js : production-style cluster manager
const cluster = require('node:cluster');
const os = require('node:os');
const { once } = require('node:events');

// In containers, os.availableParallelism() may report the HOST's cores, not your CPU limit.
// So prefer an explicit env var (WEB_CONCURRENCY is a common convention).
const WORKERS = Number(process.env.WEB_CONCURRENCY) || os.availableParallelism();

if (cluster.isPrimary) {
  console.log(`primary ${process.pid} starting ${WORKERS} workers`);
  for (let i = 0; i < WORKERS; i++) cluster.fork();

  let shuttingDown = false;

  // ---- self-healing: restart crashed workers, with crash-loop protection ----
  let recentCrashes = [];
  cluster.on('exit', (worker, code, signal) => {
    if (worker.exitedAfterDisconnect || shuttingDown) return;   // intentional stop: don't restart
    console.error(`worker ${worker.process.pid} died (code=${code}, signal=${signal}), restarting`);
    recentCrashes = recentCrashes.filter((t) => Date.now() - t < 60_000);
    recentCrashes.push(Date.now());
    if (recentCrashes.length > 10) {
      // Crashing in a loop (bad deploy, missing env var): stop and let the orchestrator alert
      console.error('crash loop detected, exiting primary');
      process.exit(1);
    }
    cluster.fork();
  });

  // ---- zero-downtime rolling restart: `kill -USR2 <primary pid>` after deploying new code ----
  process.on('SIGUSR2', async () => {
    console.log('rolling restart');
    for (const id of Object.keys(cluster.workers)) {
      const old = cluster.workers[id];
      const fresh = cluster.fork();            // new worker loads the NEW code from disk
      await once(fresh, 'listening');          // wait until it can take traffic
      old.disconnect();                        // old worker: stop accepting, finish in-flight, exit
      await once(old, 'exit');
    }
    console.log('rolling restart complete');
  });

  // ---- graceful shutdown of the whole group ----
  process.on('SIGTERM', () => {
    shuttingDown = true;
    for (const w of Object.values(cluster.workers)) w.process.kill('SIGTERM'); // each runs its own graceful shutdown (Ch. 24)
    setTimeout(() => process.exit(0), 25_000).unref();                         // hard stop safety net
  });
} else {
  // Worker: just start the normal server (server.js with graceful shutdown from Chapter 24)
  require('./server');
}
```

Run it with `node src/cluster.js`.

**The things that break under cluster (the same issues as horizontal scaling):**

| Thing kept in process memory | Problem with N workers | Fix |
|---|---|---|
| `express-session` MemoryStore | Logged in on worker 1, logged out on worker 2 | Redis store (Ch. 28) |
| In-memory rate limiter | Each worker allows the full limit, so N× the limit | Redis limiter (Ch. 10) |
| In-memory cache (`Map`) | N copies, inconsistent invalidation | Redis, or accept short TTLs |
| `node-cron` / `setInterval` jobs | Runs **N times** | Queue scheduler / lock / a separate process (Ch. 19) |
| Socket.IO | Handshake/polling hits different workers; broadcasts miss users | `@socket.io/sticky` + Redis adapter |
| WebSocket user registry in a `Map` | Users on other workers are invisible | Redis pub/sub |
| DB pool `max: 20` | **N × 20 connections** in total | Budget the pools (Ch. 7) |

**Rule: if your app works correctly with 2 cluster workers, it's ready for 20 pods.** Cluster mode on your laptop is a great way to find statefulness bugs early.

## 31.5 Option 2: PM2 (the common choice on VMs / EC2)

PM2 is a process manager that wraps `cluster` and adds restarts, logs, monitoring, memory limits, startup scripts and zero-downtime reloads.

```js
// ecosystem.config.js
module.exports = {
  apps: [
    {
      name: 'api',
      script: 'dist/server.js',
      exec_mode: 'cluster',          // uses the Node cluster module under the hood
      instances: 'max',              // one per CPU core (or a number, e.g. 4; or -1 = cores minus 1)
      max_memory_restart: '600M',    // restart a worker that leaks past 600 MB
      kill_timeout: 20000,           // ms to wait after SIGINT before SIGKILL (graceful shutdown time)
      wait_ready: true,              // wait for process.send('ready') before routing traffic to it
      listen_timeout: 15000,
      env_production: { NODE_ENV: 'production' },
    },
    {
      name: 'worker',                // queue consumers: a SEPARATE app, fork mode
      script: 'dist/workers/index.js',
      exec_mode: 'fork',
      instances: 2,
    },
  ],
};
```

```js
// server.js: tell PM2 we're ready ONLY after DB connections are up
await connectMongo();
await redisClient.connect();
server.listen(PORT, () => {
  if (process.send) process.send('ready');   // used by wait_ready (zero-downtime reload)
});
// PM2 sends SIGINT on stop/reload by default -> handle SIGINT like SIGTERM (Chapter 24)
```

```bash
pm2 start ecosystem.config.js --env production
pm2 reload api          # ZERO-DOWNTIME: restarts workers one by one (vs "restart" = all at once)
pm2 monit               # live CPU/memory per process
pm2 logs api            # aggregated logs
pm2 save && pm2 startup # restart everything automatically after a server reboot
```

**PM2 inside Docker?** Usually **no**. In Kubernetes/ECS the orchestrator already restarts, scales and load-balances containers, so the norm is **one Node process per container** and you scale the container count. PM2 (`pm2-runtime`) in Docker is reasonable only when you run on a single big VM or a PaaS that gives you one container with many cores.

## 31.6 Option 3: Worker threads (CPU work inside the process)

Cluster gives you more processes, but each process **still blocks** while running a CPU-heavy function. If one request runs a 2-second image transformation, every other request on that worker waits. **Worker threads** run JS on **other threads** of the same process.

**Use worker threads for:** image processing (`sharp` already uses native threads), PDF generation, large JSON/CSV parsing, compression, encryption, report calculations, ML inference with JS libraries.
**Don't use them for:** I/O (DB calls, HTTP). Async I/O is already non-blocking. Threads add overhead and nothing else.

Creating a thread per request is expensive (~tens of ms + memory), so use a **pool**. **Piscina** is the standard library (maintained by Node core contributors).

```js
// src/workers/report.task.js : runs INSIDE a worker thread
// Pure CPU function: no Express, no DB connections here (each thread would need its own).
module.exports = ({ rows }) => {
  let total = 0;
  const byCategory = {};
  for (const r of rows) {                       // imagine millions of rows
    total += r.amountPaise;
    byCategory[r.category] = (byCategory[r.category] || 0) + r.amountPaise;
  }
  return { total, byCategory };                 // result is structured-cloned back to the main thread
};
```

```js
// src/lib/cpuPool.js
const path = require('node:path');
const os = require('node:os');
const Piscina = require('piscina');

const cpuPool = new Piscina({
  filename: path.resolve(__dirname, '../workers/report.task.js'),
  // Leave one core for the main event loop (and other processes on the box)
  maxThreads: Math.max(1, (Number(process.env.CPU_THREADS) || os.availableParallelism()) - 1),
  maxQueue: 200,              // BACKPRESSURE: if 200 tasks are already waiting, reject new ones
  idleTimeout: 30_000,        // kill idle threads after 30s
});
module.exports = cpuPool;
```

```js
// route
const cpuPool = require('../lib/cpuPool');

router.post('/reports/summary', authenticate(), async (req, res, next) => {
  try {
    const rows = await Sale.find({ orgId: req.tenant.orgId }).select('amountPaise category').lean();
    // Main thread stays free to serve other requests while a thread crunches numbers
    const result = await cpuPool.run({ rows }, { signal: AbortSignal.timeout(10_000) });
    res.json({ data: result });
  } catch (err) {
    if (err.message?.includes('queue is at limit')  // Piscina's maxQueue error) {
      return next(new AppError(503, 'BUSY', 'Server busy, try again shortly'));
    }
    next(err);
  }
});
```

**Data transfer cost:** arguments are copied (structured clone) between threads. Sending 500 MB to a thread is slow. Options: pass **IDs/paths** and let the thread read the data itself, use **transferable** `ArrayBuffer`s (moved, not copied), or `SharedArrayBuffer` + `Atomics` for advanced shared memory.

**Is it a request-time job at all?** If a task takes more than ~1 to 2 s, it usually belongs in a **queue** (Chapter 9): the API returns `202 Accepted` with a job ID, and a separate worker fleet processes it. Worker threads are for **short, CPU-heavy work that must answer within the request**.

## 31.7 Option 4: child processes (external programs)

To run non-JS tools (ffmpeg for video, ImageMagick, a Python ML script, LibreOffice for DOCX→PDF), spawn a child process. **Never use `exec` with user input** (shell injection). Use `spawn`/`execFile` with an argument array.

```js
const { spawn } = require('node:child_process');

function makeThumbnail(inputPath, outputPath) {
  return new Promise((resolve, reject) => {
    // Arguments as an ARRAY -> no shell -> no command injection via file names
    const p = spawn('ffmpeg', ['-y', '-i', inputPath, '-ss', '00:00:01', '-vframes', '1', outputPath], {
      timeout: 30_000,                    // kill it if it hangs
    });
    let stderr = '';
    p.stderr.on('data', (d) => { stderr += d.toString().slice(-2000); }); // keep the tail for logs
    p.on('error', reject);                // e.g. ffmpeg not installed
    p.on('close', (code) => (code === 0 ? resolve(outputPath) : reject(new Error(`ffmpeg ${code}: ${stderr}`))));
  });
}
```

## 31.8 Option 5: tuning the libuv thread pool

`bcrypt`, `crypto.pbkdf2/scrypt`, `zlib`, `fs` and `dns.lookup` share a pool of **4 threads** per process. On a login-heavy service, 100 concurrent logins means only 4 hashes run at a time, and everything else queues (including file reads!).

```bash
# Must be set BEFORE the pool is first used: set it in the environment, not late in code
UV_THREADPOOL_SIZE=16 node server.js
```

Raising it helps only up to your core count for CPU-bound hashing. More processes/pods and **login rate limits** (Chapter 10) are the real fix. Don't lower the bcrypt cost to "fix" performance, because that weakens security.

## 31.9 Option 6: horizontal scaling with containers (the modern default)

```
                Internet
                   │
        ┌──────────▼───────────┐
        │  Load Balancer (L7)  │   AWS ALB / Nginx / K8s Ingress
        └──┬───────┬───────┬───┘
           │       │       │          each pod: 1 Node process, ~1 CPU
       ┌───▼──┐┌───▼──┐┌───▼──┐       autoscaled 3 -> 30 pods by CPU / RPS / latency
       │ pod1 ││ pod2 ││ pod3 │ ...
       └──┬───┘└──┬───┘└──┬───┘
          └───────┼───────┘
     ┌────────────┼──────────────┬───────────────┐
     ▼            ▼              ▼               ▼
  MongoDB/PG    Redis       Kafka/BullMQ     Worker pods (scaled by QUEUE LAG)
  (replicas)  (shared state)                 
```

**Why one process per container instead of cluster inside a container?** The orchestrator does what cluster/PM2 do (restart, scale, balance, health checks, rolling deploys), but **across machines**. Each pod is small and identical, scaling is fine-grained, metrics are per process, and a crash affects fewer users.

**Kubernetes Deployment + autoscaler (essentials):**

```yaml
# deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata: { name: order-api }
spec:
  replicas: 3
  selector: { matchLabels: { app: order-api } }
  strategy:
    rollingUpdate: { maxUnavailable: 0, maxSurge: 1 }   # zero-downtime deploys
  template:
    metadata: { labels: { app: order-api } }
    spec:
      terminationGracePeriodSeconds: 30                 # time for graceful shutdown (Ch. 24)
      containers:
        - name: api
          image: ghcr.io/acme/order-api:3f2c1ab          # immutable tag (git SHA)
          ports: [{ containerPort: 3000 }]
          resources:
            requests: { cpu: "500m", memory: "256Mi" }   # what the scheduler reserves
            limits:   { cpu: "1",    memory: "512Mi" }   # ~1 core: right-sized for ONE Node process
          readinessProbe: { httpGet: { path: /health/ready, port: 3000 }, periodSeconds: 5 }
          livenessProbe:  { httpGet: { path: /health/live,  port: 3000 }, periodSeconds: 10 }
          env:
            - { name: NODE_OPTIONS, value: "--max-old-space-size=384" }  # heap < memory limit
---
# hpa.yaml : add pods when average CPU > 60%
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata: { name: order-api }
spec:
  scaleTargetRef: { apiVersion: apps/v1, kind: Deployment, name: order-api }
  minReplicas: 3
  maxReplicas: 30
  metrics:
    - type: Resource
      resource: { name: cpu, target: { type: Utilization, averageUtilization: 60 } }
```

Why a target of **60%** and not 90%? New pods take time to start (image pull, boot, connect to the DB). The headroom absorbs traffic while scaling happens. For **queue workers**, scale on **queue lag** instead of CPU (e.g. with **KEDA**, which reads Kafka lag/SQS depth/Redis list length).

**Nginx as a load balancer on plain VMs:**

```nginx
upstream order_api {
    least_conn;                         # send to the instance with the fewest active connections
    server 10.0.1.11:3000 max_fails=3 fail_timeout=10s;
    server 10.0.1.12:3000 max_fails=3 fail_timeout=10s;
    server 10.0.1.13:3000 max_fails=3 fail_timeout=10s;
    keepalive 64;                       # reuse upstream connections (Ch. 7)
}
server {
    listen 443 ssl http2;
    server_name api.myshop.in;
    location / {
        proxy_pass http://order_api;
        proxy_http_version 1.1;
        proxy_set_header Connection "";
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;   # app uses trust proxy
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Request-Id $request_id;                     # correlation id (Ch. 14)
        proxy_read_timeout 30s;
    }
}
```

## 31.10 Capacity planning: how many instances do I need?

**Little's Law:** `concurrent requests in the system = arrival rate × average time in system`.

Example: peak traffic of **3,000 req/s** with an average latency of **80 ms** means `3000 × 0.08 = 240` requests in flight at any moment.

**Measure one instance** with a load test at your latency target:

```bash
# autocannon: 100 concurrent connections for 30s against one instance
npx autocannon -c 100 -d 30 http://localhost:3000/api/v1/products
# k6 is more realistic for flows (login -> browse -> order), with ramps and thresholds
```

Suppose one pod sustains **600 req/s** with p99 < 200 ms. Then for 3,000 req/s you need `3000 / 600 = 5` pods, **+50% headroom** for spikes and failures → **8 pods**. Now also check the **downstream**: 8 pods × pool of 10 = 80 DB connections. Does the DB allow that (Chapter 7)? Can the DB handle the query rate? Usually the **database**, not Node, is the real limit, so caching and read replicas come next (Chapter 23).

**Vertical vs horizontal decision for Node:**

- Giving one Node process more than ~1 to 1.5 cores mostly helps GC/libuv, **not** your JS. So scale Node **horizontally** (more processes/pods), not with bigger single processes.
- Bigger machines are still useful for running **many processes** (cluster/PM2) or many pods.

## 31.11 Putting it together: a scaling playbook (what seniors expect you to say)

```
1. MEASURE   p50/p99 latency, RPS, error rate, CPU per core, event-loop lag, DB time (traces)
2. FIX CODE  blocking calls (sync fs, big JSON.parse, bad regex), N+1 queries, missing indexes
3. CACHE     Redis + HTTP/CDN caching for hot reads
4. OFFLOAD   slow work -> queues; CPU spikes inside requests -> worker-thread pool
5. USE CORES cluster/PM2 on VMs, or 1 process per container x N containers
6. SCALE OUT stateless app behind a load balancer + autoscaling (CPU/RPS; workers by queue lag)
7. PROTECT   timeouts, retries with jitter, circuit breakers, rate limits, load shedding (503)
8. DATA TIER connection budgets/PgBouncer, read replicas, then partitioning/sharding
9. REPEAT    load test before big events (sales, IPL, Diwali), watch dashboards during them
```

## 31.12 Comparison table

| Approach | Unit | Shares memory? | Crash isolation | Best for |
|---|---|---|---|---|
| `cluster` | Processes | No | Good (one worker dies) | Using all cores on one VM without extra tools |
| PM2 cluster | Processes | No | Good + auto-restart | VMs/EC2 deployments, easy ops |
| `worker_threads` / Piscina | Threads | Can (SharedArrayBuffer) | Weaker (same process) | Short CPU-heavy tasks within a request |
| `child_process` | OS processes | No | Good | Running external binaries (ffmpeg, python) |
| Containers + orchestrator | Pods/containers | No | Best (and across machines) | Modern production, autoscaling |
| Queues + worker fleet | Separate services | No | Best | Long/slow/background work |

## 31.13 Interview follow-ups

**Q: Node is single-threaded. How do you use all 8 cores?** Run multiple Node processes: the cluster module or PM2 on a VM, or one process per container and multiple containers behind a load balancer. For CPU-heavy tasks inside a request, use a worker-thread pool. And the app must be stateless (shared Redis/DB) for any of this to work correctly.

**Q: Cluster vs worker threads?** Cluster = multiple **processes** each running the whole server, which scales request handling across cores and isolates crashes. Worker threads = extra **threads** in one process for specific CPU-bound functions, with cheaper communication and optional shared memory.

**Q: How does the cluster module share one port?** The primary process listens on the port and distributes incoming connections to workers (round-robin on Linux by default), or workers share the listening handle (the Windows default).

**Q: Why might adding cores to a pod not improve throughput?** A single Node process runs JS on one thread. Extra cores only help GC/libuv. Run more processes/pods instead, or check whether you're actually I/O-bound on the database.

**Q: What breaks when you go from 1 to N instances?** In-memory sessions, caches, rate limits, cron jobs, WebSocket registries, and the total DB connection count. Move shared state to Redis/DB, use distributed schedulers/locks, and budget connection pools.

**Q: How do you do a zero-downtime deploy?** Rolling updates (K8s `maxUnavailable: 0`, `pm2 reload`, or a cluster rolling restart). Readiness probes gate traffic to new instances. Graceful shutdown drains old instances (stop accepting, finish in-flight work, close pools). Migrations must be backward compatible.

**Q: How do you decide the number of instances?** Load test one instance to find its max RPS at the target p99, apply Little's Law and the peak traffic, add 30 to 50% headroom, then verify the downstream capacity (DB connections, query throughput). Autoscale between a safe minimum and maximum.

\newpage
