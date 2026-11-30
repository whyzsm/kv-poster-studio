# KV 海报与 Banner 工坊（kv-poster-studio）

面向 Agent 的用户级技能。把零散的营销诉求，通过「确认类型与要素 → 选风格模板 → 类型适配组装 → 出图 / 生成活动页」四步固定流程，编排成结构完整、经过清洗校验的提示词与成品交付物。

**核心正交原则**：**产物类型**与**视觉风格模板**完全解耦——任意模板都能生成任意类型。换类型不换风格，换风格不换流程。

## 能力一览

| 能力 | 说明 |
|---|---|
| 14 套风格模板 | 原有 1–13（国潮三段式、年画剪纸、科技银蓝、水墨留白、潮玩盲盒、集市灯会、金箔拍立得、C4D 微缩、木刻版画、波普孟菲斯、街机抽奖、鱼眼轨道、领券会场）+ 新增第 14 套 S 型动势潮流插画 |
| 4 种产物类型（正交） | 竖版 KV、横版 Banner、活动页长图、Hero Banner + 单文件 HTML 活动页 |
| 5 种构图架构 | `layout_type` 分类，决定模板的构图约束与护栏 |
| 氛围词解耦 | `{氛围词}` 独立插槽，模板专属默认 + 7 档预设，显式值可覆盖 |
| 强校验清洗 | 四字符校验、双行格式化、附件指代消解、空 Logo 留白、防污染 + 负向词 |
| 动态跳过 | 模板 11 跳过吉祥物；横版类型跳过四字符短词与前景容器 |
| 单一数据源 | `references/templates.json` 为注册表，Python / TypeScript / Markdown 共用 |

## 四种产物类型

| 产物类型 (`deliverable_type`) | 默认画幅 | 出图尺寸 | 说明 |
|---|---|---|---|
| `kv_poster`（竖版 KV 海报） | `9:16` | `1024x1536` | 主视觉海报，直接沿用所选模板的竖版构图 |
| `banner`（横版营销 Banner） | `16:9` / `21:9` / `3:1` | `1536x1024` | 保留模板配色材质，自动重构为横版安全区（左文右图 / 右文左图 / 居中压字） |
| `banner_page_img`（活动页长图） | `9:16` | `1024x1536` | 顶部 30% 运营头图 + 中部 50% 活动模块 + 底部 20% 规则与 CTA |
| `banner_page_html`（Banner + HTML） | `16:9`（头图） | `1536x1024` | 先出横向 Hero Banner，再生成可运行单文件 HTML5 活动页（`output/index.html`） |

竖版类型固定 9:16、横版类型仅接受 16:9 / 21:9 / 3:1；显式传入不匹配的 `--ratio` 会被自动纠正并告警，避免元数据与画面文案矛盾。

## 四步流程

```
STATE_1 类型确认与要素补全 → STATE_2 风格模板选择 (1-14 全通用) → STATE_3 类型适配组装与清洗 → STATE_4 生图与交付
```

严格按顺序，禁止跳步。只向用户索要两项必填字段（主标题、核心场景与主角插画），其余按类型智能补全。校验有警告必须回 STATE_1 修正；出图前必须告知积分消耗（单张约 5–10 积分）并取得同意。

## 目录结构

```
kv-poster-studio/
├── SKILL.md                      # 技能定义、四状态机、产物类型约束
├── references/
│   ├── templates.json            # 注册表单一数据源（14 套 / 5 layout / 4 产物类型 / 氛围词预设）
│   ├── templates.md              # 模板正文与场景速查表
│   ├── style-reference.md        # 参考海报的真实风格规格
│   ├── typography-spec.md        # 艺术字排版规则（规则 6）
│   └── example-trace.md          # 基准端到端示例
├── scripts/
│   ├── compose_prompt.py         # 正交组合器：校验 + 清洗 + 类型适配 + guardrail 注入
│   └── templates.ts              # TypeScript 注册表封装，供前端 / Node 消费
└── （参考素材由用户按需提供，不随包分发）
```

## 快速开始

### 在 Agent 中

把本仓库放到所用 Agent 的技能目录（例如 `skills/kv-poster-studio`）。说「用 KV 海报工坊做一张 XX 海报」「做一个横版 Banner」或「生成 XX 活动页」即可触发。Agent 会先确认产物类型，再抛出风格模板选项、展示完整提示词，确认后才出图。

### 命令行拼装提示词

最小必填（其余字段由注册表默认值补全）：

```bash
python3 scripts/compose_prompt.py \
  --elements elements.json \
  --template 1
```

`elements.json`：

```json
{
  "主标题": "618 狂欢购",
  "核心场景与主角插画": "蜿蜒的动感浪潮与潮酷冲浪人物",
  "角标词": "2026",
  "双行副标题": "好礼相送 / 惊喜不断",
  "CTA按钮文案": "立即抢购",
  "活动页核心模块": "满减券包、阶梯抽奖、活动规则",
  "品牌Logo与Slogan": "无"
}
```

同一套风格跨类型输出（正交能力演示）：

```bash
# 模板 1 → 竖版 KV（默认）
python3 scripts/compose_prompt.py --elements elements.json --template 1

# 同一模板 1 → 横版 Banner
python3 scripts/compose_prompt.py --elements elements.json --template 1 --deliverable banner --ratio 16:9

# 模板 8 → 活动页长图
python3 scripts/compose_prompt.py --elements elements.json --template 8 --deliverable banner_page_img

# 模板 14 → Hero Banner + HTML 联动的头图
python3 scripts/compose_prompt.py --elements elements.json --template 14 --deliverable banner_page_html --ratio 16:9
```

辅助命令：

```bash
python3 scripts/compose_prompt.py --list                              # 列出 14 套风格模板
python3 scripts/compose_prompt.py --list --layout dynamic_wave_banner # 按构图架构过滤
python3 scripts/compose_prompt.py --show-config                       # 查看注册表配置
```

## 模板清单

全部 14 套均可用于任意产物类型。

| # | 模板 | style_id | layout_type |
|---|---|---|---|
| 1 | 国潮三段式（默认推荐） | `style_guochao_grain` | `three_tier_plaque` |
| 2 | 年画剪纸民俗 | `style_papercut_newyear` | `three_tier_plaque` |
| 3 | 科技未来银蓝 | `style_tech_silverblue` | `three_tier_plaque` |
| 4 | 水墨留白诗意 | `style_ink_zen` | `three_tier_plaque` |
| 5 | 潮玩盲盒 3D | `style_blindbox_3d` | `three_tier_plaque` |
| 6 | 热闹集市灯会 | `style_night_fair` | `three_tier_plaque` |
| 7 | 金箔拍立得相框风 | `style_chunyun_photoframe` | `three_tier_plaque` |
| 8 | C4D 电商微缩舞台 | `style_c4d_miniature` | `three_tier_plaque` |
| 9 | 复古木刻丝网版画 | `style_vintage_screenprint` | `three_tier_plaque` |
| 10 | 波普孟菲斯高能 | `style_pop_memphis` | `three_tier_plaque` |
| 11 | 3D 互动抽奖机街机风 | `style_arcade_luckydraw` | `arcade_centerpiece` |
| 12 | 3D 鱼眼奇幻轨道 / 未来漫游风 | `style_fisheye_track_3d` | `fisheye_dynamic_track` |
| 13 | 电商领券会场 / 福利中心风 | `style_coupon_promo_ui` | `coupon_feed_banner` |
| 14 | S 型动势潮流插画 | `style_pop_vector_wave_banner` | `dynamic_wave_banner` |

### layout_type 架构

| layout_type | 模板 | 构图 |
|---|---|---|
| `three_tier_plaque` | 1–10 | 顶部牌匾/头图 + 中部视窗 + 底部前景容器 |
| `arcade_centerpiece` | 11 | 街机中心式构图；**严禁吉祥物与人物**，跳过吉祥物采集 |
| `fisheye_dynamic_track` | 12 | 广角鱼眼俯视 + 强透视纵深 + 微缩建筑群 + 冲屏轨道载具 |
| `coupon_feed_banner` | 13 | 30% 运营头图 + 70% 神券卡片流；色彩解耦，优惠券随主色调自适应 |
| `dynamic_wave_banner` | 14 | 高饱和扁平矢量 + S 型流体浪潮动势 + 簇拥穿插卡通大字 + 细腻颗粒噪点 |

## 氛围词

优先级：**显式值 > 预设 > 模板专属默认 > 全局默认**。可用 `elements.json` 的 `vibe_particles`（或 `氛围词`）键覆盖，或用 `--vibe-preset` 选预设。

| 模板 | 专属默认 |
|---|---|
| 11 | 飞舞彩带、闪烁金色星光、悬浮金币与红包 |
| 12 | 明快蓝天白云、蓝白流光数据轨道、全息科技浮窗、速度线与悬浮飞行器 |
| 13 | 红金活力渐变光效、悬浮金币、飞舞礼券碎片、微缩礼包与闪烁星点 |
| 14 | 极度平滑的矢量流体飞溅、动感波浪、蓬松云朵、动态速度线与闪烁星点 |

预设共 7 档：`节庆默认`、`冬日新年`、`电玩高能`、`春节大促`、`赛博夜经济`、`festive_red`（红金促销）、`fresh_travel`（蓝绿清新）。

## 关于参考素材

参考素材不随包分发。用户给出具体图片路径时作为 `image1` / `image2` 传入 Agent。

用「附件 N」指代时必须先确认它指向哪张图、用途是什么，并消解为具象视觉描述；**禁止把「附件 N」原样写进提示词**（脚本会对此告警）。品牌 Logo 填「无 / 不需要」时走标准留白规则，不生成任何 Logo 或水印。

## 已知限制

- 小尺寸圆徽/印章内的汉字渲染不稳定：4 字短词可能被画成 6 字（如「一路顺风」→「一 路 顺 路 顺 风」），负向提示词无法完全杜绝。关键短词建议放大字号区，或后期用设计工具叠加文字。
- 生图平台输出右下角会带「AI生成」水印，非提示词可控。
- `banner_page_html` 的 HTML 活动页功能交互（领券状态、规则弹窗、吸底 CTA 等）需按所选模板配色与氛围词在生成后落地，脚本只负责提示词编排，不直接产出 HTML 文件。

## 版本

技能版本 `3.0.0`；注册表 `registry_version`: `3.0.0`（14 套风格模板 / 4 种产物类型 / 5 种 layout_type / 7 档氛围词预设）。
