# Chapter 34: Frontend System Design

## 34.1 What's different from backend system design

Backend design is about databases, scaling servers and consistency. **Frontend** system design is about: component architecture, data flow and state, API design *from the client's point of view*, rendering strategy, performance on real devices, offline/real-time behaviour, accessibility, i18n and security. Freshers usually get a lighter version, but answering with a structure is what makes you top 1%.

## 34.2 The RADIO framework

```
 R - Requirements     functional (what features), non-functional (perf, devices, a11y, offline,
                      SEO, i18n, scale of data), out of scope. ASK questions. (5-8 min)
 A - Architecture     component tree / major modules, client vs server responsibilities,
                      rendering strategy (CSR/SSR/SSG/RSC), where state lives (5-10 min)
 D - Data model       entities, client store shape (normalized?), cache, what's server state
                      vs client state vs URL state (5 min)
 I - Interface (API)  endpoints/queries the client needs, request/response shapes,
                      pagination style, real-time channel, component props/APIs (5-10 min)
 O - Optimizations    performance, network, rendering, a11y, security, i18n, offline,
                      error handling, observability. Deep dive where the interviewer leans. (15+ min)
```

## 34.3 Worked design: a news feed (Twitter/LinkedIn/Instagram-like)

**R:** infinite feed of posts (text, images, video), like/comment/share, new-post composer, works on mobile web and low-end devices; SEO not needed for the logged-in feed; real-time "N new posts" banner; out of scope: ads ranking, DMs.

**A:**

```
 <FeedPage>                         CSR or RSC shell + client feed (logged-in, personalized)
   <Composer />                     lazy-loaded rich editor (code split)
   <NewPostsBanner />               driven by SSE/WebSocket or polling
   <VirtualizedFeed>                windowing for long sessions
     <PostCard> x N                 memoized; media lazy-loaded
       <PostHeader/> <PostBody/> <MediaGallery/> <ActionBar/> <CommentsPreview/>
```

**D:**

```js
// Normalized client cache (TanStack Query infinite query or a store)
feedPages: [{ items: ['p1','p2',...], nextCursor: 'c_abc' }]
postsById: { p1: { id, authorId, text, media: [...], likeCount, likedByMe, createdAt } }
usersById: { u1: { id, name, avatarUrl } }   // dedupe authors across posts
```

**I:**

```
 GET  /feed?cursor=c_abc&limit=20  -> { items: Post[], nextCursor }   cursor, not offset: new posts
                                                                    at the top don't cause duplicates/skips
 POST /posts/:id/like  (Idempotency-Key)  -> { likeCount, likedByMe }  optimistic UI
 SSE  /feed/stream -> { type: 'new_posts', count }   show a banner; DON'T auto-insert (content jumping = bad CLS/UX)
 Media: CDN URLs with width params (srcset), blurhash placeholders, video poster frames
```

**O (pick a few and go deep):**

- **Rendering performance**: virtualization with dynamic heights (measure), `memo(PostCard)`, stable callbacks, avoid re-rendering the feed when one post's like count changes (normalized data + per-post subscriptions).
- **Network**: cursor pagination, prefetch the next page at ~70% scroll, dedupe requests, retry with backoff, `stale-while-revalidate` on back navigation, keep scroll position.
- **Media**: lazy-load below the fold, responsive images (AVIF/WebP), autoplay videos muted only when in view (IntersectionObserver), pause offscreen.
- **Optimistic likes** with rollback; debounce rapid like/unlike toggles (send only the final state).
- **Offline/low network**: cache last feed (IndexedDB), queue likes/comments when offline (background sync), show "You're offline".
- **Security**: post text rendered as text (no HTML), links sanitized (protocol allowlist), user content in images (no SVG uploads rendered inline), rate limits on the server.
- **a11y**: feed as `role="feed"` with `aria-busy` while loading, articles with labels, keyboard shortcuts (j/k).
- **Observability**: INP of like/open-comment interactions, feed load time, error rates per endpoint.

## 34.4 Worked design: autocomplete / search typeahead component (for a library)

- **R**: reusable across products, async data source, keyboard + screen reader support, mobile, highlight matches, recent searches, configurable debounce, custom item rendering.
- **A**: headless hook (`useCombobox`) + default UI; controlled/uncontrolled; render prop for items; portal for the dropdown (avoid clipping).
- **D**: `{ query, results, status, activeIndex, isOpen }`; a cache `Map<query, {results, timestamp}>` with TTL and LRU size limit.
- **I**: `<Autocomplete fetchSuggestions={(q, {signal}) => Promise<Item[]>} renderItem onSelect minChars debounceMs />`.
- **O**: debounce, cancel stale requests (AbortController), cache + TTL, prefix caching (results for "app" can be filtered locally for "appl" if complete), virtualize long lists, ARIA combobox pattern, `inputMode`/`enterKeyHint` for mobile, escaping regex for highlighting, no `innerHTML`, server-side rate limiting, i18n (accent-insensitive matching with `Intl.Collator` / `normalize('NFD')`).

## 34.5 Worked design: chat app (WhatsApp Web-like)

- **Real-time**: one WebSocket per tab, heartbeats, reconnect with backoff + jitter, **resume from last seen message ID** after reconnect to fill gaps.
- **Message states**: sending (client-generated ID, optimistic) → sent (server ack, server ID) → delivered → read. Retry unsent messages; dedupe by client ID (idempotency).
- **Ordering**: by server sequence number per conversation, not client clock.
- **Data**: conversations list (sorted by last message), messages per conversation in pages (cursor upward for history), normalized users.
- **Performance**: virtualized message list anchored at the bottom (reverse infinite scroll), keep scroll position when older messages load above.
- **Multi-tab**: BroadcastChannel or a SharedWorker to share one socket; leader election.
- **Offline**: IndexedDB store of recent messages, an outbox queue.
- **Security**: E2E encryption is a product decision (Signal protocol); at minimum TLS, auth on the socket handshake (cookie + Origin check, or a short-lived token), escape message text, sanitize link previews (fetched server-side to avoid SSRF from clients and IP leaks), file uploads via presigned URLs with type/size limits.

## 34.6 Worked design: e-commerce product detail page (PDP)

- **Rendering**: SSR/ISR or PPR. Product info, images, specs → static/cached (SEO, fast LCP); price for the user's PIN code, delivery date, stock, cart count → dynamic holes streamed in; reviews → streamed lower on the page.
- **LCP**: hero image preloaded, responsive, priority; no client-side fetch for above-the-fold content.
- **Variants** (size/colour) in the URL (`?size=M&color=blue`): shareable, SEO canonical tags.
- **Add to cart**: Server Action or API with optimistic badge update; the server re-validates stock and price.
- **SEO**: metadata, JSON-LD Product schema (escaped), canonical URLs, breadcrumb.
- **Performance budget**: JS for the PDP < ~150 KB gz; third-party scripts deferred; reviews widget lazy.
- **Experiments**: A/B tests decided at the edge/server (no flicker), not by client-side DOM swapping.

## 34.7 Interview follow-ups

**Q: How do you decide CSR vs SSR for a page?**
Is the page public and SEO/share-preview sensitive? Is first-load speed critical on slow devices? Is the data personalized or real-time? Public + SEO → SSR/SSG/ISR/PPR; logged-in, highly interactive dashboards → CSR (or an RSC shell + client islands) is fine.

**Q: How would you keep a feed fast after the user scrolls for 20 minutes?**
Virtualization (constant DOM size), cap cached pages (drop far-away pages and refetch if they scroll back), lazy media with offscreen pausing, memoized items, and watch memory with heap snapshots.

\newpage

# Chapter 35: Scenario-Based Questions (Debugging Like a Senior)

Interviewers increasingly ask "what would you do if..." questions. A good answer has: **hypotheses → how you'd verify each (tools) → fix → prevent recurrence.**

**1. "Users say the app is slow."**
Clarify: which page, which action, which devices/regions, since when (a deploy?). Check RUM (LCP/INP/CLS at p75 by page/device). Reproduce with CPU 4x + slow 4G throttling. If loading: TTFB, bundle size, render-blocking resources, the LCP element and when it's discovered. If interaction: Performance panel long tasks, React Profiler for re-renders. Fix the largest contributor, re-measure, add a budget/alert.

**2. "A component re-renders infinitely / 'Too many re-renders'."**
Look for: `setState` during render (`onClick={setX(1)}`), an effect that sets state it depends on without a guard, an effect dep that's a new object/function every render. Fix: call setters in handlers, derive state instead of syncing it, stabilize or remove the deps.

**3. "The list shows data for the previous filter for a moment / wrong results."**
Race condition: older requests resolving after newer ones. Verify in the Network panel with throttling. Fix: AbortController/ignore flag, or key queries by params (TanStack Query).

**4. "After editing a product, the list still shows the old name."**
Stale cache: the mutation didn't invalidate/update related queries (or a Next.js cached route wasn't revalidated). Fix: invalidate the right query keys / `revalidateTag`; check CDN cache headers too.

**5. "Hydration failed: the server-rendered HTML didn't match."**
Find the differing element (React 19 shows a diff). Causes: dates/random values, `window`/`localStorage` in render, locale/timezone, invalid nesting, extensions. Fix: two-pass rendering for client-only values, explicit timezone, fix the nesting, `dynamic(..., { ssr: false })` for browser-only widgets.

**6. "Typing in an input is laggy."**
Profiler: what re-renders per keystroke? Fixes: colocate the state, memo heavy siblings, `useDeferredValue` for expensive results, debounce network calls, virtualize lists, check for synchronous `localStorage` writes per keystroke.

**7. "The input loses focus after every keystroke."**
The component is being remounted: defined inside another component, an unstable `key` (`Math.random()`/index changes), or a conditional wrapper that changes element type. Fix the identity.

**8. "Memory grows over hours in our dashboard."**
Heap snapshots before/after repeated actions; detached DOM nodes; growing Maps; un-cleared intervals/listeners/subscriptions; chart instances never destroyed; an infinite list never trimmed. Fix the cleanups, bound caches, virtualize.

**9. "Users randomly get logged out / see 401s."**
Access token expired with no refresh flow, or **concurrent refreshes** (five parallel requests all get 401, all try to refresh, refresh-token rotation invalidates the others). Fix: a single-flight refresh (a shared promise that other requests wait on), retry queued requests once, then log out cleanly. Check the clock skew and cookie attributes (`SameSite`, `Secure`, domain) too.

```js
let refreshing = null;   // the shared in-flight refresh promise
async function apiFetch(input, init) {
  let res = await fetch(input, { ...init, credentials: 'include' });
  if (res.status !== 401) return res;
  refreshing ??= fetch('/auth/refresh', { method: 'POST', credentials: 'include' })
    .finally(() => { refreshing = null; });       // only ONE refresh, no matter how many 401s
  const r = await refreshing;
  if (!r.ok) { window.location.assign('/login'); throw new Error('Session expired'); }
  return fetch(input, { ...init, credentials: 'include' });   // retry once
}
```

**10. "Works locally, broken in production."**
Env variables not set at build time, different API base URL/CORS, minification (code relying on function names), a service worker serving an old bundle, CSP blocking a script, case-sensitive file paths on Linux servers, SPA refresh 404s. Check the console, the network tab, the error tracker with source maps, and the build logs.

**11. "A user reports they saw another user's data."**
Severity 1 incident. Likely causes: a CDN/edge or Next.js cache caching a personalized response (missing `Cache-Control: private`, a user-specific fetch inside a shared cache), client cache not cleared on logout on a shared device, or a server-side IDOR. Act: disable the cache/rollback first, then investigate, then notify per policy (DPDP Act obligations), then fix (cache keys/headers, `private`/`no-store`, DAL ownership checks) and add tests.

**12. "Page jumps while loading (high CLS)."**
Images/ads without dimensions, a banner inserted at the top, web font swap. Fix: reserve space (`width`/`height`/`aspect-ratio`, fixed-size skeletons), overlay banners, font metric overrides.

**13. "Our bundle is 2 MB."**
Analyze with a visualizer; route-level splitting; lazy-load heavy widgets; replace moment/lodash/full icon packs; dedupe versions; ensure tree shaking (ESM, `sideEffects`); move rendering-only libraries to Server Components; set a CI budget.

**14. "The button can be clicked twice and creates two orders."**
Disable while pending (UI), guard in the handler, and an idempotency key so the server dedupes (the real fix: networks retry, users double-tap, two tabs exist).

**15. "An effect runs twice in development."**
StrictMode's intentional mount-unmount-mount. Verify there's a correct cleanup; don't remove StrictMode.

**16. "The site breaks for some users after a new deploy."**
Users on the old HTML request old chunk filenames that no longer exist (`ChunkLoadError`), or a cached service worker. Fix: keep old assets for a while after deploys, catch chunk-load errors and do a one-time reload, version the service worker.

\newpage
