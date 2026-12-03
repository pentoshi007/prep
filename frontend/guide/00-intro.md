---
title: "Real-World Frontend Engineering"
subtitle: "React + Next.js In Depth: Internals, Performance, Security, Machine Coding & System Design, for Freshers Aiming at the Top 1%"
---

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

\newpage
