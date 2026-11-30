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
NAME, VERSION = "dsh-theme-deepsea", "2.1.3"
STYLE_ID = "dsh-theme-deepsea/styles"
STAGE_ID = "deepsea-theme-stage"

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
    # Opaque deep-sea gradient so the sidebar reads as a solid slab (not a haze the
    # widgets bleed through). Consumed by the host as `background: var(...)`, so a
    # `linear-gradient` value is valid here.
    "--dsw-specific-sidebar-fill": {
        "dark": "linear-gradient(180deg, #0e1f34 0%, #0b1a2c 55%, #091523 100%)",
        "light": "linear-gradient(180deg, #eef8fd 0%, #e2f1fa 100%)",
    },
}

# Build-time shadow lift (gamma < 1 raises midtones without clipping highlights).
# Kept subtle on purpose: an over-lifted backdrop washes the deep-sea blacks to grey
# and drowns the glowing lines. The hero gets a gentle lift so the portrait reads.
GAMMA_LIFT = {"backdrop": 0.86, "hero": 0.9}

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
            # Pillow is optional: without it we simply ship the committed .webp
            # untouched, so `python tools/build_bundle.py` still succeeds.
            try:
                from PIL import Image
            except ImportError:
                Image = None  # type: ignore[assignment]
            if Image is not None:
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
        "description": "Dynamic deep-ocean stage for DeepSeek Harness.",
        "icon": "icon.svg",
        "engines": {"dsh": ">=0.2.2-rc.3"},
        "exports": {".": "./index.js", "./client": "./client.js", "./locale/*.json": "./locale/*.json", "./icon": "./icon.svg", "./package.json": "./package.json"},
        "files": ["index.js", "client.js", "skin.css", "cordis.patch.yml", "locale/*.json", "docs", "icon.svg"],
        "dsh": {"bundle": {"patch": "./cordis.patch.yml"}, "client": {"platform": "web", "immediately": True, "inject": []}},
    }
    write(THEME / "package.json", json.dumps(pkg, indent=2))
    write(THEME / "locale/en.json", json.dumps({"meta": {"title": "DeepSea", "description": "Dynamic deep-ocean stage for DeepSeek Harness.", "detail": "docs/DETAIL.md"}}, indent=2))
    write(THEME / "locale/zh.json", json.dumps({"meta": {"title": "深海（DeepSea）", "description": "带声呐星图与动态挂件的深海主题。", "detail": "docs/DETAIL.md"}}, ensure_ascii=False, indent=2))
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
4. **Stage** — one fixed `#deepsea-theme-stage` prepended to `<body>` at `z-index:-1`. No
   host *hash* class name is ever addressed: geometry is derived only from public host
   attributes (`html[data-windows-titlebar]`, `--dsh-windows-titlebar-height`,
   `--dsh-windows-sidebar-width`, `[data-rightbar-col]`, the `aside`/`nav` column
   `getBoundingClientRect()`), so the stage snaps to the real main-content rectangle and
   falls back to full-bleed `inset:0` when no sidebar is found. A `ResizeObserver` on the
   documentElement / frame columns plus a `resize` listener coalesce into one
   `requestAnimationFrame`; `measure()` writes `left/top/width/height` and repaints a
   HiDPI (`min(3, devicePixelRatio)`) canvas on a `1600×1000` logical grid (`slice`-fit),
   drawing a 45° lattice, a galaxy band, micro-dust and four-point gem stars. Sonar, frame
   and hero rings are inline SVG sharing that coordinate space; the seven manifest assets
   are WebP data URIs inside `client.js`, and the two background layers get a gentle
   build-time gamma lift (`GAMMA_LIFT`: backdrop 0.86, hero 0.9) so the scene stays
   legible without washing out. The stage is `pointer-events:none`, so dialogs, portals,
   tooltips and lightboxes stay interactive.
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
    write(THEME / "docs/DETAIL.md", detail)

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