"""Build the self-contained DeepSea DSH bundle from assets/manifest.json.

Delivery model: DeepSea is a pure Web-client skin. The generated `client.js` is
loaded by the DSH web client module loader; it inserts the stylesheet, stacks the
theme tokens through `ctx.theme.overrideTokens`, mounts the stage and registers
the on/off badge into the `shell.overlay` slot. The host half (`index.js`) stays
empty on purpose: injecting the same stylesheet and runtime a second time through
`webserver/index-inject` used to ship ~620 KB of inline script per page load and
leaked the stage on unload.
"""
from __future__ import annotations

import base64
import io
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS, THEME = ROOT / "assets", ROOT / "theme"
NAME, VERSION = "dsh-theme-deepsea", "2.2.0"
STYLE_ID = "dsh-theme-deepsea/styles"
STAGE_ID = "deepsea-theme-stage"

# Feature image for the Plugin Manager / market detail page. Text-free, inline
# attributes only (no <style>, <text>, <foreignObject>, animation or external refs);
# self-contained so it stays readable on both light and dark pages.
PREVIEW_SVG = '''<svg xmlns="http://www.w3.org/2000/svg" width="640" height="300" viewBox="0 0 640 300">
 <defs>
  <linearGradient id="dbg" x1="0" y1="0" x2="0" y2="1">
   <stop offset="0" stop-color="#0b2c46"/><stop offset="0.55" stop-color="#082238"/><stop offset="1" stop-color="#051829"/>
  </linearGradient>
  <radialGradient id="dglow" cx="50%" cy="8%" r="72%">
   <stop offset="0" stop-color="#5fe3ff" stop-opacity="0.3"/><stop offset="1" stop-color="#5fe3ff" stop-opacity="0"/>
  </radialGradient>
  <radialGradient id="djelly" cx="50%" cy="40%" r="62%">
   <stop offset="0" stop-color="#c9f9ff" stop-opacity="0.85"/><stop offset="0.6" stop-color="#5fe3ff" stop-opacity="0.33"/><stop offset="1" stop-color="#5fe3ff" stop-opacity="0"/>
  </radialGradient>
 </defs>
 <rect width="640" height="300" rx="20" fill="url(#dbg)"/>
 <rect x="0.5" y="0.5" width="639" height="299" rx="20" fill="none" stroke="#5fe3ff" stroke-opacity="0.35"/>
 <ellipse cx="320" cy="34" rx="300" ry="150" fill="url(#dglow)"/>
 <g fill="none" stroke="#5fe3ff" stroke-opacity="0.15">
  <ellipse cx="320" cy="150" rx="250" ry="105"/><ellipse cx="320" cy="150" rx="205" ry="86"/><ellipse cx="320" cy="150" rx="160" ry="67"/>
 </g>
 <g stroke="#5fe3ff" stroke-opacity="0.06"><path d="M0 40 L600 300"/><path d="M0 120 L520 300"/><path d="M40 0 L640 240"/><path d="M120 0 L640 200"/></g>
 <g>
  <path d="M452 96 A48 42 0 0 1 548 96 Q548 108 530 104 Q516 101 500 104 Q484 101 470 104 Q452 108 452 96 Z" fill="url(#djelly)" stroke="#c9f9ff" stroke-opacity="0.6" stroke-width="1.2"/>
  <g fill="none" stroke="#c9f9ff" stroke-opacity="0.4" stroke-width="1.1" stroke-linecap="round">
   <path d="M468 106 C466 140 472 176 462 224"/><path d="M482 108 C481 148 487 190 480 232"/><path d="M500 109 C500 150 500 196 500 238"/><path d="M518 108 C519 148 513 190 520 232"/><path d="M532 106 C534 140 528 176 538 224"/>
  </g>
 </g>
 <g>
  <path d="M150 178 A30 26 0 0 1 210 178 Q210 185 198 182 Q188 180 180 182 Q172 180 162 182 Q150 185 150 178 Z" fill="url(#djelly)" stroke="#c9f9ff" stroke-opacity="0.5" stroke-width="1"/>
  <g fill="none" stroke="#c9f9ff" stroke-opacity="0.32" stroke-width="1" stroke-linecap="round">
   <path d="M160 186 C158 208 162 226 156 248"/><path d="M175 188 C174 210 178 228 174 252"/><path d="M190 188 C191 210 187 228 192 252"/><path d="M201 186 C203 208 199 226 206 246"/>
  </g>
 </g>
 <g fill="#eaf7ff" fill-opacity="0.5" stroke="#bfeaff" stroke-opacity="0.5">
  <circle cx="120" cy="220" r="3"/><circle cx="132" cy="196" r="2.4"/><circle cx="112" cy="172" r="2"/><circle cx="560" cy="230" r="3.2"/><circle cx="572" cy="202" r="2.4"/><circle cx="552" cy="178" r="2"/>
 </g>
 <g fill="#eaf7ff" fill-opacity="0.6">
  <circle cx="90" cy="90" r="1.4"/><circle cx="230" cy="60" r="1.2"/><circle cx="360" cy="250" r="1.4"/><circle cx="600" cy="120" r="1.3"/><circle cx="430" cy="200" r="1.1"/><circle cx="300" cy="120" r="1.2"/>
 </g>
 <rect x="24" y="24" width="92" height="26" rx="13" fill="#051829" fill-opacity="0.85" stroke="#5fe3ff" stroke-opacity="0.5"/>
 <path d="M40 31 L43 37 L49.5 38 L44.7 42.4 L45.9 49 L40 45.6 L34.1 49 L35.3 42.4 L30.5 38 L37 37 Z" fill="#e9dfb8"/>
 <circle cx="64" cy="37" r="6.5" fill="none" stroke="#7fffd4" stroke-width="2"/>
</svg>
'''

# The 14 canonical tokens of the public theme surface, both colour schemes. The
# rest of the DeepSea palette has no public override entry point and stays in the
# stylesheet (see tools/theme.css.txt).
# Token overrides, stacked with ctx.theme.overrideTokens (the documented way for a
# third-party skin: layers fold into whichever built-in theme is active, per scheme).
# Alpha values are what let the full-viewport stage show through the panels. The
# design is dark-first, so client.js also flips a light preference to `dark` once
# (and restores it on unload) — otherwise a light scheme washes the artwork out.
TOKEN_MODES = {
    "--dsw-alias-bg-base": {"dark": "rgba(8,22,38,.36)", "light": "rgba(235,247,252,.6)"},
    "--dsw-alias-bg-layer-1": {"dark": "rgba(11,32,52,.44)", "light": "rgba(255,255,255,.68)"},
    "--dsw-alias-bg-layer-2": {"dark": "rgba(15,42,66,.50)", "light": "rgba(240,250,255,.62)"},
    "--dsw-alias-bg-overlay": {"dark": "rgba(4,12,22,.95)", "light": "rgba(248,253,255,.96)"},
    "--dsw-alias-border-l1": {"dark": "rgba(95,227,255,.2)", "light": "rgba(14,90,120,.2)"},
    "--dsw-alias-border-l2": {"dark": "rgba(95,227,255,.34)", "light": "rgba(14,90,120,.34)"},
    "--dsw-alias-brand-primary": {"dark": "#5fe3ff", "light": "#0b7f9e"},
    "--dsw-alias-label-primary": {"dark": "#f4f9fc", "light": "#06202c"},
    "--dsw-alias-label-secondary": {"dark": "#b3cfe3", "light": "#33566a"},
    "--dsw-alias-state-error-primary": {"dark": "#ff8f9e", "light": "#c9455a"},
    "--dsw-alias-state-idle-primary": {"dark": "#86a8c2", "light": "#5b7c8d"},
    "--dsw-alias-state-success-primary": {"dark": "#7fffd4", "light": "#0f8f6b"},
    "--dsw-alias-state-warn-primary": {"dark": "#e9dfb8", "light": "#a9752a"},
    "--dsw-specific-sidebar-fill": {"dark": "rgba(8,24,42,.44)", "light": "rgba(232,246,252,.62)"},
}

# Build-time shadow lift (gamma < 1 raises midtones without clipping highlights).
GAMMA_LIFT = {"backdrop": 0.44, "hero": 0.75}

CLIENT_TEMPLATE = '''window.__ModuleLoader__.load({id:"__NAME__",factory:require=>{
var module={exports:{}};var exports=module.exports;
const React=require("react");
const h=React.createElement;
const CSS=__CSS__;
const RUNTIME=__RUNTIME__;
const TOKEN_MODES=__TOKENS__;
const STYLE_ID="__STYLE_ID__";
const MODE_KEY="__NAME__/mode";
const TEXT={en:{on:"DeepSea",off:"Default skin"},zh:{on:"深海主题",off:"默认皮肤"}};
let root=null,stage=null,theme=null,releaseTokens=null,prevPreference=null,t=key=>key;

function readMode(){try{return localStorage.getItem(MODE_KEY)==="off"}catch(e){return false}}
function writeMode(off){try{localStorage.setItem(MODE_KEY,off?"off":"on")}catch(e){}}

/* The design is dark-first: on first activation of a light preference, switch to
   the built-in `dark` theme once and remember the previous preference so the
   unload path can put it back. setTheme(dark) is the documented preference write. */
function preferDark(){
  if(prevPreference!==null||!theme)return;
  const snapshot=theme.getTheme&&theme.getTheme();
  if(snapshot&&snapshot.active&&snapshot.active.colorScheme!=="dark"){
    prevPreference=snapshot.preference;
    try{theme.setTheme("dark")}catch(e){prevPreference=null}
  }
}
function restorePreference(){
  if(prevPreference===null||!theme)return;
  const restore=prevPreference;prevPreference=null;
  try{theme.setTheme(restore)}catch(e){}
}

/** Single owner of the mode: DOM attribute, stage pause, token layer. */
function setMode(off){
  if(stage)stage.setMode(off);
  if(off){
    if(releaseTokens){releaseTokens();releaseTokens=null}
    restorePreference();
  }else{
    if(!releaseTokens&&theme)releaseTokens=theme.overrideTokens("__NAME__",TOKEN_MODES);
    preferDark();
  }
}

function Badge(){
  const [off,setOff]=React.useState(readMode);
  React.useEffect(()=>{setMode(off)},[off]);
  const next=()=>{const value=!off;writeMode(value);setOff(value)};
  return h("button",{type:"button",className:"ds-badge",role:"switch","aria-checked":!off,
    "aria-label":t("on"),title:off?t("on"):t("off"),onClick:next},
    off?"\u2727 "+t("off"):"\u2726 "+t("on"));
}

function apply(context){
  root=context;
  context.effect(()=>{
    const style=document.createElement("style");style.id=STYLE_ID;style.textContent=CSS;document.head.appendChild(style);
    context.locale.register("theme.deepsea",TEXT);t=context.locale.bind("theme.deepsea");
    stage=new Function(RUNTIME+";return {mount:dsMount,setMode:dsSetMode};")();
    const disposeStage=stage.mount();
    theme=context.theme||null;
    setMode(readMode());
    const disposeSlot=context.slots.inject("shell.overlay",()=>context.slots.register(
      {name:"shell.overlay",id:"deepsea-badge",order:900,label:()=>t("on")},Badge));
    return ()=>{
      try{disposeSlot&&disposeSlot()}catch(e){}
      try{disposeStage&&disposeStage()}catch(e){}
      if(releaseTokens){try{releaseTokens()}catch(e){}releaseTokens=null}
      restorePreference();
      stage=null;root=null;theme=null;style.remove();
      document.documentElement.removeAttribute("data-deepsea");
    };
  },"deepsea: stage + badge");
}
exports.apply=apply;exports.inject=["slots","theme","locale"];
return module.exports}});
'''

HOST = '''// DeepSea ships as a pure client skin: stylesheet, artwork, theme tokens and the
// badge all live in client.js (see package.json dsh.client). This host half only
// exists so the bundle patch row resolves to a module; it injects nothing.
export function apply() {}
'''


def load_assets() -> dict[str, dict]:
    manifest = json.loads((ASSETS / "manifest.json").read_text(encoding="utf-8"))
    result = {}
    for key, info in manifest.items():
        if key == "hero_full":
            continue
        raw, w, h = None, int(info["w"]), int(info["h"])
        png = ASSETS / f"{key}.png"
        if png.exists():
            try:
                from PIL import Image
                im = Image.open(png).convert("RGBA")
                max_h = 900 if key == "hero" else 760
                if im.height > max_h:
                    im = im.resize((max(1, round(im.width * max_h / im.height)), max_h), Image.Resampling.LANCZOS)
                buf = io.BytesIO(); im.save(buf, "WEBP", lossless=key == "hero", quality=92, method=4)
                raw, w, h = buf.getvalue(), im.width, im.height
            except ImportError:
                pass
        if raw is None:
            path = ASSETS / info["file"]
            if not path.exists():
                raise FileNotFoundError(path)
            raw = path.read_bytes()
        lift = GAMMA_LIFT.get(key)
        if lift:
            from PIL import Image
            im2 = Image.open(io.BytesIO(raw)).convert("RGBA")
            lut = [min(255, int(255 * ((i / 255) ** lift) + 0.5)) for i in range(256)]
            r, g, b, a = im2.split()
            im2 = Image.merge("RGBA", (r.point(lut), g.point(lut), b.point(lut), a))
            buf2 = io.BytesIO()
            im2.save(buf2, "WEBP", quality=90, method=5)
            raw, w, h = buf2.getvalue(), im2.width, im2.height
        result[key] = {"src": "data:image/webp;base64," + base64.b64encode(raw).decode(), "w": w, "h": h}
    required = {"backdrop", "hero", "ribbon", "pendant", "hourglass", "cat", "lantern"}
    missing = required - result.keys()
    if missing:
        raise ValueError("manifest missing: " + ", ".join(sorted(missing)))
    return result


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8")


def main() -> None:
    assets = json.dumps(load_assets(), separators=(",", ":"))
    css = (ROOT / "tools" / "theme.css.txt").read_text(encoding="utf-8").strip()
    runtime = (ROOT / "tools" / "runtime_template.js").read_text(encoding="utf-8").strip().replace("__ASSETS__", assets)

    # The stylesheet is generated as a real file so it can be reviewed and
    # published on its own; it is embedded once, in the client half only.
    write(THEME / "skin.css", css)

    client = (
        CLIENT_TEMPLATE
        .replace("__CSS__", json.dumps(css))
        .replace("__RUNTIME__", json.dumps(runtime))
        .replace("__TOKENS__", json.dumps(TOKEN_MODES, indent=2))
        .replace("__STYLE_ID__", STYLE_ID)
        .replace("__NAME__", NAME)
    )
    write(THEME / "client.js", client)
    write(THEME / "index.js", HOST)
    write(THEME / "cordis.patch.yml", "# DeepSea dynamic theme\n- insert:\n    - id: theme-deepsea\n      name: 'dsh-theme-deepsea'\n")

    pkg = {
        "name": NAME,
        "version": VERSION,
        "private": True,
        "type": "module",
        "description": "Deep-ocean animated theme for the DSH Web UI: sonar star chart, bioluminescent jellyfish, rising bubbles and marine snow over a translucent teal palette.",
        "icon": "icon.svg",
        "engines": {"dsh": ">=0.2.2-rc.3"},
        "exports": {".": "./index.js", "./client": "./client.js", "./locale/*.json": "./locale/*.json", "./icon": "./icon.svg", "./package.json": "./package.json"},
        "files": ["index.js", "client.js", "skin.css", "cordis.patch.yml", "locale/*.json", "docs", "icon.svg"],
        "dsh": {"bundle": {"patch": "./cordis.patch.yml"}, "client": {"platform": "web", "immediately": True, "inject": []}},
    }
    write(THEME / "package.json", json.dumps(pkg, indent=2))
    write(THEME / "locale/en.json", json.dumps({"meta": {"title": "DeepSea", "description": "A deep-ocean theme for the DSH Web UI: a full-viewport animated stage (sonar star chart, bioluminescent jellyfish, rising bubbles, marine snow) over a translucent teal palette, plus a frame-wide badge. Toggle it with the ✦ DeepSea / ✧ Default skin badge at the top-right; the choice is remembered. Purely cosmetic — no network requests and no data leaves your machine; turning it off restores the default palette and removes the stage.", "detail": "docs/DETAIL.md"}}, ensure_ascii=False, indent=2))
    write(THEME / "locale/zh.json", json.dumps({"meta": {"title": "深海（DeepSea）", "description": "为 DSH Web 界面换上一整幅动态深海舞台：声呐星图、发光水母、上升气泡与海雪，配半透明青蓝调色板与全框悬浮按钮。右上角 ✦ 深海主题 / ✧ 默认皮肤 按钮切换，选择会被记住。纯视觉皮肤，不发起网络请求、不外传任何数据；关闭后恢复默认调色板并移除舞台。", "detail": "docs/DETAIL.md"}}, ensure_ascii=False, indent=2))
    write(THEME / "icon.svg", '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#061522"/><circle cx="32" cy="32" r="21" fill="none" stroke="#5fe3ff" stroke-width="3"/><path d="M17 37c10-16 20-16 30 0" fill="none" stroke="#7fffd4" stroke-width="3"/><circle cx="32" cy="21" r="4" fill="#e9dfb8"/></svg>')

    detail = f'''# DeepSea {VERSION}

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
'''
    # DETAIL.md is the Plugin Manager detail page: it must be exactly one preview
    # image. The long architecture note moves to docs/ARCHITECTURE.md (still shipped).
    write(THEME / "docs/ARCHITECTURE.md", detail)
    write(THEME / "docs/DETAIL.md", "![DeepSea 深海主题效果：发光水母、上升气泡与海雪](preview.svg)\n")
    write(THEME / "docs/preview.svg", PREVIEW_SVG)

    readme = f'''# DeepSea · DeepSeek Harness

动态深海主题：HiDPI 浮游星尘、声呐 SVG 星图、角色前后双层光环，以及 ribbon / pendant /
hourglass / cat / lantern 独立挂件。纯前端皮肤，不改 `app.asar`。

```bash
python tools/build_assets.py     # 生成 assets/*.webp + manifest.json
python tools/build_bundle.py     # 生成 theme/ 插件包
```

## 结构

| 文件 | 作用 |
| --- | --- |
| `theme/client.js` | 唯一的运行时：样式、挂件、星尘画布、主题令牌、开关按钮 |
| `theme/index.js` | 空宿主半，仅用于 bundle patch 行 |
| `theme/skin.css` | 生成的样式源（与 `client.js` 内嵌的一致，供阅读/发布） |
| `theme/docs/DETAIL.md` | 实现细节 |

## 使用

在 profile 中把 `theme/` 目录作为 `link:` 依赖安装，并在 `dsh.profile.bundles` 中启用
`{NAME}`。页面右上角 `✦ 深海主题` / `✧ 默认皮肤` 按钮切换皮肤（`ctx.theme` 令牌层 +
舞台），选择保存在 `localStorage`（`{NAME}/mode`），重载后保持。禁用插件时舞台、
样式、令牌层与按钮一并移除，不会残留。
'''
    write(THEME / "README.md", readme)
    print(f"[bundle] {NAME} {VERSION} -> {THEME}")


if __name__ == "__main__":
    main()