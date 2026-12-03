# Part D: Deep Dives: Authentication, Authorization & Multi-Core Node

Chapter 11 gave you the overview. This part is the **full, production-style implementation** that you can copy into a project and defend line by line in an interview.

# 28. Session-Based Authentication: Complete Real-World Implementation

## 28.1 What we are building

Banking dashboards, admin panels, Django/Rails/Laravel apps, and many Indian fintech and SaaS products use this setup:

- Signup / login / logout
- Sessions stored in **Redis** (shared by all servers)
- Secure cookies (HttpOnly, Secure, SameSite)
- **Session fixation** protection
- **Idle timeout** (inactive for 30 min = logged out) **and absolute timeout** (max 7 days, even if active)
- **"Remember me"**
- **List active devices** + **logout from one device** + **logout from all devices**
- **Password change kills all other sessions**
- **Brute-force protection** (account lockout) and **timing-safe login** (no user enumeration)
- **CSRF protection**
- The frontend (React) setup and the **deployment gotchas** (Vercel + Render, cross-site cookies)

## 28.2 How sessions work internally

```
                 LOGIN
 Browser ──POST /login {email,pwd}──> API
                                       │ 1. verify password (bcrypt)
                                       │ 2. generate session id: 32+ random bytes (unguessable)
                                       │ 3. store in Redis:
                                       │      sess:Xk9a...  ->  { userId, role, createdAt, ip, ua }
                                       │      with TTL (idle timeout)
                                       │ 4. Set-Cookie: sid=s%3AXk9a....<HMAC signature>;
                                       │      HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=...
 Browser <────────────── 200 ──────────┘

                 EVERY LATER REQUEST
 Browser ──GET /orders  (Cookie: sid=...) automatically──> API
                                       │ 1. verify cookie signature (tampered? -> ignore)
                                       │ 2. GET sess:Xk9a... from Redis
                                       │      missing/expired -> not logged in (401)
                                       │ 3. req.session = { userId, role ... }
                                       │ 4. (rolling) reset TTL -> idle timer restarts

                 LOGOUT
 API: DEL sess:Xk9a...  + clear cookie  -> session is dead EVERYWHERE, instantly
```

Important points:

- The cookie holds **only a random ID**, never user data. The ID is meaningless without the server-side store.
- `express-session` **signs** the cookie with your secret (HMAC). A user can't forge or modify a session ID: the signature check fails.
- The **server is the source of truth**. Delete the Redis key and the user is logged out. That's the big advantage over JWT.
- The **default `MemoryStore` of express-session is NOT for production**. It leaks memory, and each server/worker has its own memory, so a user logged in on server 1 appears logged out on server 2.

## 28.3 Cookie attributes: know every one of them

| Attribute | What it does | Our value | Why |
|---|---|---|---|
| `HttpOnly` | JavaScript (`document.cookie`) can't read it | `true` | An XSS attack can't steal the session |
| `Secure` | Only sent over HTTPS | `true` in prod | No sniffing on public Wi-Fi |
| `SameSite=Strict` | Never sent on cross-site requests (even clicking a link from Gmail) | — | Strongest CSRF protection, but users appear logged out when arriving from external links |
| `SameSite=Lax` | Sent on top-level GET navigations from other sites, **not** on cross-site POST/fetch | **`lax`** | Good balance (the browser default today) |
| `SameSite=None` | Sent everywhere (requires `Secure`) | only if needed | Needed when frontend and API are on **different sites**. Weakest |
| `Domain` | Which hosts receive it | omit | Omitted = only the exact host. Setting `.myshop.in` shares it with all subdomains (a bigger attack surface) |
| `Path` | URL path prefix | `/` | |
| `Max-Age` / `Expires` | Lifetime | depends on "remember me" | No Max-Age = a **session cookie** that dies when the browser closes |
| `__Host-` name prefix | The browser enforces Secure + Path=/ + no Domain | `__Host-sid` | Prevents subdomain cookie-injection attacks |

**"Site" vs "origin"** (asked often): `https://app.myshop.in` and `https://api.myshop.in` are **different origins** (so CORS applies) but the **same site** (same registrable domain `myshop.in`), so `SameSite=Lax` cookies still work between them. `myshop.vercel.app` and `myshop-api.onrender.com` are **different sites**. Cookies need `SameSite=None; Secure`, and browsers increasingly **block third-party cookies** entirely. More on this in 28.11.

## 28.4 Project setup

```bash
npm i express express-session connect-redis redis bcrypt zod helmet cors
```

```js
// src/lib/redisSession.js
// We use the official "redis" (node-redis v4+) client here because connect-redis
// supports it in all recent versions.
const { createClient } = require('redis');

const redisClient = createClient({ url: process.env.REDIS_URL });
redisClient.on('error', (err) => console.error('Redis error', err));

module.exports = redisClient;   // call `await redisClient.connect()` in server.js before listen()
```

```js
// src/lib/sessionMiddleware.js
const session = require('express-session');
const { RedisStore } = require('connect-redis'); // v8 export style (v7: require('connect-redis').default)
const redisClient = require('./redisSession');
const config = require('../config');

const IDLE_TIMEOUT_MS = 30 * 60 * 1000;          // 30 minutes of inactivity

const SESSION_COOKIE_NAME = config.NODE_ENV === 'production' ? '__Host-sid' : 'sid';

const sessionMiddleware = session({
  store: new RedisStore({
    client: redisClient,
    prefix: 'sess:',          // keys look like sess:<sessionId>
    // TTL in Redis follows cookie.maxAge automatically
  }),
  name: SESSION_COOKIE_NAME,
  // An ARRAY of secrets enables SECRET ROTATION: the first one signs new cookies,
  // all of them are accepted for verification. Add the new secret first, remove the old later.
  secret: [config.SESSION_SECRET, config.SESSION_SECRET_OLD].filter(Boolean),
  resave: false,              // don't write to Redis if the session didn't change
  saveUninitialized: false,   // don't create sessions (or cookies) for anonymous visitors
  rolling: true,              // re-send cookie + refresh TTL on each response -> IDLE timeout
  cookie: {
    httpOnly: true,
    secure: config.NODE_ENV === 'production',
    sameSite: 'lax',
    path: '/',
    maxAge: IDLE_TIMEOUT_MS,
  },
});

module.exports = { sessionMiddleware, IDLE_TIMEOUT_MS, SESSION_COOKIE_NAME };
```

```js
// src/app.js (relevant parts)
const express = require('express');
const helmet = require('helmet');
const cors = require('cors');
const { sessionMiddleware } = require('./lib/sessionMiddleware');

const app = express();
// Behind Nginx/ALB the app sees plain HTTP. Without this, express-session
// refuses to set "secure" cookies because it thinks the connection isn't HTTPS.
app.set('trust proxy', 1);

app.use(helmet());
app.use(cors({
  origin: ['https://app.myshop.in'],  // EXACT origin. "*" is not allowed with credentials
  credentials: true,                  // allow the browser to send cookies
}));
app.use(express.json({ limit: '100kb' }));
app.use(sessionMiddleware);

app.use('/api/v1/auth', require('./routes/auth.routes'));
// ... other routes
module.exports = app;
```

## 28.5 Helpers: promisify the callback API

`express-session` uses callbacks. Wrap them once so the rest of the code can use `async/await`.

```js
// src/utils/sessionHelpers.js
const regenerate = (req) => new Promise((res, rej) => req.session.regenerate((e) => (e ? rej(e) : res())));
const save       = (req) => new Promise((res, rej) => req.session.save((e) => (e ? rej(e) : res())));
const destroy    = (req) => new Promise((res, rej) => req.session.destroy((e) => (e ? rej(e) : res())));
module.exports = { regenerate, save, destroy };
```

## 28.6 Tracking a user's sessions (for "devices" and "logout everywhere")

Redis stores `sess:<id>` keys, but there's no built-in way to find "all sessions of user 42". We maintain a **Redis Set** per user: `user_sessions:42 = { sid1, sid2, sid3 }`.

```js
// src/services/sessionRegistry.js
const redis = require('../lib/redisSession');

const setKey = (userId) => `user_sessions:${userId}`;

async function addSession(userId, sessionId) {
  await redis.sAdd(setKey(userId), sessionId);
  await redis.expire(setKey(userId), 60 * 60 * 24 * 30); // tidy up eventually
}

async function removeSession(userId, sessionId) {
  await redis.sRem(setKey(userId), sessionId);
}

// List active sessions with device info (for a "Where you're logged in" page)
async function listSessions(userId) {
  const ids = await redis.sMembers(setKey(userId));
  const sessions = [];
  for (const id of ids) {
    const raw = await redis.get(`sess:${id}`);   // connect-redis stores JSON strings
    if (!raw) { await redis.sRem(setKey(userId), id); continue; } // expired -> clean the set
    const s = JSON.parse(raw);
    sessions.push({ id, device: s.device, createdAt: s.createdAt, lastSeenAt: s.lastSeenAt });
  }
  return sessions;
}

// Kill every session of the user, optionally keeping the current one
async function destroyAllSessions(userId, exceptSessionId = null) {
  const ids = await redis.sMembers(setKey(userId));
  const toKill = ids.filter((id) => id !== exceptSessionId);
  if (toKill.length) {
    await redis.del(toKill.map((id) => `sess:${id}`));     // instant logout on all those devices
    await redis.sRem(setKey(userId), toKill);
  }
  return toKill.length;
}

module.exports = { addSession, removeSession, listSessions, destroyAllSessions };
```

## 28.7 Brute-force protection & timing-safe login

Two real attacks on login:

1. **Brute force / credential stuffing**: attackers try leaked passwords from other sites. We add a **per-account failure counter** in Redis (plus the per-IP rate limiter from Chapter 10).
2. **User enumeration via timing**: if the email doesn't exist, the code returns in 2 ms; if it exists, bcrypt takes 250 ms. Attackers measure this to learn which emails are registered. Fix: **always run bcrypt**, even for unknown users.

```js
// src/services/loginProtection.js
const redis = require('../lib/redisSession');

const MAX_FAILS = 5;
const LOCK_SECONDS = 15 * 60;

const failKey = (email) => `login_fail:${email}`;

async function isLocked(email) {
  const fails = Number(await redis.get(failKey(email))) || 0;
  return fails >= MAX_FAILS;
}

async function recordFailure(email) {
  const n = await redis.incr(failKey(email));          // atomic
  if (n === 1) await redis.expire(failKey(email), LOCK_SECONDS);
  return n;
}

async function clearFailures(email) {
  await redis.del(failKey(email));
}

module.exports = { isLocked, recordFailure, clearFailures, MAX_FAILS };
```

> Lockout can be abused to lock real users out (an attacker deliberately fails 5 times). Real systems prefer **progressive delays** or a **CAPTCHA after N failures**, and notify the user by email.

## 28.8 The auth routes (complete)

```js
// src/controllers/sessionAuth.controller.js
const bcrypt = require('bcrypt');
const { z } = require('zod');
const User = require('../models/User');
const AppError = require('../utils/AppError');
const { regenerate, save, destroy } = require('../utils/sessionHelpers');
const { SESSION_COOKIE_NAME } = require('../lib/sessionMiddleware');
const registry = require('../services/sessionRegistry');
const protection = require('../services/loginProtection');

const BCRYPT_COST = 12;
// A real bcrypt hash of a random string, used to "waste" the same time for unknown emails
const DUMMY_HASH = bcrypt.hashSync('timing-attack-dummy-password', BCRYPT_COST);

const REMEMBER_ME_MS = 30 * 24 * 60 * 60 * 1000;     // 30 days
const ABSOLUTE_TIMEOUT_MS = 7 * 24 * 60 * 60 * 1000; // a normal session lives max 7 days

const signupSchema = z.object({
  name: z.string().trim().min(1).max(80),
  email: z.string().trim().toLowerCase().email().max(254),
  // Length matters more than complexity rules (NIST guidance). Max 72: bcrypt ignores bytes beyond 72.
  password: z.string().min(10).max(72),
}).strict();

const loginSchema = z.object({
  email: z.string().trim().toLowerCase().email(),
  password: z.string().min(1).max(72),
  rememberMe: z.boolean().optional().default(false),
}).strict();

// ---------- helper: create a logged-in session ----------
async function startSession(req, user, { rememberMe = false } = {}) {
  // 1. SESSION FIXATION defence: throw away the old (pre-login) session id and get a new one.
  //    Otherwise an attacker who planted a known session id in the victim's browser
  //    would be logged in as the victim once the victim logs in.
  await regenerate(req);

  // 2. Store the MINIMUM needed. Load the rest from the DB when needed.
  req.session.userId = user.id;
  req.session.role = user.role;
  req.session.authVersion = user.authVersion;   // see "password change" below
  req.session.createdAt = Date.now();            // for the absolute timeout
  req.session.lastSeenAt = Date.now();
  req.session.rememberMe = rememberMe;
  req.session.device = {
    userAgent: req.get('User-Agent')?.slice(0, 200),
    ip: req.ip,
  };

  // 3. "Remember me" = a longer-living cookie. Otherwise keep the default idle timeout.
  if (rememberMe) req.session.cookie.maxAge = REMEMBER_ME_MS;

  await save(req);                                // persist to Redis BEFORE responding
  await registry.addSession(user.id, req.sessionID);
}

// ---------- POST /signup ----------
exports.signup = async (req, res) => {
  const { name, email, password } = signupSchema.parse(req.body);
  const passwordHash = await bcrypt.hash(password, BCRYPT_COST);
  let user;
  try {
    user = await User.create({ name, email, passwordHash, role: 'user', authVersion: 1 });
  } catch (err) {
    // Unique index on email. (Product decision: some apps say "check your email" to avoid
    // revealing that the email exists. Signup usually reveals it anyway.)
    if (err.code === 11000) throw new AppError(409, 'EMAIL_TAKEN', 'Email already registered');
    throw err;
  }
  await startSession(req, user);
  res.status(201).json({ data: { id: user.id, name: user.name, email: user.email } });
};

// ---------- POST /login ----------
exports.login = async (req, res) => {
  const { email, password, rememberMe } = loginSchema.parse(req.body);

  if (await protection.isLocked(email)) {
    throw new AppError(429, 'ACCOUNT_LOCKED', 'Too many failed attempts. Try again in 15 minutes.');
  }

  // passwordHash has select:false in the schema, so we ask for it explicitly
  const user = await User.findOne({ email }).select('+passwordHash');

  // ALWAYS run bcrypt: same response time whether or not the user exists
  const passwordOk = await bcrypt.compare(password, user?.passwordHash ?? DUMMY_HASH);

  if (!user || !passwordOk) {
    await protection.recordFailure(email);
    // SAME message for both cases -> no user enumeration
    throw new AppError(401, 'INVALID_CREDENTIALS', 'Invalid email or password');
  }
  if (user.status === 'banned') throw new AppError(403, 'ACCOUNT_DISABLED', 'Account disabled');

  await protection.clearFailures(email);
  await startSession(req, user, { rememberMe });
  res.json({ data: { id: user.id, name: user.name, role: user.role } });
};

// ---------- GET /me ----------
exports.me = async (req, res) => {
  const user = await User.findById(req.session.userId).select('name email role').lean();
  res.json({ data: user });
};

// ---------- POST /logout ----------
exports.logout = async (req, res) => {
  const { userId } = req.session;
  const sid = req.sessionID;
  await destroy(req);                                   // DEL sess:<id> in Redis
  if (userId) await registry.removeSession(userId, sid);
  // Clear the cookie with the SAME attributes it was set with, or the browser keeps it
  res.clearCookie(SESSION_COOKIE_NAME, {
    path: '/', httpOnly: true, sameSite: 'lax', secure: process.env.NODE_ENV === 'production',
  });
  res.status(204).end();
};

// ---------- GET /sessions : "devices where you're logged in" ----------
exports.listSessions = async (req, res) => {
  const sessions = await registry.listSessions(req.session.userId);
  res.json({ data: sessions.map((s) => ({ ...s, current: s.id === req.sessionID })) });
};

// ---------- POST /logout-all : logout everywhere except here ----------
exports.logoutOthers = async (req, res) => {
  const killed = await registry.destroyAllSessions(req.session.userId, req.sessionID);
  res.json({ data: { loggedOutDevices: killed } });
};

// ---------- POST /change-password ----------
exports.changePassword = async (req, res) => {
  const { currentPassword, newPassword } = z.object({
    currentPassword: z.string().min(1).max(72),
    newPassword: z.string().min(10).max(72),
  }).strict().parse(req.body);

  const user = await User.findById(req.session.userId).select('+passwordHash');
  if (!(await bcrypt.compare(currentPassword, user.passwordHash))) {
    throw new AppError(401, 'INVALID_CREDENTIALS', 'Current password is wrong');
  }
  user.passwordHash = await bcrypt.hash(newPassword, BCRYPT_COST);
  user.authVersion += 1;          // any session carrying the old version becomes invalid
  await user.save();

  // Common real-world behaviour: kill all OTHER sessions (maybe one was the attacker!)
  await registry.destroyAllSessions(user.id, req.sessionID);
  // And rotate the current session id as well (privilege change -> new id)
  const oldSid = req.sessionID;
  await startSession(req, user, { rememberMe: req.session.rememberMe });
  await registry.removeSession(user.id, oldSid);

  res.json({ data: { ok: true } });
};
```

And the endpoint that logs out exactly one device (add it to the same controller):

```js
exports.revokeSession = async (req, res) => {
  const userId = req.session.userId;
  const targetId = req.params.id;
  const owned = (await registry.listSessions(userId)).some((s) => s.id === targetId);
  if (!owned) throw new AppError(404, 'NOT_FOUND', 'Session not found');

  const redis = require('../lib/redisSession');
  await redis.del(`sess:${targetId}`);               // that device is now logged out
  await registry.removeSession(userId, targetId);
  res.status(204).end();
};
```

## 28.9 The `requireAuth` middleware (with idle + absolute timeout)

```js
// src/middlewares/requireSession.js
const AppError = require('../utils/AppError');
const User = require('../models/User');
const { destroy } = require('../utils/sessionHelpers');
const registry = require('../services/sessionRegistry');

const ABSOLUTE_TIMEOUT_MS = 7 * 24 * 60 * 60 * 1000;
const REMEMBER_ME_ABSOLUTE_MS = 30 * 24 * 60 * 60 * 1000;

module.exports = async function requireSession(req, res, next) {
  try {
    const s = req.session;
    if (!s?.userId) throw new AppError(401, 'UNAUTHENTICATED', 'Please log in');

    // ABSOLUTE timeout: even an active session must re-login eventually.
    // (The IDLE timeout is handled by Redis TTL + rolling cookie.)
    const maxAge = s.rememberMe ? REMEMBER_ME_ABSOLUTE_MS : ABSOLUTE_TIMEOUT_MS;
    if (Date.now() - s.createdAt > maxAge) {
      const { userId } = s;
      const sid = req.sessionID;
      await destroy(req);
      await registry.removeSession(userId, sid);
      throw new AppError(401, 'SESSION_EXPIRED', 'Session expired, please log in again');
    }

    // Optional but common: re-check the user is still allowed (banned? password changed?)
    // Cheap with a lean, projected query, or cache it in Redis for ~60s.
    const user = await User.findById(s.userId).select('status authVersion role').lean();
    if (!user || user.status === 'banned' || user.authVersion !== s.authVersion) {
      await destroy(req);
      throw new AppError(401, 'SESSION_REVOKED', 'Please log in again');
    }

    // Keep the role fresh (an admin may have changed it)
    req.user = { id: s.userId, role: user.role };

    // Update "last seen" at most once a minute (avoid a Redis write on every request)
    if (Date.now() - (s.lastSeenAt || 0) > 60_000) s.lastSeenAt = Date.now();

    next();
  } catch (err) {
    next(err);
  }
};
```

## 28.10 CSRF protection for cookie-based auth

**The attack:** the user is logged in to `myshop.in`. They visit `evil.com`, which has a hidden form that auto-submits `POST https://api.myshop.in/api/v1/account/email` with `email=attacker@evil.com`. The browser **automatically attaches the session cookie**, so the request is authenticated and the attacker takes over the account.

**Layers of defence (use at least the first two):**

1. `SameSite=Lax` cookies: the browser won't attach the cookie to cross-site POSTs. This blocks most CSRF today.
2. **Origin/Referer check** on state-changing requests.
3. **CSRF token** (the synchronizer token pattern), for defence-in-depth and older browsers.
4. Never change state on `GET`.

> The old `csurf` package is **deprecated**. It's easy to implement yourself:

```js
// src/middlewares/csrf.js
const crypto = require('node:crypto');
const AppError = require('../utils/AppError');

const SAFE_METHODS = new Set(['GET', 'HEAD', 'OPTIONS']);
const ALLOWED_ORIGINS = new Set(['https://app.myshop.in']);

// GET /api/v1/auth/csrf-token -> the frontend calls this once and keeps the token in memory
function issueCsrfToken(req, res) {
  if (!req.session.csrfToken) {
    req.session.csrfToken = crypto.randomBytes(32).toString('base64url'); // stored server-side
  }
  res.json({ csrfToken: req.session.csrfToken });
}

function csrfProtection(req, res, next) {
  if (SAFE_METHODS.has(req.method)) return next();

  // Layer 2: Origin check. Browsers always send Origin on cross-origin POSTs.
  const origin = req.get('Origin');
  if (origin && !ALLOWED_ORIGINS.has(origin)) {
    return next(new AppError(403, 'CSRF_ORIGIN', 'Bad origin'));
  }

  // Layer 3: token check. evil.com cannot read our token (Same-Origin Policy),
  // so it cannot put it in the header.
  const sent = req.get('X-CSRF-Token') || '';
  const expected = req.session?.csrfToken || '';
  const ok = sent.length === expected.length && expected.length > 0 &&
    crypto.timingSafeEqual(Buffer.from(sent), Buffer.from(expected));
  if (!ok) return next(new AppError(403, 'CSRF_TOKEN', 'Invalid CSRF token'));
  next();
}

module.exports = { issueCsrfToken, csrfProtection };
```

```js
// src/routes/auth.routes.js
const router = require('express').Router();
const c = require('../controllers/sessionAuth.controller');
const requireSession = require('../middlewares/requireSession');
const { issueCsrfToken, csrfProtection } = require('../middlewares/csrf');
const rateLimiter = require('../middlewares/rateLimiter');

const loginLimiter = rateLimiter({ name: 'login-ip', capacity: 10, refillPerSec: 10 / 60, keyFn: (r) => r.ip });

// Login/signup happen BEFORE a session exists -> protected by SameSite + Origin + rate limit
router.post('/signup', loginLimiter, c.signup);
router.post('/login', loginLimiter, c.login);

router.get('/csrf-token', requireSession, issueCsrfToken);
router.get('/me', requireSession, c.me);
router.post('/logout', requireSession, csrfProtection, c.logout);
router.get('/sessions', requireSession, c.listSessions);
router.delete('/sessions/:id', requireSession, csrfProtection, c.revokeSession);
router.post('/logout-all', requireSession, csrfProtection, c.logoutOthers);
router.post('/change-password', requireSession, csrfProtection, c.changePassword);

module.exports = router;
```

Note: the `csrfToken` must be issued **after** login, because `regenerate()` creates a new session (and so a new token).

## 28.11 Frontend (React) and deployment gotchas

```js
// src/api.js (React)
import axios from 'axios';

export const api = axios.create({
  baseURL: 'https://api.myshop.in/api/v1',
  withCredentials: true,        // REQUIRED: send/receive cookies cross-origin
});

let csrfToken = null;
export async function loadCsrf() {
  const { data } = await api.get('/auth/csrf-token');
  csrfToken = data.csrfToken;
}

// Attach the CSRF token to every state-changing request
api.interceptors.request.use((config) => {
  if (csrfToken && !['get', 'head', 'options'].includes(config.method)) {
    config.headers['X-CSRF-Token'] = csrfToken;
  }
  return config;
});

// Session expired anywhere -> go to login
api.interceptors.response.use(undefined, (err) => {
  if (err.response?.status === 401) window.location.href = '/login';
  return Promise.reject(err);
});
// With fetch(): fetch(url, { credentials: 'include' })
```

**The #1 deployment bug for MERN freshers:** "Login works on localhost but not after deploying to Vercel (frontend) + Render (backend)."

Why: `myshop.vercel.app` and `myshop-api.onrender.com` are **different sites**, so:

- the cookie needs `SameSite=None; Secure`,
- CORS needs the exact origin + `credentials: true`,
- `app.set('trust proxy', 1)` is needed or the Secure cookie isn't set,
- and even then, **Safari and some Chrome settings block third-party cookies**.

**Real fix:** put both on the **same site**: `app.myshop.in` + `api.myshop.in` (custom domain), or use the frontend host's **proxy/rewrites** (e.g. Vercel `rewrites` `/api/*` → backend) so the browser sees only one origin. Then `SameSite=Lax` works.

## 28.12 Scaling sessions

- All servers share one **Redis**, so any instance can serve any user (no sticky sessions needed).
- Redis becomes critical. Use a replicated/managed Redis (ElastiCache, Upstash, Redis Cloud). If Redis is down, **nobody is logged in**. That's the trade-off of stateful auth.
- Each authenticated request costs one Redis GET (~0.3 to 1 ms). That's fine for almost everyone. If not, cache the session in-process for a few seconds.
- Memory: about 1 KB per session × 1 million sessions ≈ 1 GB of Redis. Keep sessions small.

## 28.13 Interview follow-ups

**Q: What is session fixation and how do you prevent it?** An attacker makes the victim use a session ID the attacker knows (via a link or a subdomain-set cookie). After the victim logs in, the attacker shares the authenticated session. Prevent it by **regenerating the session ID on login** and on privilege changes, and use `__Host-` cookies.

**Q: Idle vs absolute timeout?** Idle: logout after N minutes of inactivity (rolling TTL). Absolute: maximum lifetime no matter what (a stored `createdAt` check). Banks use short idle timeouts (5 to 15 min).

**Q: How do you implement "logout from all devices" with sessions?** Keep a per-user set of session IDs (or store `userId` in an indexed DB sessions table) and delete them all. With an `authVersion` on the user, bumping it invalidates every session on its next request.

**Q: Why is MemoryStore bad?** It leaks memory, sessions are lost on restart, and they aren't shared across processes, cluster workers or servers.

**Q: Do you need CSRF protection if you use SameSite=Lax?** Lax blocks most cases, but defence-in-depth (Origin checks, CSRF tokens) is still recommended: GET endpoints that change state, older browsers, and same-site subdomain attacks (a compromised `blog.myshop.in` counts as *same site*!).

\newpage

# 29. JWT Access + Refresh Tokens: Complete Real-World Implementation

## 29.1 What we are building

This is the pattern used by most modern SPAs + mobile apps + microservice backends (it's how Auth0, Firebase, Cognito and Keycloak work):

- **Access token**: a JWT, short-lived (**10 to 15 min**), sent as `Authorization: Bearer ...`, verified **without a DB call**.
- **Refresh token**: a **random opaque string** (not a JWT), long-lived (**days/weeks**), stored **hashed** in the DB, used only on `/auth/refresh`.
- **Rotation**: every refresh returns a **new** refresh token, and the old one dies.
- **Reuse detection**: if an old refresh token is used again, assume theft and kill the whole login session (the "family").
- **Race-safe refresh** (multiple tabs / parallel requests).
- Device sessions list, logout, logout-all, password change.
- **Instant revocation** of access tokens when needed (denylist).
- **RS256 + key rotation + JWKS** so other services can verify tokens.
- Different delivery for **web** (HttpOnly cookie) and **mobile** (secure storage).
- The **frontend interceptor** that refreshes automatically.

## 29.2 Why two tokens? (Understand this deeply)

| | Access token | Refresh token |
|---|---|---|
| Purpose | Prove identity on **every API call** | Get a new access token |
| Lifetime | Short: 5 to 15 min | Long: 7 to 90 days |
| Format | JWT (self-contained, signed) | Random string (opaque) |
| Verified by | Signature check, **no DB** | **DB lookup** (can be revoked) |
| Sent to | Every API | Only `POST /auth/refresh` |
| If stolen | Useful for ≤15 min | Rotation + reuse detection limit the damage |

**The trade-off it solves:** we want **fast, stateless verification** (JWT) on every request, **and** the ability to **revoke** (logout, ban, theft). Short access tokens limit the damage window, and the refresh token gives a **revocation checkpoint** every 15 minutes. So we get **"stateless 99% of the time, stateful every 15 minutes"**.

## 29.3 JWT anatomy & claims

```
eyJhbGciOiJSUzI1NiIsImtpZCI6IjIwMjYtMTEifQ . eyJzdWIiOiI2NGYx...  . SflKxwRJSMeKKF2QT4fwpMeJf36P...
        HEADER (base64url)                      PAYLOAD (base64url)        SIGNATURE
{ "alg": "RS256", "typ": "JWT", "kid": "2026-11" }

{
  "iss": "https://auth.myshop.in",   issuer: who created it
  "aud": "myshop-api",               audience: who it's meant for (reject tokens meant for others!)
  "sub": "64f1c2...",                subject: the user id
  "iat": 1764662400,                 issued at (seconds)
  "nbf": 1764662400,                 not valid before
  "exp": 1764663300,                 expiry (iat + 15 min)
  "jti": "9b1d...",                  unique token id (for denylisting)
  "sid": "fam_3c9...",               our custom claim: login session (refresh family) id
  "role": "user",                    custom claim (keep it small!)
  "ver": 3                           custom claim: user's tokenVersion
}
```

Remember: the payload is only **base64url-encoded**, not encrypted. Paste any JWT into jwt.io and you can read it. Never put passwords, OTPs, Aadhaar/PAN numbers, addresses or anything secret in it.

**Signing algorithms:**

| Alg | Type | Key | When |
|---|---|---|---|
| HS256 | HMAC (symmetric) | One shared secret signs **and** verifies | Monolith: the same app issues and verifies |
| RS256 | RSA (asymmetric) | Private key signs, **public key verifies** | Many services verify, only the auth service signs |
| ES256 / EdDSA | Elliptic curve (asymmetric) | Same idea, smaller keys/signatures, faster | Modern choice |

With HS256 across 10 microservices, **every service holds the secret** and can therefore **mint tokens**. One compromised service compromises all of them. That's why asymmetric keys are preferred in microservices.

## 29.4 Delivery patterns: where tokens live

```
PATTERN A: Web SPA (recommended)
  access token  -> JS memory (a variable / React state). Lost on page reload -> silently refresh.
  refresh token -> HttpOnly; Secure; SameSite=Strict cookie; Path=/api/v1/auth
                   JS can never read it (XSS-safe). The browser sends it ONLY to the auth path.

PATTERN B: Mobile app (React Native / Android / iOS)
  both tokens -> OS secure storage (iOS Keychain, Android Keystore / EncryptedSharedPreferences)
  refresh token sent in the JSON body of /auth/refresh (no cookies in native apps)

PATTERN C: BFF (Backend-For-Frontend), the most secure for high-risk web apps
  The browser has ONLY a session cookie to a small backend (the BFF).
  The BFF holds the access/refresh tokens server-side and calls the APIs.
  -> no tokens in the browser at all. Used by banks; recommended by the IETF's
     OAuth "browser-based apps" guidance.
```

**Why not `localStorage`?** Any XSS (a malicious npm package, an injected script, a compromised CDN script) can read it and send it to an attacker, who can then use it **from their own machine**. HttpOnly cookies can't be exfiltrated by JS. (XSS can still *make requests* as the user while the page is open, so XSS must be prevented anyway, but the attacker can't steal a long-lived token.)

## 29.5 Data model

```js
// src/models/User.js
const userSchema = new mongoose.Schema({
  name: String,
  email: { type: String, unique: true, lowercase: true, trim: true },
  passwordHash: { type: String, select: false },
  role: { type: String, enum: ['user', 'seller', 'support', 'admin'], default: 'user' },
  status: { type: String, enum: ['active', 'banned'], default: 'active' },
  tokenVersion: { type: Number, default: 0 },   // bump -> all access tokens with an older "ver" die
}, { timestamps: true });
```

```js
// src/models/RefreshToken.js
// One document per ISSUED refresh token. All tokens from one login share a familyId.
const refreshTokenSchema = new mongoose.Schema({
  userId:   { type: mongoose.Schema.Types.ObjectId, ref: 'User', required: true, index: true },
  familyId: { type: String, required: true, index: true },   // = one login session / device
  tokenHash:{ type: String, required: true, unique: true },  // SHA-256 of the token, never the raw token
  expiresAt:{ type: Date, required: true },                  // sliding (idle) expiry
  familyExpiresAt: { type: Date, required: true },           // absolute expiry of the whole login
  revokedAt:    { type: Date, default: null },
  revokeReason: { type: String, enum: ['rotated', 'logout', 'logout_all', 'reuse_detected', 'password_change', 'admin'], default: null },
  device: { userAgent: String, ip: String },
  createdAt: { type: Date, default: Date.now },
});
// Auto-delete documents some time after they expire (keeps the collection small)
refreshTokenSchema.index({ familyExpiresAt: 1 }, { expireAfterSeconds: 7 * 24 * 3600 });

module.exports = mongoose.model('RefreshToken', refreshTokenSchema);
```

**Why hash the refresh token in the DB?** If the database leaks (backup stolen, SQL injection elsewhere), raw refresh tokens would let attackers log in as everyone. SHA-256 is fine here (no bcrypt needed): the token is 256+ bits of randomness, so it can't be brute-forced.

## 29.6 Keys: RS256 with rotation (kid) and a JWKS endpoint

```bash
# Generate a key pair (do this per rotation; store in a secrets manager, NOT in git)
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -out private-2026-11.pem
openssl rsa -in private-2026-11.pem -pubout -out public-2026-11.pem
```

```js
// src/lib/keys.js
const crypto = require('node:crypto');

// Loaded from env/secrets manager. NEWEST key first: it signs new tokens.
// Older keys stay here (verify-only) until all tokens signed by them have expired (> 15 min).
const keyRing = JSON.parse(process.env.JWT_KEYS_JSON);
// e.g. [{ "kid": "2026-11", "privatePem": "-----BEGIN PRIVATE KEY-----..." },
//       { "kid": "2026-08", "privatePem": "..." }]

const keys = keyRing.map(({ kid, privatePem }) => {
  const privateKey = crypto.createPrivateKey(privatePem);
  const publicKey = crypto.createPublicKey(privateKey);       // derive the public key
  return { kid, privateKey, publicKey };
});

const signingKey = keys[0];
const findPublicKey = (kid) => keys.find((k) => k.kid === kid)?.publicKey;

// Public keys in JWK format: other services fetch this to verify our tokens
function jwks() {
  return {
    keys: keys.map(({ kid, publicKey }) => ({
      ...publicKey.export({ format: 'jwk' }),   // { kty, n, e }
      kid, alg: 'RS256', use: 'sig',
    })),
  };
}

module.exports = { signingKey, findPublicKey, jwks };
```

```js
// Public endpoint (standard path). Other services cache it for a few minutes.
app.get('/.well-known/jwks.json', (req, res) => {
  res.set('Cache-Control', 'public, max-age=300');
  res.json(require('./lib/keys').jwks());
});
```

**Key rotation procedure (real-world):** (1) generate a new key and add it at the **front** of the ring, (2) deploy. New tokens get the new `kid`, and old tokens still verify with the old key. (3) After the max access-token lifetime has passed, remove the old key. If a key is **leaked**, remove it immediately: everyone with tokens signed by it must refresh.

## 29.7 Token service

```js
// src/services/token.service.js
const crypto = require('node:crypto');
const jwt = require('jsonwebtoken');
const { signingKey, findPublicKey } = require('../lib/keys');
const RefreshToken = require('../models/RefreshToken');
const AppError = require('../utils/AppError');

const ISSUER = 'https://auth.myshop.in';
const AUDIENCE = 'myshop-api';
const ACCESS_TTL_SEC = 15 * 60;                     // 15 minutes
const REFRESH_IDLE_MS = 14 * 24 * 3600 * 1000;      // unused for 14 days -> expired
const REFRESH_ABSOLUTE_MS = 60 * 24 * 3600 * 1000;  // must log in again after 60 days, no matter what
const ROTATION_GRACE_MS = 10 * 1000;                // see the "race" section

const sha256 = (s) => crypto.createHash('sha256').update(s).digest('hex');
const newOpaqueToken = () => crypto.randomBytes(48).toString('base64url'); // 384 bits of randomness

// ---------- ACCESS TOKEN ----------
function signAccessToken(user, familyId) {
  return jwt.sign(
    { role: user.role, ver: user.tokenVersion, sid: familyId },
    signingKey.privateKey,
    {
      algorithm: 'RS256',
      keyid: signingKey.kid,            // header.kid -> verifier knows which key to use
      subject: String(user._id),
      issuer: ISSUER,
      audience: AUDIENCE,
      expiresIn: ACCESS_TTL_SEC,
      jwtid: crypto.randomUUID(),       // jti: for denylisting a single token
    }
  );
}

function verifyAccessToken(token) {
  // Read the header WITHOUT trusting it, just to pick the key
  const decoded = jwt.decode(token, { complete: true });
  const publicKey = decoded && findPublicKey(decoded.header.kid);
  if (!publicKey) throw new AppError(401, 'INVALID_TOKEN', 'Invalid token');

  return jwt.verify(token, publicKey, {
    algorithms: ['RS256'],   // PIN IT. Never let the token choose (prevents alg:none / HS256-confusion attacks)
    issuer: ISSUER,
    audience: AUDIENCE,
    clockTolerance: 5,       // allow 5s clock skew between servers
  });
}

// ---------- REFRESH TOKEN ----------
async function createRefreshToken({ userId, familyId, familyExpiresAt, device }) {
  const token = newOpaqueToken();
  const now = Date.now();
  await RefreshToken.create({
    userId,
    familyId,
    tokenHash: sha256(token),
    // sliding expiry, but never beyond the family's absolute expiry
    expiresAt: new Date(Math.min(now + REFRESH_IDLE_MS, familyExpiresAt.getTime())),
    familyExpiresAt,
    device,
  });
  return token;   // the RAW token goes to the client only; we keep only the hash
}

// Called at LOGIN: starts a new family (a new "device session")
async function startFamily(user, device) {
  const familyId = `fam_${crypto.randomUUID()}`;
  const familyExpiresAt = new Date(Date.now() + REFRESH_ABSOLUTE_MS);
  const refreshToken = await createRefreshToken({ userId: user._id, familyId, familyExpiresAt, device });
  return { familyId, familyExpiresAt, refreshToken, accessToken: signAccessToken(user, familyId) };
}

async function revokeFamily(familyId, reason) {
  await RefreshToken.updateMany(
    { familyId, revokedAt: null },
    { $set: { revokedAt: new Date(), revokeReason: reason } }
  );
}

async function revokeAllForUser(userId, reason) {
  await RefreshToken.updateMany(
    { userId, revokedAt: null },
    { $set: { revokedAt: new Date(), revokeReason: reason } }
  );
}

module.exports = {
  ACCESS_TTL_SEC, ROTATION_GRACE_MS, sha256,
  signAccessToken, verifyAccessToken, createRefreshToken, startFamily, revokeFamily, revokeAllForUser,
};
```

## 29.8 Refresh with rotation, reuse detection and the multi-tab race

**The race problem (real-world bug):** the access token expires. The user has 3 tabs open (or the app fires 5 API calls at once). All of them get 401 and all call `/refresh` with the **same** refresh token at the same time. The first call rotates it. The others now present an **already-rotated** token, which looks exactly like **theft**, so naive reuse detection logs the user out of everything. Users get randomly logged out.

**Two-part fix:**

1. **Client**: single-flight refresh. Only one refresh runs at a time, and other requests wait for it (see 29.11).
2. **Server**: a short **grace window**. If a token was rotated less than ~10 s ago, answer `409 REFRESH_RACE` (no family kill). The client then retries with the latest cookie, which the browser already updated from the first response.

```
          ┌─────────────────────── POST /auth/refresh ───────────────────────┐
          │ hash = sha256(presented token)                                    │
          │ record = find by hash                                             │
          │   not found ─────────────────────────────────> 401 (login again)  │
          │   revoked?                                                        │
          │     reason=rotated AND < 10s ago ────────────> 409 REFRESH_RACE   │
          │     otherwise ─> REUSE! revoke whole family ─> 401 + security log │
          │   expired (idle or absolute) ─────────────────> 401               │
          │   atomic: revoke THIS record (where revokedAt=null)               │
          │     0 rows updated (lost the race) ──────────> 409 REFRESH_RACE   │
          │   user banned / missing ──> revoke family ───> 401                │
          │   issue new refresh (same family) + new access token ──> 200      │
          └───────────────────────────────────────────────────────────────────┘
```

```js
// src/services/refresh.service.js
const RefreshToken = require('../models/RefreshToken');
const User = require('../models/User');
const AppError = require('../utils/AppError');
const t = require('./token.service');
const logger = require('../lib/logger');

async function rotate(presentedToken, device) {
  if (!presentedToken) throw new AppError(401, 'NO_REFRESH_TOKEN', 'Please log in');

  const record = await RefreshToken.findOne({ tokenHash: t.sha256(presentedToken) }).lean();
  if (!record) throw new AppError(401, 'INVALID_REFRESH_TOKEN', 'Please log in');

  // ---- already revoked: race or theft? ----
  if (record.revokedAt) {
    const age = Date.now() - new Date(record.revokedAt).getTime();
    if (record.revokeReason === 'rotated' && age < t.ROTATION_GRACE_MS) {
      throw new AppError(409, 'REFRESH_RACE', 'Token was just rotated, retry');
    }
    if (record.revokeReason === 'rotated') {
      // An OLD token from a rotated chain came back after the grace window.
      // Either the legit client or an attacker has a copy -> we can't tell -> kill the family.
      await t.revokeFamily(record.familyId, 'reuse_detected');
      logger.warn({ userId: record.userId, familyId: record.familyId, ip: device.ip },
        'SECURITY: refresh token reuse detected, family revoked');
      // (Real systems also email the user: "Suspicious activity on your account")
    }
    throw new AppError(401, 'SESSION_REVOKED', 'Please log in again');
  }

  // ---- expiry checks ----
  const now = new Date();
  if (record.expiresAt < now || record.familyExpiresAt < now) {
    throw new AppError(401, 'REFRESH_EXPIRED', 'Session expired, please log in again');
  }

  // ---- atomically claim this token (only ONE concurrent request can win) ----
  const claimed = await RefreshToken.updateOne(
    { _id: record._id, revokedAt: null },
    { $set: { revokedAt: now, revokeReason: 'rotated' } }
  );
  if (claimed.modifiedCount === 0) throw new AppError(409, 'REFRESH_RACE', 'Retry');

  // ---- is the user still allowed in? (refresh is our revocation checkpoint) ----
  const user = await User.findById(record.userId).select('role status tokenVersion').lean();
  if (!user || user.status !== 'active') {
    await t.revokeFamily(record.familyId, 'admin');
    throw new AppError(401, 'ACCOUNT_DISABLED', 'Account disabled');
  }

  // ---- issue the new pair (same family, same absolute expiry) ----
  const refreshToken = await t.createRefreshToken({
    userId: user._id,
    familyId: record.familyId,
    familyExpiresAt: record.familyExpiresAt,
    device,
  });
  const accessToken = t.signAccessToken(user, record.familyId);
  return { accessToken, refreshToken, familyExpiresAt: record.familyExpiresAt };
}

module.exports = { rotate };
```

## 29.9 Controllers & routes

```js
// src/controllers/jwtAuth.controller.js
const bcrypt = require('bcrypt');
const { z } = require('zod');
const User = require('../models/User');
const RefreshToken = require('../models/RefreshToken');
const AppError = require('../utils/AppError');
const t = require('../services/token.service');
const { rotate } = require('../services/refresh.service');
const denylist = require('../services/denylist.service');
const protection = require('../services/loginProtection');   // same as Chapter 28

const DUMMY_HASH = bcrypt.hashSync('dummy-password-for-timing', 12);
const REFRESH_COOKIE = 'refresh_token';
const REFRESH_COOKIE_PATH = '/api/v1/auth';   // the browser sends it ONLY to auth endpoints

const isMobile = (req) => req.get('X-Client-Type') === 'mobile';
const deviceOf = (req) => ({ userAgent: req.get('User-Agent')?.slice(0, 200), ip: req.ip });

function sendTokens(req, res, status, { accessToken, refreshToken, familyExpiresAt }) {
  const body = { accessToken, tokenType: 'Bearer', expiresIn: t.ACCESS_TTL_SEC };
  if (isMobile(req)) {
    // Native apps: return the refresh token in the body -> stored in Keychain/Keystore
    body.refreshToken = refreshToken;
  } else {
    // Browsers: refresh token ONLY in an HttpOnly cookie, never visible to JS
    res.cookie(REFRESH_COOKIE, refreshToken, {
      httpOnly: true,
      secure: true,
      sameSite: 'strict',                // only same-site requests carry it
      path: REFRESH_COOKIE_PATH,
      expires: new Date(familyExpiresAt),
    });
  }
  res.set('Cache-Control', 'no-store');  // never cache token responses
  return res.status(status).json({ data: body });
}

const readRefreshToken = (req) => (isMobile(req) ? req.body?.refreshToken : req.cookies?.[REFRESH_COOKIE]);

// POST /auth/login
exports.login = async (req, res) => {
  const { email, password } = z.object({
    email: z.string().trim().toLowerCase().email(),
    password: z.string().min(1).max(72),
  }).strict().parse(req.body);

  if (await protection.isLocked(email)) throw new AppError(429, 'ACCOUNT_LOCKED', 'Try again later');

  const user = await User.findOne({ email }).select('+passwordHash'); // hidden field + all normal fields
  const ok = await bcrypt.compare(password, user?.passwordHash ?? DUMMY_HASH);   // timing-safe
  if (!user || !ok) {
    await protection.recordFailure(email);
    throw new AppError(401, 'INVALID_CREDENTIALS', 'Invalid email or password');
  }
  if (user.status !== 'active') throw new AppError(403, 'ACCOUNT_DISABLED', 'Account disabled');
  await protection.clearFailures(email);

  const tokens = await t.startFamily(user, deviceOf(req));   // a new family = a new device session
  return sendTokens(req, res, 200, tokens);
};

// POST /auth/refresh
exports.refresh = async (req, res) => {
  const result = await rotate(readRefreshToken(req), deviceOf(req));
  return sendTokens(req, res, 200, result);
};

// POST /auth/logout : end THIS device's session.
// Identified by the REFRESH token, so logout works even if the access token already expired.
exports.logout = async (req, res) => {
  const token = readRefreshToken(req);
  if (token) {
    const record = await RefreshToken.findOne({ tokenHash: t.sha256(token) }).lean();
    if (record) {
      await t.revokeFamily(record.familyId, 'logout');
      // Strict mode: kill this device's current access token immediately too (see 29.10)
      await denylist.revokeSessionAccess(record.familyId);
    }
  }
  res.clearCookie(REFRESH_COOKIE, { path: REFRESH_COOKIE_PATH, httpOnly: true, secure: true, sameSite: 'strict' });
  res.status(204).end();
};

// POST /auth/logout-all : every device (requires a valid access token)
exports.logoutAll = async (req, res) => {
  await t.revokeAllForUser(req.user.id, 'logout_all');
  // Bump tokenVersion -> every outstanding access token fails the "ver" check (29.10)
  await User.updateOne({ _id: req.user.id }, { $inc: { tokenVersion: 1 } });
  await denylist.cacheTokenVersion(req.user.id, null);   // drop the cached version
  res.clearCookie(REFRESH_COOKIE, { path: REFRESH_COOKIE_PATH, httpOnly: true, secure: true, sameSite: 'strict' });
  res.status(204).end();
};

// GET /auth/sessions : active devices (one per family)
exports.sessions = async (req, res) => {
  const active = await RefreshToken.aggregate([
    { $match: { userId: new (require('mongoose').Types.ObjectId)(req.user.id), revokedAt: null,
                expiresAt: { $gt: new Date() } } },
    { $sort: { createdAt: -1 } },
    { $group: { _id: '$familyId', lastUsedAt: { $first: '$createdAt' }, device: { $first: '$device' } } },
  ]);
  res.json({ data: active.map((s) => ({ id: s._id, ...s, current: s._id === req.auth.sid })) });
};

// DELETE /auth/sessions/:familyId : log out one device
exports.revokeSession = async (req, res) => {
  // Ownership check inside the query: you can only revoke YOUR OWN sessions
  const exists = await RefreshToken.exists({ familyId: req.params.familyId, userId: req.user.id });
  if (!exists) throw new AppError(404, 'NOT_FOUND', 'Session not found');
  await t.revokeFamily(req.params.familyId, 'logout');
  await denylist.revokeSessionAccess(req.params.familyId);   // kill its access token now
  res.status(204).end();
};

// POST /auth/change-password
exports.changePassword = async (req, res) => {
  const { currentPassword, newPassword } = z.object({
    currentPassword: z.string().min(1).max(72),
    newPassword: z.string().min(10).max(72),
  }).strict().parse(req.body);

  const user = await User.findById(req.user.id).select('+passwordHash');
  if (!(await bcrypt.compare(currentPassword, user.passwordHash))) {
    throw new AppError(401, 'INVALID_CREDENTIALS', 'Current password is wrong');
  }
  user.passwordHash = await bcrypt.hash(newPassword, 12);
  user.tokenVersion += 1;                       // invalidates ALL existing access tokens
  await user.save();
  await t.revokeAllForUser(user._id, 'password_change');
  await denylist.cacheTokenVersion(user.id, user.tokenVersion);

  // Give THIS device a fresh login so the user isn't kicked out
  return sendTokens(req, res, 200, await t.startFamily(user, deviceOf(req)));
};
```

```js
// src/routes/jwtAuth.routes.js
const router = require('express').Router();
const cookieParser = require('cookie-parser');
const c = require('../controllers/jwtAuth.controller');
const authenticate = require('../middlewares/authenticate');
const rateLimiter = require('../middlewares/rateLimiter');
const AppError = require('../utils/AppError');

router.use(cookieParser());

// CSRF defence for cookie-based endpoints: SameSite=Strict + Origin check
const ALLOWED = new Set(['https://app.myshop.in']);
const checkOrigin = (req, res, next) => {
  const origin = req.get('Origin');
  if (origin && !ALLOWED.has(origin)) return next(new AppError(403, 'BAD_ORIGIN', 'Bad origin'));
  next();
};

const loginLimiter = rateLimiter({ name: 'login', capacity: 10, refillPerSec: 10 / 60, keyFn: (r) => r.ip });
const refreshLimiter = rateLimiter({ name: 'refresh', capacity: 30, refillPerSec: 0.5, keyFn: (r) => r.ip });

router.post('/login', loginLimiter, checkOrigin, c.login);
router.post('/refresh', refreshLimiter, checkOrigin, c.refresh);
router.post('/logout', checkOrigin, c.logout);
router.post('/logout-all', authenticate(), c.logoutAll);
router.get('/sessions', authenticate(), c.sessions);
router.delete('/sessions/:familyId', authenticate(), c.revokeSession);
router.post('/change-password', authenticate(), c.changePassword);

module.exports = router;
```

## 29.10 The `authenticate` middleware & instant revocation

Pure JWT verification can't see logouts or bans until the token expires (≤15 min). For most apps that's acceptable. When it isn't (banking, admin panels, "logout all devices" must take effect instantly), add a **cheap Redis check**:

- **Denylist by session (`sid`)**: on logout/revoke, store `revoked_sid:<familyId>` in Redis with a TTL equal to the access token lifetime.
- **Token version**: the token carries `ver`. If the user's current `tokenVersion` (cached in Redis) is higher, reject it.

```js
// src/services/denylist.service.js
const redis = require('../lib/redis');               // ioredis client (Chapter 8)
const User = require('../models/User');
const { ACCESS_TTL_SEC } = require('./token.service');

// Mark a login session's access tokens as dead until they'd expire anyway
async function revokeSessionAccess(familyId) {
  await redis.set(`revoked_sid:${familyId}`, '1', 'EX', ACCESS_TTL_SEC);
}
async function isSessionRevoked(familyId) {
  return (await redis.exists(`revoked_sid:${familyId}`)) === 1;
}

// tokenVersion cache: avoids a DB hit per request
async function getTokenVersion(userId) {
  const cached = await redis.get(`tokver:${userId}`);
  if (cached !== null) return Number(cached);
  const user = await User.findById(userId).select('tokenVersion').lean();
  const v = user?.tokenVersion ?? -1;
  await redis.set(`tokver:${userId}`, String(v), 'EX', 300);
  return v;
}
async function cacheTokenVersion(userId, v) {
  if (v === null) return redis.del(`tokver:${userId}`);
  return redis.set(`tokver:${userId}`, String(v), 'EX', 300);
}

module.exports = { revokeSessionAccess, isSessionRevoked, getTokenVersion, cacheTokenVersion };
```

```js
// src/middlewares/authenticate.js
const AppError = require('../utils/AppError');
const { verifyAccessToken } = require('../services/token.service');
const denylist = require('../services/denylist.service');

/**
 * @param {object} opts
 * @param {boolean} opts.optional  continue as anonymous if no token
 * @param {boolean} opts.strict    also check Redis revocation (instant logout); default true
 */
module.exports = ({ optional = false, strict = true } = {}) => async (req, res, next) => {
  try {
    const header = req.get('Authorization') || '';
    const [scheme, token] = header.split(' ');
    if (scheme !== 'Bearer' || !token) {
      if (optional) return next();
      throw new AppError(401, 'UNAUTHENTICATED', 'Login required');
    }

    let payload;
    try {
      payload = verifyAccessToken(token);
    } catch (err) {
      // The frontend uses this code to decide "refresh and retry" vs "go to login"
      if (err.name === 'TokenExpiredError') throw new AppError(401, 'TOKEN_EXPIRED', 'Access token expired');
      throw new AppError(401, 'INVALID_TOKEN', 'Invalid token');
    }

    if (strict) {
      // Two Redis calls in parallel (~1ms). Fail CLOSED for auth: if Redis is down,
      // this throws -> 5xx. Some teams fail open for low-risk APIs; decide consciously.
      const [revoked, currentVer] = await Promise.all([
        denylist.isSessionRevoked(payload.sid),
        denylist.getTokenVersion(payload.sub),
      ]);
      if (revoked || payload.ver !== currentVer) {
        throw new AppError(401, 'TOKEN_REVOKED', 'Session ended, please log in again');
      }
    }

    req.auth = payload;                                   // full claims (sid, jti, ...)
    req.user = { id: payload.sub, role: payload.role };   // convenient shape for handlers
    next();
  } catch (err) {
    next(err);
  }
};
```

> **Be honest in interviews:** once you add a Redis check per request, JWT is no longer "fully stateless". That's fine and very common. You still avoid a DB query, and other services can verify signatures independently, with the denylist as an extra layer only where it matters.

**Role changes:** the `role` inside an access token is a **snapshot**. If an admin is demoted, their token still says `admin` for up to 15 minutes. For sensitive permissions, either bump `tokenVersion` on role change (forcing a refresh, which reads the fresh role) or look up permissions server-side (Chapter 30).

## 29.11 Frontend: an axios interceptor with single-flight refresh

```js
// src/auth/http.js (React SPA)
import axios from 'axios';

let accessToken = null;                    // IN MEMORY only (not localStorage)
export const setAccessToken = (t) => { accessToken = t; };

export const api = axios.create({ baseURL: '/api/v1', withCredentials: true });

// 1) Attach the access token
api.interceptors.request.use((config) => {
  if (accessToken) config.headers.Authorization = `Bearer ${accessToken}`;
  return config;
});

// 2) Single-flight refresh: if 10 requests fail at once, only ONE refresh call is made
let refreshPromise = null;

async function refreshAccessToken(retry = true) {
  try {
    const { data } = await axios.post('/api/v1/auth/refresh', null, { withCredentials: true });
    setAccessToken(data.data.accessToken);
    return data.data.accessToken;
  } catch (err) {
    // Another tab rotated the token at the same moment: the browser already has the
    // NEW cookie, so simply try once more.
    if (retry && err.response?.status === 409) return refreshAccessToken(false);
    throw err;
  }
}

api.interceptors.response.use(undefined, async (error) => {
  const original = error.config;
  const code = error.response?.data?.error?.code;

  if (error.response?.status === 401 && code === 'TOKEN_EXPIRED' && !original._retried) {
    original._retried = true;                       // never loop forever
    try {
      refreshPromise ??= refreshAccessToken().finally(() => { refreshPromise = null; });
      const newToken = await refreshPromise;        // everyone waits for the same refresh
      original.headers.Authorization = `Bearer ${newToken}`;
      return api(original);                         // replay the failed request
    } catch {
      setAccessToken(null);
      window.location.href = '/login';              // refresh failed -> real logout
    }
  }
  return Promise.reject(error);
});

// 3) On app start / page reload: we have no access token in memory, but the
//    refresh cookie may still be valid -> "silent login"
export async function bootstrapAuth() {
  try { await refreshAccessToken(); return true; } catch { return false; }
}
```

**Multiple tabs:** each tab has its own memory. They share the cookie, and the 409 handling makes parallel refreshes safe. Advanced apps also use the `BroadcastChannel` API to share the new access token and to broadcast "logged out" to all tabs.

**Proactive refresh:** some apps refresh ~1 minute *before* `exp` (decode `exp` from the token) to avoid the failed-request round trip.

## 29.12 Common JWT mistakes (the checklist seniors use)

1. Not pinning `algorithms` in verify (the `alg: none` / RS↔HS confusion attacks).
2. Not checking `aud` and `iss`, so a token issued for another app/environment is accepted.
3. Long-lived access tokens (7 days) with no refresh/revocation design.
4. Refresh tokens that are JWTs, stored in plain text, never rotated.
5. Tokens in `localStorage` combined with XSS-prone code.
6. Sensitive data in the payload.
7. A weak HS256 secret like `"secret123"`. Offline brute force is possible! Use ≥256-bit random secrets.
8. No clock-skew tolerance between servers.
9. Not re-checking the user's status/version at refresh time.
10. Logging tokens (Authorization headers) in logs. Redact them (Chapter 14).
11. Sending tokens in URLs (`?token=`). They end up in logs, browser history and Referer headers.

## 29.13 Sessions vs JWT: how to actually decide

| Situation | Recommended |
|---|---|
| Classic web app / admin panel on one domain | **Sessions** (simple, instant revocation) |
| SPA + same-site API, single backend | Sessions **or** JWT (access in memory + refresh cookie) |
| Mobile apps + web + multiple services | **JWT access + rotating refresh** |
| Microservices that verify identity independently | **JWT (RS256/ES256 + JWKS)** |
| High-security web (banking) | **Sessions or BFF** (no tokens in the browser), short idle timeout |
| Third-party login / SSO | **OAuth2/OIDC** with a provider, then your own session or JWT |

## 29.14 End-to-End: What Happens When a Request Arrives with a JWT

This section ties everything together. A user sends:

```
GET /api/v1/orders/66b2f0c1e4a1b2c3d4e5f601 HTTP/1.1
Host: api.myshop.in
Authorization: Bearer eyJhbGciOiJSUzI1NiIsInR5cCI6ImF0K2p3dCIsImtpZCI6IjIwMjYtMTEifQ.eyJzdWIiOi...
```

How does the server decide whether to answer **200**, **401**, **403**, **404**, **429** or **503**? What exactly is checked, in what order, and what goes wrong if a step is skipped? This is one of the most common senior grilling topics, and real bugs at real companies come from getting one small step wrong.

### 29.14.1 The big picture: the request pipeline

```
 REQUEST
   │
   ▼
 [0] Edge: TLS, WAF, global rate limit ─────────────────────────> 429 / blocked
   │
   ▼
 [1] EXTRACT the token from the Authorization header
   │   missing (protected route) ───────────────────────────────> 401  UNAUTHENTICATED
   │   malformed header ("Bearer" missing, 2 tokens, too long) ─> 401  INVALID_TOKEN  (RFC 6750 allows 400)
   ▼
 [2] STRUCTURE: 3 base64url parts, header JSON parses ──────────> 401  INVALID_TOKEN
   │
   ▼
 [3] HEADER CHECKS: alg in OUR allow-list, typ = at+jwt,
   │   kid known in OUR key ring; ignore jku/x5u/jwk ──────────> 401  INVALID_TOKEN
   ▼
 [4] SIGNATURE verified with OUR key for that kid ──────────────> 401  INVALID_TOKEN
   │
   ▼
 [5] CLAIMS: exp, nbf (with small clock skew), iat sane,
   │   iss == ours, aud includes us, sub present ───────────────> 401  TOKEN_EXPIRED / INVALID_TOKEN
   ▼
 [6] STATE CHECKS (optional but common): session revoked?
   │   tokenVersion current? user exists & active? ────────────> 401  TOKEN_REVOKED
   │   (user banned: 401 or 403 ACCOUNT_DISABLED, see below)
   │   Redis/DB needed for this is DOWN ───────────────────────> 503  (NOT 401!)
   ▼
 [7] PRINCIPAL built: req.user = { id, roles, sid } from VERIFIED claims only
   │                                    ── AUTHENTICATION ENDS HERE ──
   ▼                                    ── AUTHORIZATION STARTS HERE ──
 [8] FUNCTION-LEVEL authZ: does this principal have the permission/scope
   │   for this endpoint at all? ───────────────────────────────> 403  FORBIDDEN / insufficient_scope
   ▼
 [9] INPUT VALIDATION (params, query, body) ────────────────────> 400  VALIDATION_FAILED
   │
   ▼
 [10] LOAD RESOURCE + OBJECT-LEVEL authZ (owner/tenant/policy)
   │   not found OR not yours ──────────────────────────────────> 404  NOT_FOUND
   │   visible to you but action not allowed ───────────────────> 403  FORBIDDEN
   ▼
 [11] BUSINESS RULES (state machine, limits) ───────────────────> 409 CONFLICT / 422
   │
   ▼
 [12] FIELD-LEVEL authZ on the RESPONSE (serializer by role) ──> 200 with only allowed fields
```

**Mental model:**

- **Steps 1–7 answer "Who are you, and can I trust this token?"** Any failure → **401** ("authenticate again").
- **Steps 8–12 answer "Are you allowed to do *this*, to *this* record?"** Failure → **403/404** ("re-logging in won't help").

### 29.14.2 Step 1: extracting the token correctly

```js
const MAX_TOKEN_LENGTH = 4096;   // JWTs are usually < 1-2 KB; huge tokens = abuse/DoS

function extractBearerToken(req) {
  const header = req.headers.authorization;     // Node joins duplicate headers? For Authorization it keeps one,
  if (!header) return { error: 'missing' };     // but some proxies merge with ", " -> we reject commas below

  // RFC 6750 format: "Bearer <token>"; the scheme is case-insensitive, exactly one space
  const match = /^Bearer ([A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+)$/i.exec(header);
  if (!match) return { error: 'malformed' };    // wrong scheme, extra parts, spaces, commas...
  if (match[1].length > MAX_TOKEN_LENGTH) return { error: 'malformed' };
  return { token: match[1] };
}
```

Rules and the security reasons behind them:

| Rule | Why |
|---|---|
| Accept tokens **only** from the `Authorization` header (for APIs) | Tokens in **URLs** (`?token=`) leak into server/proxy/CDN logs, browser history and `Referer` headers |
| Don't silently accept a token from *both* a cookie and a header | Ambiguity bugs: one path checks the cookie, another the header. Pick one source per client type |
| Length limit and strict format | Prevents oversized-header abuse and weird parsing edge cases |
| Missing token on a **public** route = anonymous, not an error | Use `authenticate({ optional: true })` for routes that work for both guests and users |
| Never log the raw header | A token in logs is a usable credential for its lifetime (pino `redact`) |

### 29.14.3 Steps 2–4: header checks and signature verification (where most attacks are)

**The #1 real-world JWT bug: decoding instead of verifying.**

```js
// ❌ CATASTROPHIC: jwt.decode() does NOT check the signature.
//    Anyone can create a token with {"sub":"<admin id>","role":"admin"} and be "logged in".
const payload = jwt.decode(token);
req.user = { id: payload.sub, role: payload.role };

// ✅ jwt.verify() checks the signature AND the claims you configure
const payload = jwt.verify(token, publicKey, { algorithms: ['RS256'], issuer: ISSUER, audience: AUDIENCE });
```

`decode` is only for **non-security** purposes, like reading the `kid` to choose a key (which we then verify) or showing an expiry countdown in the UI.

**The JWT header is attacker-controlled.** Everything in it (`alg`, `kid`, `jku`, `x5u`, `jwk`) was written by whoever made the token. Treat it as **hints to be validated against your own configuration**, never as instructions.

| Attack | How it works | Defence |
|---|---|---|
| **`alg: none`** | The attacker sets `"alg":"none"` and removes the signature. Some old libraries accepted it as "no signature needed" | Pin `algorithms: ['RS256']`. Modern `jsonwebtoken` rejects `none` unless you explicitly allow it |
| **Algorithm confusion (RS256 → HS256)** | The server uses RS256 and its **public** key is public (JWKS). The attacker signs a token with **HS256 using the public key as the HMAC secret**. A library that picks the algorithm from the header verifies it with `HMAC(publicKey)`, so the forgery is accepted | Pin algorithms; use key objects bound to one algorithm (`crypto.createPublicKey`); libraries since `jsonwebtoken` v9 refuse HS* with asymmetric keys |
| **Weak HMAC secret** | HS256 with `secret123`: attackers take any token you issued and **crack the secret offline** (hashcat/jwt_tool), then mint admin tokens | ≥ 256-bit random secrets from a secrets manager, or use asymmetric algorithms |
| **`kid` injection** | Code like `fs.readFileSync('keys/' + header.kid)` or `SELECT key FROM keys WHERE kid = '${kid}'`. Then `kid: "../../dev/null"` (empty key) or SQL injection makes the attacker choose the key | Look up `kid` only in an **in-memory map of your keys**; unknown kid → 401 |
| **`jku` / `x5u` / `jwk` header injection** | The header says "verify me with the key at `https://evil.com/jwks.json`" (or embeds a key). Naive code fetches it, so the attacker controls the verification key (plus SSRF) | **Ignore** these header params. Keys come only from your configured key ring/JWKS URL |
| **Signature-stripping bugs in custom code** | Hand-rolled JWT parsing compares signatures wrongly | Never hand-roll. Use maintained libraries (`jsonwebtoken`, `jose`) and keep them updated |

```js
// Header checks before verify (in addition to the library's own checks)
const ALLOWED_ALGS = new Set(['RS256']);

function checkHeader(token) {
  const decoded = jwt.decode(token, { complete: true });         // parse only, NO trust yet
  if (!decoded || typeof decoded.header !== 'object') return null;
  const { alg, typ, kid } = decoded.header;
  if (!ALLOWED_ALGS.has(alg)) return null;                         // blocks none / HS256 confusion early
  if (typ !== 'at+jwt') return null;                               // must be an ACCESS token (see 29.14.4)
  const publicKey = findPublicKey(kid);                            // in-memory map lookup ONLY
  if (!publicKey) return null;                                     // unknown kid
  // header.jku / x5u / jwk are deliberately IGNORED
  return publicKey;
}
```

### 29.14.4 Step 5: claim validation (each check prevents a specific attack)

| Claim | Check | If you skip it… |
|---|---|---|
| `exp` | Must be in the future (allow ≤ 30–60 s of clock skew) | Stolen tokens work **forever** |
| `nbf` | Not before this time | Tokens pre-issued for later are usable now |
| `iat` | Not in the future; optionally `maxAge` (e.g. reject tokens older than 15 min even if `exp` says otherwise) | A misconfigured issuer creates super-long tokens |
| `iss` | Exactly your issuer | Tokens from **another issuer** (staging auth server, another tenant's IdP) are accepted |
| `aud` | Contains **this API's** identifier | **Token replay across services**: a token issued for the low-security "blog-api" is accepted by "payments-api" |
| `sub` | Present and well-formed (e.g. an ObjectId) | Garbage subject → crashes or empty-filter queries like `find({ userId: undefined })` that can match unintended data |
| Type (`typ` header `at+jwt`, or a `token_use: "access"` claim) | Must be an **access** token | **Token type confusion**: an **ID token** from "Login with Google" (signed by Google, `aud` = your client ID) or a refresh/email-verification/password-reset JWT gets accepted as an API access token |
| Custom (`role`, `scope`, `tid`) | Known values only | A typo'd or unexpected role crashes logic or falls through to an unintended branch |

To make the type check work, sign access tokens with an explicit type (update the `signAccessToken` from 29.7):

```js
jwt.sign(
  { role: user.role, ver: user.tokenVersion, sid: familyId, scope: 'orders:read orders:write' },
  signingKey.privateKey,
  {
    algorithm: 'RS256',
    keyid: signingKey.kid,
    header: { typ: 'at+jwt' },     // RFC 9068: "this is an OAuth access token JWT"
    subject: String(user._id), issuer: ISSUER, audience: AUDIENCE,
    expiresIn: ACCESS_TTL_SEC, jwtid: crypto.randomUUID(),
  }
);
// Other JWTs you issue (email verification, password reset, etc.) MUST use a different typ
// and ideally a different key/audience, so they can never be accepted as access tokens.
```

**Clock skew:** servers' clocks drift. With zero tolerance, a token issued by a server 2 s ahead is "not yet valid" (`nbf`/`iat`) on another, giving random 401s. Use a small tolerance (5–60 s) and run NTP everywhere. **Don't** use huge tolerances: they extend every token's life.

### 29.14.5 Step 6: state checks (the "stateless" token meets reality)

A signature only proves that **we issued this token at some point**. It says nothing about what happened **since then**:

| Event after issuance | Detect with | Response |
|---|---|---|
| User logged out (this device) | `revoked_sid:<sid>` in Redis (29.10) | 401 `TOKEN_REVOKED` |
| "Logout all devices" / password changed / reset | `tokenVersion` mismatch (29.10), or `iat` < `passwordChangedAt` | 401 `TOKEN_REVOKED` |
| User deleted | User lookup (cached) | 401 |
| User banned / suspended | User status (cached) | 403 `ACCOUNT_DISABLED` (a clear message) or 401 (forces logout). Pick one consistently |
| Role downgraded | `tokenVersion` bump on role change, or fresh permission lookup | 401 (forces a refresh with the new role) |
| Removed from an organization | Membership lookup per request (Ch. 30 tenant middleware) | 404/403 for that org's resources |

**Fail closed vs fail open.** If Redis (the denylist) is down:

- Returning **401** tells every client "your login is invalid", so all users get logged out and refresh storms hit your auth service. ❌
- Returning **503** ("temporarily unavailable, retry") is honest: the token may be fine and *we* can't check right now. ✅
- Skipping the check (**fail open**) keeps the site up but lets revoked tokens through for a while. Acceptable for low-risk reads, **not** for payments or admin actions.

Decide per route: `authenticate({ strict: true })` for money/admin routes, and a relaxed mode for public-ish reads.

### 29.14.6 Step 7: building the principal (trust only verified data)

```js
req.user = {
  id: payload.sub,
  roles: [payload.role],
  sessionId: payload.sid,
  scopes: new Set(String(payload.scope || '').split(' ').filter(Boolean)),
  tokenId: payload.jti,
};
```

**Never** let anything else override identity:

```js
// ❌ Identity from the body/query: any user can act as anyone (IDOR by design)
const orders = await Order.find({ userId: req.body.userId });
// ❌ Trusting headers set by "the gateway": if the service is reachable directly
//    (misconfigured network, SSRF from another service), anyone can send X-User-Id: <admin>
const userId = req.get('X-User-Id');
// ✅ Identity only from the verified token (or a signed internal token from the gateway, verified here)
const orders = await Order.find({ userId: req.user.id });
```

### 29.14.7 Steps 8–12: authorization after authentication

Authentication only tells us **who**. A perfectly valid token from user A must still be blocked from user B's order. Most data breaches happen here, *after* JWT verification succeeds (BOLA/IDOR, OWASP API #1).

**Recommended order of checks, and why:**

1. **Function-level** (`requirePermission('order:read:own')` / scope `orders:read`): cheap, needs no DB, and rejects early → **403**.
2. **Input validation** (Zod) → **400**. Done *after* authN/authZ so anonymous users can't probe your validation rules, and before any DB work.
3. **Object-level**: load the resource **with ownership/tenant in the query** → **404** if not found *or* not yours (hides existence). Use **403** only where existence isn't secret (e.g. "you can see this order but you can't refund it").
4. **Business rules**: wrong state → **409**; semantically invalid → **422**.
5. **Field-level**: serializer returns only the fields this role may see; incoming updates are limited to the fields this role may change → **403** for forbidden fields.

**Scopes vs permissions:** **scopes** (in OAuth tokens) limit what *the token/client* may do (e.g. a third-party app granted only `orders:read`). **Permissions/roles** describe what *the user* may do. Effective access = **both**: an admin's token with only `orders:read` scope still can't refund.

### 29.14.8 The status-code decision table (memorize this)

| Situation | Status | Error code (body) | What the client should do |
|---|---|---|---|
| No token on a protected route | **401** | `UNAUTHENTICATED` | Go to login (or silent refresh first) |
| Malformed Authorization header / garbage token | **401** (RFC 6750 says 400 `invalid_request`; most APIs use 401) | `INVALID_TOKEN` | Logout + login |
| Bad signature, unknown `kid`, wrong `alg`/`typ`, wrong `iss`/`aud` | **401** | `INVALID_TOKEN` | Logout + login (don't loop refreshing) |
| Token expired | **401** | `TOKEN_EXPIRED` | **Call /refresh once**, retry the request |
| Token revoked (logout, tokenVersion) | **401** | `TOKEN_REVOKED` | Logout + login |
| User deleted | **401** | `INVALID_TOKEN` | Logout + login |
| Account disabled/banned | **403** (or 401) | `ACCOUNT_DISABLED` | Show "account suspended" (no refresh) |
| Authenticated, lacks permission/role | **403** | `FORBIDDEN` | Show "not allowed" (re-login won't help) |
| Token lacks required OAuth scope | **403** | `INSUFFICIENT_SCOPE` | Request more consent/scopes |
| Resource missing **or** belongs to someone else | **404** | `NOT_FOUND` | Show "not found" |
| Invalid input | **400** | `VALIDATION_FAILED` | Fix the input |
| Valid input, but business rule violated | **409 / 422** | `STATE_CHANGED`, ... | Reload / show message |
| Too many requests | **429** + `Retry-After` | `RATE_LIMITED` | Back off |
| Revocation store/JWKS unreachable | **503** + `Retry-After` | `AUTH_UNAVAILABLE` | Retry later (do **not** log out) |
| Bug in our code | **500** | `INTERNAL_ERROR` | Retry later / report |

**The standard `WWW-Authenticate` header** (RFC 6750) should accompany 401s for Bearer tokens, telling clients and tools *why*:

```
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Bearer realm="myshop-api", error="invalid_token", error_description="The access token expired"

HTTP/1.1 403 Forbidden
WWW-Authenticate: Bearer realm="myshop-api", error="insufficient_scope", scope="orders:write"
```

**How much detail to reveal?** "Expired" is fine to reveal: the client needs it to refresh. For everything else (bad signature, wrong audience, unknown key) return a **generic** `INVALID_TOKEN` to clients and log the precise reason **server-side**, so attackers don't get a debugging oracle.

### 29.14.9 The complete production middleware

This is the final, complete version of the `authenticate` middleware. It **replaces** the shorter one from 29.10 (same denylist service, more checks).

```js
// src/middlewares/authenticate.js : the full pipeline from 29.14.1, steps 1-7
const jwt = require('jsonwebtoken');
const AppError = require('../utils/AppError');
const { findPublicKey } = require('../lib/keys');
const denylist = require('../services/denylist.service');
const securityLog = require('../lib/securityLog');
const metrics = require('../lib/metrics');

const ISSUER = 'https://auth.myshop.in';
const AUDIENCE = 'myshop-api';
const ALLOWED_ALGS = ['RS256'];
const SUB_RE = /^[a-f0-9]{24}$/;          // our user IDs are Mongo ObjectIds
const KNOWN_ROLES = new Set(['user', 'seller', 'support', 'admin']);

// Helper: 401 with the RFC 6750 header
function unauthorized(res, code, description, error = 'invalid_token') {
  res.set('WWW-Authenticate', `Bearer realm="myshop-api", error="${error}", error_description="${description}"`);
  return new AppError(401, code, description);
}

function extractBearerToken(req) {
  const header = req.headers.authorization;
  if (!header) return { error: 'missing' };
  const m = /^Bearer ([A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+)$/i.exec(header);
  if (!m || m[1].length > 4096) return { error: 'malformed' };
  return { token: m[1] };
}

/**
 * @param {object} opts
 * @param {boolean} opts.optional  allow anonymous (req.user stays undefined)
 * @param {boolean} opts.strict    check revocation/user state in Redis; 503 if unavailable
 */
module.exports = function authenticate({ optional = false, strict = true } = {}) {
  return async function authenticateMiddleware(req, res, next) {
    // ---------- Step 1: extract ----------
    const { token, error } = extractBearerToken(req);
    if (error === 'missing') {
      if (optional) return next();
      res.set('WWW-Authenticate', 'Bearer realm="myshop-api"');   // no error param when nothing was sent
      return next(new AppError(401, 'UNAUTHENTICATED', 'Authentication required'));
    }
    if (error) return next(unauthorized(res, 'INVALID_TOKEN', 'Invalid token'));

    // ---------- Steps 2-3: structure + header (alg / typ / kid) ----------
    const decoded = jwt.decode(token, { complete: true });          // parse only, NOT trusted
    const header = decoded?.header;
    const publicKey = header && findPublicKey(header.kid);
    if (!header || !ALLOWED_ALGS.includes(header.alg) || header.typ !== 'at+jwt' || !publicKey) {
      securityLog.invalidToken?.(req, 'bad_header');               // precise reason stays server-side
      metrics.authFailures?.inc({ reason: 'bad_header' });
      return next(unauthorized(res, 'INVALID_TOKEN', 'Invalid token'));
    }

    // ---------- Steps 4-5: signature + claims ----------
    let payload;
    try {
      payload = jwt.verify(token, publicKey, {
        algorithms: ALLOWED_ALGS,      // pinned (defence in depth on top of the header check)
        issuer: ISSUER,
        audience: AUDIENCE,
        clockTolerance: 30,            // seconds of allowed clock skew
        maxAge: '20m',                 // reject tokens older than 20 min by iat, whatever exp says
      });
    } catch (err) {
      if (err.name === 'TokenExpiredError') {
        metrics.authFailures?.inc({ reason: 'expired' });
        return next(unauthorized(res, 'TOKEN_EXPIRED', 'The access token expired'));
      }
      // JsonWebTokenError (bad signature, wrong aud/iss, malformed) or NotBeforeError
      securityLog.invalidToken?.(req, err.message);                 // e.g. "invalid signature", "jwt audience invalid"
      metrics.authFailures?.inc({ reason: 'invalid' });
      return next(unauthorized(res, 'INVALID_TOKEN', 'Invalid token'));
    }

    // Custom claim validation: don't trust the shape just because the signature is valid
    if (!SUB_RE.test(String(payload.sub)) || !KNOWN_ROLES.has(payload.role) || typeof payload.sid !== 'string') {
      securityLog.invalidToken?.(req, 'bad_claims');
      return next(unauthorized(res, 'INVALID_TOKEN', 'Invalid token'));
    }

    // ---------- Step 6: state checks ----------
    if (strict) {
      let revoked, currentVersion, status;
      try {
        [revoked, currentVersion, status] = await Promise.all([
          denylist.isSessionRevoked(payload.sid),
          denylist.getTokenVersion(payload.sub),        // cached in Redis, DB fallback (29.10)
          denylist.getUserStatus?.(payload.sub) ?? 'active',
        ]);
      } catch (err) {
        // Can't verify revocation right now: 503, NOT 401 (don't mass-logout users)
        req.log?.error({ err }, 'auth state check unavailable');
        res.set('Retry-After', '2');
        return next(new AppError(503, 'AUTH_UNAVAILABLE', 'Temporarily unable to verify session'));
      }
      if (revoked || currentVersion !== payload.ver) {
        return next(unauthorized(res, 'TOKEN_REVOKED', 'Session has ended'));
      }
      if (currentVersion === -1) {                       // user no longer exists
        return next(unauthorized(res, 'INVALID_TOKEN', 'Invalid token'));
      }
      if (status !== 'active') {
        return next(new AppError(403, 'ACCOUNT_DISABLED', 'Your account is disabled'));
      }
    }

    // ---------- Step 7: principal from VERIFIED claims only ----------
    req.auth = payload;
    req.user = {
      id: payload.sub,
      roles: [payload.role],
      sessionId: payload.sid,
      scopes: new Set(String(payload.scope || '').split(' ').filter(Boolean)),
    };
    return next();
  };
};
```

```js
// src/middlewares/requireScope.js : OAuth-style scope check (403 insufficient_scope)
module.exports = (scope) => (req, res, next) => {
  if (req.user?.scopes?.has(scope)) return next();
  res.set('WWW-Authenticate', `Bearer realm="myshop-api", error="insufficient_scope", scope="${scope}"`);
  next(new AppError(403, 'INSUFFICIENT_SCOPE', `Requires scope ${scope}`));
};
```

**The full chain on a real route** (steps 1–12, using the Chapter 30 building blocks):

```js
router.post('/orders/:id/refund',
  authenticate({ strict: true }),                       // 1-7: 401 / 503
  loadPermissions,                                      // roles -> permission set
  requireScope('orders:write'),                         // 8a: what the TOKEN may do     -> 403
  requireAnyPermission(P.ORDER_REFUND),                 // 8b: what the USER may do      -> 403
  validate({ params: idParamSchema, body: refundSchema }), // 9: input                   -> 400
  authorizeResource({ model: Order, type: 'order', action: 'refund',
                      context: (req) => ({ amountPaise: req.body.amountPaise }) }), // 10 -> 404/403
  orders.refund);                                       // 11-12: 409/422, serializer, audit log
```

### 29.14.10 How the client reacts (avoid refresh loops)

```
401 TOKEN_EXPIRED     -> refresh ONCE (single-flight, 29.11) -> retry original request
                         refresh fails -> logout
401 INVALID_TOKEN /
    TOKEN_REVOKED     -> do NOT refresh-loop; clear tokens -> login screen
403 *                 -> show "not allowed" / "account disabled"; never refresh (a new token won't help)
404                   -> "not found"
429 / 503             -> back off using Retry-After; keep the session
```

A classic bug: the client refreshes on **every** 401, including `INVALID_TOKEN`. The refresh also fails, and the app loops hundreds of times per second, DoS-ing your own auth service. The `_retried` flag and the error-code check in 29.11 prevent this.

### 29.14.11 Microservices: where should JWTs be verified?

```
                  ┌──────────── API Gateway ─────────────┐
 client ──JWT──>  │ verify JWT (sig, exp, iss, aud),     │
                  │ coarse rate limits, routing          │
                  └──┬──────────────────┬────────────────┘
                     │ forwards JWT     │
                     v                  v
              orders-service      payments-service
              (verifies AGAIN     (verifies AGAIN + checks its
               via cached JWKS)    own aud / scopes / permissions)
```

- **Zero trust:** each service verifies the token itself (cheap with cached public keys). Never rely only on the gateway, and never accept plain `X-User-Id` headers unless they come with a **signed** internal token, over mTLS, from a network the public can't reach.
- **Audience per service:** if every service accepts `aud: "myshop"`, a token leaked from the least-secure service works everywhere. Prefer per-service audiences, or **token exchange** (the gateway swaps the user's token for a short-lived, narrowly scoped internal token).
- **JWKS caching and rotation:** cache keys (e.g. 10 min). On an **unknown `kid`**, refetch the JWKS **once** (rate-limited, because attackers can send random `kid`s to make you hammer the auth server), then 401 if it's still unknown. The `jose` library does this:

```js
const { createRemoteJWKSet, jwtVerify } = require('jose');

// Caches keys, refetches on unknown kid with a cooldown, fixed URL (never from the token header)
const JWKS = createRemoteJWKSet(new URL('https://auth.myshop.in/.well-known/jwks.json'), {
  cooldownDuration: 30_000,   // at most one refetch per 30s
  timeoutDuration: 3_000,
});

async function verifyInService(token) {
  const { payload, protectedHeader } = await jwtVerify(token, JWKS, {
    issuer: 'https://auth.myshop.in',
    audience: 'payments-api',          // THIS service's audience
    algorithms: ['RS256'],
    typ: 'at+jwt',
    clockTolerance: 30,
  });
  return payload;
}
// If the JWKS endpoint is unreachable and the kid isn't cached -> treat as 503, not 401.
```

### 29.14.12 Security risks: cause → impact → prevention (summary)

| # | Risk | Caused by | Impact | Prevention |
|---|---|---|---|---|
| 1 | Forged tokens accepted | `jwt.decode` instead of `verify` | Full account takeover, any user | Always `verify`; code review rule; tests with tampered tokens |
| 2 | `alg: none` / algorithm confusion | Algorithm taken from the header | Forged admin tokens | Pin `algorithms`; key objects; updated libraries |
| 3 | Secret cracked | Weak HS256 secret | Attacker mints tokens | 256-bit random secret / asymmetric keys; rotation |
| 4 | Attacker-chosen key | `kid` used in a file path/SQL; `jku`/`x5u` honored | Forged tokens, SSRF | In-memory key map; ignore `jku`/`x5u`/`jwk` |
| 5 | Token never expires | Missing `exp` or check disabled | Stolen tokens valid forever | Require `exp`, short TTL, `maxAge` |
| 6 | Cross-service replay | `aud` not checked / shared audience | A token from a weak service opens a critical one | Per-service `aud`; token exchange |
| 7 | Foreign issuer accepted | `iss` not checked; multiple IdPs | Tokens from staging/another tenant work in prod | Exact `iss`; separate keys per environment |
| 8 | Token type confusion | No `typ`/`token_use` check | ID tokens/reset tokens used as access tokens | `typ: at+jwt`; separate keys/audiences per token type |
| 9 | Stolen token reuse | XSS (localStorage), logs, URLs, Referer, malware | Session hijack until expiry | Memory + HttpOnly refresh cookie, redaction, short TTL, revocation; advanced: sender-constrained tokens (DPoP, mTLS) |
| 10 | Revocation gap | Pure stateless checks | Logged-out/banned users keep access ≤ TTL | Denylist by `sid`/`jti`, `tokenVersion`, short TTL |
| 11 | Stale privileges | Role stored in the token | A demoted admin stays admin until expiry | Version bump on role change; fresh checks for sensitive actions |
| 12 | IDOR after valid auth | No object-level authorization | Read/modify other users' data | Scoped queries, policies, 404, authZ tests |
| 13 | Spoofed identity headers | Trusting `X-User-Id` from "the gateway" | Impersonate anyone | Verify tokens in each service; mTLS; network policies |
| 14 | Mass logout during outages | Returning 401 when Redis/JWKS is down | Outage becomes "everyone logged out" plus a refresh storm | 503 + Retry-After; circuit breakers |
| 15 | Error oracle | Detailed error messages | Helps attackers tune forgeries | Generic `INVALID_TOKEN`; detail only in logs |
| 16 | Oversized tokens/headers | Huge custom claims | DoS, proxy 431 errors | Small payloads; length limit |
| 17 | Sensitive data exposure | PII/secrets in the payload (it's only base64) | Data leak to anyone holding the token | IDs only in claims; JWE only if really needed |
| 18 | Clock problems | No skew tolerance / unsynced clocks | Random 401s, or overly long validity | NTP; 5–60 s tolerance |
| 19 | Refresh loop DoS | The client refreshes on any 401 | Self-inflicted DoS of the auth service | Refresh only on `TOKEN_EXPIRED`, once, single-flight |
| 20 | Leaked signing key | Key in git/env dumps/logs | Total compromise | KMS/secrets manager, rotation with `kid`, emergency key revocation runbook |

### 29.14.13 Tests that prove your JWT validation works

```js
// tests/authenticate.test.js
const request = require('supertest');
const jwt = require('jsonwebtoken');
const crypto = require('node:crypto');
const app = require('../src/app');
const { signAccessToken } = require('../src/services/token.service');

const base64url = (obj) => Buffer.from(JSON.stringify(obj)).toString('base64url');
const call = (token) => request(app).get('/api/v1/orders').set('Authorization', `Bearer ${token}`);

describe('JWT validation', () => {
  let user, valid;
  beforeAll(async () => { user = await seedUser(); valid = signAccessToken(user, 'fam_test'); });

  test('valid token -> 200', async () => { expect((await call(valid)).status).toBe(200); });

  test('no token -> 401 with WWW-Authenticate', async () => {
    const res = await request(app).get('/api/v1/orders');
    expect(res.status).toBe(401);
    expect(res.headers['www-authenticate']).toMatch(/^Bearer/);
  });

  test('alg:none token -> 401', async () => {
    const [, payload] = valid.split('.');
    const forged = `${base64url({ alg: 'none', typ: 'at+jwt' })}.${payload}.`;
    expect((await call(forged)).status).toBe(401);
  });

  test('tampered payload (role escalation) -> 401', async () => {
    const [h, p, s] = valid.split('.');
    const claims = JSON.parse(Buffer.from(p, 'base64url').toString());
    claims.role = 'admin';
    expect((await call(`${h}.${base64url(claims)}.${s}`)).status).toBe(401);   // signature no longer matches
  });

  test('HS256 signed with the PUBLIC key (alg confusion) -> 401', async () => {
    const publicPem = require('../src/lib/keys').findPublicKey('2026-11').export({ type: 'spki', format: 'pem' });
    const forged = jwt.sign({ sub: String(user._id), role: 'admin' }, crypto.createSecretKey(Buffer.from(publicPem)),
      { algorithm: 'HS256', header: { typ: 'at+jwt', kid: '2026-11' } });
    expect((await call(forged)).status).toBe(401);
  });

  test('expired token -> 401 TOKEN_EXPIRED', async () => {
    jest.useFakeTimers({ now: Date.now() + 60 * 60 * 1000 });     // jump 1 hour ahead
    const res = await call(valid);
    jest.useRealTimers();
    expect(res.status).toBe(401);
    expect(res.body.error.code).toBe('TOKEN_EXPIRED');
  });

  test('wrong audience -> 401', async () => { /* sign with audience: 'other-api' and expect 401 */ });
  test('revoked session -> 401 TOKEN_REVOKED', async () => { /* revokeSessionAccess('fam_test') then call */ });
  test('banned user -> 403 ACCOUNT_DISABLED', async () => { /* set status banned, clear cache, call */ });
  test("another user's order -> 404", async () => { /* create order for user B, call with A's token */ });
  test('Redis down -> 503, not 401', async () => { /* mock denylist to throw, expect 503 */ });
});
```

### 29.14.14 Interview follow-ups (JWT request handling)

**Q: Walk me through what your server does with an incoming JWT.** Extract it from the Authorization header (strict format, size limit). Parse the header without trusting it: check `alg` against an allow-list, `typ` is an access token, and `kid` exists in our key ring (ignore `jku`/`x5u`). Verify the signature with our key. Validate `exp`/`nbf` with small skew, then `iss`, `aud`, `sub` format and custom claims. Optionally check revocation/version/user status in Redis (503 if unavailable). Build `req.user` from verified claims only. Then authorization: function-level permission/scope (403), validation (400), object-level ownership with scoped queries (404), business rules (409/422) and field-level filtering in the response.

**Q: When do you return 401 vs 403?** 401 when we can't establish a trustworthy identity: missing, invalid, expired or revoked token. Re-authenticating could fix it. 403 when identity is fine but the action isn't allowed (permission, scope, disabled account). Re-authenticating won't help. Resources the user shouldn't know about get 404.

**Q: Why not just use `jwt.decode()` since we issued the token?** `decode` doesn't verify the signature. Anyone can craft a token with any claims. Only `verify` with a pinned algorithm and our key proves we issued it.

**Q: What's the algorithm confusion attack?** A server that lets the token header choose the algorithm can be tricked into verifying an HS256 token using its RSA public key as the HMAC secret. Since the public key is public, the attacker can forge valid-looking tokens. Fix: pin the algorithms and use typed key objects.

**Q: The token is valid but the user was banned 2 minutes ago. What happens?** With pure stateless checks they keep access until expiry (≤15 min). With our strict mode, the cached status/tokenVersion check blocks them immediately (403/401), and the refresh endpoint refuses new tokens.

**Q: Your Redis denylist is down. What do you return?** 503 with Retry-After for routes that require the check (fail closed without logging people out). Optionally fail open for low-risk read routes, which is a conscious, documented decision.

**Q: How do microservices validate tokens?** Each service verifies locally with cached JWKS keys (zero trust), checks its own audience and scopes, refetches the JWKS on an unknown `kid` with a cooldown, and never trusts unsigned identity headers.

## 29.15 Interview follow-ups

**Q: Why is the refresh token opaque instead of a JWT?** It's always checked against the DB anyway (for rotation/revocation), so self-containment adds nothing, and opaque tokens leak no information.

**Q: Explain refresh token rotation and reuse detection.** Each refresh invalidates the presented token and issues a new one in the same family. If an invalidated token is presented again, two parties had it, so one is an attacker. Revoke the whole family to force re-authentication.

**Q: How do you handle parallel refresh requests?** Client-side single-flight (a shared promise), plus a server-side atomic claim (`updateOne where revokedAt = null`) and a short grace period that returns 409 instead of treating it as theft.

**Q: How does logout work with JWT?** Revoke the refresh family (DB) and clear the cookie. The access token either expires naturally (≤15 min) or is killed instantly via a Redis denylist (`sid`/`jti`) or a `tokenVersion` bump.

**Q: How do other microservices verify your tokens?** They fetch the auth service's **JWKS** (public keys), cache them, select the key by the `kid` header, and verify the signature, `iss`, `aud` and `exp` locally.

**Q: What's the difference between `exp` of the refresh token and the absolute expiry?** Idle (sliding) expiry: unused for 14 days means logged out. Absolute expiry: after 60 days you must log in again even if active, which limits how long a stolen family stays useful.

\newpage
