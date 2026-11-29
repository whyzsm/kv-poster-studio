# KV 海报工坊（kv-poster-studio）

WorkBuddy 用户级技能。把零散的海报要素，通过「确认要素 → 选模板 → 组合提示词 → 出图」四步固定流程，编排成一条结构完整、经过清洗校验、可直接投喂图像模型的竖版海报提示词，并在用户确认后生成图片。换主题不换流程。

## 能力一览

| 能力 | 说明 |
|---|---|
| 13 套模板 | 国潮三段式、年画剪纸、科技银蓝、水墨留白、潮玩盲盒、集市灯会、平安春运相框、C4D 微缩舞台、木刻版画、波普孟菲斯、街机抽奖、鱼眼轨道、领券会场 |
| 4 种构图架构 | `layout_type` 分类，决定采集字段与交互差异 |
| 氛围词解耦 | `{氛围词}` 独立插槽，模板专属默认 + 7 档预设，显式值可覆盖 |
| 强校验清洗 | 四字符校验、双行格式化、附件指代消解、空 Logo 留白、防污染 + 负向词 |
| 动态插槽 | 模板 11 自动跳过吉祥物采集；其余模板照常采集 |
| 三端单一数据源 | `references/templates.json` 为注册表，Python / TypeScript / Markdown 共用 |
| 素材库 | 人物与吉祥物形象 26 张、Logo 8 张、快递车 1 张，共 35 张 |

## 四步流程

```
STATE_1 要素收集与补全 → STATE_2 风格选择 → STATE_3 提示词组装与预览 → STATE_4 生图执行
```

严格按顺序，禁止跳步。校验有警告必须回 STATE_1 修正；出图前必须告知积分消耗（单张约 5–10 积分）并取得同意。

## 目录结构

```
kv-poster-studio/
├── SKILL.md                      # 技能定义、状态机、Hard Rules
├── references/
│   ├── templates.json            # 注册表单一数据源（13 套 / layout_type / 氛围词预设）
│   ├── templates.md              # 13 套模板正文与场景速查表
│   ├── style-reference.md        # 「平安春运」参考海报的真实风格规格
│   └── example-trace.md          # 3 个端到端示例（模板 1 / 7 / 11）
├── scripts/
│   ├── compose_prompt.py         # 组合器：校验 + 5 条清洗 + guardrail 注入
│   └── templates.ts              # TypeScript 注册表封装，供前端/Node 消费
└── assets/                       # 素材库，含三个子目录：角色形象 / Logo / 车辆
```

素材子目录的具体名称以仓库 `assets/` 实际结构为准。

## 快速开始

### 在 WorkBuddy 中

把本仓库放到 `~/.workbuddy/skills/kv-poster-studio`，说「用 KV 海报工坊做一张 XX 海报」即可触发。Agent 会逐步回显要素、抛出模板选项、展示完整提示词，确认后才出图。

### 命令行拼装提示词

```bash
python3 scripts/compose_prompt.py \
  --elements elements.json \
  --template 13 \
  --vibe-preset fresh_travel
```

`elements.json`：

```json
{
  "主标题": "新年返乡寄",
  "角标词": "2026",
  "双行副标题": "领券寄年货 / 返乡更划算",
  "四位数字或短词": "限时好礼",
  "核心场景与主角插画": "品牌快递车与城市地标微缩模型",
  "前景容器": "敞口品牌快递盒",
  "主题元素与吉祥物": "橙黄色方块吉祥物手持优惠券",
  "品牌Logo与Slogan": "无"
}
```

辅助命令：

```bash
python3 scripts/compose_prompt.py --list                          # 列出模板（带 layout_type）
python3 scripts/compose_prompt.py --list --layout coupon_feed_banner  # 按架构过滤
python3 scripts/compose_prompt.py --show-config                   # 查看注册表配置
```

## 模板清单

| # | 模板 | style_id | layout_type |
|---|---|---|---|
| 1 | 国潮三段式（默认推荐） | `style_guochao_grain` | `three_tier_plaque` |
| 2 | 年画剪纸民俗 | `style_papercut_newyear` | `three_tier_plaque` |
| 3 | 科技未来银蓝 | `style_tech_silverblue` | `three_tier_plaque` |
| 4 | 水墨留白诗意 | `style_ink_zen` | `three_tier_plaque` |
| 5 | 潮玩盲盒 3D | `style_blindbox_3d` | `three_tier_plaque` |
| 6 | 热闹集市灯会 | `style_night_fair` | `three_tier_plaque` |
| 7 | 平安春运相框风（严格还原参考图） | `style_chunyun_photoframe` | `three_tier_plaque` |
| 8 | C4D 电商微缩舞台 | `style_c4d_miniature` | `three_tier_plaque` |
| 9 | 复古木刻丝网版画 | `style_vintage_screenprint` | `three_tier_plaque` |
| 10 | 波普孟菲斯高能 | `style_pop_memphis` | `three_tier_plaque` |
| 11 | 3D 互动抽奖机街机风 | `style_arcade_luckydraw` | `arcade_centerpiece` |
| 12 | 3D 鱼眼奇幻轨道 / 未来漫游风 | `style_fisheye_track_3d` | `fisheye_dynamic_track` |
| 13 | 电商领券会场 / 福利中心风 | `style_coupon_promo_ui` | `coupon_feed_banner` |

### layout_type 架构

| layout_type | 模板 | 构图 |
|---|---|---|
| `three_tier_plaque` | 1–10 | 顶部牌匾/头图 + 中部视窗 + 底部前景容器 |
| `arcade_centerpiece` | 11 | 20% 悬浮头图 + 60% 九宫格街机 + 20% 底座出奖口；**严禁吉祥物与人物**，跳过吉祥物采集 |
| `fisheye_dynamic_track` | 12 | 顶部悬浮标题 + 中景微缩建筑群 + 前景鱼眼冲屏轨道载具 |
| `coupon_feed_banner` | 13 | 30% 运营头图 + 70% 神券卡片流；色彩解耦，优惠券随主色调自适应 |

## 氛围词

优先级：**显式值 > 预设 > 模板专属默认 > 全局默认**。可用 `elements.json` 的 `vibe_particles`（或 `氛围词`）键覆盖，或用 `--vibe-preset` 选预设。

| 模板 | 专属默认 |
|---|---|
| 11 | 飞舞彩带、闪烁金色星光、悬浮金币与红包 |
| 12 | 明快蓝天白云、蓝白流光数据轨道、全息科技浮窗、速度线与悬浮飞行器 |
| 13 | 红金活力渐变光效、悬浮金币、飞舞礼券碎片、微缩礼包与闪烁星点 |

预设共 7 档：`节庆默认`、`冬日新年`、`电玩高能`、`春节大促`、`赛博夜经济`、`festive_red`（红金促销）、`fresh_travel`（蓝绿清新）。

## 素材库

| 类别 | 内容 | 用途 |
|---|---|---|
| 角色形象素材 | 26 张，含 3D 角色、方块吉祥物多版本、人物多视角与秋季工服版等 | 前景容器取快递盒、吉祥物取角色形象；不出现原图人物 |
| Logo 素材 | 8 张品牌 Logo 变体 | 需要展示 Logo 时按规范选版本；字段为「无」时不引用 |
| 车辆素材 | 1 张品牌快递车实景图 | 「核心场景与主角插画」参考 |

用「附件 N」指代时禁止原样写进提示词，必须先确认指向哪张素材、消解为具象视觉描述。

## 已知限制

- 小尺寸圆徽/印章内的汉字渲染不稳定：4 字短词可能被画成 6 字（如「一路顺风」→「一 路 顺 路 顺 风」），负向提示词无法完全杜绝。关键短词建议放大字号区，或后期用设计工具叠加文字。
- 生图平台输出右下角会带「AI生成 / WORKBUDDY」水印，非提示词可控。

## 版本

注册表 `registry_version`: `2.4.0`（13 套模板 / 4 种 layout_type / 7 档氛围词预设）。
