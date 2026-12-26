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

\newpage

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

\newpage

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

\newpage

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

\newpage
