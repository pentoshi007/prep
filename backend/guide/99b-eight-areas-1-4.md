\newpage

# Part H: Final Revision: The 8 Interview Areas

# 46. The 8 Areas Every Backend Interview Covers (51 Questions, Answered)

Almost every backend interview for freshers and juniors in India uses some version of this checklist. Interviewers pick from 8 areas:

| # | Area | Questions |
|---|---|---|
| 1 | HTTP and REST | URL → response, methods & idempotency, status codes, PUT vs PATCH, RESTful, headers, HTTP/1.1 vs 2 vs HTTPS |
| 2 | APIs and Auth | authN vs authZ, sessions vs JWT, how a JWT works, OAuth 2.0, offset vs cursor, rate limiting |
| 3 | Databases and SQL | SQL vs NoSQL, indexes, joins, normalization, N+1, WHERE vs HAVING |
| 4 | Transactions and Locks | ACID, isolation levels, dirty/non-repeatable/phantom, optimistic vs pessimistic, deadlock, lost updates |
| 5 | Caching | why/where, cache-aside vs write-through, invalidation & TTL, LRU & eviction, stampede, CDN & HTTP caching |
| 6 | Async and Queues | event loop, concurrency vs parallelism, why queues, queue vs pub/sub, at-least-once, retries & DLQ |
| 7 | Scaling, Reliability | vertical vs horizontal, load balancing, replicas, sharding, CAP, timeouts & circuit breakers |
| 8 | Security and Testing | SQLi, XSS, CSRF, CORS, password hashing, unit vs integration, mocking & the test pyramid |

Every topic here already has a deep chapter earlier in the guide. This chapter is the **revision layer**. Each question has the same shape:

- **Say this (30 seconds):** the crisp answer to give first.
- **Go deeper:** the detail, code or table that shows you really understand it.
- **Trap:** the follow-up that catches most candidates.
- **Deep dive:** where to revise in this guide.

> **How to use it:** the night before an interview, read only the "Say this" lines aloud. A week before, work through the "Go deeper" parts and type out the code.

\newpage

## 46.1 Area 1: HTTP and REST

### Q1. What happens when you type a URL and press Enter?

**Say this:** "The browser parses the URL and checks its caches. DNS turns the hostname into an IP. It opens a TCP connection and does a TLS handshake. It sends the HTTP request. The request passes through a CDN, a load balancer and a reverse proxy to my Node app. The app runs middleware, talks to the DB and cache, and sends a response. The browser then parses the HTML, fetches CSS/JS/images and renders the page."

**Go deeper**, step by step:

```
1. URL parsing       https://shop.example.com/orders?page=2
                     scheme=https host=shop.example.com path=/orders query=page=2
   HSTS check        if the domain is on the HSTS list, http:// is upgraded to https:// in the browser itself
   Cache check       a fresh HTTP cache entry (Cache-Control: max-age) or service worker may answer with no network at all

2. DNS               browser cache -> OS cache (/etc/hosts too) -> recursive resolver (ISP / 1.1.1.1 / 8.8.8.8)
                     -> root servers -> .com TLD servers -> authoritative server for example.com
                     answer: A/AAAA record (IP), cached for its TTL. Often a CNAME to a CDN first.

3. TCP handshake     SYN -> SYN-ACK -> ACK                      (1 round trip)
4. TLS 1.3           ClientHello (+ key share) -> ServerHello + certificate + Finished   (1 round trip)
                     browser verifies the cert chain up to a trusted CA and that the name matches
   (HTTP/3: QUIC merges steps 3 and 4 over UDP; resumed connections can even send data in 0-RTT)

5. HTTP request      GET /orders?page=2  Host, Cookie/Authorization, Accept, Accept-Encoding ...
6. Edge              CDN (may answer from cache) -> load balancer (picks a healthy instance)
                     -> reverse proxy, e.g. nginx (TLS termination, gzip, limits)
7. Your app          Express: request-id -> logger -> helmet/CORS -> rate limit -> auth -> validation
                     -> controller -> service -> Redis cache / DB (from a connection pool) -> response
8. Response          status + headers (Content-Type, Cache-Control, Set-Cookie) + body (gzip/br compressed)
9. Rendering         parse HTML -> DOM; CSS -> CSSOM; JS may block parsing (use defer)
                     -> render tree -> layout -> paint -> composite
                     connection is kept alive and reused for the next requests
```

**Trap:** "Where can this be slow, and how do you find out?" Answer with numbers. DNS takes 20–100 ms uncached. Each round trip from India to a US region is about 200 ms, so put servers or a CDN close to users. Then there is app time: check p99 latency, traces and slow queries. Browser DevTools' **Timing** tab shows DNS, connect, TLS, TTFB and download separately.

**Deep dive:** Ch. 38.1, the "Big Picture" in the intro, Ch. 14 (tracing).

### Q2. HTTP methods and idempotency

**Say this:** "**Safe** means the method doesn't change server state, like GET and HEAD. **Idempotent** means doing it once or ten times leaves the server in the same state. GET, PUT and DELETE are idempotent. POST is not. PATCH isn't guaranteed to be. Idempotency matters because networks fail and clients retry. Only idempotent requests are safe to retry blindly. To make POST safe to retry, use an `Idempotency-Key`."

| Method | Meaning | Safe | Idempotent | Typical success |
|---|---|---|---|---|
| GET | read | ✅ | ✅ | 200 |
| HEAD | GET without body (check existence/size) | ✅ | ✅ | 200 |
| OPTIONS | which methods are allowed (CORS preflight) | ✅ | ✅ | 204 |
| POST | create / run an action | ❌ | ❌ | 201 + `Location`, or 202 |
| PUT | replace the whole resource | ❌ | ✅ | 200 / 204 (201 if created) |
| PATCH | partial update | ❌ | not guaranteed | 200 / 204 |
| DELETE | delete | ❌ | ✅ | 204 |

**Trap 1:** "DELETE returns 204 the first time and 404 the second. Is it still idempotent?" **Yes.** Idempotency is about **server state**, not the response. After 1 or 10 calls the resource is gone either way.

**Trap 2:** "Is `PATCH {"stock": {"$inc": -1}}` idempotent?" No. Relative operations ("add 1", "append item") change the result each time. `PATCH {"name":"Asha"}` (set a value) *is* idempotent in practice.

**Trap 3:** "Can a GET change data?" It must not. Crawlers, link prefetchers and `<img src>` tags fire GETs automatically. `GET /logout` or `GET /delete?id=5` are bugs, and also CSRF holes.

```js
// Making POST safe to retry (full version in Ch. 6)
app.post('/api/v1/payments', requireIdempotencyKey, async (req, res) => {
  // first request: process + store the response under the key
  // retry with same key + same body: replay the stored response, do NOT charge again
  // same key + different body: 422 (key reuse is a client bug)
});
```

**Deep dive:** Ch. 2.2, Ch. 6.

### Q3. Common HTTP status codes

**Say this:** "2xx means success, 3xx redirect, 4xx the client did something wrong, 5xx the server failed. The ones I use daily are 200, 201, 204, 400, 401, 403, 404, 409, 422, 429, 500, 502, 503 and 504."

| Code | Meaning | When to use it (real example) |
|---|---|---|
| 200 OK | success with body | `GET /orders/42` |
| 201 Created | resource created | `POST /orders`, plus `Location: /orders/43` |
| 202 Accepted | accepted, processed later | report export queued to a worker |
| 204 No Content | success, no body | `DELETE /orders/42` |
| 301 / 308 | moved permanently | old domain → new domain. **308 keeps the method** (POST stays POST) |
| 302 / 307 | temporary redirect | after login. **307 keeps the method** |
| 304 Not Modified | your cached copy is still valid | reply to `If-None-Match` with a matching ETag |
| 400 Bad Request | malformed request | invalid JSON, wrong types |
| 401 Unauthorized | **not authenticated** (who are you?) | missing/expired/invalid token |
| 403 Forbidden | **authenticated but not allowed** | a customer calling an admin route |
| 404 Not Found | doesn't exist (or you may not know it exists) | someone else's order: 404 hides that it exists |
| 405 Method Not Allowed | wrong method | `DELETE /login` |
| 409 Conflict | clashes with current state | email already registered, version conflict |
| 412 Precondition Failed | `If-Match` ETag doesn't match | someone else edited first (lost-update protection) |
| 415 Unsupported Media Type | wrong `Content-Type` | XML sent to a JSON API |
| 422 Unprocessable Content | valid JSON, but fails business rules | quantity = 0, end date before start date |
| 429 Too Many Requests | rate limited | plus `Retry-After: 30` |
| 500 Internal Server Error | unhandled bug | never leak the stack trace |
| 502 Bad Gateway | upstream sent a bad/no response | nginx can't reach Node (app crashed) |
| 503 Service Unavailable | temporarily can't serve | overloaded, maintenance, DB down (readiness fails) |
| 504 Gateway Timeout | upstream too slow | LB timed out waiting for your app |

**Trap:** "401 vs 403?" 401 means "log in (again)". The client should refresh the token or redirect to login. 403 means "you are logged in, and the answer is still no". Re-authenticating won't help. Also: **don't return 200 with `{ "error": ... }`**. Monitoring, retries, caches and clients all rely on the status code.

**Deep dive:** Ch. 2.3, Ch. 29 (401 vs 403 vs 404 vs 503 in detail).

### Q4. PUT vs PATCH

**Say this:** "PUT **replaces** the whole resource with the body I send. Any field I leave out is removed or reset, and PUT is idempotent. PATCH sends **only the changes**. It is smaller and convenient, but not guaranteed to be idempotent."

```
Current:   { "name": "Asha", "email": "a@x.com", "city": "Pune" }

PUT   /users/7  { "name": "Asha K", "email": "a@x.com" }
  ->  { "name": "Asha K", "email": "a@x.com" }                    city is GONE (full replace)

PATCH /users/7  { "name": "Asha K" }
  ->  { "name": "Asha K", "email": "a@x.com", "city": "Pune" }    only name changed
```

Two standard PATCH formats:

- **JSON Merge Patch** (RFC 7396, `Content-Type: application/merge-patch+json`): send the fields to change, and `null` means delete. Simple, and what most APIs do.
- **JSON Patch** (RFC 6902, `application/json-patch+json`): a list of operations, e.g. `[{"op":"replace","path":"/name","value":"Asha K"},{"op":"remove","path":"/city"}]`. Precise, and handles arrays well.

```js
// A safe PATCH in Express: whitelist fields (prevents mass assignment, Ch. 33.3)
const UpdateProfile = z.object({
  name: z.string().min(1).max(80),
  city: z.string().max(60).nullable(),
}).partial().strict();          // .partial(): every field optional; .strict(): unknown keys -> 400 (no "role": "admin")

app.patch('/api/v1/me', requireAuth, async (req, res) => {
  const changes = UpdateProfile.parse(req.body);
  const user = await User.findByIdAndUpdate(req.user.id, { $set: changes }, { new: true, runValidators: true });
  res.json({ data: toPublicUser(user) });
});
```

**Trap:** "Two admins edit the same product at once. How do you stop one silently overwriting the other?" Use **optimistic concurrency over HTTP**. `GET` returns an `ETag` (a version). The client sends `If-Match: <etag>` with its PUT/PATCH. If the version changed, return **412 Precondition Failed** (Area 4, Q6 below).

**Deep dive:** Ch. 2.9, Ch. 33.3.

### Q5. What makes an API RESTful?

**Say this:** "REST is an architectural style from Roy Fielding's PhD thesis, defined by constraints: client-server, **stateless**, **cacheable**, a **uniform interface**, layered system, and optional code-on-demand. In practice it means resources identified by URLs (nouns), standard methods as verbs, correct status codes, stateless requests that carry their own auth, and cacheable responses. Using JSON over HTTP doesn't by itself make an API RESTful."

| Constraint | Meaning | In your Express API |
|---|---|---|
| Client–server | UI and data storage evolve separately | React app and API deploy independently |
| **Stateless** | each request carries everything needed; no server memory of the client between requests | token/session ID on every request; any instance can serve it → easy horizontal scaling |
| **Cacheable** | responses say whether they can be cached | `Cache-Control`, `ETag` |
| **Uniform interface** | (a) resources identified by URI, (b) changed via representations (JSON), (c) self-descriptive messages (method, `Content-Type`, status), (d) HATEOAS: responses link to the next actions | `/orders/42`, proper verbs and codes, `links: { cancel: "/orders/42/cancel" }` |
| Layered system | client can't tell if it talks to the server or a CDN/proxy | CDN → LB → nginx → app |
| Code on demand (optional) | server can send code | rare in APIs |

**Richardson Maturity Model** (a common follow-up):

```
Level 0: one URL, everything is POST          POST /api  { "action": "getOrder", "id": 42 }
Level 1: resources                             POST /orders/42/get
Level 2: resources + HTTP verbs + status codes GET /orders/42 -> 200 / 404     <- most "REST APIs" in industry
Level 3: + hypermedia (HATEOAS)                response includes links to allowed next actions
```

```
❌ Not RESTful                      ✅ RESTful
GET  /getAllOrders                  GET    /orders?status=paid&limit=20
POST /createOrder                   POST   /orders
POST /deleteOrder?id=42             DELETE /orders/42
GET  /orders/42/cancel              POST   /orders/42/cancellation   (an action modelled as a sub-resource)
200 { "success": false }            404 / 409 / 422 with a consistent error body
```

**Trap:** "Is a stateful login session against REST?" The server *storing* session data in Redis is fine. The constraint is that each **request** is self-contained: it carries the session ID or token, so any instance can handle it. Keeping per-user state in the memory of one Node process (sticky sessions) is what breaks statelessness and scaling.

**Deep dive:** Ch. 2.4–2.6, Ch. 39 (REST vs GraphQL vs gRPC).

### Q6. Important HTTP headers

**Say this:** "Headers carry metadata. Each group does a different job: content (`Content-Type`, `Accept`), auth (`Authorization`, `Cookie`/`Set-Cookie`), caching (`Cache-Control`, `ETag`), CORS (`Origin`, `Access-Control-*`), security (`Strict-Transport-Security`, `Content-Security-Policy`), and operations (`X-Request-Id`, `Retry-After`, `X-Forwarded-For`)."

| Group | Header | What it does / why you care |
|---|---|---|
| Content | `Content-Type` | format of the body: `application/json; charset=utf-8`. Validate it on input (415) |
| | `Accept` | which format the client wants (content negotiation) |
| | `Content-Encoding` / `Accept-Encoding` | gzip/br compression |
| | `Content-Length` | body size; lets you reject huge bodies early |
| Auth | `Authorization` | `Bearer <jwt>` or `Basic ...` |
| | `Cookie` / `Set-Cookie` | session ID; always `HttpOnly; Secure; SameSite=Lax` (or `Strict`) |
| | `WWW-Authenticate` | sent with 401 to say how to authenticate |
| Caching | `Cache-Control` | `no-store`, `private, max-age=60`, `public, max-age=31536000, immutable` |
| | `ETag` / `If-None-Match` | version of a response → 304 Not Modified |
| | `Last-Modified` / `If-Modified-Since` | date-based version of the same idea |
| | `If-Match` | only update if the version still matches → else 412 |
| | `Vary` | which request headers change the response (e.g. `Vary: Accept-Encoding, Origin`) so caches don't mix them up |
| CORS | `Origin` | which site the browser request came from |
| | `Access-Control-Allow-Origin/-Methods/-Headers/-Credentials` | the server's answer to "may this origin call me?" |
| Security | `Strict-Transport-Security` | HTTPS only for this domain, for `max-age` seconds |
| | `Content-Security-Policy` | which scripts/sources may run → limits XSS |
| | `X-Content-Type-Options: nosniff` | browser must not guess the type (stops JSON being run as HTML) |
| | `X-Frame-Options` / CSP `frame-ancestors` | clickjacking protection |
| Operations | `X-Request-Id` / `traceparent` | correlate logs and traces across services |
| | `X-Forwarded-For` / `X-Forwarded-Proto` | real client IP/scheme behind a proxy; only trust them from your own proxy (`app.set('trust proxy', 1)`) |
| | `Retry-After` | with 429/503: when to retry |
| | `RateLimit-Limit/-Remaining/-Reset` | rate limit status (IETF draft, widely used) |
| | `Idempotency-Key` | makes POST safely retryable |
| | `Location` | URL of the new resource (201) or redirect target (3xx) |
| | `Host` | which site on a shared IP. Never trust it to build password-reset links (Ch. 33.13) |

**Trap:** "Why is trusting `X-Forwarded-For` dangerous?" A client can send its own fake value. If your rate limiter keys on it without `trust proxy` configured for exactly your proxy hops, attackers rotate fake IPs and bypass the limit (Ch. 10.8).

**Deep dive:** Ch. 2.7, Ch. 8.9, Ch. 16.4, Ch. 32.4.

### Q7. HTTP/1.1 vs HTTP/2 vs HTTPS

**Say this:** "HTTPS isn't a version. It is HTTP (any version) carried inside TLS, which gives encryption, integrity and server authentication. HTTP/1.1 is text-based and handles one request at a time per connection, so browsers open about 6 connections per host. HTTP/2 is binary and **multiplexes** many requests over one connection with header compression. It still suffers TCP head-of-line blocking. HTTP/3 fixes that by running over QUIC on UDP."

| | HTTP/1.1 (1997) | HTTP/2 (2015) | HTTP/3 (2022) |
|---|---|---|---|
| Format | text | binary frames | binary frames |
| Transport | TCP | TCP | **QUIC over UDP** |
| Concurrency | one in-flight request per connection (pipelining is unused in practice) → ~6 connections per host | **many streams on one connection** | many independent streams |
| Header compression | none | HPACK | QPACK |
| Head-of-line blocking | at HTTP level | fixed at HTTP level, **still at TCP level** (one lost packet stalls all streams) | gone (per-stream loss recovery) |
| Encryption | optional | browsers require TLS (`h2`) | always (TLS 1.3 built into QUIC) |
| Handshake | TCP + TLS | TCP + TLS | combined, 1-RTT (0-RTT on resume) |
| Server push | – | existed, now removed from browsers | – |

**HTTPS = HTTP + TLS.** TLS gives three guarantees:

1. **Confidentiality**: nobody on the café Wi-Fi can read the traffic (symmetric encryption, e.g. AES-GCM, with a key agreed by ECDHE).
2. **Integrity**: tampering is detected.
3. **Authentication**: the certificate, signed by a trusted CA, proves you are talking to the real `example.com`.

Old HTTP/1.1 tricks such as domain sharding, sprite sheets and bundling everything into one file matter much less under HTTP/2.

**In a Node deployment:** the CDN or load balancer speaks HTTP/2 or 3 with TLS to users. It **terminates TLS**, then talks plain HTTP/1.1 keep-alive (or re-encrypted HTTPS/mTLS inside a zero-trust network) to your Node instances. Add HSTS so browsers never fall back to `http://`.

**Trap:** "Does HTTP/2 make my API faster?" It helps pages that make many parallel requests over high-latency links (mobile in India). It doesn't help a single slow DB query. Measure before you claim a speed-up.

**Deep dive:** Ch. 38.2–38.3.

\newpage

## 46.2 Area 2: APIs and Auth

### Q1. Authentication vs authorization

**Say this:** "Authentication (**authN**) answers *who are you?*: password, OTP, OAuth login, token check. Failure is **401**. Authorization (**authZ**) answers *what are you allowed to do?*: roles, permissions, ownership. Failure is **403**, or 404 to hide that the resource exists. AuthN always comes first, and authZ must be checked on **every** request and every object, on the server."

```js
// The order is the whole point:
router.get('/orders/:id',
  authenticate,                       // authN: verify token/session -> req.user, else 401
  requirePermission('orders:read'),   // authZ (function level): role has the permission, else 403
  async (req, res) => {
    // authZ (object level): THIS order must belong to THIS user -> prevents IDOR/BOLA
    const order = await Order.findOne({ _id: req.params.id, userId: req.user.id });
    if (!order) return res.status(404).json({ error: { code: 'NOT_FOUND' } });
    res.json({ data: order });
  });
```

**Trap:** "The UI hides the Delete button for non-admins. Is that authorization?" No. That is UX. Anyone can call the API directly with curl. The #1 API vulnerability (OWASP API1, BOLA/IDOR) is a missing *object-level* check like the `userId` filter above.

**Deep dive:** Ch. 11.1, Ch. 29 (request validation pipeline), Ch. 30.

### Q2. Sessions vs JWT

**Say this:** "With **sessions**, the server stores the login state (usually in Redis), and the browser holds only a random session ID in an HttpOnly cookie. Logout and revocation are instant, but every request needs a store lookup. With **JWT**, the server signs a token that contains the claims, and any service with the key can verify it with no lookup. You can't easily revoke a JWT before it expires, though. That's why we use short-lived access tokens plus rotating refresh tokens. For a typical web app, I'd pick sessions. For many services or mobile clients, JWT access tokens with refresh rotation."

| | Session (stateful) | JWT (stateless) |
|---|---|---|
| Where state lives | server store (Redis) | inside the signed token |
| Client holds | random ID in HttpOnly cookie | token (memory/cookie) |
| Verify cost | 1 Redis lookup (~0.5 ms) | signature check, no I/O |
| Logout / revoke | delete the session: **instant** | hard: short expiry + denylist (`jti`) or token version |
| Change role now | instant | only after the token expires (or check version) |
| Size | ~32 bytes | 500 B – 1 KB+ on every request |
| Cross-service | services need the session store | any service with the public key (RS256/JWKS) |
| Main risks | CSRF (cookie), session fixation | XSS theft if in localStorage, alg confusion, no revocation |

**Trap:** "Is a JWT more secure because it's signed?" No. A signature proves the token wasn't **modified**, not that it is **secret**. The payload is only base64url, so anyone can read it. Also, putting a JWT in a cookie means you still need CSRF protection.

**Deep dive:** Ch. 11.7, Ch. 28 (sessions), Ch. 29 (JWT + refresh).

### Q3. How does a JWT work?

**Say this:** "A JWT is three base64url parts joined by dots: **header.payload.signature**. The header says the algorithm, the payload holds claims like `sub`, `exp` and `role`, and the signature is computed over the first two parts with a secret (HS256) or a private key (RS256/ES256). To verify, the server recomputes or checks the signature with the *expected* algorithm and key, then checks `exp`, `iss` and `aud`. If anyone changes one character of the payload, the signature no longer matches."

```
eyJhbGciOiJSUzI1NiIsImtpZCI6ImsxIn0 . eyJzdWIiOiJ1XzQyIiwicm9sZSI6ImN1c3RvbWVyIiwiZXhwIjoxNzMzMjAwMDAwfQ . <signature>
        header                                         payload                                              signature
{"alg":"RS256","kid":"k1"}        {"sub":"u_42","role":"customer","exp":1733200000,                RSASHA256(base64url(header) + "." +
                                   "iat":1733199100,"iss":"auth.shop.in","aud":"shop-api"}        base64url(payload), privateKey)
```

| Claim | Meaning |
|---|---|
| `sub` | subject (user ID) |
| `exp` / `iat` / `nbf` | expires at / issued at / not before (Unix seconds) |
| `iss` / `aud` | who issued it / who it is meant for |
| `jti` | unique token ID (for denylist / reuse detection) |

```js
const jwt = require('jsonwebtoken');

// Sign (auth service, private key)
const token = jwt.sign({ role: 'customer' }, privateKey, {
  algorithm: 'RS256', subject: user.id, expiresIn: '15m',
  issuer: 'auth.shop.in', audience: 'shop-api', keyid: 'k1',
});

// Verify (any API, public key). ALWAYS pin algorithms, issuer and audience.
function authenticate(req, res, next) {
  const [scheme, token] = (req.headers.authorization || '').split(' ');
  if (scheme !== 'Bearer' || !token) return res.status(401).json({ error: { code: 'NO_TOKEN' } });
  try {
    const claims = jwt.verify(token, publicKey, {
      algorithms: ['RS256'], issuer: 'auth.shop.in', audience: 'shop-api', clockTolerance: 5,
    });
    req.user = { id: claims.sub, role: claims.role };
    next();
  } catch (err) {
    const code = err.name === 'TokenExpiredError' ? 'TOKEN_EXPIRED' : 'INVALID_TOKEN';
    res.status(401).json({ error: { code } });   // client refreshes on TOKEN_EXPIRED
  }
}
```

**Trap:** the classic JWT attacks.

1. `alg: none`, accepted by naive libraries.
2. **Algorithm confusion**: an RS256 public key used as an HS256 secret. Fix: pin `algorithms`.
3. Weak HS256 secrets that can be brute-forced offline.
4. Sensitive data (PAN, phone) in the payload, which anyone can read.
5. Tokens in `localStorage`, where XSS can steal them.
6. No `aud` check, so a token for service A works on service B.

**Deep dive:** Ch. 11.4, Ch. 29.

### Q4. OAuth 2.0 in simple words

**Say this:** "OAuth 2.0 is for **delegated authorization**. It lets an app act on your behalf at another service without ever seeing your password. Think of a hotel key card: reception (the authorization server) gives you a card that opens only your room (scopes), only until checkout (expiry), and the doors (APIs) check the card, not your ID. **OpenID Connect** adds login on top: an `id_token` that says who the user is. 'Login with Google' is OIDC."

Four roles: **Resource Owner** (you), **Client** (the app, e.g. a Canva-like site), **Authorization Server** (Google's auth), **Resource Server** (the Google Drive API).

**Authorization Code + PKCE**, the flow to use for web and mobile apps:

```
1. App creates code_verifier (random) and code_challenge = SHA256(code_verifier), plus random state
2. App redirects the browser to:
   https://accounts.google.com/o/oauth2/v2/auth?response_type=code&client_id=...
     &redirect_uri=https://app.in/callback&scope=openid email drive.readonly
     &state=<random>&code_challenge=<hash>&code_challenge_method=S256
3. User logs in at Google (password never touches your app) and approves the scopes
4. Google redirects back: https://app.in/callback?code=<one-time code>&state=<same random>
5. App checks state (CSRF protection), then server-to-server:
   POST /token  code + code_verifier + client_id (+ client_secret for confidential clients)
6. Google returns access_token (call the Drive API), refresh_token, id_token (who the user is, OIDC)
```

| Grant | Use it for |
|---|---|
| Authorization Code + **PKCE** | web apps, SPAs, mobile apps (the default today) |
| Client Credentials | machine-to-machine (cron service → internal API), no user involved |
| Device Code | TVs/CLIs without a browser |
| ~~Implicit~~, ~~Password~~ | deprecated (OAuth 2.1 removes them) |

**Trap:** "Is OAuth authentication?" Plain OAuth gives you an access token for an API, not proof of who logged in. Use OIDC's `id_token`, and verify its signature, `iss`, `aud` and `nonce`. Also always validate `state`, use exact-match `redirect_uri`s, and use PKCE. Most real OAuth bugs come from skipping these (Ch. 34).

**Deep dive:** Ch. 11.5, Ch. 34 (OAuth pitfalls).

### Q5. Pagination: offset vs cursor

**Say this:** "**Offset** pagination (`LIMIT 20 OFFSET 10000`) is simple and lets you jump to page N. But the database still reads and discards all the skipped rows, so deep pages get slow, and inserts make items shift or repeat between pages. **Cursor (keyset)** pagination says 'give me 20 items after this last one' (`WHERE (created_at, id) < ($1, $2)`). It uses the index, so every page costs the same and results stay stable. You lose jump-to-page. I use cursor pagination for feeds and large tables, and offset for small admin tables."

```sql
-- Offset: page 501 reads 10,020 rows and throws away 10,000
SELECT id, total, created_at FROM orders
WHERE user_id = $1 ORDER BY created_at DESC, id DESC
LIMIT 20 OFFSET 10000;

-- Cursor/keyset: always reads ~20 rows via the index (user_id, created_at DESC, id DESC)
SELECT id, total, created_at FROM orders
WHERE user_id = $1 AND (created_at, id) < ($2, $3)     -- values from the last row of the previous page
ORDER BY created_at DESC, id DESC
LIMIT 21;                                              -- fetch 1 extra to know if there is a next page
```

```js
// Opaque cursor: clients must not build or depend on its format
const encode = (row) => Buffer.from(JSON.stringify([row.created_at, row.id])).toString('base64url');
const decode = (c) => JSON.parse(Buffer.from(c, 'base64url').toString());   // validate shape/types before using!
// Response: { data: [...20 items], page: { nextCursor: hasMore ? encode(last) : null } }
```

| | Offset | Cursor |
|---|---|---|
| Deep pages | slow (O(offset)) | fast (O(limit)) |
| Concurrent inserts/deletes | items skipped or duplicated | stable |
| Jump to page 37 / total pages | ✅ | ❌ (only next/prev) |
| Sort by any column | easy | needs a unique tie-breaker (`id`) + matching index |
| Best for | small admin tables, search results | feeds, order history, infinite scroll, sync APIs |

**Trap:** "Why add `id` to the cursor?" `created_at` isn't unique. Two orders created in the same millisecond would be skipped or duplicated at the page boundary. The tie-breaker makes the order total.

**Deep dive:** Ch. 12.

### Q6. Rate limiting an API

**Say this:** "Rate limiting caps how many requests a client can make in a time window. It protects against abuse, brute force, scraping and one noisy tenant hurting everyone else. I'd pick an algorithm (usually token bucket or sliding window), a key (user ID or API key, falling back to IP), and keep the counters in **Redis** so all instances share them. Updates must be atomic (a Lua script). Over the limit, respond **429** with `Retry-After`."

| Algorithm | Idea | Pros / cons |
|---|---|---|
| Fixed window | counter per minute, reset at :00 | simple; allows 2× burst at the window edge |
| Sliding log | store each timestamp, count the last 60 s | exact; memory heavy |
| Sliding window counter | weighted mix of current + previous window | accurate enough, cheap (very common) |
| **Token bucket** | bucket refills at R tokens/s up to B; each request takes one | allows controlled bursts; used by AWS, Stripe |
| Leaky bucket | requests leave at a constant rate (queue) | smooth output; adds latency |

```js
// Minimal fixed-window limiter in Redis (atomic via MULTI). Production token bucket with Lua: Ch. 10.5
async function rateLimit(req, res, next) {
  const key = `rl:${req.user?.id ?? req.ip}:${Math.floor(Date.now() / 60000)}`;   // per minute
  const [[, count]] = await redis.multi().incr(key).expire(key, 60).exec();
  const limit = req.user ? 600 : 60;
  res.set('RateLimit-Limit', String(limit)).set('RateLimit-Remaining', String(Math.max(0, limit - count)));
  if (count > limit) return res.set('Retry-After', '60').status(429).json({ error: { code: 'RATE_LIMITED' } });
  next();
}
```

**Layers:** CDN/WAF (per IP, DDoS) → API gateway (per API key/plan) → app (per user + per route). Use **tighter limits on sensitive routes**: login, OTP, password reset. Rate limit by account as well as by IP, because attackers rotate IPs.

**Trap:** "Redis goes down. Fail open or fail closed?" Usually **fail open** for general traffic, so the outage doesn't become yours, with a local in-memory fallback limit. **Fail closed** for login/OTP, where abuse costs real money (SMS) or accounts.

**Deep dive:** Ch. 10.

\newpage

## 46.3 Area 3: Databases and SQL

### Q1. SQL vs NoSQL

**Say this:** "SQL databases (PostgreSQL, MySQL) store data in tables with a fixed schema, relations, joins and strong ACID transactions. They suit data that is relational and must be correct, like orders, payments and inventory. NoSQL is a family: document (MongoDB), key-value (Redis), wide-column (Cassandra), graph (Neo4j). Each trades some of that for flexible schemas, a specific access pattern, or easier horizontal scaling. I choose by **access patterns and consistency needs**, not hype. Modern Postgres has JSONB, and MongoDB has multi-document transactions, so the line is blurrier than people think."

| | SQL (PostgreSQL) | Document NoSQL (MongoDB) |
|---|---|---|
| Model | tables, rows, foreign keys | JSON-like documents, embedded data |
| Schema | enforced, migrations | flexible (enforce with Mongoose / `$jsonSchema`) |
| Relations | JOINs (strong) | embed or reference; `$lookup` (weaker) |
| Transactions | ACID, mature | single-doc atomic; multi-doc transactions on replica sets (costlier) |
| Scaling | vertical + read replicas; sharding via Citus etc. | built-in sharding |
| Great for | payments, orders, accounting, reporting | catalogs, content, user profiles, event data with varying shape |

**Trap:** "MongoDB because it scales better?" A single well-indexed Postgres server handles thousands of transactions a second, which is more than most startups ever need. Choosing NoSQL "for scale" while losing constraints and joins is a common junior mistake. Say the trade-off.

**Deep dive:** Ch. 18.1, Ch. 37.18.

### Q2. What is an index?

**Say this:** "An index is a separate sorted data structure, usually a **B-Tree**, that maps column values to row locations. The database can then jump to matching rows in O(log n) instead of scanning the whole table, like the index at the back of a book. The cost: extra storage, and every INSERT/UPDATE/DELETE must update the index too. So I index the columns my queries filter, join and sort on, and verify with `EXPLAIN`."

```sql
-- Query: a user's latest orders
SELECT * FROM orders WHERE user_id = 42 ORDER BY created_at DESC LIMIT 20;

-- Without an index: Seq Scan on orders (10M rows) -> ~2 s
CREATE INDEX idx_orders_user_created ON orders (user_id, created_at DESC);
-- With it: Index Scan using idx_orders_user_created -> ~2 ms

EXPLAIN ANALYZE SELECT ...;   -- look for Seq Scan vs Index Scan, rows read vs returned, actual time
```

Key rules:

- **Composite index order matters** (the leftmost prefix rule). `(user_id, created_at)` helps `WHERE user_id=?` and `WHERE user_id=? ORDER BY created_at`, but not `WHERE created_at > ?` alone. In MongoDB, use the **ESR** order: Equality → Sort → Range.
- **Selectivity**: indexing `gender` or `is_active` rarely helps.
- **Indexes are skipped when** you wrap the column in a function (`WHERE LOWER(email)=...` unless it's an expression index), use a leading wildcard (`LIKE '%abc'`), compare mismatched types, or when the query returns most of the table.
- A **covering index** (`INCLUDE (total)`) can answer the query without touching the table.
- **Unique indexes** also enforce correctness (one account per email) and protect against races.

**Trap:** "Why not index every column?" Writes get slower, memory fills with indexes that don't fit in RAM, and the planner has more bad choices. Drop indexes nobody uses (`pg_stat_user_indexes`).

**Deep dive:** Ch. 4.

### Q3. SQL joins explained

**Say this:** "A join combines rows from two tables on a condition. **INNER** keeps only matching pairs. **LEFT** keeps all rows of the left table, with NULLs where nothing matches on the right. RIGHT is the mirror. **FULL OUTER** keeps everything from both sides. **CROSS** gives every combination. A **self join** joins a table to itself."

```
users                       orders
id | name                   id | user_id | total
1  | Asha                   10 | 1       | 500
2  | Ravi                   11 | 1       | 200
3  | Meena                  12 | 2       | 900
                            13 | 9       | 100     <- user 9 doesn't exist (orphan)
```

```sql
-- INNER JOIN: only users WITH orders, only orders WITH users
SELECT u.name, o.total FROM users u JOIN orders o ON o.user_id = u.id;
-- Asha 500 | Asha 200 | Ravi 900                                          (3 rows)

-- LEFT JOIN: every user, orders if any
SELECT u.name, o.total FROM users u LEFT JOIN orders o ON o.user_id = u.id;
-- Asha 500 | Asha 200 | Ravi 900 | Meena NULL                             (4 rows)

-- "Users who never ordered" (anti-join): LEFT JOIN + IS NULL, or NOT EXISTS
SELECT u.name FROM users u
WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.user_id = u.id);         -- Meena

-- FULL OUTER JOIN: everything from both sides
-- Asha 500 | Asha 200 | Ravi 900 | Meena NULL | NULL 100                  (5 rows)

-- SELF JOIN: employee and their manager from one table
SELECT e.name AS employee, m.name AS manager
FROM employees e LEFT JOIN employees m ON m.id = e.manager_id;

-- Aggregate across a join: total spend per user, including users with 0
SELECT u.name, COALESCE(SUM(o.total), 0) AS spend
FROM users u LEFT JOIN orders o ON o.user_id = u.id
GROUP BY u.id, u.name;
```

**Trap 1:** "I used LEFT JOIN, but users without orders disappeared." You put a condition on the right table in `WHERE` (`WHERE o.status='paid'`). That removes the NULL rows and silently turns it into an INNER JOIN. Move the condition into `ON`: `LEFT JOIN orders o ON o.user_id = u.id AND o.status = 'paid'`.

**Trap 2:** "Why did my SUM double?" Joining two one-to-many tables (orders and addresses) multiplies rows. Aggregate in subqueries first, then join.

**Bonus (how the DB executes joins):** nested loop (small inputs or indexed inner side), hash join (large unsorted inputs), merge join (both inputs sorted). You'll see these in `EXPLAIN`. In MongoDB, `$lookup` is a left outer join. Index the foreign field.

**Deep dive:** Ch. 37.2, Ch. 37.10.

### Q4. Normalization basics

**Say this:** "Normalization means organizing tables so **each fact is stored once**. That removes update, insert and delete anomalies. **1NF**: atomic values, no repeating groups. **2NF**: no column depends on only part of a composite key. **3NF**: no column depends on another non-key column. Then I **denormalize deliberately** where reads need it, like storing `order_total` or a product name snapshot on the order, and accept the cost of keeping it in sync."

```
❌ Unnormalized: orders(order_id, customer_name, customer_phone, items="pen x2, book x1")
   - items is a list in one column               -> violates 1NF (can't query/index items)
   - customer phone repeated on every order      -> change phone = update 500 rows (update anomaly)

✅ Normalized (3NF):
   customers(id, name, phone)
   orders(id, customer_id -> customers.id, created_at)
   products(id, name, price)
   order_items(order_id, product_id, qty, unit_price_at_purchase)   PK (order_id, product_id)
```

Why `unit_price_at_purchase` isn't a violation: it's a **different fact** (the price *at that time*). Copying `products.price` into orders is correct because historical orders must not change when the price changes. Interviewers love this.

| Normalize when | Denormalize when |
|---|---|
| data changes often, correctness matters (OLTP) | read-heavy, data rarely changes (product name on an order line) |
| many relationships | you need precomputed counts/totals (`comments_count`) |
| | analytics/reporting (star schema, OLAP) |
| | MongoDB: data read together → embed |

**Deep dive:** Ch. 18.2, Ch. 37.9 (1NF → BCNF worked example).

### Q5. The N+1 query problem

**Say this:** "N+1 happens when you run 1 query to fetch a list, then **one more query per item** to fetch related data. That's 101 round trips for 100 items. It usually hides inside an ORM loop or a GraphQL resolver. The fix is to fetch the related data in **one batched query**: a JOIN, `WHERE id IN (...)`, Mongoose `populate` (which batches with `$in`), or DataLoader in GraphQL."

```js
// ❌ N+1: 1 query for orders + 100 queries for users (100 × ~1 ms network = 100 ms+)
const orders = await Order.find().limit(100).lean();
for (const o of orders) {
  o.user = await User.findById(o.userId).lean();
}

// ✅ 2 queries total, regardless of N
const orders = await Order.find().limit(100).lean();
const ids = [...new Set(orders.map((o) => String(o.userId)))];
const users = await User.find({ _id: { $in: ids } }, { name: 1 }).lean();
const byId = new Map(users.map((u) => [String(u._id), u]));
orders.forEach((o) => { o.user = byId.get(String(o.userId)); });

// ✅ SQL: one query with a JOIN
// SELECT o.*, u.name FROM orders o JOIN users u ON u.id = o.user_id ORDER BY o.created_at DESC LIMIT 100;
```

**How you find it in production:** traces show a "comb" of many identical short DB spans under one request. DB logs show the same query with different IDs. Enable ORM query logging in development. Also run a test that asserts the query count.

**Trap:** "Is `populate` always the fix?" It turns N+1 into 1+1, which is great. But populating huge arrays or nested populates can still fetch far too much. Select only the fields you need, and consider embedding for data that is always read together.

**Deep dive:** Ch. 18.4.

### Q6. WHERE vs HAVING

**Say this:** "`WHERE` filters **rows before** grouping, so it can't use aggregates. `HAVING` filters **groups after** `GROUP BY` and aggregation, so it can use `COUNT`, `SUM` and friends. Put every filter you can in `WHERE`, so fewer rows reach the expensive grouping step."

```sql
-- Customers who placed more than 5 PAID orders in 2026, and their total spend
SELECT user_id, COUNT(*) AS paid_orders, SUM(total) AS spend
FROM orders
WHERE status = 'paid'                                         -- row filter (can use an index)
  AND created_at >= '2026-01-01' AND created_at < '2027-01-01'
GROUP BY user_id
HAVING COUNT(*) > 5                                           -- group filter (needs the aggregate)
ORDER BY spend DESC;
```

**Logical order of execution** (explains everything, including "why can't I use my SELECT alias in WHERE?"):

```
FROM / JOIN  ->  WHERE  ->  GROUP BY  ->  HAVING  ->  SELECT (aliases, window functions)  ->  DISTINCT  ->  ORDER BY  ->  LIMIT
```

| | WHERE | HAVING |
|---|---|---|
| Filters | individual rows | groups |
| Runs | before GROUP BY | after GROUP BY |
| Aggregates (`COUNT`, `SUM`) | ❌ not allowed | ✅ |
| Can use indexes | ✅ | usually not (works on grouped results) |
| Without GROUP BY | normal | treats the whole result as one group |

**Trap:** "`HAVING status = 'paid'` gives the same answer, so what's wrong?" It may work (Postgres allows it only if `status` is grouped), but it filters after grouping all rows. That's slower and confusing. Row conditions belong in `WHERE`. MongoDB's equivalent: `$match` before `$group` = WHERE, `$match` after `$group` = HAVING.

**Deep dive:** Ch. 37.2.

\newpage

## 46.4 Area 4: Transactions and Locks

### Q1. ACID properties

**Say this:** "A transaction is a group of operations that succeed or fail as one unit. **Atomicity**: all or nothing. **Consistency**: constraints and rules hold before and after. **Isolation**: concurrent transactions don't see each other's half-done work. **Durability**: once committed, it survives a crash. Example: transferring ₹500 debits A and credits B. Without atomicity, a crash between the two steps loses money."

| Letter | Guarantee | How the DB implements it |
|---|---|---|
| **A**tomicity | all or nothing; rollback on error | undo information / MVCC versions; WAL replay on crash |
| **C**onsistency | constraints (FK, UNIQUE, CHECK) never broken | constraint checks at statement/commit time. **Your app's** rules are your job |
| **I**solation | concurrent transactions behave as if (more or less) alone | MVCC snapshots + locks; the level is configurable (Q2) |
| **D**urability | committed = permanent | write-ahead log (WAL) flushed (`fsync`) before COMMIT returns; replicas |

```js
// node-postgres: always use ONE client from the pool for the whole transaction
const client = await pool.connect();
try {
  await client.query('BEGIN');
  const { rowCount } = await client.query(
    'UPDATE accounts SET balance = balance - $1 WHERE id = $2 AND balance >= $1', [500, fromId]);
  if (rowCount === 0) throw new Error('INSUFFICIENT_FUNDS');
  await client.query('UPDATE accounts SET balance = balance + $1 WHERE id = $2', [500, toId]);
  await client.query('INSERT INTO ledger (from_id, to_id, amount) VALUES ($1, $2, $3)', [fromId, toId, 500]);
  await client.query('COMMIT');
} catch (e) {
  await client.query('ROLLBACK');
  throw e;
} finally {
  client.release();   // forget this and the pool leaks connections (Ch. 7)
}
```

**Trap:** "The C in ACID and the C in CAP: same thing?" No. ACID's C means *data satisfies the constraints*. CAP's C means *linearizability*: every read sees the latest write across replicas. Mixing them up is a classic tell.

**Deep dive:** Ch. 5.2–5.4, Ch. 37.7.

### Q2. Transaction isolation levels

**Say this:** "Isolation levels trade correctness for concurrency. From weakest to strongest: **Read Uncommitted**, **Read Committed** (Postgres default), **Repeatable Read** (MySQL InnoDB default), **Serializable**. Higher levels prevent more anomalies, but cause more blocking or more aborted transactions that you must retry."

| Level | Dirty read | Non-repeatable read | Phantom read | Notes |
|---|---|---|---|---|
| Read Uncommitted | possible | possible | possible | Postgres silently treats it as Read Committed |
| **Read Committed** | ✗ | possible | possible | **Postgres default**; each *statement* sees a fresh snapshot |
| **Repeatable Read** | ✗ | ✗ | possible by the standard; ✗ in Postgres (snapshot) and mostly ✗ in InnoDB (gap locks) | **MySQL default**; one snapshot for the whole transaction |
| **Serializable** | ✗ | ✗ | ✗ | result equals *some* one-at-a-time order; may fail with `40001`, so **retry** |

```js
await client.query('BEGIN ISOLATION LEVEL SERIALIZABLE');
// ... reads and writes ...
await client.query('COMMIT');   // may throw code '40001' (serialization_failure) -> retry the WHOLE transaction
```

**How it works:** **MVCC**. The DB keeps multiple versions of each row. Readers see a consistent snapshot and never block writers. Writers lock the rows they change.

**Trap:** "Does Read Committed prevent lost updates?" No. Two read-modify-write transactions can still overwrite each other (Q6). Use atomic updates, `FOR UPDATE`, or a version check. Raising the level isn't the only, or cheapest, tool.

**Deep dive:** Ch. 5.5, Ch. 37.11.

### Q3. Dirty, non-repeatable and phantom reads

**Say this:** "A **dirty read** sees another transaction's uncommitted data, which may be rolled back. A **non-repeatable read** reads the same row twice and gets different values, because someone committed an update in between. A **phantom read** re-runs a range query and **new rows** appear or disappear, because someone inserted or deleted matching rows."

```
DIRTY READ (only possible in Read Uncommitted)
T1: UPDATE accounts SET balance = 0 WHERE id=1;     (not committed)
T2:                                   SELECT balance -> 0      <- reads uncommitted data
T1: ROLLBACK;                                                    balance was never really 0

NON-REPEATABLE READ (same ROW, different VALUE; possible in Read Committed)
T1: SELECT price FROM products WHERE id=7;  -> 100
T2:                                   UPDATE products SET price=120 WHERE id=7; COMMIT;
T1: SELECT price FROM products WHERE id=7;  -> 120   <- same row, changed inside one transaction

PHANTOM READ (same QUERY, different SET of rows; possible in Read Committed)
T1: SELECT COUNT(*) FROM bookings WHERE seat=5 AND show=9;  -> 0
T2:                                   INSERT INTO bookings(seat, show) VALUES (5, 9); COMMIT;
T1: SELECT COUNT(*) FROM bookings WHERE seat=5 AND show=9;  -> 1   <- a "phantom" row appeared
```

**Why it matters in real code:** the phantom case is exactly the **double booking** bug. "Check that no booking exists, then insert" is a race. The best fix is a **UNIQUE constraint** `(show_id, seat_id)`: the database rejects the second insert no matter the timing. Serializable, or locking the parent row, also works.

**Trap:** "Name an anomaly that Repeatable Read (snapshot isolation) still allows." **Write skew**. Two doctors each check "is someone else on call?", both see yes, both go off call. Each transaction updated a *different* row, so no row-level conflict is detected. Fix with Serializable, or by locking the rows you read (`SELECT ... FOR UPDATE`).

**Deep dive:** Ch. 5.5, Ch. 17.

### Q4. Optimistic vs pessimistic locking

**Say this:** "**Pessimistic** locking assumes conflicts are likely, so it locks the row before working (`SELECT ... FOR UPDATE`) and others wait. **Optimistic** locking assumes conflicts are rare. It doesn't lock, and instead checks a **version** at write time (`UPDATE ... WHERE version = 3`). If someone else changed the row, 0 rows are updated and you retry or report a conflict. I use optimistic for low-contention edits like profiles and documents, and pessimistic (or an atomic update) for hot rows like stock and seats."

```sql
-- PESSIMISTIC: lock the row inside a transaction
BEGIN;
SELECT stock FROM products WHERE id = 7 FOR UPDATE;      -- other transactions wanting this row WAIT here
-- app checks stock >= qty
UPDATE products SET stock = stock - 2 WHERE id = 7;
COMMIT;                                                   -- lock released
-- Variants: FOR UPDATE NOWAIT (error instead of waiting), FOR UPDATE SKIP LOCKED (job queues: grab unlocked rows)
```

```js
// OPTIMISTIC: version column, no locks held while the user thinks
async function updateProduct(id, changes, expectedVersion) {
  const { rowCount } = await pool.query(
    `UPDATE products SET name = $1, price = $2, version = version + 1
     WHERE id = $3 AND version = $4`,
    [changes.name, changes.price, id, expectedVersion]);
  if (rowCount === 0) throw new ConflictError('Product was modified by someone else');   // -> HTTP 409/412
}

// MongoDB equivalent: conditional update
const res = await Product.updateOne({ _id: id, version: expectedVersion },
                                    { $set: changes, $inc: { version: 1 } });
if (res.modifiedCount === 0) throw new ConflictError();
```

| | Optimistic | Pessimistic |
|---|---|---|
| Assumes | conflicts are rare | conflicts are common |
| Mechanism | version/timestamp check on write | row locks (`FOR UPDATE`) |
| Waiting | none; a loser retries | others block |
| Risk | many retries under high contention | deadlocks, lock waits, held connections |
| Good for | profile/document edits, long user "think time" | inventory, seat booking, wallet balance |

**Trap:** "Can you hold a `FOR UPDATE` lock while calling the payment gateway?" Never hold DB locks or transactions across slow network calls. You'd block other requests and exhaust the connection pool. Reserve the item, commit, call the gateway, then confirm in a new transaction (Ch. 13.7).

**Deep dive:** Ch. 17.2, Ch. 37.11.

### Q5. What is a deadlock?

**Say this:** "A deadlock is when two or more transactions each hold a lock the other needs, so they wait for each other forever. Databases detect the cycle and **abort one transaction** as the victim. Postgres raises error `40P01`. I prevent deadlocks by **always locking rows in the same order**, keeping transactions short, and **retrying** the aborted transaction."

```
T1: UPDATE accounts ... WHERE id = 1;   -- T1 locks row 1
T2: UPDATE accounts ... WHERE id = 2;   -- T2 locks row 2
T1: UPDATE accounts ... WHERE id = 2;   -- T1 waits for T2
T2: UPDATE accounts ... WHERE id = 1;   -- T2 waits for T1  -> cycle -> DB kills one (40P01)

Classic cause: transfer(A -> B) and transfer(B -> A) at the same time.
```

```js
// Prevention: lock in a consistent order (e.g. by id) no matter the transfer direction
const [first, second] = [fromId, toId].sort();
await client.query('SELECT id FROM accounts WHERE id IN ($1, $2) ORDER BY id FOR UPDATE', [first, second]);

// Recovery: retry deadlocks and serialization failures with backoff (transaction must be re-run from BEGIN)
async function withTxRetry(fn, attempts = 3) {
  for (let i = 1; ; i++) {
    try { return await runInTransaction(fn); }
    catch (e) {
      if (!['40P01', '40001'].includes(e.code) || i >= attempts) throw e;
      await sleep(2 ** i * 20 + Math.random() * 20);   // backoff + jitter
    }
  }
}
```

The four **Coffman conditions** must all hold for a deadlock: mutual exclusion, hold-and-wait, no preemption, circular wait. Consistent lock ordering breaks *circular wait*.

**Trap:** "Can Node.js deadlock without a database?" Yes, logically. Two async flows that each acquire a Redis/in-memory lock and wait for the other's, or a pool of size 1 where a transaction waits for a second connection from the same pool. The latter is **pool deadlock**, a real Node bug.

**Deep dive:** Ch. 5.6, Ch. 37.11.

### Q6. Preventing lost updates

**Say this:** "A lost update happens when two requests both read a value, both modify it in app memory, and both write it back. The second write silently erases the first. Stock 10 → both write 9, but two units were sold. The fixes, in order of preference: let the DB do it with an **atomic update** (`SET stock = stock - 1 WHERE stock >= 1`); a **version check** (optimistic); `SELECT ... FOR UPDATE` (pessimistic); Serializable with retry. Over HTTP, use **ETag + If-Match**."

```js
// ❌ Read-modify-write in JavaScript (lost update under concurrency)
const p = await Product.findById(id);
p.stock -= qty;                 // both requests compute 10 - 1 = 9
await p.save();

// ✅ 1. Atomic conditional update: the DB does read+check+write as one step
// SQL:   UPDATE products SET stock = stock - $1 WHERE id = $2 AND stock >= $1   -> rowCount 0 = out of stock
const r = await Product.updateOne({ _id: id, stock: { $gte: qty } }, { $inc: { stock: -qty } });
if (r.modifiedCount === 0) throw new ConflictError('OUT_OF_STOCK');

// ✅ 2. Optimistic version check (Q4): UPDATE ... WHERE id=$1 AND version=$2
// ✅ 3. Pessimistic lock (Q4):         SELECT ... FOR UPDATE inside a transaction
// ✅ 4. Constraint as safety net:      CHECK (stock >= 0), UNIQUE (show_id, seat_id)
```

```js
// ✅ Lost updates across the network: ETag / If-Match (two admins editing the same product)
app.get('/api/v1/products/:id', async (req, res) => {
  const p = await Product.findById(req.params.id).lean();
  res.set('ETag', `"${p.version}"`).json({ data: p });
});
app.put('/api/v1/products/:id', async (req, res) => {
  const version = Number(String(req.get('If-Match') || '').replaceAll('"', ''));
  if (!version) return res.status(428).json({ error: { code: 'PRECONDITION_REQUIRED' } });
  const r = await Product.updateOne({ _id: req.params.id, version }, { $set: req.body.data, $inc: { version: 1 } });
  if (r.matchedCount === 0) return res.status(412).json({ error: { code: 'STALE_VERSION' } });   // reload, then retry
  res.status(204).end();
});
```

(In real code, validate `req.body.data` with a schema first, as in Area 1, Q4.)

**Trap:** "Does wrapping the read-modify-write in a transaction fix it?" **Not at Read Committed.** Both transactions read 10, both write 9, and both commit. You also need `FOR UPDATE`, an atomic update, or Serializable. Saying "just use a transaction" is the most common wrong answer.

**Deep dive:** Ch. 5.5 ("The lost update problem, shown"), Ch. 17, Ch. 5.9 (race-condition exploits).
