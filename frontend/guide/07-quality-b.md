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

\newpage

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

\newpage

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

\newpage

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

\newpage
