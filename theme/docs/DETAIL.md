# DeepSea 2.0.0

Pure Web-client skin. `client.js` is loaded by the DSH web client module loader
(`package.json` → `dsh.client`, modules injected: `slots`, `theme`, `locale`); the host
half (`index.js`) is intentionally empty — nothing goes through `webserver/index-inject`.

Four pieces, one `ctx.effect` in `apply`:

1. **Stylesheet** — `skin.css` inlined into a `<style>` element (`dsh-theme-deepsea/styles`): stage
   geometry, artwork layout, keyframes, scoped scrollbars and the 13 palette tokens the
   public override surface does not expose.
2. **Theme tokens** — the 14 canonical `--dsw-alias-*` / `--dsw-specific-*` tokens are
   stacked with `ctx.theme.overrideTokens("dsh-theme-deepsea", TOKENS)`, both `light` and `dark`
   values. The base theme stays untouched, the layer composes over it, and disposing the
   layer restores whatever it covered. DeepSea therefore follows the built-in
   light/dark preference instead of forcing `color-scheme:dark`.
3. **Stage** — one fixed `#deepsea-theme-stage` element prepended to `<body>`. `ResizeObserver`
   on `documentElement` plus a `MutationObserver` on `<body>` (layout attributes only)
   coalesce into one `requestAnimationFrame`; `measure()` reads the reading column
   (`[class*="_centerCol"]`, fallback `[data-shell-main]`, then the viewport), skips work
   when the rounded geometry did not change and repaints a DPR-aware
   (`min(2, devicePixelRatio)`) canvas: hatch lines, a radial mask, ~2600 stars from a
   fixed-seed LCG. Sonar, frame and hero rings are inline SVG; the seven manifest assets
   are WebP data URIs inside `client.js`. The stage is `pointer-events:none`, so dialogs,
   portals, tooltips and lightboxes stay interactive.
4. **Badge** — a React component registered into `shell.overlay` (frame-wide floating
   layer above every column, click-through except the badge itself). It shows
   `✦ 深海主题` / `✧ 默认皮肤`, and its label text comes from `ctx.locale`, so it follows
   the interface language.

Mode: `dsh-theme-deepsea/mode` in `localStorage` (`"on"` / `"off"`), restored on mount.
`off` sets `data-deepsea="off"` on `<html>`, disposes the token layer, pauses the stage
and hides its children, releasing both the palette and the scrollbar skin. Everything —
stage, stylesheet, token layer, slot entry — is removed when the effect disposes.

Build: `python tools/build_assets.py` then `python tools/build_bundle.py`, then point the
profile at the generated `theme/` directory (`link:` dependency) and enable
`theme-deepsea`.
