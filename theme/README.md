# DeepSea · DeepSeek Harness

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
`dsh-theme-deepsea`。页面右上角 `✦ 深海主题` / `✧ 默认皮肤` 按钮切换皮肤（`ctx.theme` 令牌层 +
舞台），选择保存在 `localStorage`（`dsh-theme-deepsea/mode`），重载后保持。禁用插件时舞台、
样式、令牌层与按钮一并移除，不会残留。
