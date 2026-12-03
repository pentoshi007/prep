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

\newpage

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

\newpage
