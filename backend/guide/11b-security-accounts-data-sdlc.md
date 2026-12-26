# 34. Account Security: Password Reset, OTP, MFA, OAuth Pitfalls, Enumeration

Account takeover (ATO) is the most profitable attack against consumer apps (wallets, food delivery, e-commerce, gaming). Most ATOs don't break the login. They abuse the **side doors**: reset flows, OTPs, OAuth linking and email changes.

## 34.1 Password reset: the secure flow

**Common bugs found in real apps:**

| Bug | Exploit |
|---|---|
| Token generated with `Math.random()` or a timestamp | Predictable: the attacker computes the token |
| Token stored in plain text | A DB leak lets the attacker reset anyone's password |
| No expiry / reusable token | Old emails in a compromised inbox stay valid forever |
| Reset link built from `req.headers.host` | **Host header injection**: the attacker requests a reset for the victim with `Host: evil.com`. The victim gets a real email from you with a link to evil.com containing **their valid token**, clicks it, and the attacker captures the token |
| Token leaked via `Referer` | The reset page loads third-party scripts/analytics; the URL with the token leaks to them |
| Different response for known/unknown emails | User enumeration |
| Old sessions stay alive after reset | The attacker who already had access stays logged in |
| Reset token not bound to the user / OTP brute-forceable | Change `userId` in the request, or brute-force a 4-digit code |

```js
// models/PasswordResetToken.js
const schema = new mongoose.Schema({
  userId: { type: ObjectId, required: true, index: true },
  tokenHash: { type: String, required: true, unique: true },
  expiresAt: { type: Date, required: true },
});
schema.index({ expiresAt: 1 }, { expireAfterSeconds: 0 });   // Mongo deletes expired tokens
```

```js
// services/passwordReset.service.js
const crypto = require('node:crypto');
const config = require('../config');

const sha256 = (s) => crypto.createHash('sha256').update(s).digest('hex');
const RESET_TTL_MS = 15 * 60 * 1000;   // 15 minutes

// POST /auth/forgot-password { email }
async function requestReset(email) {
  const user = await User.findOne({ email: email.trim().toLowerCase() }).lean();

  if (user && user.status === 'active') {
    await PasswordResetToken.deleteMany({ userId: user._id });     // only ONE valid token at a time
    const token = crypto.randomBytes(32).toString('base64url');     // CSPRNG, 256 bits
    await PasswordResetToken.create({
      userId: user._id,
      tokenHash: sha256(token),                                     // store only the hash
      expiresAt: new Date(Date.now() + RESET_TTL_MS),
    });
    // Link from CONFIG, never from the Host header
    const link = `${config.APP_BASE_URL}/reset-password#token=${token}`;
    // Fragment (#) instead of query (?): fragments are not sent to servers or in Referer headers
    await emailQueue.add('password-reset', { userId: String(user._id), link });
  }
  // SAME response (and roughly the same timing, since the email is queued) whether or not the user exists
  return { message: 'If an account exists for this email, a reset link has been sent.' };
}

// POST /auth/reset-password { token, newPassword }
async function resetPassword(token, newPassword) {
  // Atomic find-and-delete: single use, race-safe (Ch. 17)
  const record = await PasswordResetToken.findOneAndDelete({
    tokenHash: sha256(token),
    expiresAt: { $gt: new Date() },
  });
  if (!record) throw new AppError(400, 'INVALID_TOKEN', 'This link is invalid or has expired');

  const passwordHash = await bcrypt.hash(newPassword, 12);
  await User.updateOne(
    { _id: record.userId },
    { $set: { passwordHash }, $inc: { tokenVersion: 1, authVersion: 1 } }   // kill JWTs & sessions
  );
  await revokeAllForUser(record.userId, 'password_change');                // refresh tokens (Ch. 29)
  await destroyAllSessions(String(record.userId));                         // sessions (Ch. 28)
  await emailQueue.add('password-changed-notice', { userId: String(record.userId) }); // "wasn't you?" email
}
```

Also on the reset page: `Referrer-Policy: no-referrer`, no third-party scripts, and rate limit both endpoints (per IP and per email).

## 34.2 OTP (SMS/email) done right

OTP login is everywhere in India (phone-number-first apps). Requirements:

1. **Generate with a CSPRNG** (`crypto.randomInt`), never `Math.random()`.
2. **Store hashed**, with a short expiry (3 to 5 min).
3. **Limit verification attempts per OTP** (e.g. 5), then invalidate it. This is the key defence against brute force.
4. **Limit sends** per phone / IP / device / globally (SMS pumping, Chapter 10).
5. **Bind to purpose and target**: an OTP issued for "login" can't be used for "change bank account". An OTP for number A can't verify number B.
6. **Single use**, atomically consumed.
7. **Same response** whether or not the number is registered (where the UX allows).

```js
// services/otp.service.js : Redis-based OTP with attempt limits
const crypto = require('node:crypto');
const redis = require('../lib/redis');

const OTP_TTL_SEC = 300;     // 5 minutes
const MAX_ATTEMPTS = 5;

const key = (purpose, target) => `otp:${purpose}:${target}`;
const hmac = (otp, target) =>
  crypto.createHmac('sha256', process.env.OTP_PEPPER).update(`${target}:${otp}`).digest('hex');

async function issueOtp(purpose, target) {
  const otp = String(crypto.randomInt(0, 1_000_000)).padStart(6, '0');   // 000000-999999, uniform
  await redis.hset(key(purpose, target), { hash: hmac(otp, target), attempts: 0 });
  await redis.expire(key(purpose, target), OTP_TTL_SEC);
  return otp;   // hand it to the SMS/email provider via a queue; NEVER return it in the API response
}

// Lua: atomically check attempts, compare, and consume -> no parallel-guess race
const VERIFY_LUA = `
local k = KEYS[1]
if redis.call('EXISTS', k) == 0 then return -1 end              -- expired / never issued
local attempts = tonumber(redis.call('HGET', k, 'attempts'))
if attempts >= tonumber(ARGV[2]) then redis.call('DEL', k) return -2 end   -- too many attempts
if redis.call('HGET', k, 'hash') == ARGV[1] then
  redis.call('DEL', k)                                           -- success: single use
  return 1
end
redis.call('HINCRBY', k, 'attempts', 1)
return 0                                                         -- wrong code
`;

async function verifyOtp(purpose, target, otp) {
  const result = await redis.eval(VERIFY_LUA, 1, key(purpose, target), hmac(otp, target), MAX_ATTEMPTS);
  if (result === 1) return true;
  if (result === -2) throw new AppError(429, 'OTP_LOCKED', 'Too many attempts. Request a new OTP.');
  throw new AppError(400, 'OTP_INVALID', 'Invalid or expired OTP');
}

module.exports = { issueOtp, verifyOtp };
```

Why HMAC with a server-side "pepper" instead of plain SHA-256? With only 1 million possible OTPs, a plain hash is trivially reversed if Redis leaks. A keyed HMAC can't be brute-forced without the secret.

**Response manipulation bug (very common in Indian bug bounty reports):** the client sends the OTP, the server replies `{ "success": false }`, the attacker edits the response to `true` in Burp, and the **app proceeds** because the next step doesn't re-check. Every subsequent step must verify server-side state (e.g. "this phone was verified in this session/token"), never trust the client's interpretation.

## 34.3 MFA with TOTP (authenticator apps)

TOTP (RFC 6238) is what Google Authenticator / Authy / Microsoft Authenticator use: a shared secret + the current 30-second window → a 6-digit code.

```js
const { authenticator } = require('otplib');   // popular TOTP library
const QRCode = require('qrcode');

// 1) Enrollment start: generate a secret, show a QR code (secret stays PENDING until confirmed)
async function startTotpEnrollment(user) {
  const secret = authenticator.generateSecret();                       // base32
  await User.updateOne({ _id: user.id }, { $set: { pendingTotpSecret: encrypt(secret) } }); // encrypted at rest (Ch. 35)
  const otpauth = authenticator.keyuri(user.email, 'MyShop', secret);  // otpauth://totp/MyShop:email?secret=...
  return { qrDataUrl: await QRCode.toDataURL(otpauth) };
}

// 2) Enrollment confirm: the user proves the app works by entering a code
async function confirmTotp(user, code) {
  const u = await User.findById(user.id).select('+pendingTotpSecret');
  const secret = decrypt(u.pendingTotpSecret);
  if (!authenticator.check(code, secret)) throw new AppError(400, 'BAD_CODE', 'Invalid code');

  // One-time BACKUP CODES for when the phone is lost (store hashed!)
  const backupCodes = Array.from({ length: 10 }, () => crypto.randomBytes(5).toString('hex'));
  await User.updateOne({ _id: user.id }, {
    $set: {
      totpSecret: u.pendingTotpSecret, mfaEnabled: true,
      backupCodeHashes: await Promise.all(backupCodes.map((c) => bcrypt.hash(c, 10))),
    },
    $unset: { pendingTotpSecret: 1 },
  });
  return { backupCodes };   // show ONCE, the user must save them
}

// 3) Login: password OK -> issue a short-lived "mfa_pending" token (NOT a full session) ->
//    the client submits the TOTP code -> verify -> issue the real session/tokens.
//    Rate limit this step and prevent code reuse within the same window (store the last used time-step).
```

**MFA bypass bugs to avoid:** issuing full tokens *before* the MFA step; other login paths (OAuth, password reset, refresh tokens, mobile API v1) that skip MFA; no rate limit on codes; "remember this device" cookies that never expire; disabling MFA without re-authentication. **SMS OTP is the weakest MFA** (SIM-swap fraud is common in India). Prefer TOTP or passkeys (WebAuthn) for high-value accounts.

## 34.4 User enumeration: every place it leaks

| Endpoint | Leaky behaviour | Fix |
|---|---|---|
| Login | "User not found" vs "Wrong password"; timing difference | Same message; dummy bcrypt (Ch. 28) |
| Forgot password | "No account with this email" | Same message always |
| Signup | "Email already registered" | Hard to avoid entirely. Alternative: "Check your email to continue" and send "you already have an account" to existing users. Rate limit + CAPTCHA |
| OTP send | "Number not registered" | Same response; decide by product needs |
| Profile URLs | `/users/rahul` returns 404 vs 200 | Acceptable for public profiles; make it a conscious decision |

Enumeration makes credential stuffing and targeted phishing much more effective, so treat it as a real (usually low-to-medium severity) issue.

## 34.5 Credential stuffing defence: breached password check

Billions of leaked email/password pairs circulate. Block passwords that are known to be breached at signup/change using the **Have I Been Pwned "Pwned Passwords" API** with **k-anonymity**: you send only the first 5 characters of the SHA-1 hash, so the password never leaves your server.

```js
const crypto = require('node:crypto');

async function isBreachedPassword(password) {
  const sha1 = crypto.createHash('sha1').update(password).digest('hex').toUpperCase();
  const prefix = sha1.slice(0, 5), suffix = sha1.slice(5);
  const res = await fetch(`https://api.pwnedpasswords.com/range/${prefix}`, {
    headers: { 'Add-Padding': 'true' },        // hides the response size too
    signal: AbortSignal.timeout(3000),
  });
  if (!res.ok) return false;                    // fail open: don't block signups if the API is down
  const text = await res.text();
  return text.split('\n').some((line) => line.split(':')[0] === suffix && Number(line.split(':')[1]) > 0);
}

// In signup / change-password:
if (await isBreachedPassword(password)) {
  throw new AppError(422, 'BREACHED_PASSWORD', 'This password appeared in a data breach. Please choose another.');
}
```

NIST SP 800-63B guidance: minimum 8 characters (we use 10+), allow long passphrases, **check against breached lists**, and **no forced periodic rotation or composition rules** (they lead to `Password@123`).

## 34.6 OAuth / "Login with Google" pitfalls

| Pitfall | Exploit | Fix |
|---|---|---|
| Missing/unchecked `state` | Login CSRF: the attacker logs the victim into the *attacker's* account (the victim then saves cards/addresses into it) | Random `state` bound to the session, verified on callback |
| No PKCE (public clients) | An intercepted authorization code gets exchanged by the attacker | PKCE S256 always |
| Loose `redirect_uri` matching | Prefix/wildcard matching sends the code to `https://myshop.in.evil.com` or to an open redirect on your domain | Exact-match registered redirect URIs; no open redirects (Ch. 33) |
| Linking accounts by email without checking `email_verified` | The attacker creates a provider account with the victim's email (unverified) and gets logged into the victim's account | Require `email_verified: true` from a trusted provider, and ask for a password/OTP confirmation before linking to an existing account |
| Identifying users by email instead of `sub` | Email changes/recycling at the provider leads to the wrong account | Store `(provider, sub)` as the identity key |
| Not validating the `id_token` | Forged tokens accepted | Verify signature (JWKS), `iss`, `aud` = your client ID, `exp`, `nonce` |
| Tokens in URL fragments (implicit flow) | Leak via history/Referer | Authorization Code + PKCE |

## 34.7 Change email / change phone flows

The attacker's usual path to permanent takeover: get temporary access (a stolen session), then **change the email**, then reset the password and lock the owner out. Secure flow:

1. Require **re-authentication** (password/OTP) to start the change.
2. Send a confirmation to the **new** address (verify ownership) **and** a notification with a "this wasn't me" revert link to the **old** address.
3. Don't apply the change until the new address is confirmed.
4. Optionally add a cooling-off period for withdrawals/payouts after a change (fintech practice).
5. Revoke other sessions after the change.

## 34.8 Interview follow-ups

**Q: Design a secure password reset.** CSPRNG token, store only its hash, 15-min expiry, single use (atomic consume), link from configured base URL (no Host header), token in the fragment, same response for unknown emails, rate limits, and after reset: revoke all sessions/tokens and notify the user.

**Q: How do you stop OTP brute force?** 6+ digits, short expiry, per-OTP attempt limit with invalidation, per-target and per-IP send/verify rate limits, atomic attempt counting (Lua), and HMAC-hashed storage.

**Q: What is the Host header injection in password resets?** If the app builds the reset URL from the request's Host header, an attacker triggers a reset for the victim with a spoofed Host. The victim receives a genuine email containing a link to the attacker's domain with a valid token.

**Q: Why is SMS OTP considered weak MFA?** SIM-swap and SS7 attacks, SMS interception malware, and social engineering of telecom staff. TOTP, push with number matching, or WebAuthn/passkeys are stronger.

\newpage

# 35. Business Logic Flaws, Data Protection & Secure Development Lifecycle

## 35.1 Business logic vulnerabilities

Scanners can't find these: they require understanding the **business**. They're also the most valuable bugs in bug bounty programs for e-commerce, fintech and food-delivery apps.

| Flaw | Example | Fix |
|---|---|---|
| **Client-controlled price/total** | `POST /checkout { items: [...], total: 1 }` | Recompute everything server-side from DB prices |
| **Negative / zero / fractional quantities** | `qty: -3` creates a refund-like negative total; `qty: 0.001` | Integer, ≥1, max per item (Zod) |
| **Coupon abuse** | Stacking coupons, reusing single-use coupons in parallel, applying a coupon after the cart changes below the minimum | Coupon rules evaluated at final checkout, atomic redemption counters, unique `(coupon, user)` |
| **Workflow skipping** | Calling `POST /orders/:id/confirm` without paying; skipping the KYC step | Explicit **state machine**: allowed transitions only, checked in the write |
| **Currency confusion** | Pay in a cheap currency, credited as INR | Currency fixed server-side per order |
| **Referral/cashback farming** | Self-referral with fake accounts | Device/phone uniqueness, delayed rewards, fraud rules |
| **Refund abuse** | Refund more than paid; refund twice | Refund ≤ captured − already refunded, idempotent, atomic |
| **Trusting client-side checks** | "Max 2 per user" enforced only in the UI | Server-side enforcement with counters/constraints |
| **Time-of-check bugs** | Price changes between cart and payment | Lock the price snapshot on the order; validate at payment |

**Server-side pricing (the most important one):**

```js
// ✅ The server computes the total. The client only sends WHAT it wants, never how much it costs.
const checkoutSchema = z.object({
  items: z.array(z.object({
    productId: z.string().length(24),
    qty: z.number().int().min(1).max(10),
  })).min(1).max(50),
  couponCode: z.string().trim().toUpperCase().max(20).optional(),
}).strict();

async function priceCart({ items, couponCode }, userId) {
  const ids = items.map((i) => i.productId);
  const products = await Product.find({ _id: { $in: ids }, active: true }).select('pricePaise name').lean();
  if (products.length !== new Set(ids).size) throw new AppError(422, 'INVALID_ITEMS', 'Some items are unavailable');

  const byId = new Map(products.map((p) => [String(p._id), p]));
  const lines = items.map((i) => {
    const p = byId.get(i.productId);
    return { productId: i.productId, name: p.name, unitPricePaise: p.pricePaise, qty: i.qty,
             lineTotalPaise: p.pricePaise * i.qty };
  });
  const subtotal = lines.reduce((s, l) => s + l.lineTotalPaise, 0);
  const discount = couponCode ? await evaluateCoupon(couponCode, userId, subtotal) : 0; // server rules
  return { lines, subtotal, discount, total: Math.max(0, subtotal - discount), currency: 'INR' };
}
```

**State machine for orders:**

```js
const TRANSITIONS = {
  PENDING:   ['PAID', 'CANCELLED'],
  PAID:      ['SHIPPED', 'REFUND_PENDING'],
  SHIPPED:   ['DELIVERED'],
  REFUND_PENDING: ['REFUNDED'],
};

async function transition(orderId, from, to, extra = {}) {
  if (!TRANSITIONS[from]?.includes(to)) throw new AppError(409, 'BAD_TRANSITION', `${from} -> ${to} not allowed`);
  // The condition on the CURRENT status makes it atomic and blocks skipped steps & races
  const r = await Order.updateOne({ _id: orderId, status: from }, { $set: { status: to, ...extra } });
  if (r.modifiedCount === 0) throw new AppError(409, 'STATE_CHANGED', 'Order state changed');
}
// "confirm" can only happen through the payment webhook path: transition(id, 'PENDING', 'PAID')
```

## 35.2 Cryptography essentials for backend developers

**Golden rule: don't invent crypto. Use well-known primitives correctly.**

| Need | Use | Don't use |
|---|---|---|
| Password storage | Argon2id / bcrypt / scrypt | MD5, SHA-1/256 (even salted), encryption |
| Random tokens/IDs/OTPs | `crypto.randomBytes`, `crypto.randomUUID`, `crypto.randomInt` | `Math.random`, `Date.now`, UUIDv1 |
| Integrity/authenticity with a shared secret | HMAC-SHA256 | Plain hash `sha256(secret + data)` (length extension) |
| Encrypting data | **AES-256-GCM** (authenticated) or libsodium | AES-ECB, AES-CBC without a MAC, home-made XOR |
| Comparing secrets | `crypto.timingSafeEqual` | `===` (timing leak) |
| Transport | TLS 1.2+ (prefer 1.3) | Custom encryption over HTTP |
| Signatures/tokens across services | Ed25519 / ECDSA / RSA-PSS (via JWT RS256/ES256) | HS256 shared among many services |

**Encoding ≠ encryption ≠ hashing:**

- Base64 is **encoding**: reversible by anyone. It isn't security.
- Hashing is one-way (passwords, integrity).
- Encryption is reversible **with a key** (data you need to read back).

## 35.3 Field-level encryption (AES-256-GCM) + blind index

Disk/DB encryption at rest protects against stolen disks, **not** against someone with DB access (a leaked DB credential, SQL injection, an insider, backups shared wrongly). For highly sensitive fields (PAN, Aadhaar, bank account numbers, health data, TOTP secrets), encrypt **in the application**.

```js
// lib/fieldCrypto.js
const crypto = require('node:crypto');

// 32-byte keys from a secrets manager / KMS. Keep a KEY ID so you can rotate keys.
const KEYS = { k2: Buffer.from(process.env.FIELD_KEY_K2, 'base64'), k1: Buffer.from(process.env.FIELD_KEY_K1, 'base64') };
const CURRENT_KEY_ID = 'k2';
const BLIND_INDEX_KEY = Buffer.from(process.env.BLIND_INDEX_KEY, 'base64');

/** Encrypt -> "k2:iv:tag:ciphertext" (all base64). GCM gives confidentiality AND integrity. */
function encrypt(plaintext, aad = '') {
  const iv = crypto.randomBytes(12);                          // 96-bit nonce, UNIQUE per encryption (never reuse!)
  const cipher = crypto.createCipheriv('aes-256-gcm', KEYS[CURRENT_KEY_ID], iv);
  cipher.setAAD(Buffer.from(aad));                            // bind to context, e.g. the userId
  const ct = Buffer.concat([cipher.update(String(plaintext), 'utf8'), cipher.final()]);
  const tag = cipher.getAuthTag();                            // detects any tampering
  return [CURRENT_KEY_ID, iv.toString('base64'), tag.toString('base64'), ct.toString('base64')].join(':');
}

function decrypt(payload, aad = '') {
  const [keyId, ivB64, tagB64, ctB64] = payload.split(':');
  const decipher = crypto.createDecipheriv('aes-256-gcm', KEYS[keyId], Buffer.from(ivB64, 'base64'));
  decipher.setAAD(Buffer.from(aad));
  decipher.setAuthTag(Buffer.from(tagB64, 'base64'));
  // final() THROWS if the ciphertext, tag or AAD was modified
  return Buffer.concat([decipher.update(Buffer.from(ctB64, 'base64')), decipher.final()]).toString('utf8');
}

/** Deterministic keyed hash for EXACT-MATCH lookups on encrypted fields */
function blindIndex(value) {
  const normalized = String(value).trim().toUpperCase().replace(/\s+/g, '');
  return crypto.createHmac('sha256', BLIND_INDEX_KEY).update(normalized).digest('hex');
}

module.exports = { encrypt, decrypt, blindIndex };
```

```js
// Usage: store a PAN number
const { encrypt, decrypt, blindIndex } = require('../lib/fieldCrypto');

await KycRecord.create({
  userId,
  panEncrypted: encrypt(pan, String(userId)),   // AAD = userId: a ciphertext copied to another user fails to decrypt
  panIndex: blindIndex(pan),                     // unique index here -> detect duplicate PANs without decrypting
  panLast4: pan.slice(-4),                       // for display: "XXXXXX1234F"
});

// Find by PAN without decrypting every row:
const existing = await KycRecord.findOne({ panIndex: blindIndex(inputPan) });
```

**Key management:** keys live in a **KMS** (AWS KMS, GCP KMS, HashiCorp Vault), never in the repo. Real systems use **envelope encryption**: a per-record/per-tenant *data key* encrypts the data, and the KMS master key encrypts the data key. Keep the key ID in the ciphertext (we did) so you can **rotate** keys and re-encrypt gradually.

## 35.4 Data protection and India's DPDP Act (what a developer should know)

The **Digital Personal Data Protection Act, 2023** (with the DPDP Rules notified in 2025) applies to digital personal data of people in India. Developer-relevant principles:

- **Consent & notice**: collect personal data for a stated purpose, with consent (or another lawful basis). Store consent records.
- **Purpose limitation & data minimization**: collect only what's needed. Don't keep it forever.
- **Rights**: access, correction, **erasure**, grievance redressal. Build APIs/admin tools for them.
- **Security safeguards**: "reasonable security safeguards" are a legal duty. Breaches must be reported to the Data Protection Board and to affected users.
- **Children's data**: verifiable parental consent; no tracking/targeted ads to children.
- Penalties can reach **₹250 crore** per instance for failing to implement security safeguards.

Engineering practices that follow: a PII inventory (which fields, where they're copied: logs, analytics, backups, third parties), retention jobs, masking in non-production environments (**never copy production PII into dev/staging**), access logging for PII, and encryption for sensitive fields.

## 35.5 Supply chain security (npm)

Your app has ~1,000 transitive dependencies. Attacks seen in the wild: **typosquatting** (`expresss`, `crossenv`), **maintainer account takeover** (`ua-parser-js` 2021, the 2025 compromise of popular packages like `debug`/`chalk` via a phished maintainer), **malicious install scripts**, **protestware** (`node-ipc`), and **dependency confusion** (a public package with your private package's name).

```bash
npm ci                         # install EXACTLY what's in package-lock.json (commit the lockfile!)
npm audit --audit-level=high   # known CVEs (CI gate)
npm ci --ignore-scripts        # don't run install scripts (where your deps allow it)
npm config set ignore-scripts true   # or as a default in CI, with explicit rebuilds for native deps
npm query ":attr(scripts, [postinstall])"   # list packages that have postinstall scripts
```

Practices:

- **Dependabot/Renovate** for updates, with CI tests. Don't auto-merge majors blindly.
- Review **new** dependencies: weekly downloads, maintainers, recent ownership changes, install scripts. Tools: Socket.dev, Snyk, `npm view <pkg>`.
- **Scoped private packages** (`@yourco/utils`) + registry config to prevent dependency confusion.
- Pin GitHub Actions to commit SHAs. Use least-privilege CI tokens. Keep CI secrets out of PR builds from forks.
- Generate an **SBOM** (`npm sbom` / CycloneDX) so you can answer "are we affected by CVE-X?" in minutes.
- Fewer dependencies is better: don't add a package for a 5-line function.

## 35.6 Secrets hygiene

```bash
# Pre-commit secret scanning (blocks the commit if a key is detected)
brew install gitleaks   # or download the binary / use the pre-commit framework
gitleaks protect --staged --verbose
# In CI: scan the full history
gitleaks detect --source . --verbose
```

GitHub's **push protection** (secret scanning) also blocks known token formats. If a secret is committed: **rotate it first** (assume it's compromised), then clean the history (`git filter-repo`), and check the access logs of the affected service.

## 35.7 Security testing in the development lifecycle (DevSecOps)

| Stage | Practice | Tools |
|---|---|---|
| Design | Threat modeling (STRIDE), security requirements | Whiteboard, OWASP Threat Dragon |
| Code | Secure coding standards, linters | `eslint-plugin-security`, `eslint-plugin-n`, TypeScript strict |
| Commit | Secret scanning | gitleaks, GitHub push protection |
| CI | SAST (static analysis), dependency scanning, container scanning | Semgrep, CodeQL, `npm audit`, Snyk, Trivy |
| Test | Security unit/integration tests (authz matrix, injection payloads, race tests) | Jest + Supertest |
| Staging | DAST (dynamic scanning of the running app) | OWASP ZAP baseline scan, Burp Suite |
| Production | WAF, monitoring, alerts, bug bounty, pentests | Cloudflare/AWS WAF, SIEM, HackerOne/Bugcrowd |

```yaml
# Add to .github/workflows/ci.yml
  security:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with: { fetch-depth: 0 }
      - uses: gitleaks/gitleaks-action@v2              # secrets in history
        env: { GITHUB_TOKEN: "${{ secrets.GITHUB_TOKEN }}" }
      - run: pipx run semgrep scan --config p/nodejs --config p/owasp-top-ten --error   # SAST
      - run: npm ci && npm audit --audit-level=high      # vulnerable deps
      - run: docker build -t app:ci . && docker run --rm -v /var/run/docker.sock:/var/run/docker.sock aquasec/trivy image --exit-code 1 --severity CRITICAL app:ci
```

(Mounting the Docker socket is acceptable here: it's a throwaway CI runner, not your app container.)

**Security regression tests**: when you fix a vulnerability, add a test that reproduces the exploit:

```js
test('NoSQL operator injection on login is rejected', async () => {
  const res = await request(app).post('/api/v1/auth/login')
    .send({ email: 'admin@shop.in', password: { $gt: '' } });
  expect(res.status).toBe(400);   // schema rejects non-string password
});

test('mass assignment of role is rejected', async () => {
  const res = await request(app).post('/api/v1/auth/signup')
    .send({ name: 'x', email: 'x@y.in', password: 'longpassword1', role: 'admin' });
  expect(res.status).toBe(400);
});

test('prototype pollution payload does not pollute', async () => {
  await request(app).patch('/api/v1/me/settings').set(auth).send(JSON.parse('{"__proto__":{"polluted":true}}'));
  expect({}.polluted).toBeUndefined();
});
```

## 35.8 Incident response basics (what to do when something goes wrong)

1. **Detect & triage**: alerts, user reports, bug bounty submissions. Assign an owner.
2. **Contain**: revoke leaked keys, block IPs/accounts, disable the vulnerable feature (feature flag), force logouts (`tokenVersion` bump).
3. **Eradicate & recover**: fix and deploy, restore data, rotate credentials.
4. **Assess impact** from logs: what data, which users, what time window. (This is why Chapter 14's security logs matter.)
5. **Notify**: legal and compliance (DPDP Board, and **CERT-In within 6 hours** for reportable cyber incidents in India), affected users.
6. **Postmortem** (blameless): root cause, what detection missed, and action items.

Publish a `/.well-known/security.txt` with a contact email so researchers can report issues responsibly, and respond professionally to reports.

## 35.9 The master security checklist (print this)

**Input & output**

- [ ] Zod schemas on every body/query/params; `.strict()`; size limits; `query parser: simple`
- [ ] Parameterized SQL; allow-listed identifiers; `sanitizeFilter` for Mongo; no `$where`
- [ ] No `eval`/`new Function`/unsafe deserialization; no shell with user input
- [ ] Paths and URLs from users never reach the filesystem/network unchecked (traversal, SSRF)
- [ ] JSON responses with correct Content-Type; encode HTML output; sanitize rich text

**Identity & access**

- [ ] bcrypt/argon2; breached-password check; rate limits + lockout/CAPTCHA
- [ ] Sessions: regenerate on login, secure cookie flags, idle + absolute timeouts
- [ ] JWT: pinned algs, `iss`/`aud`/`exp`, short access tokens, rotating hashed refresh tokens
- [ ] Function + object + field-level authorization; deny by default; 404 for hidden resources
- [ ] Secure reset/OTP/MFA/email-change flows; no enumeration
- [ ] CSRF defences for cookie auth; strict CORS allow-list; WebSocket Origin checks

**Data**

- [ ] TLS everywhere (including to DB/Redis); HSTS
- [ ] Encryption at rest + field-level encryption for highly sensitive fields; keys in KMS
- [ ] No secrets/PII in logs, URLs, queues, caches, error messages
- [ ] `Cache-Control: private, no-store` for user data; cache keys include identity
- [ ] Data minimization, retention, erasure (DPDP)

**Infrastructure**

- [ ] DB/Redis/queues not public; auth on all; least-privilege users and IAM roles
- [ ] Containers non-root, read-only, scanned; no secrets in images
- [ ] Admin tools/dashboards behind auth; no debug endpoints; old API versions retired
- [ ] Rate limits, timeouts, body limits, WAF/CDN for DoS

**Process**

- [ ] Threat model per feature; security tests in CI (SAST, deps, secrets, containers)
- [ ] Security event logging + alerts; incident response plan; security.txt
- [ ] Dependency updates; review new packages; lockfile committed

## 35.10 Interview follow-ups

**Q: Hashing vs encryption vs encoding?** Encoding (Base64) is a reversible format change with no key, so it's not security. Hashing is one-way (integrity, passwords with slow salted hashes). Encryption is reversible with a key (confidentiality). AES-GCM also provides integrity.

**Q: Why AES-GCM and what's the danger with it?** It's authenticated encryption: confidentiality plus tamper detection. The danger: **never reuse a nonce (IV) with the same key**. That breaks confidentiality and integrity, which is why we generate a random 96-bit IV per encryption and rotate keys.

**Q: How do you search an encrypted field?** For exact matches, store a blind index (an HMAC of the normalized value with a separate key). Range/fuzzy search on encrypted data needs specialized approaches (MongoDB Queryable Encryption, tokenization services).

**Q: Give an example of a business logic vulnerability.** Trusting a client-sent total at checkout; skipping the payment step by calling the confirm endpoint directly; parallel coupon redemption. Fix: server-side computation, state machines with atomic transitions, unique constraints.

**Q: How do you secure your npm dependencies?** Lockfile + `npm ci`, automated audits and updates, review new packages, limit install scripts, scoped private packages, pinned CI actions, SBOMs, and minimal dependencies.

\newpage
