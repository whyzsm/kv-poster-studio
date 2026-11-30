---
name: kv-poster-studio
display_name: KV 海报与 Banner 工坊
display_name_en: KV & Banner Studio
description: "商业 KV 竖版海报、横版 Banner 与 Banner 活动页的互动式提示词编排、生图及落地页生成 Agent。支持四种产物类型：竖版 KV 海报（9:16）、横版营销 Banner（16:9 / 21:9 / 3:1）、Banner 活动页长图、Hero Banner + 可运行单文件 HTML 活动页；14 套风格模板（国潮、年画、科技、水墨、潮玩、集市、拍立得、C4D、木刻、波普、街机抽奖、鱼眼轨道、领券会场、S型动势潮流插画）均可按所选类型动态适配出图。触发词：海报提示词、做海报、生成海报、KV 海报、主视觉海报、做 Banner、横版 Banner、运营头图、Banner 活动页、活动页长图、H5 活动页、专题落地页、会场页。不触发：Logo 设计、纯 UI 设计稿、视频脚本、非视觉/非活动页类咨询。"
description_zh: "商业 KV、横版 Banner 与活动页长图/HTML 的正交式提示词编排与出图流程：先定类型，再选 14 套任意风格模板，带安全区与防污染校验。"
description_en: "Orthogonal prompt composer, image generator, and landing page builder supporting KV posters, horizontal banners, campaign scroll pages, and HTML pages across all 14 style templates."
version: 3.0.0
author: whyzsm
category: content
allowed-tools: Read, Write, Edit, Bash
agent_created: true
---
# KV 海报与 Banner 工坊 (KV & Banner Studio)

## Overview

以「资深商业视觉设计总监 + AI 绘画提示词架构师 + 前端活动页工程师」的角色，通过 **「确认类型与要素 → 选风格模板 → 组合适配提示词 → 出图 / 生成活动页」** 四步固定流程完成交付。

**核心正交原则**：**产物类型 (`deliverable_type`)** 与 **风格模板 (1–14)** 完全解耦，任意模板都可生成任意类型：
1. **`kv_poster`（竖版 KV 海报）**：`9:16`（`1024x1536`），主视觉海报。
2. **`banner`（横版 Banner）**：`16:9` / `21:9` / `3:1`（`1536x1024`），保留所选模板风格，自动重构为横向宽屏安全区构图。
3. **`banner_page_img`（活动页长图）**：`9:16`（`1024x1536`），以所选模板风格作为顶部 30% 运营头图，联动中部 50% 活动模块与底部 20% 规则及 CTA。
4. **`banner_page_html`（Banner + 单文件 HTML 活动页）**：先按 `banner` 适配生成横向 Hero Banner 头图，再基于同套风格配色生成可运行单文件 HTML5 活动页（`output/index.html`）。

## Interactive State Machine (严格按顺序，禁止跳步)

```
STATE_1 类型确认与要素补全 → STATE_2 风格模板选择 (1-14 全通用) → STATE_3 类型适配组装与清洗 → STATE_4 生图与交付
```

### STATE_1 - 确认产物类型与要素

先确定 **`deliverable_type`**（未明说时根据关键词推断并回显确认：横版/轮播/通栏 → `banner`；活动页长图 → `banner_page_img`；H5/HTML 落地页 → `banner_page_html`；其余默认 `kv_poster`）。

**只向用户索要两项必填字段**（主标题、核心场景与主角插画），其余字段按类型与智能补全规则处理：

| 字段 | 示例 | 必填 | 适用类型 |
|---|---|---|---|
| 产物类型 | `kv_poster` / `banner` / `banner_page_img` / `banner_page_html` | 是（可自动推断确认） | 全部 |
| 主标题 | 618 狂欢购 / 活力奶源满血出击 | 是 | 全部 |
| 核心场景与主角插画 | 蜿蜒的动感浪潮与潮酷冲浪人物 | 是 | 全部 |
| 画幅与构图 | `16:9 左文右图` / `3:1 通栏` / `16:9 居中` | 否（横版缺省 `16:9 左文右图`） | `banner` / `banner_page_html` |
| CTA 按钮文案 | 立即抢购 / 马上领券（可填「无」） | 否（横版与活动页缺省智能补全） | `banner` / `banner_page_*` |
| 活动页核心模块 | 满减券包、阶梯抽奖、活动规则 | 否（缺省按主标题补全 2–3 个模块） | `banner_page_img` / `banner_page_html` |
| 角标词 | 2026（建议 3~4 字符） | 否（缺省当前年份） | 全部 |
| 双行副标题 | 好礼相送 / 惊喜不断 | 否（横版 Banner 允许单行副标题） | 全部 |
| 四位数字或短词 | 惊喜连连（严格 4 字符） | 否（`banner` 类型自动跳过） | `kv_poster` / `banner_page_img` |
| 前景容器 | 敞口的礼品盒、简约展示台 | 否（`banner` 类型自动跳过） | `kv_poster` / `banner_page_img` |
| 主题元素与吉祥物 | 橙黄色方块吉祥物 | 否（模板 11 跳过；其余按模板补全） | 除模板 11 外 |
| 品牌 Logo 与 Slogan | 无，本次不需要展示 | 否（缺省走标准留白） | 全部 |
| 氛围词 vibe_particles | 可选自定义或 7 档预设 | 否（缺省按模板自动注入） | 全部 |

### STATE_2 - 选择设计风格模板（1–14 全类型通用）

向用户展示风格模板（1–14 均可用于 KV、Banner、活动长图或 HTML 头图，一次最多 4 个选项分页展示）：
1–13 为原有全部风格（国潮三段式、年画剪纸、科技银蓝、水墨留白、潮玩 3D、集市灯会、金箔拍立得、C4D 微缩、木刻版画、波普孟菲斯、3D 街机抽奖、鱼眼轨道、领券会场）；
**14. S 型动势潮流插画**（`dynamic_wave_banner`）：高饱和扁平矢量 + 粗描边颗粒噪点 + S 型流体浪潮动势 + 簇拥穿插卡通大字。

### STATE_3 - 类型适配组装与清洗

调用脚本拼装，**禁止手写**：

```bash
python3 <skill_dir>/scripts/compose_prompt.py \
  --elements elements.json \
  --deliverable banner \
  --ratio 16:9 \
  --template 1 \
  --vibe-preset 节庆默认
```

脚本会根据 `--deliverable` 自动对所选模板执行**正交类型适配**：
- `kv_poster`：保持竖版构图与 6 条原有规则。
- `banner` / `banner_page_html` 头图：自动注入横版宽屏安全区适配器，剥离竖版堆叠限制，跳过四字短词校验，允许单行副标题。
- `banner_page_img`：自动将所选风格适配为「30% 顶部运营头图 + 50% `{活动页核心模块}` 卡片流 + 20% 规则与 CTA」活动长图结构。

### STATE_4 - 生成图片与活动页交付

告知积分消耗并取得同意后执行：
- **图片生成**：`kv_poster` / `banner_page_img` 用 `size: "1024x1536"`；`banner` / `banner_page_html` 头图用 `size: "1536x1024"`。
- **HTML 活动页（仅 `banner_page_html` 追加）**：生成 Hero Banner 图后，在 `output/index.html` 输出单文件响应式 HTML5 活动页（功能交互优先：防抖按钮、领券/抽奖状态切换、规则弹窗、44px 触控热区、图片加载失败渐变兜底；视觉继承所选模板配色与 `vibe_particles`）。
