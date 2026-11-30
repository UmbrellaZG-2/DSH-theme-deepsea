// Smoke test for the generated bundle: verifies the single client half inserts the
// stylesheet, stacks the theme tokens, mounts the stage, registers the shell.overlay
// badge, restores the persisted mode and disposes everything — without a browser.
import fs from "node:fs";

const code = fs.readFileSync("theme/client.js", "utf8");
const host = fs.readFileSync("theme/index.js", "utf8");
const pkg = JSON.parse(fs.readFileSync("theme/package.json", "utf8"));
const log = [];
let bodyKids = [];
const attrs = new Map();
const store = new Map();

const el = (tag) => {
  const node = {
    tag, id: "", className: "", textContent: "", innerHTML: "", style: {}, children: [],
    addEventListener: (t, fn) => { node["on" + t] = fn; },
    removeEventListener: () => {},
    appendChild: (c) => { node.children.push(c); if (c.id) node.children.find((n) => n.id === c.id); return c; },
    prepend: (c) => { node.children.unshift(c); return c; },
    remove: () => { node.removed = true; log.push("remove:" + (node.id || tag)); },
    querySelector: (sel) => {
      if (sel === ".ds-stars") return { getContext: () => ctx2d };
      if (sel === ".ds-toggle") return null;
      return el(tag + sel);
    },
    getBoundingClientRect: () => ({ left: 0, top: 0, width: 640, height: 480 }),
  };
  return node;
};
const ctx2d = new Proxy({}, { get: (t, k) => (k === "createRadialGradient" ? () => ({ addColorStop() {} }) : () => {}), set: () => true });

const documentElement = {
  ...el("html"),
  getAttribute: (n) => (attrs.has(n) ? attrs.get(n) : null),
  setAttribute: (n, v) => attrs.set(n, v),
  removeAttribute: (n) => attrs.delete(n),
};
const document = {
  documentElement,
  head: el("head"),
  body: { ...el("body"), prepend: (c) => { bodyKids.unshift(c); return c; } },
  createElement: el,
  getElementById: (id) => bodyKids.find((n) => n.id === id) || null,
  querySelector: () => null,
};

// --- React stub: enough useState/useEffect to render the badge -------------
let renderTarget = null, latestBadge = null, hookState = [], hookIdx = 0, pendingEffects = [];
const render = () => {
  if (!renderTarget) return null;
  hookIdx = 0;
  const out = renderTarget();
  const effects = pendingEffects;
  pendingEffects = [];
  hookIdx = 0;
  for (const fn of effects) if (typeof fn === "function") fn();
  return (latestBadge = out);
};
const React = {
  createElement(tag, props, ...kids) {
    const node = el(tag);
    Object.assign(node, props || {});
    node.props = props || {};
    node.textContent = kids.filter((k) => typeof k === "string").join("");
    node.children = kids;
    node.click = () => node.props.onClick && node.props.onClick();
    return node;
  },
  useState(init) {
    const i = hookIdx++;
    if (!(i in hookState)) hookState[i] = typeof init === "function" ? init() : init;
    const set = (v) => { hookState[i] = v; render(); };
    return [hookState[i], set];
  },
  useEffect(fn) { pendingEffects[hookIdx++] = fn; },
};

// --- DSH service stubs -----------------------------------------------------
const layers = [], slotCalls = [], localeRegs = [], localeText = {}, disposers = [];
const themeStub = {
  preference: "light",
  colorScheme: "light",
  setThemeCalls: [],
  overrideTokens(source, tokens) {
    const layer = { source, tokens, disposed: false };
    layers.push(layer);
    return () => { layer.disposed = true; };
  },
  getTheme() { return { preference: themeStub.preference, active: { id: themeStub.preference, colorScheme: themeStub.colorScheme } }; },
  setTheme(id) {
    themeStub.setThemeCalls.push(id);
    themeStub.preference = id;
    themeStub.colorScheme = id === "dark" ? "dark" : "light";
  },
};
const localeStub = {
  active: "en",
  texts: {},
  register(key, texts) { localeRegs.push({ key, texts }); localeStub.texts[key] = texts; return () => {}; },
  bind(key) { return (k) => (localeStub.texts[key]?.[localeStub.active] ?? {})[k] ?? k; },
};
const slotsStub = {
  inject(name, cb) { slotCalls.push(name); return cb(); },
  register(cfg, Comp) {
    slotCalls.push(cfg);
    hookState = []; pendingEffects = [];
    renderTarget = () => Comp({});
    render();
    return () => { cfg.disposed = true; };
  },
};
const requireStub = (id) => { if (id === "react") return React; throw new Error("unexpected require " + id); };

let captured = null;
const globals = {
  document,
  window: { __ModuleLoader__: { load: (m) => { captured = m; } } },
  localStorage: { getItem: (k) => (store.has(k) ? store.get(k) : null), setItem: (k, v) => store.set(k, String(v)), removeItem: (k) => store.delete(k) },
  addEventListener: () => {},
  removeEventListener: () => {},
  requestAnimationFrame: (fn) => { fn(); return 1; },
  cancelAnimationFrame: () => {},
  innerWidth: 1440,
  innerHeight: 900,
  devicePixelRatio: 2,
  ResizeObserver: class { observe() {} disconnect() { log.push("ro.disconnect"); } },
  MutationObserver: class { observe() {} disconnect() { log.push("mo.disconnect"); } },
};

const run = () => { Object.assign(globalThis, globals); new Function(code)(); };
const assert = (cond, msg) => { if (!cond) { console.error("FAIL " + msg); process.exitCode = 1; } else console.log("ok   " + msg); };

let cleanup = null;
const ctx = { theme: themeStub, slots: slotsStub, locale: localeStub, effect: (fn) => { disposers.push(fn); cleanup = fn() || (() => {}); } };

// 1. package + host half are the pure-client shape
assert(pkg.exports["./client"] === "./client.js" && !pkg.exports["./runtime"], "package exports ./client, no orphan ./runtime");
assert(pkg.dsh.client.platform === "web" && pkg.dsh.client.immediately === true, "package declares dsh.client web/immediately");
assert(!/runtime\.js/.test(JSON.stringify(pkg.files)), "files no longer ship runtime.js");
assert(/export function apply\(\) \{\}/.test(host) && !/index-inject|tapIndex|register\(/.test(host), "host half is an empty no-op");

// 2. loader + apply
run();
assert(captured && captured.id === "dsh-theme-deepsea", "loader got module id dsh-theme-deepsea");
const mod = captured.factory(requireStub);
assert(typeof mod.apply === "function" && mod.inject.join(",") === "slots,theme,locale", "module exports apply + inject slots,theme,locale");
mod.apply(ctx);

const style = document.head.children.find((n) => n.id === "dsh-theme-deepsea/styles");
assert(!!style && style.textContent.includes('html:not([data-deepsea="off"])'), "stylesheet element in <head> with the CSS");
assert(!/--dsw-alias-bg-base\s*:/.test(style.textContent), "canonical tokens are no longer in the stylesheet");
assert(!/color-scheme:dark/.test(style.textContent), "no forced color-scheme:dark");
assert(bodyKids.length === 1 && bodyKids[0].id === "deepsea-theme-stage", "stage mounted once at top of body");
assert(!attrs.has("data-deepsea"), "on by default (no data-deepsea)");

// 3. token layer + dark-first preference + slot + locale
const layer0 = layers[0];
assert(!!layer0 && layer0.source === "dsh-theme-deepsea", "theme.overrideTokens called with the package id");
assert(Object.keys(layer0.tokens).length === 14, "token layer carries all 14 canonical tokens");
assert(Object.values(layer0.tokens).every((t) => typeof t.light === "string" && typeof t.dark === "string"), "every token has light + dark values");
assert(JSON.stringify(themeStub.setThemeCalls) === '["dark"]' && themeStub.preference === "dark", "light preference flipped to dark exactly once");
assert(!/_centerCol|_sidebarCol|data-shell-main|_mainPanel|_bottomRow/.test(code + style.textContent), "no host-internal class names anywhere");
assert(/position:\s*fixed\s*!important/.test(style.textContent) && /z-index:\s*-1\s*!important/.test(style.textContent), "stage is a fixed layer behind content (geometry set by runtime)");
assert(/getBoundingClientRect/.test(code) && /ResizeObserver/.test(code) && /data-rightbar-col/.test(code) && /data-windows-titlebar/.test(code), "runtime probes host geometry and reflows on resize");
assert(slotCalls.includes("shell.overlay"), "badge injected into shell.overlay");
const cfg = slotCalls.find((c) => typeof c === "object");
assert(cfg.id === "deepsea-badge" && cfg.order === 900, "badge registered as deepsea-badge/order 900");
assert(localeRegs[0] && localeRegs[0].key === "theme.deepsea" && localeRegs[0].texts.en && localeRegs[0].texts.zh, "locale texts registered en+zh");
assert(latestBadge && latestBadge.props.className === "ds-badge" && latestBadge.textContent === "✦ DeepSea", "badge renders ✦ DeepSea");
localeStub.active = "zh";
render();
assert(latestBadge.textContent === "✦ 深海主题", "badge follows the locale (zh)");
localeStub.active = "en";
render();

// 4. toggle off -> attribute, persistence, token layer released
latestBadge.click();
assert(attrs.get("data-deepsea") === "off", "click sets data-deepsea=off");
assert(store.get("dsh-theme-deepsea/mode") === "off", "click persists mode=off");
assert(layers[0].disposed === true && layers.length === 1, "off disposes the token layer");
assert(JSON.stringify(themeStub.setThemeCalls) === '["dark","light"]' && themeStub.preference === "light", "off restores the previous preference");
assert(latestBadge.textContent === "✧ Default skin", "badge shows the off label (en)");

// 5. toggle back on -> layer stacked again
latestBadge.click();
assert(!attrs.has("data-deepsea") && layers.length === 2 && layers[1].disposed === false, "on re-stacks the token layer");
assert(latestBadge.textContent === "✦ DeepSea", "badge shows ✦ DeepSea again");

// 6. dispose -> nothing left behind
cleanup();
assert(style.removed === true, "cleanup removes the stylesheet");
assert(bodyKids[0].removed === true, "cleanup removes the stage art");
assert(!attrs.has("data-deepsea"), "cleanup releases data-deepsea");
assert(cfg.disposed === true, "cleanup disposes the slot entry");
assert(layers[1].disposed === true, "cleanup disposes the active token layer");
assert(log.includes("ro.disconnect") && !/MutationObserver/.test(code), "cleanup disconnects the resize observer (no MutationObserver left)");

// 7. remount honours the persisted off state, without a token layer
bodyKids = []; document.head.children = []; layers.length = 0;
store.set("dsh-theme-deepsea/mode", "off");
run();
captured.factory(requireStub).apply(ctx);
assert(attrs.get("data-deepsea") === "off", "remount restores persisted off");
assert(layers.length === 0, "no token layer while off");
assert(latestBadge.textContent === "✧ Default skin", "remount restores the off label");
cleanup();
assert(!attrs.has("data-deepsea"), "post-dispose attribute is clean again");