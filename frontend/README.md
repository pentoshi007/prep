# Real-World Frontend Engineering (React + Next.js)

The frontend companion to the backend guide. It is a structured, in-depth guide for fresher and intermediate React developers aiming to be in the top 1% of fresher frontend candidates in India.

- **PDF:** [Real-World-Frontend-Engineering.pdf](Real-World-Frontend-Engineering.pdf) (163 pages)
- **Markdown (single file):** [Real-World-Frontend-Engineering.md](Real-World-Frontend-Engineering.md)
- **Source chapters:** [`guide/`](guide/)

Each chapter covers the real-world problem, the core idea in simple words, internals with diagrams, commented code (React 19, Next.js App Router), best practices, common mistakes, a security angle, and interview follow-up questions.

| Part | Chapters |
|---|---|
| A. Foundations | How the browser works (CRP, event loop, reflow), JavaScript for React, what React really is (reconciliation, Fiber, keys) |
| B. Core React | Components, state, effects, refs/portals, state management (Context, Zustand, Redux Toolkit), custom hooks, forms (RHF + Zod, React 19 Actions), data fetching (TanStack Query, Suspense, `use`), routing |
| C. Performance | Re-renders, memo, React Compiler, virtualization, concurrent React, Core Web Vitals, bundles, memory leaks |
| D. Next.js | CSR/SSR/SSG/ISR/streaming/PPR, hydration errors, Server Components, caching and `"use cache"`, Server Actions, `proxy.ts`, auth with a Data Access Layer, SEO |
| E. Security | XSS in React, CSP with nonces, token storage, CSRF, CORS, clickjacking, open redirects, `postMessage`, secrets in bundles, RSC/Server Action risks, supply chain |
| F. Engineering quality | TypeScript, testing (Vitest, RTL, MSW, Playwright), styling, accessibility, error boundaries and observability, design patterns, browser APIs, tooling and micro-frontends |
| G. Interviews | Polyfills and output questions, the machine coding round (full solutions), frontend system design (RADIO), scenario-based debugging, a 128-question bank, roadmap and capstone |

## Rebuild

```bash
python3 frontend/build/build.py     # from the repo root; needs pandoc, Node.js and Playwright (Chromium)
```
