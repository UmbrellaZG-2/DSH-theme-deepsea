# 🐋 DSH 深海皮肤 · AI 美术资源提示词包

> 对标 `antigravity-hakimi-theme` 星轨皮肤的资源结构，1:1 替换成「深海」主题。
> 星轨 = 夜空 + 星盘 + 猫猫 + 提灯；深海 = 深渊 + 发光生物 + 水母 + 灯笼鱼 + 潜水員。
> **全部素材统一风格**：扁平矢量插画（flat vector / cel-shaded）、克制的双色渐变、发光的点状与线状细节、无写实纹理、无照片感。

---

## 0. 全局风格规范（每次生成都要带上这段前缀）

**英文风格前缀（优先用英文，效果更稳）：**

```
Flat vector illustration, dark-fantasy deep-sea theme, ultra clean 2D game UI asset style.
Palette: abyss navy #070d1d, deep teal #0b2238, cyan glow #5fe3ff, 
aqua mint #7fffd4, bioluminescent violet #a78bff, jellyfish pink #ff9ecf, 
pearl gold #e9dfb8 (sparingly, only for frames/highlights).
Shapes are crisp with soft inner glow; shading uses 2-3 flat tones, no photo textures, 
no gradients inside each flat shape except deliberate glow halos.
All glowing elements emit a soft outer bloom (additive light) on a dark field.
No text, no letters, no watermark, no border, no drop shadow on the canvas edges.
```

**中文风格前缀（若使用中文生成）：**

```
扁平矢量插画，深海暗黑幻想主题，极简 2D 游戏 UI 素材风格。
配色：深渊藏青 #070d1d、深海墨绿 #0b2238、青色微光 #5fe3ff、
水母青 #7fffd4、生物荧光紫 #a78bff、水母粉 #ff9ecf、珍珠米金 #e9dfb8（仅少量用于边框高光）。
造型干净利落，内发光柔和；明暗只用 2~3 个纯色块，不使用照片质感；
所有发光元素带柔和的外发光（叠加光），背景为深色。
画面中不要出现任何文字、字母、水印、外边框。
```

**通用负面提示词：**

```
blurry, photorealistic, 3d render, sketch lines, paper texture, noisy grain, 
text, letters, numbers, signature, watermark, frame, border, cropped subject, 
oversaturated colors, cartoon outlines that are too thick, chibi, anime face
```

**通用生成参数建议：**

- 透明背景图层（主体素材一律用 **PNG with transparency** 输出，或纯黑底后自行抠图；GPT 图像生成若不能透明，请要求"pure black background, subject only"再用去背工具）
- 尺寸：先给「目标尺寸」，生成后不必严格精确，只要比例和高宽比一致即可
- 每个素材一次只生成一个对象（不要拼图）

---

## 1. 资源清单（与星轨皮肤一一对应）

| key | 对应星轨资产 | 目标尺寸 (w×h) | 用途 / 屏幕位置 |
|---|---|---|---|
| `backdrop` | 丝绒夜空底图 | 1600×1000 | 全屏底色层（**不透明**，非透明 PNG） |
| `hero` | 猫耳少女立绘 | 714×828（竖版 5:6，主体居中偏下） | **右下角**主视觉（DSH 的"鲸歌少女"潜水员） |
| `ribbon` | 左上丝带 | 363×340 | 左上角装饰 |
| `pendant` | 右上挂坠 | 304×360 | 右上角装饰（会左右轻摆） |
| `hourglass` | 左中沙漏 | 220×320 | 左中悬浮装饰（会上下浮沉） |
| `cat` | 左下睡猫 | 313×340 | 左下角"睡眠生物"装饰（呼吸缩放动画） |
| `lantern` | 左下提灯 | 174×280 | 左下角"灯光"装饰（呼吸发光动画） |

> **布局锚点（与星轨相同，由 CSS 决定，素材只需留好透明边）**
> - `hero`：`right:-0.6cqw; bottom:0; height:min(66cqh,44cqw)` —— 立绘底部贴着窗口底部，右侧稍微出血
> - `ribbon`：左上 `left:1.2cqw top:1.4cqh`，高度约 19cqh，**从左上角垂下来**（锚点在左上，尾巴向右下飘）
> - `pendant`：右上 `right:1.8cqw top:1.2cqh`，**必须有一条细线从图片顶边正中挂出**（锚点在顶部中点，会左右摆动约 ±2°）
> - `hourglass`：左中偏左 `left:12.8cqw top:52cqh` 居中，**上下真浮空、四周留白足够**
> - `cat`：左下一组，**主体占满画布、底部对齐**
> - `lantern`：左下一组，比 cat 小一圈，**主体占满画布、底部对齐**

---

## 2. 底图 `backdrop`（1600×1000，不透明）

**Prompt (EN):**

```
Vertical view down through an ocean into the abyss, as a flat vector background for a dark UI.
Top third: faint turquoise light rays (god rays) slanting down from the surface, extremely subtle.
Middle: layered water columns in deep teal and sapphire with a barely visible diamond-pattern 
scale texture at 3% opacity; a few drifting plankton dots and thin curved currents.
Lower third: fade into near-black abyss with soft bioluminescent violet and cyan bokeh orbs 
in the far distance, like out-of-focus jellyfish.
A large, extremely dim luminous spiral (whale-song sonar ripple) hinted at around the center, 
drawn as thin concentric arcs at 6% opacity.
Colors must stay dark and calm: #070d1d base, #0b2238 mid, #103b52 highlights. No bright areas.
Fully opaque, no text, no characters, no creatures, no frame. Clean vector painting, 
smooth gradients, subtle grain-free.
--ar 16:10
```

**中文：**

```
从海面俯视深海的扁平矢量背景图，供暗色 UI 使用。
上三分之一：非常微弱的青色耶稣光从海面斜射而下。
中部：深海青与蓝宝石色的层叠水层，极淡的 3% 不透明度菱形鱼鳞暗纹；几粒漂浮的浮游光点、
几道细长的弧形海流线。
下部：过渡到近黑的深渊，远处有柔和虚化的青色与紫色水母状光斑。
中央隐约有一个巨大的极暗螺旋（鲸歌回响的同心弧线），6% 不透明度。
整体保持深暗克制：#070d1d 底、#0b2238 中、#103b52 亮部，不要出现大面积亮区。
完全不透明，无文字、无角色、无生物、无边框。干净的矢量平涂，平滑渐变。
比例 16:10。
```

---

## 3. 主视觉 `hero`（714×828，透明背景）

**角色设定（给 GPT 的"人设"段落，先粘这段，再粘 Prompt）：**

> 深海主题的"鲸歌少女"：一位少女潜水员，半身构图，**无脸/闭眼**（与星轨皮肤的星之少女同样的无脸极简脸处理，只画闭眼弧线与腮红点缀）。深色湿发向后飘散在"水中"，像水草或海带；身穿以鲸鱼骨骼与珍珠白为灵感的白色长袍/潜水服，胸前有鲸骨护胸与一枚发光的青金色小灯；周围环绕细小气泡与粒子光点。气质安静、神秘、温柔。

**Prompt (EN):**

```
Full-body-below-waist cutout illustration of a "whale-song maiden" deep-sea diver girl, 
transparent background, 714x828 aspect ratio, figure centered slightly low, 
drawn in flat vector cel-shading.

Character:
- Faceless minimal face (no eyes, no mouth), a serene closed-eye arc and a soft peach blush only.
- Long, flowing dark-navy hair drifting upward and outward as if underwater, 
  with two thin bioluminescent mint streaks running through it.
- Pearl-white and pale-sea-foam robe with whale-bone-like armor ridges on the chest, 
  black-navy underlayer, cyan glow accents at the waist and collar.
- A small teal-gold lantern hanging at her chest, emitting a soft cyan bloom.
- One hand raised near her chin in a quiet thinking pose, the other hand relaxed.
- A thin glowing ring of sonar ripples and tiny bubbles around her silhouette.

Palette strictly: #070d1d hair, #0f2b3f robe shadows, #f4f9fc robe highlights, 
#5fe3ff glow lines, #7fffd4 accents, #e9dfb8 lantern metal.
Background fully transparent. No ground, no props behind her except 6-10 tiny bubbles.
Crisp clean vectors, soft inner glow, no photographic texture, no text.
Do NOT draw any eyes or facial features.
```

**中文：**

```
"鲸歌少女"深海潜水少女的半身至大腿截断立绘，透明背景，比例 714:828，
人物居中稍偏下，扁平矢量赛璐璐上色。

角色：
- 无脸极简脸（不画眼睛嘴巴），只用一条闭合的温柔眼弧线与淡淡腮红。
- 深藏青长发像在水下一样向上向外飘散，发丝中有两条细的生物荧光薄荷色流光。
- 珍珠白/浅海沫色长袍，胸口有鲸骨质感的护甲肋条，内衬近黑藏青，
  腰部和领口有青色微光带。
- 胸前垂挂一盏青金色小灯，散发柔和青色光晕。
- 一只手托在下巴旁（安静的思考姿态），另一只手自然放松。
- 她身后有极细的声呐同心涟漪和几颗小气泡环绕轮廓。

配色严格：发色 #070d1d、袍阴影 #0f2b3f、袍高光 #f4f9fc、发光线 #5fe3ff、
点缀 #7fffd4、灯金属 #e9dfb8。
背景完全透明，不要地面，除 6-10 颗小气泡外不要其他背景元素。
干净利落的矢量造型，内发光柔和，不要照片质感，不要文字。
绝对不要画眼睛或嘴巴。
```

---

## 4. 左上装饰 `ribbon`（363×340，透明，锚点在左上）

**Prompt (EN):**

```
A flowing bioluminescent kelp ribbon ornament for the top-left corner of a dark UI, 
transparent background, 363x340.
Anchor point at the TOP-LEFT: a small pearl-gold knot sits at the top-left corner, 
and a long translucent sea-silk ribbon flows diagonally toward the bottom-right, 
ending in thin strands that dissolve into glowing plankton dots.
Palette: deep teal ribbon #0f3b52 with a luminous cyan edge #5fe3ff, 
a mint inner stripe #7fffd4, tiny pearl-gold accent beads #e9dfb8, and 3-4 small violet 
plankton sparkles #a78bff.
Flat vector, soft outer glow, no text, no frame.
```

**中文：**

```
为暗色 UI 左上角设计的飘动生物荧光海藻丝带装饰，透明背景，363×340。
锚点在左上角：左上角一朵小小的珍珠米金色绳结，一条半透明的海丝绸带向右下方斜向飘落，
末端散成几缕细丝并化为发光浮游光点。
配色：深青丝带 #0f3b52，边缘青色流光 #5fe3ff，内部薄荷细条 #7fffd4，
几颗珍珠米金小珠 #e9dfb8，3-4 个紫色发光光点 #a78bff。
扁平矢量，柔和外发光，无文字，无边框。
```

---

## 5. 右上挂坠 `pendant`（304×360，透明，锚点在顶边正中）

**Prompt (EN):**

```
A hanging deep-sea amulet ornament for the top-right corner of a dark UI, 
transparent background, 304x360.
A thin pearl-gold cord descends from the EXACT TOP-CENTER of the canvas, 
tied to an ornate amulet: an abyss-black teardrop shell with pearl-white ribbed edges, 
a small cyan glowing pearl at its heart, two small kelp-tendrils and a tiny jellyfish 
suspended below it on delicate chains, with 3 small violet bioluminescent beads.
The amulet is centered horizontally; the cord must leave a clear gap at the very top 
so the piece can sway from its top-center pivot.
Palette: #070d1d shell body, #f4f9fc pearl, #5fe3ff glow, #a78bff beads, #e9dfb8 cord/metal.
Flat vector, soft bloom, no text, no border.
```

**中文：**

```
为暗色 UI 右上角设计的深海挂饰，透明背景，304×360。
一条细珍珠米金吊线从画布顶边正中央垂直垂下，连接一枚华丽的护符：
深渊黑色水滴贝母外框、珍珠白肋纹边、中心一颗青色发光宝珠；
下方用细链垂着两缕小海带和一只迷你水母，另点缀 3 颗紫色发光小珠。
护符水平居中；**顶部必须留出空间让画面能绕顶边中点摆动**。
配色：#070d1d 壳体、#f4f9fc 珍珠、#5fe3ff 青光、#a78bff 紫珠、#e9dfb8 金属。
扁平矢量，柔和光晕，无文字，无边框。
```

---

## 6. 左中悬浮 `hourglass`（220×320，透明）

星轨皮肤用沙漏代表"时间/额度消耗"，深海版可以保留"沙漏"的隐喻，改成**被气泡托举的沉船计时器**：

**Prompt (EN):**

```
A floating sunken hourglass relic for the left-middle of a dark UI, transparent background, 220x320.
Design: an antique brass hourglass with pearl-gold caps and a dark-navy wooden frame, 
the upper bulb filled with glowing cyan sand, the lower bulb with glowing violet sand, 
grains falling in a thin luminous thread; two thin kelp strands wrap around the frame; 
a tiny jellyfish floats at the top of the hourglass, its tentacles curling toward the glass; 
a ring of tiny bubbles and one small fish skeleton motif on the base cap; 
a faint pearl-white glow around the rim.
Palette: #070d1d frame, #e9dfb8 brass, #5fe3ff cyan sand, #a78bff violet sand, #7fffd4 glow.
Perfectly symmetric, centered, plenty of transparent margin, flat vector, soft bloom, no text.
```

**中文：**

```
为暗色 UI 左中部设计的漂浮沉船沙漏，透明背景，220×320。
造型：复古黄铜沙漏，珍珠米金顶盖、近黑藏青木框；上半球是青色发光细沙，
下半球是紫色发光细沙，中间一条细亮的光线沙流；两缕海带缠绕框架；
沙漏顶端浮着一只迷你水母，触须向玻璃盘旋；底座上有气泡环和一尾小鱼骨压纹；
边缘有淡淡的珍珠白光晕。
配色：#070d1d 框体、#e9dfb8 黄铜、#5fe3ff 青沙、#a78bff 紫沙、#7fffd4 光晕。
完全左右对称、居中，四周留足透明边，扁平矢量，柔和光晕，无文字。
```

---

## 7. 左下"睡眠生物" `cat`（313×340，透明，底部对齐）

星轨里是睡在月牙上的黑猫。深海版换成 **睡在贝壳里的发光小鲸**（或灯笼鱼宝宝）：

**Prompt (EN):**

```
A cute sleeping baby whale curled inside a giant luminous scallop shell, for the bottom-left 
of a dark UI, transparent background, 313x340.
The whale is deep-navy with a soft mint belly patch, tiny closed-eye arc, one small fin 
resting on its side, a blue whale tail sticking out; the scallop shell is pearl-white with 
ribbed arcs and a subtle cyan inner glow, sitting on a nest of small glowing plankton.
A small string of pearls hangs below the shell with a tiny jellyfish charm.
Subject fills the canvas, base aligned to the BOTTOM edge (nothing important near the bottom 
edge except the base), centered horizontally.
Palette: #070d1d whale, #0f2b3f whale shading, #f4f9fc shell, #5fe3ff glow, #e9dfb8 pearls.
Flat vector, cute but restrained (NOT chibi, NOT anime cute style — same clean graphic 
illustration style as the rest of the set), soft bloom, no text.
```

**中文：**

```
在巨大发光扇贝里蜷缩睡觉的小鲸鱼，供暗色 UI 左下角使用，透明背景，313×340。
小鲸鱼深藏青色、腹部一块柔和的薄荷色，短短一条闭眼弧线，一只小鳍搭在身侧，
尾巴露在贝壳外面；贝壳珍珠白带肋纹弧线、内有淡淡青光，坐在一小堆发光浮游生物上。
贝壳下方垂一串珍珠，挂一只迷你水母吊坠。
主体占满画布，底部对齐画布底边，水平居中。
配色：#070d1d 鲸身、#0f2b3f 鲸阴影、#f4f9fc 贝壳、#5fe3ff 光、#e9dfb8 珍珠。
扁平矢量，可爱但克制（不要 Q 版、不要日系萌系，与整套保持同一图形插画风），
柔和光晕，无文字。
```

---

## 8. 左下"灯光" `lantern`（174×280，透明，底部对齐）

**Prompt (EN):**

```
A deep-sea anglerfish lantern on a stand, for the bottom-left of a dark UI next to a sleeping 
whale, transparent background, 174x280.
Design: an ornate black-navy metal lantern frame shaped like a fish's head with an 
anglerfish lure hanging above it; inside the lantern, a pearlescent jellyfish floats 
emitting warm cyan-mint light; the metal frame has pearl-gold rivets and a small 
six-point star motif at the base; two tiny kelp leaves at the feet.
The glow inside is the brightest part of the image, blooming outward in mint 
#7fffd4 and cyan #5fe3ff.
Subject fills the canvas, base aligned to the BOTTOM edge, centered.
Palette: #070d1d metal, #e9dfb8 rivets, #f4f9fc jellyfish, #7fffd4/#5fe3ff light.
Flat vector, soft bloom, no text.
```

**中文：**

```
立在支架上的深海鮟鱇灯，放在暗色 UI 左下角睡着小鲸旁边，透明背景，174×280。
造型：华丽的近黑藏青金属灯框，外形像鱼头，顶上一根鮟鱇鱼额灯垂下来；
灯罩内部漂浮一只珠光水母，散发青薄荷色的暖光；金属框上有珍珠米金铆钉，
底座一枚六角星纹；脚边两片小海带叶。
灯内的光是全图最亮处，向外晕出薄荷 #7fffd4 与青色 #5fe3ff 辉光。
主体占满画布，底部对齐画布底边，水平居中。
配色：#070d1d 金属、#e9dfb8 铆钉、#f4f9fc 水母、#7fffd4/#5fe3ff 光。
扁平矢量，柔和光晕，无文字。
```

---

## 9. 可选补充装饰（后续做程序化特效时可能用得上）

这些星轨皮肤里是代码画的（SVG 星盘、太阳系轨道、流星、散景圆），深海版对应也用代码画，**不需要 GPT 资源**，但如果想更精致也可以生成：

| 可选 asset | 目标尺寸 | 说明 / 替代关系 |
|---|---|---|
| `jellyfish` | 240×240 | 立绘光环里旋转的水母环，替代星轨的星盘天文图 |
| `bubbles` | 512×512 平铺 | 可平铺的气泡纹理，替代星尘 canvas（其实代码生成更轻） |
| `sonar` | 512×512 | 只有同心弧线的发光声呐环（透明底） |
| `plankton` | 512×512 | 可平铺极淡光点纹理（也建议代码生成） |

**`sonar` Prompt (EN):**

```
A glowing sonar ripple ring motif, transparent background, 512x512.
Concentric thin arcs and a few radial tick marks like a whale's echolocation pulse, 
in cyan #5fe3ff and violet #a78bff with soft bloom, drawn centered., 
flat vector, no text, no background.
```

**中文：**

```
发光的声呐涟漪环图形，透明背景，512×512。
中心对称的细同心弧线加少量放射状刻度，像鲸鱼回声定位的脉冲，
青色 #5fe3ff 与紫色 #a78bff，带柔和光晕，扁平矢量，无文字，无背景。
```

---

## 10. 生成顺序建议

1. **先出 `backdrop` + `hero`** —— 这两张决定整体气质，先确认风格，再批量生成六个小件。
2. 每个小件单独生成（不要做成一张九宫格）。
3. 生成后把 PNG 按 `assets/<key>.png` 命名（星轨皮肤的安装器会自动寻找同名 PNG，并用 Pillow 无损转成 WebP 并改写 `manifest.json` 宽高）。
4. 尺寸不必精确，安装脚本会自动把高度超过 360 的装饰件缩小，`hero` 放宽到 900 高。
5. 如果 GPT 出图带底色，去背时注意保留光晕边缘的柔边（不要用"锐利抠图"，否则光晕会被切掉）。

---

## 11. 调色板速查

| 名称 | Hex | 用途 |
|---|---|---|
| 深渊藏青 | `#070d1d` | 底色 / 深色主体 |
| 深海墨绿 | `#0b2238` | 水层中间调 |
| 深青 | `#0f3b52` | 丝带 / 阴影 |
| 青色微光 | `#5fe3ff` | 主发光色 |
| 水母薄荷 | `#7fffd4` | 副发光色 |
| 生物荧光紫 | `#a78bff` | 点缀色 |
| 水母粉 | `#ff9ecf` | 极少量点缀（腮红、小珠） |
| 珍珠米金 | `#e9dfb8` | 金属边 / 珍珠（少量） |
| 珍珠白 | `#f4f9fc` | 高光 / 贝壳 / 袍 |