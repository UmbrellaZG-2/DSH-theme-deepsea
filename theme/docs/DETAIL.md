# DeepSea 2.1.2

Pure Web-client skin. `client.js` is loaded by the DSH web client module loader
(`package.json` → `dsh.client`, modules injected: `slots`, `theme`, `locale`); the host
half (`index.js`) is intentionally empty — nothing goes through `webserver/index-inject`.

Four pieces, one `ctx.effect` in `apply`:

1. **Stylesheet** — `skin.css` inlined into a `<style>` element (`dsh-theme-deepsea/styles`):
   stage geometry, artwork layout, keyframes, scoped scrollbars and the 13 palette tokens
   the public override surface does not expose (a dark set and a light set).
2. **Theme tokens** — the 14 canonical `--dsw-alias-*` / `--dsw-specific-*` tokens are
   stacked with `ctx.theme.overrideTokens("dsh-theme-deepsea", TOKEN_MODES)`, both `light`
   and `dark` values; the base theme stays untouched and disposing the layer restores
   whatever it covered. The tokens are translucent so the stage shows through the panels.
3. **Dark-first preference** — the design is a deep-sea dark skin, so on first activation a
   light preference is switched once with `ctx.theme.setTheme("dark")` (the documented
   preference write entry) and the previous preference is remembered; switching the skin
   off or unloading restores it. No `color-scheme:dark` CSS is forced anywhere.
4. **Stage** — one fixed, **full-viewport** `#deepsea-theme-stage` prepended to `<body>` at
   `z-index:-1`. No host element is measured and no host class name is addressed: geometry
   is `inset:0` in CSS, a `ResizeObserver` on `documentElement` plus a `resize` listener
   coalesce into one `requestAnimationFrame`, and `measure()` repaints a DPR-aware
   (`min(2, devicePixelRatio)`) canvas only when the viewport size changed: hatch lines, a
   radial mask, ~2600 stars from a fixed-seed LCG. Sonar, frame and hero rings are inline
   SVG; the seven manifest assets are WebP data URIs inside `client.js`, and the two
   background layers get a build-time gamma lift (`GAMMA_LIFT`: backdrop 0.44, hero 0.75)
   so the scene stays legible through the translucent panels. The stage is
   `pointer-events:none`, so dialogs, portals, tooltips and lightboxes stay interactive.
5. **Badge** — a React component registered into `shell.overlay` (frame-wide floating layer
   above every column, click-through except the badge itself). It shows `✦ 深海主题` /
   `✧ 默认皮肤`, and its label text comes from `ctx.locale`, so it follows the interface
   language.

Mode: `dsh-theme-deepsea/mode` in `localStorage` ("on" / "off"), restored on mount. `off`
sets `data-deepsea="off"` on `<html>`, disposes the token layer, restores the previous
preference, pauses the stage and hides its children, releasing both the palette and the
scrollbar skin. Everything — stage, stylesheet, token layer, slot entry, preference — is
removed when the effect disposes.

Build: `python tools/build_assets.py` then `python tools/build_bundle.py`, then point the
profile at the generated `theme/` directory (`link:` dependency) and enable
`theme-deepsea`.
