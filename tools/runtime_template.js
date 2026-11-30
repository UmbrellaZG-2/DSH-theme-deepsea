/* ============================================================================
   DeepSea runtime — 纯视觉层：构建 / 销毁一个贴合主内容区的固定舞台。
   ----------------------------------------------------------------------------
   * 不读取任何宿主哈希类名；几何探测只用 DSH 的公开属性：
       html[data-windows-titlebar]        —— 自绘标题栏（顶部偏移）
       --dsh-windows-titlebar-height      —— 标题栏高度
       --dsh-windows-sidebar-width        —— 侧边栏宽度（frame 内联变量）
       [data-rightbar-col]                —— 右侧栏列（rightbar 左边界）
       [data-shell-bottom]                —— 底部行（用于找到 frame 并观察其子列）
       [data-sidebar-drawer] / [data-sidebar-collapsed] —— 抽屉/折叠态
       aside / nav 的 getBoundingClientRect()          —— 侧边栏右边界
     → 得到主内容区安全矩形 (left, top, width, height) 并实时写内联样式。
   * 舞台用 cqw/cqh 布局，因此所有挂件与 SVG 声呐/画布 100% 落在主内容区内。
   * 模式（on/off）、持久化、徽标都属于 client 半侧，这里只提供 mount / setMode。
   ========================================================================== */
var DS_ASSETS = __ASSETS__;
var DS_STAGE_ID = "deepsea-theme-stage";

var paused = false;
var dsSchedule = null;

function dsSetMode(off) {
  paused = !!off;
  var html = document.documentElement;
  if (paused) {
    html.setAttribute("data-deepsea", "off");
  } else {
    html.removeAttribute("data-deepsea");
    if (dsSchedule) dsSchedule();
  }
}

/* ---- 小工具 --------------------------------------------------------------- */

/* 四角星 / 多边形顶点串（用于 SVG polygon points）。 */
function dsStarPoints(cx, cy, n, rOut, rIn, rotDeg) {
  var pts = [];
  var step = 180 / n;
  for (var i = 0; i < n * 2; i++) {
    var ang = (rotDeg + i * step - 90) * Math.PI / 180;
    var r = (i % 2 === 0) ? rOut : rIn;
    pts.push((cx + r * Math.cos(ang)).toFixed(1) + "," + (cy + r * Math.sin(ang)).toFixed(1));
  }
  return pts.join(" ");
}

/* 固定种子伪随机，保证每次重绘星场完全一致。 */
function dsMulberry32(seed) {
  var a = seed >>> 0;
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    var t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/* 在 canvas 上画一颗 4 角星芒。 */
function dsDrawStar4(ctx, x, y, r, col, thin) {
  thin = thin || 0.28;
  ctx.beginPath();
  for (var k = 0; k < 8; k++) {
    var ang = (Math.PI / 2) * Math.floor(k / 2) + (k % 2 ? Math.PI / 4 : 0) - Math.PI / 2;
    var rr = (k % 2 === 0) ? r : r * thin;
    var px = x + rr * Math.cos(ang);
    var py = y + rr * Math.sin(ang);
    if (k === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
  }
  ctx.closePath();
  ctx.fillStyle = col;
  ctx.fill();
}

/* ---- 星盘光环（角色头部后方的精细深海声呐星盘） -------------------------- */
function dsAstrolabeSvg() {
  var p = [];
  p.push('<circle cx="0" cy="0" r="222" fill="#8a86dc" fill-opacity="0.10"/>');
  p.push('<circle cx="0" cy="0" r="272" fill="none" stroke="#f4dca8" stroke-opacity="0.62" stroke-width="1.7"/>');
  p.push('<circle cx="0" cy="0" r="294" fill="none" stroke="#98e0f5" stroke-opacity="0.48" stroke-width="2.1" stroke-dasharray="320 70 280 85"/>');
  p.push('<circle cx="0" cy="0" r="318" fill="none" stroke="#eb96de" stroke-opacity="0.42" stroke-width="1.4" stroke-dasharray="420 90 200 70"/>');
  p.push('<circle cx="0" cy="0" r="236" fill="none" stroke="#98e0f5" stroke-opacity="0.38" stroke-width="1.2" stroke-dasharray="280 95"/>');

  // 72 颗交替珍珠金 / 青色刻度点
  for (var i = 0; i < 72; i++) {
    var ang = i * 5 * Math.PI / 180;
    var px = 283 * Math.cos(ang), py = 283 * Math.sin(ang);
    var dr = (i % 3 === 0) ? 2.3 : 1.2;
    var col = (i % 2 === 0) ? "#f4dca8" : "#98e0f5";
    p.push('<circle cx="' + px.toFixed(1) + '" cy="' + py.toFixed(1) + '" r="' + dr + '" fill="' + col + '" fill-opacity="0.76"/>');
  }
  // 72 条长中短放射线 + 12 颗主刻度四角星芒
  for (var j = 0; j < 72; j++) {
    var a = j * 5 * Math.PI / 180;
    var major = (j % 6 === 0);
    var mid = (j % 3 === 0) && !major;
    var r0 = 324;
    var r1 = major ? 398 : (mid ? 368 : 346);
    var c2 = (major || mid) ? "#f4dca8" : "#98e0f5";
    var op = major ? 0.72 : (mid ? 0.50 : 0.30);
    var sw = major ? 1.7 : (mid ? 1.2 : 0.9);
    p.push('<line x1="' + (r0 * Math.cos(a)).toFixed(1) + '" y1="' + (r0 * Math.sin(a)).toFixed(1) +
      '" x2="' + (r1 * Math.cos(a)).toFixed(1) + '" y2="' + (r1 * Math.sin(a)).toFixed(1) +
      '" stroke="' + c2 + '" stroke-opacity="' + op + '" stroke-width="' + sw + '"/>');
    if (major) {
      var sx = (r1 + 10) * Math.cos(a), sy = (r1 + 10) * Math.sin(a);
      p.push('<polygon points="' + dsStarPoints(sx, sy, 4, 7.8, 2.1) + '" fill="#f4dca8" fill-opacity="0.86"/>');
    }
  }
  return p.join("");
}

/* ---- 中央动态声呐星图（1600×1000 逻辑坐标，slice 对齐画布） ---------------- */
function dsSonarChart() {
  var cx = 800, cy = 485, r = 300;
  var r2 = r * 0.84, r3 = r * 0.72, r4 = r * 0.46;

  var out = [];
  out.push('<circle cx="0" cy="0" r="' + r.toFixed(1) + '" fill="none" stroke="#8f8be8" stroke-opacity="0.46" stroke-width="0.95"/>');
  out.push('<circle cx="0" cy="0" r="' + (r - 6).toFixed(1) + '" fill="none" stroke="#8f8be8" stroke-opacity="0.18" stroke-width="0.75"/>');
  out.push('<circle cx="0" cy="0" r="' + r2.toFixed(1) + '" fill="none" stroke="#8f8be8" stroke-opacity="0.44" stroke-width="0.9"/>');
  out.push('<circle cx="0" cy="0" r="' + r3.toFixed(1) + '" fill="none" stroke="#8f8be8" stroke-opacity="0.22" stroke-width="0.8"/>');

  // 72 刻度
  for (var k = 0; k < 72; k++) {
    var a = 2 * Math.PI * k / 72;
    var ln = (k % 6 === 0) ? 14 : 6;
    out.push('<line x1="' + (r * Math.cos(a)).toFixed(1) + '" y1="' + (r * Math.sin(a)).toFixed(1) +
      '" x2="' + ((r + ln) * Math.cos(a)).toFixed(1) + '" y2="' + ((r + ln) * Math.sin(a)).toFixed(1) +
      '" stroke="#edd5a2" stroke-opacity="0.46" stroke-width="0.9"/>');
  }
  // 4 颗方位闪烁四角星
  for (var c = 0; c < 4; c++) {
    var aa = c * Math.PI / 2;
    var sx = (r + 22) * Math.cos(aa), sy = (r + 22) * Math.sin(aa);
    out.push('<polygon class="ds-twinkle" style="--dur:' + (4.5 + c * 0.7).toFixed(1) + 's;--delay:' + (c * 0.6).toFixed(1) +
      's" points="' + dsStarPoints(sx, sy, 4, 7.2, 2.0) + '" fill="#edd5a2" fill-opacity="0.82"/>');
  }

  // 12 宫径向分隔线 + 3 种交替深海微符号（4 角星 / 迷你水母 / 弯月）
  var zod = [];
  for (var z = 0; z < 12; z++) {
    var za = 2 * Math.PI * z / 12;
    zod.push('<line x1="' + (r3 * Math.cos(za)).toFixed(1) + '" y1="' + (r3 * Math.sin(za)).toFixed(1) +
      '" x2="' + (r2 * Math.cos(za)).toFixed(1) + '" y2="' + (r2 * Math.sin(za)).toFixed(1) +
      '" stroke="#8f8be8" stroke-opacity="0.42" stroke-width="0.85"/>');
    var za2 = za + Math.PI / 12, rm = (r2 + r3) / 2;
    var zx = rm * Math.cos(za2), zy = rm * Math.sin(za2);
    var g = z % 3;
    if (g === 0) {
      zod.push('<polygon points="' + dsStarPoints(zx, zy, 4, 7.0, 2.0) + '" fill="#edd5a2" fill-opacity="0.46"/>');
    } else if (g === 1) {
      zod.push('<g fill="#98e0f5" fill-opacity="0.42">' +
        '<ellipse cx="' + zx.toFixed(1) + '" cy="' + (zy + 2).toFixed(1) + '" rx="4" ry="3.4"/>' +
        '<circle cx="' + (zx - 5).toFixed(1) + '" cy="' + (zy - 2.8).toFixed(1) + '" r="1.6"/>' +
        '<circle cx="' + (zx - 1.6).toFixed(1) + '" cy="' + (zy - 5).toFixed(1) + '" r="1.6"/>' +
        '<circle cx="' + (zx + 1.6).toFixed(1) + '" cy="' + (zy - 5).toFixed(1) + '" r="1.6"/>' +
        '<circle cx="' + (zx + 5).toFixed(1) + '" cy="' + (zy - 2.8).toFixed(1) + '" r="1.6"/></g>');
    } else {
      zod.push('<path d="M ' + (zx + 1.5).toFixed(1) + ',' + (zy - 5.6).toFixed(1) +
        ' A 5.8,5.8 0 1,0 ' + (zx + 1.5).toFixed(1) + ',' + (zy + 5.6).toFixed(1) +
        ' A 4.3,4.3 0 1,1 ' + (zx + 1.5).toFixed(1) + ',' + (zy - 5.6).toFixed(1) + ' Z" fill="#edd5a2" fill-opacity="0.44"/>');
    }
  }

  // 内层缓慢逆转虚线圆
  var inner = '<g class="ds-spin-ccw-slow"><circle cx="0" cy="0" r="' + r4.toFixed(1) +
    '" fill="none" stroke="#8f8be8" stroke-opacity="0.44" stroke-width="0.95" stroke-dasharray="3.2 6.8"/></g>';

  // 2 条倾斜椭圆洋流轨道 + 巡游光珠
  var orbits = [];
  var combos = [[r * 0.95, r * 0.36, -18, 44, "#98e0f5"], [r * 0.80, r * 0.30, 24, 62, "#e896dc"]];
  for (var o = 0; o < combos.length; o++) {
    var rx = combos[o][0], ry = combos[o][1], rot = combos[o][2], dur = combos[o][3], col = combos[o][4];
    var pd = "M " + (-rx).toFixed(1) + ",0 A " + rx.toFixed(1) + "," + ry.toFixed(1) + " 0 1,0 " +
      rx.toFixed(1) + ",0 A " + rx.toFixed(1) + "," + ry.toFixed(1) + " 0 1,0 " + (-rx).toFixed(1) + ",0";
    orbits.push('<g transform="rotate(' + rot + ')"><path d="' + pd +
      '" fill="none" stroke="#8f8be8" stroke-opacity="0.34" stroke-width="0.9" stroke-dasharray="4.5 4.5"/>' +
      '<circle r="4" fill="' + col + '" fill-opacity="0.78"><animateMotion dur="' + dur + 's" begin="' +
      (-o * 17) + 's" repeatCount="indefinite" path="' + pd + '"/></circle></g>');
  }

  // 下弧 7 相潮汐月相
  var moon = [];
  var rp = r * 0.60;
  for (var mi = 0; mi < 7; mi++) {
    var ma = (40 + mi * 16.7) * Math.PI / 180;
    var mx = rp * Math.cos(ma), my = rp * Math.sin(ma), rr = 8;
    var f = mi / 6, sh = (f * 2 - 1) * rr * 1.95, cid = "ds-mp-" + mi;
    moon.push('<defs><clipPath id="' + cid + '"><circle cx="' + mx.toFixed(1) + '" cy="' + my.toFixed(1) +
      '" r="' + rr.toFixed(1) + '"/></clipPath></defs>' +
      '<g opacity="0.84"><circle cx="' + mx.toFixed(1) + '" cy="' + my.toFixed(1) + '" r="' + rr.toFixed(1) +
      '" fill="#f3e6c8" fill-opacity="0.54"/><circle cx="' + (mx + sh).toFixed(1) + '" cy="' + my.toFixed(1) +
      '" r="' + rr.toFixed(1) + '" fill="#12253a" clip-path="url(#' + cid + ')"/><circle cx="' + mx.toFixed(1) +
      '" cy="' + my.toFixed(1) + '" r="' + rr.toFixed(1) + '" fill="none" stroke="#f3e6c8" stroke-opacity="0.48" stroke-width="0.85"/></g>');
  }

  // 右上轨道：微微浮沉的带光环发光珍珠星
  var px = r * 0.62, py = -r * 0.42;
  var planet = '<g class="ds-planet-bob" transform="translate(' + px.toFixed(1) + ',' + py.toFixed(1) + ')">' +
    '<path d="M -25,0 A 25,6.8 0 0,1 25,0" transform="rotate(-14)" fill="none" stroke="#edd5a2" stroke-opacity="0.45" stroke-width="1.2"/>' +
    '<circle cx="0" cy="0" r="11.5" fill="#e896dc" fill-opacity="0.62"/>' +
    '<circle cx="-3.5" cy="-3.5" r="4.8" fill="#ffe6fa" fill-opacity="0.34"/>' +
    '<path d="M 25,0 A 25,6.8 0 0,1 -25,0" transform="rotate(-14)" fill="none" stroke="#edd5a2" stroke-opacity="0.80" stroke-width="1.45"/></g>';

  return '<g transform="translate(' + cx + ',' + cy + ')">' +
    '<g class="ds-spin-cw-ultra">' + out.join("") + zod.join("") + '</g>' +
    inner + orbits.join("") + moon.join("") + planet + '</g>';
}

function dsSonarSvg() {
  // 7 颗错频闪烁的 4 角点缀星
  var tw = [
    [250, 118, 7.2, 4.2, 0.2, "#edd5a2"], [1065, 195, 7.6, 4.8, 1.4, "#f3e6c8"],
    [1310, 165, 6.2, 5.2, 0.7, "#e896dc"], [375, 735, 6.5, 4.6, 1.9, "#edd5a2"],
    [945, 815, 6.8, 5.4, 0.9, "#e896dc"], [1485, 310, 7.2, 4.4, 1.1, "#edd5a2"],
    [90, 415, 5.8, 5.0, 2.0, "#f3e6c8"]
  ];
  var stars = "";
  for (var i = 0; i < tw.length; i++) {
    var t = tw[i];
    stars += '<polygon class="ds-twinkle" style="--dur:' + t[3] + 's;--delay:' + t[4] +
      's" points="' + dsStarPoints(t[0], t[1], 4, t[2], t[2] * 0.28) + '" fill="' + t[5] + '"/>';
  }
  return '<svg class="ds-sonar" viewBox="0 0 1600 1000" preserveAspectRatio="xMidYMid slice" aria-hidden="true">' +
    stars + dsSonarChart() + '</svg>';
}

/* ---- 外框：响应式双细线 + 四角珍珠金星饰（CSS 几何，避免 SVG 属性里写 calc） -- */
function dsFrameSvg() {
  var star = function (cls) { return '<i class="ds-frame-star ' + cls + '"></i>'; };
  return '<div class="ds-frame" aria-hidden="true">' +
    star("tl") + star("tr") + star("bl") + star("br") +
    '</div>';
}

/* ---- 沙漏外圈双层精细 SVG 环 ----------------------------------------------- */
function dsHgRingSvg() {
  var s = '<svg class="ds-hg-ring" viewBox="-140 -140 280 280" aria-hidden="true">' +
    '<g class="ds-spin-cw-mid"><circle cx="0" cy="0" r="118" fill="none" stroke="#edd5a2" stroke-opacity="0.48" stroke-width="1.2" stroke-dasharray="3.2 5.8"/></g>' +
    '<circle cx="0" cy="0" r="96" fill="none" stroke="#8f8be8" stroke-opacity="0.38" stroke-width="1.05"/>';
  var tw = [
    [0, 106, 7.0, 4.0, 0.4, "#edd5a2", 0.95], [-124, -34, 6.2, 4.2, 0.2, "#f3e6c8", 0.90],
    [118, 52, 5.2, 5.0, 1.1, "#f3e6c8", 0.86], [-82, 122, 4.6, 4.6, 1.8, "#edd5a2", 0.84],
    [102, -98, 4.2, 5.4, 0.6, "#e896dc", 0.84]
  ];
  for (var i = 0; i < tw.length; i++) {
    var t = tw[i];
    s += '<polygon class="ds-twinkle" style="--dur:' + t[3] + 's;--delay:' + t[4] +
      's" points="' + dsStarPoints(t[0], t[1], 4, t[2], t[2] * 0.28) + '" fill="' + t[5] + '" fill-opacity="' + t[6] + '"/>';
  }
  return s + '</svg>';
}

function dsHgAnchorSvg() {
  return '<svg class="ds-hg-anchor-star" viewBox="0 0 16 16" aria-hidden="true">' +
    '<polygon points="8,0 10,6 16,8 10,10 8,16 6,10 0,8 6,6" fill="#edd5a2" fill-opacity="0.90"/></svg>';
}

/* ---- 角色后层光环：星盘 + 3D 双轨道后半弧 -------------------------------- */
function dsHeroBackSvg() {
  return '<svg class="ds-hero-back" viewBox="0 0 826 900" overflow="visible" aria-hidden="true">' +
    '<defs>' +
    '<radialGradient id="ds-hero-glow" cx="50%" cy="50%" r="50%">' +
    '<stop offset="0%" stop-color="#e896dc" stop-opacity="0.50"/>' +
    '<stop offset="46%" stop-color="#a78bff" stop-opacity="0.20"/>' +
    '<stop offset="100%" stop-color="#0b1826" stop-opacity="0"/>' +
    '</radialGradient>' +
    '<linearGradient id="ds-prism-back" x1="0%" y1="0%" x2="100%" y2="0%">' +
    '<stop offset="0%" stop-color="#5fe3ff"/><stop offset="38%" stop-color="#8a8ee8"/>' +
    '<stop offset="72%" stop-color="#e492da"/><stop offset="100%" stop-color="#f2daa6"/>' +
    '</linearGradient>' +
    '</defs>' +
    '<circle class="ds-hero-aura" cx="425" cy="315" r="400" fill="url(#ds-hero-glow)"/>' +
    '<g transform="translate(425,315) scale(1.04)"><g class="ds-spin-ccw">' + dsAstrolabeSvg() + '</g></g>' +
    '<g transform="translate(430,510) rotate(-21)" class="ds-orbit-sway">' +
    '<path d="M -380 0 A 380 116 0 0 1 380 0" fill="none" stroke="url(#ds-prism-back)" stroke-opacity="0.68" stroke-width="3.2"/>' +
    '<path class="ds-orbit-dash" d="M -402 0 A 402 130 0 0 1 402 0" fill="none" stroke="url(#ds-prism-back)" stroke-opacity="0.52" stroke-width="1.9" stroke-dasharray="10 8"/>' +
    '<circle r="4.8" fill="#98e0f5" fill-opacity="0.92"><animateMotion dur="14s" repeatCount="indefinite" path="M -380 0 A 380 116 0 0 1 380 0"/></circle>' +
    '</g></svg>';
}

/* ---- 角色前层光环：与后半弧首尾相接的前半弧 + 2 颗星芒 -------------------- */
function dsHeroFrontSvg() {
  return '<svg class="ds-hero-front" viewBox="0 0 826 900" overflow="visible" aria-hidden="true">' +
    '<defs><linearGradient id="ds-prism-front" x1="0%" y1="0%" x2="100%" y2="0%">' +
    '<stop offset="0%" stop-color="#5fe3ff"/><stop offset="40%" stop-color="#9294ee"/>' +
    '<stop offset="72%" stop-color="#eb96de"/><stop offset="100%" stop-color="#f4dca8"/>' +
    '</linearGradient></defs>' +
    '<g transform="translate(430,510) rotate(-21)" class="ds-orbit-sway">' +
    '<path d="M 380 0 A 380 116 0 0 1 -380 0" fill="none" stroke="url(#ds-prism-front)" stroke-opacity="0.95" stroke-width="3.4"/>' +
    '<path class="ds-orbit-dash" d="M 402 0 A 402 130 0 0 1 -402 0" fill="none" stroke="url(#ds-prism-front)" stroke-opacity="0.72" stroke-width="2" stroke-dasharray="10 8"/>' +
    '<g><polygon points="' + dsStarPoints(0, 0, 4, 11.5, 3.0) + '" fill="#fffaf0" fill-opacity="0.98"/><animateMotion dur="14s" repeatCount="indefinite" path="M 380 0 A 380 116 0 0 1 -380 0"/></g>' +
    '<g><polygon points="' + dsStarPoints(0, 0, 4, 8.8, 2.3) + '" fill="#f4dca8" fill-opacity="0.94"/><animateMotion dur="19s" begin="-6s" repeatCount="indefinite" path="M 402 0 A 402 130 0 0 1 -402 0"/></g>' +
    '</g></svg>';
}

/* ---- 前景散景：5 颗 ---------------------------------------------------------- */
function dsBokehHtml() {
  var b = [
    "left:4.5cqw;top:40cqh;width:3.8cqh;height:3.8cqh;background:rgba(95,227,255,0.10);--dur:13s;--delay:0s",
    "left:62cqw;top:6cqh;width:3.4cqh;height:3.4cqh;background:rgba(167,139,255,0.09);--dur:15s;--delay:2.2s",
    "left:35cqw;top:92cqh;width:3.0cqh;height:3.0cqh;background:rgba(233,223,184,0.09);--dur:11s;--delay:1.1s",
    "right:2.5cqw;top:49cqh;width:4.4cqh;height:4.4cqh;background:rgba(232,150,220,0.10);--dur:14s;--delay:3.4s",
    "right:8cqw;bottom:6cqh;width:4.0cqh;height:4.0cqh;background:rgba(127,255,212,0.09);--dur:12.5s;--delay:0.7s"
  ];
  var h = "";
  for (var i = 0; i < b.length; i++) h += '<i class="ds-bokeh" style="' + b[i] + '"></i>';
  return h;
}

/* ---- HiDPI 星尘画布（1600×1000 逻辑坐标，slice 居中映射） ------------------ */
function dsStarCanvas(canvas, stageW, stageH, dpr) {
  if (!canvas || stageW < 10 || stageH < 10) return;
  dpr = dpr || 1;
  var pw = Math.max(1, Math.round(stageW * dpr));
  var ph = Math.max(1, Math.round(stageH * dpr));
  canvas.width = pw;
  canvas.height = ph;
  var ctx = (typeof canvas.getContext === "function") ? canvas.getContext("2d") : null;
  if (!ctx) return;
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.clearRect(0, 0, pw, ph);

  var W = 1600, H = 1000;
  var scale = Math.max(pw / W, ph / H);
  var offX = (pw - W * scale) * 0.5;
  var offY = (ph - H * scale) * 0.5;
  ctx.save();
  ctx.translate(offX, offY);
  ctx.scale(scale, scale);

  /* 1. 45° 双向菱格暗纹 + 珍珠光格点 + 中心径向擦除 */
  if (typeof document.createElement === "function") {
    var tr = document.createElement("canvas");
    tr.width = pw; tr.height = ph;
    var tctx = (tr && typeof tr.getContext === "function") ? tr.getContext("2d") : null;
    if (tctx) {
      tctx.translate(offX, offY);
      tctx.scale(scale, scale);
      var step = 70;
      tctx.strokeStyle = "rgba(95,227,255,0.062)";
      tctx.lineWidth = 0.55 / Math.max(1, scale * 0.55);
      tctx.beginPath();
      for (var k = -H; k <= W + H; k += step) {
        tctx.moveTo(k, 0); tctx.lineTo(k + H, H);
        tctx.moveTo(k, 0); tctx.lineTo(k - H, H);
      }
      tctx.stroke();
      tctx.fillStyle = "rgba(233,223,184,0.13)";
      for (var i2 = 0; i2 <= Math.floor(W / step) + 1; i2++) {
        for (var j2 = 0; j2 <= Math.floor(H / step) + 1; j2++) {
          tctx.beginPath(); tctx.arc(i2 * step, j2 * step, 1.15, 0, Math.PI * 2); tctx.fill();
          tctx.beginPath(); tctx.arc(i2 * step + step / 2, j2 * step + step / 2, 1.15, 0, Math.PI * 2); tctx.fill();
        }
      }
      tctx.globalCompositeOperation = "destination-out";
      var mg = tctx.createRadialGradient(704, 470, 120, 704, 470, 590);
      mg.addColorStop(0, "rgba(0,0,0,1)");
      mg.addColorStop(0.42, "rgba(0,0,0,0.88)");
      mg.addColorStop(1, "rgba(0,0,0,0)");
      tctx.fillStyle = mg;
      tctx.fillRect(-200, -200, W + 400, H + 400);
      ctx.save();
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.drawImage(tr, 0, 0);
      ctx.restore();
    }
  }

  /* 2. 斜向深海荧光洋流带：~2400 颗粒子（中央阅读区稀疏过滤 75%） */
  var rand = dsMulberry32(7);
  var gauss = function () {
    var u = Math.max(1e-7, rand()), v = rand();
    return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
  };
  var ax = 90, ay = 70, bx = 1351, by = 503;
  var dist = Math.sqrt((bx - ax) * (bx - ax) + (by - ay) * (by - ay));
  var ux = (bx - ax) / dist, uy = (by - ay) / dist, nx = -uy, ny = ux;
  var cols = [[243, 230, 200], [95, 227, 255], [233, 223, 184], [232, 150, 220]];
  var radii = [0.55, 0.65, 0.85, 1.05, 1.4];
  for (var i = 0; i < 2400; i++) {
    var s = Math.pow(rand(), 0.8);
    var off = gauss() * 55 * (0.6 + 0.6 * Math.sin(s * Math.PI));
    var x = ax + ux * dist * s + nx * off;
    var y = ay + uy * dist * s + ny * off;
    if (x < 0 || x > W || y < 0 || y > H) continue;
    if (x > 430 && x < 1170 && y > 110 && y < 860 && rand() < 0.75) continue;
    var r = radii[Math.floor(rand() * radii.length)];
    var cc = cols[Math.floor(rand() * cols.length)];
    var al = (60 + rand() * 140) / 255;
    ctx.fillStyle = "rgba(" + cc[0] + "," + cc[1] + "," + cc[2] + "," + al.toFixed(3) + ")";
    ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
  }

  /* 3. 240 微尘 + 22 颗 4 角宝石星芒 */
  var sr = [0.65, 0.85, 1.15];
  for (var m = 0; m < 240; m++) {
    var mx = rand() * W, my = rand() * H;
    var mr = sr[Math.floor(rand() * sr.length)];
    var ma = (75 + rand() * 135) / 255;
    ctx.fillStyle = "rgba(243,230,200," + ma.toFixed(3) + ")";
    ctx.beginPath(); ctx.arc(mx, my, mr, 0, Math.PI * 2); ctx.fill();
  }
  var starCols = ["rgba(237,213,162,0.88)", "rgba(243,230,200,0.88)", "rgba(232,150,220,0.86)"];
  for (var n = 0; n < 22; n++) {
    var sx = 40 + rand() * (W - 80), sy = 40 + rand() * (H - 80);
    dsDrawStar4(ctx, sx, sy, 4.2 + rand() * 5.0, starCols[Math.floor(rand() * starCols.length)], 0.28);
  }

  /* 4. 左上几何小鲸鱼星座连线 */
  var ox = 195, oy = 152, csc = 0.9;
  var whale = [[0, 46], [10, 26], [34, 16], [70, 18], [104, 30], [126, 50], [110, 66], [78, 74], [40, 70], [12, 60]]
    .map(function (p) { return [ox + p[0] * csc, oy + p[1] * csc]; });
  ctx.strokeStyle = "rgba(243,230,200,0.42)";
  ctx.lineWidth = 0.95;
  ctx.beginPath();
  for (var w = 0; w < whale.length; w++) {
    if (w === 0) ctx.moveTo(whale[w][0], whale[w][1]); else ctx.lineTo(whale[w][0], whale[w][1]);
  }
  ctx.closePath();
  ctx.stroke();
  for (var w2 = 0; w2 < whale.length; w2++) dsDrawStar4(ctx, whale[w2][0], whale[w2][1], 6.6, "rgba(243,230,200,0.95)", 0.28);
  dsDrawStar4(ctx, ox + 30 * csc, oy + 8 * csc, 3.6, "rgba(237,213,162,0.90)", 0.28);

  /* 5. 右上珍珠弯月 + 双伴星 */
  var mc = (typeof document.createElement === "function") ? document.createElement("canvas") : null;
  if (mc) {
    mc.width = 120; mc.height = 120;
    var mctx = (typeof mc.getContext === "function") ? mc.getContext("2d") : null;
    if (mctx) {
      mctx.fillStyle = "rgba(243,230,200,0.88)";
      mctx.beginPath(); mctx.arc(60, 60, 22, 0, Math.PI * 2); mctx.fill();
      mctx.globalCompositeOperation = "destination-out";
      mctx.beginPath(); mctx.arc(70, 50, 19, 0, Math.PI * 2); mctx.fill();
      ctx.drawImage(mc, 1150 - 60, 150 - 60);
    }
  }
  dsDrawStar4(ctx, 1134, 124, 6.2, "rgba(237,213,162,0.92)", 0.28);
  dsDrawStar4(ctx, 1168, 174, 4.0, "rgba(232,150,220,0.88)", 0.28);

  ctx.restore();
}

/* ---- 几何探测：计算主内容区安全矩形并贴合舞台 ------------------------------ */
function dsMeasure(stage) {
  var vw = (typeof innerWidth !== "undefined" && innerWidth) ||
    (typeof window !== "undefined" && window.innerWidth) || 1440;
  var vh = (typeof innerHeight !== "undefined" && innerHeight) ||
    (typeof window !== "undefined" && window.innerHeight) || 900;
  var html = document.documentElement;
  var top = 0;

  // 顶部：Windows 自绘标题栏
  try {
    if (html && html.getAttribute && html.getAttribute("data-windows-titlebar") !== null &&
      typeof getComputedStyle === "function") {
      var cs = getComputedStyle(html);
      var th = parseFloat(cs.getPropertyValue("--dsh-windows-titlebar-height")) || 0;
      if (th > 0 && th < 200) top = th;
    }
  } catch (e) { /* ignore */ }

  var q = function (sel) {
    try { return (document.querySelector ? document.querySelector(sel) : null); } catch (e) { return null; }
  };
  var qAll = function (sel) {
    try { return (typeof document.querySelectorAll === "function") ? document.querySelectorAll(sel) : []; }
    catch (e) { return []; }
  };

  var frame = q("[data-sidebar-drawer],[data-sidebar-collapsed]");
  var drawer = !!(frame && frame.getAttribute && frame.getAttribute("data-sidebar-drawer") !== null);

  // 左边界：侧边栏右缘（抽屉悬浮态不占列 → 0）
  var left = 0;
  if (!drawer) {
    var cands = qAll("aside, nav");
    for (var i = 0; i < cands.length; i++) {
      var el = cands[i];
      if (!el || typeof el.getBoundingClientRect !== "function") continue;
      if (stage && typeof stage.contains === "function" && stage.contains(el)) continue;
      var r = el.getBoundingClientRect();
      if (r.height >= vh * 0.5 && r.left <= vw * 0.5 && r.width > 0 && r.width <= 520 && r.right > left && r.right < vw) {
        left = Math.max(left, r.right);
      }
    }
    // 回退：宿主内联的侧边栏宽度变量
    if (left === 0 && frame && typeof getComputedStyle === "function") {
      try {
        var sw = parseFloat(getComputedStyle(frame).getPropertyValue("--dsh-windows-sidebar-width")) || 0;
        if (sw > 0 && sw < 520) left = sw;
      } catch (e) { /* ignore */ }
    }
  }

  // 右边界：右侧栏左缘
  var right = vw;
  var rb = q("[data-rightbar-col]");
  if (rb && typeof rb.getBoundingClientRect === "function") {
    var rr = rb.getBoundingClientRect();
    if (rr.width > 20 && rr.left > left && rr.left < right) right = rr.left;
  }

  left = Math.max(0, Math.round(left));
  right = Math.min(vw, Math.round(right));
  var w = Math.max(300, right - left);
  var h = Math.max(300, vh - Math.round(top));

  stage.style.left = left + "px";
  stage.style.top = Math.round(top) + "px";
  stage.style.width = w + "px";
  stage.style.height = h + "px";

  var canvas = (typeof stage.querySelector === "function") ? stage.querySelector(".ds-stars") : null;
  if (canvas) {
    var dpr = Math.min(3, (typeof devicePixelRatio !== "undefined" && devicePixelRatio) || 1);
    dsStarCanvas(canvas, w, h, dpr);
  }
}

/* ---- 挂载 ------------------------------------------------------------------ */
function dsMount() {
  if (!document.body || (document.getElementById && document.getElementById(DS_STAGE_ID))) return;

  var stage = document.createElement("div");
  stage.id = DS_STAGE_ID;
  stage.innerHTML = [
    '<img class="ds-backdrop" src="' + DS_ASSETS.backdrop.src + '" alt="">',
    '<canvas class="ds-stars"></canvas>',
    dsSonarSvg(),
    '<div class="ds-meteor"></div>',
    '<div class="ds-props">',
    '<img class="ds-prop ds-ribbon" src="' + DS_ASSETS.ribbon.src + '" alt="">',
    '<div class="ds-pendant-wrap"><i class="ds-pendant-cord"></i><img class="ds-prop ds-pendant" src="' + DS_ASSETS.pendant.src + '" alt=""></div>',
    '<div class="ds-hourglass-unit"><i class="ds-hg-thread"></i>' + dsHgAnchorSvg() + '<i class="ds-hg-glow"></i>' + dsHgRingSvg() + '<img class="ds-prop ds-hourglass" src="' + DS_ASSETS.hourglass.src + '" alt=""></div>',
    '<div class="ds-bl-group"><img class="ds-prop ds-cat" src="' + DS_ASSETS.cat.src + '" alt=""><div class="ds-lantern-wrap"><i class="ds-lantern-glow"></i><img class="ds-prop ds-lantern" src="' + DS_ASSETS.lantern.src + '" alt=""></div></div>',
    '<div class="ds-hero-unit">' + dsHeroBackSvg() + '<img class="ds-hero" src="' + DS_ASSETS.hero.src + '" alt="">' + dsHeroFrontSvg() + '</div>',
    '</div>',
    dsBokehHtml(),
    '<div class="ds-reading-veil"></div>',
    dsFrameSvg()
  ].join("");
  document.body.prepend(stage);

  var raf = 0;
  function measure() {
    raf = 0;
    if (paused) return;
    dsMeasure(stage);
  }
  function schedule() {
    if (raf) return;
    raf = requestAnimationFrame(measure);
  }
  dsSchedule = schedule;
  schedule();

  var ro = null;
  var observed = [document.documentElement];
  try {
    ro = new ResizeObserver(schedule);
    ro.observe(document.documentElement);
  } catch (e) { ro = null; }

  // 观察宿主 frame 的各列，捕捉侧边栏拖拽 / 折叠 / 右侧栏开关引起的宽度变化
  function observeExtra() {
    if (!ro) return;
    var els = [];
    try {
      var b = document.querySelector("[data-shell-bottom]");
      if (b && b.parentElement) {
        els.push(b.parentElement);
        var kids = b.parentElement.children || [];
        for (var i = 0; i < kids.length; i++) els.push(kids[i]);
      }
    } catch (e) { /* ignore */ }
    try { var rb = document.querySelector("[data-rightbar-col]"); if (rb) els.push(rb); } catch (e) { /* ignore */ }
    try {
      var cands = document.querySelectorAll("aside, nav");
      for (var j = 0; j < cands.length; j++) els.push(cands[j]);
    } catch (e) { /* ignore */ }
    for (var k = 0; k < els.length; k++) {
      var el = els[k];
      if (!el || observed.indexOf(el) >= 0) continue;
      try { ro.observe(el); observed.push(el); } catch (e) { /* ignore */ }
    }
  }
  observeExtra();

  addEventListener("resize", schedule, { passive: true });
  addEventListener("load", schedule, { passive: true });

  // 宿主列可能在挂载后稍晚才出现，几拍后补一次探测
  var retimers = [];
  if (typeof setTimeout === "function") {
    [200, 600, 1400].forEach(function (ms) {
      retimers.push(setTimeout(function () { observeExtra(); schedule(); }, ms));
    });
  }

  return function dispose() {
    dsSchedule = null;
    paused = false;
    cancelAnimationFrame(raf);
    try { if (ro) ro.disconnect(); } catch (e) { /* ignore */ }
    removeEventListener("resize", schedule);
    removeEventListener("load", schedule);
    for (var i = 0; i < retimers.length; i++) { try { clearTimeout(retimers[i]); } catch (e) { /* ignore */ } }
    stage.remove();
  };
}
