# 艺术字排版与结构迁移规范（Typography & Structure Transfer Spec）

本规范定义 `kv-poster-studio` 在进行结构迁移（Structure & Style Reference）与中/英双语提示词编排时的几何字数约束与参数标准。

## 一、 容器与字数几何映射规则

在传统牌匾与圆徽类构图（如模板 01 国潮三段式）中，文字字数必须与图形容器数量严格对齐，以防止文字挤压变形或圆徽数量错乱：

| 插槽字段 | 推荐长度 | 容器映射关系 | 超长/不等长降级策略 |
| :--- | :--- | :--- | :--- |
| `{角标词}` | **3 ~ 4 字符** | 左上角祥云/胶囊标签（如 `2026`、`新年快乐`） | 超过 4 字时提示精简，避免标签过宽遮挡主体 |
| `{主标题}`（圆徽模式） | **严格 3 个汉字** | 顶部牌匾 **3 枚金边圆徽**（一字一徽） | 若非 3 字，预警并自动将提示词切换为「牌匾横幅整体排布」或建议精简为 3 字 |
| `{双行副标题}` | **每行 4 ~ 6 字** | 中部 `上行 / 下行` 对仗排布 | 自动格式化为 `上行 / 下行` 双行结构 |
| `{四位数字或短词}` | **严格 4 字符** | 底部 **4 枚白边红底圆徽**（如 `一路顺风`、`2026`） | 严格校验 4 字符，不一致时退回 `STATE_1` 修正 |

## 二、 双语结构隔离前缀（防原图残留）

- **中文结构迁移前缀（适配即梦、可灵、通义万相）**：
  > `严格参考上传海报的视觉风格、配色与构图结构，但完全替换为全新主题与内容，禁止出现原图中的残留人物、文字或主体元素。`
- **英文高精迁移前缀（适配 Flux、Midjourney、GPT-Image）**：
  > `Transfer ONLY the layout structure, color palette, texture, and illustration style from the reference image. Completely replace all subjects and text with the custom theme below; do NOT copy any original characters, koi fish, or text:`

## 三、 参考图生图参数控制标准

1. **参考模式选择**：在外部生图工具（即梦 / Midjourney / Flux）中，务必选择 **「参考风格 / 构图（Style & Structure Reference）」**，切勿使用高重绘幅度的「图生图重绘（Img2Img）」。
2. **垫图权重建议**：若工具仅提供单一参考权重滑块，建议设置为 **`0.45 ~ 0.55`**（权重过高会导致原图文字、人物或主体元素残留）。内置 ImageGen 工具默认使用 `input_fidelity: "low"`。
3. **画幅比例**：竖版海报默认输出 `--ar 9:16` 或 `--ar 9:19`（移动端全屏 KV）。
