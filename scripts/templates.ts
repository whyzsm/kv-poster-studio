/**
 * 海报模板注册表（TypeScript）
 * 数据来源：references/templates.json（单一数据源，本文件提供类型安全封装与 Node 端加载）。
 * 与 compose_prompt.py 共用同一份 registry_version / layout_type / 氛围词预设。
 */

export type LayoutType =
  | "three_tier_plaque"
  | "arcade_centerpiece"
  | "fisheye_dynamic_track"
  | "coupon_feed_banner";

export interface TemplateMeta {
  id: number;
  style_id: string;
  name: string;
  layout_type: LayoutType;
  category?: string;
  summary: string;
  applicable_scenarios?: string[];
  visual_keywords?: string[];
  skip_slots?: string[];
  hard_constraints?: string[];
  template_body: string;
  prompt_en?: string;
  typography_constraints?: {
    title_circle_count?: number;
    badge_length_range?: [number, number];
    stamp_length?: number;
    reference_weight_range?: [number, number];
  };
}

export interface Registry {
  registry_version: string;
  default_aspect_ratio: string;
  default_image_size: string;
  layout_types: Record<LayoutType, { description: string; templates: number[] }>;
  guardrail: string;
  guardrail_by_layout?: Record<string, string>;
  global_negative_prompt: string;
  blank_footer_clause: string;
  default_slots: Record<string, string>;
  template_vibe_defaults?: Record<string, string>;
  vibe_particle_presets: Record<string, string>;
  templates: TemplateMeta[];
}

/** 从 JSON 注册表加载（Node 端需 fs，浏览器端可直接 import JSON） */
export function loadRegistry(json: Registry | string): Registry {
  return typeof json === "string" ? (JSON.parse(json) as Registry) : json;
}

/** 按编号取模板 */
export function getTemplate(registry: Registry, id: number): TemplateMeta | undefined {
  return registry.templates.find((t) => t.id === id);
}

/** 按 layout_type 过滤模板（arcade_centerpiece=11 / fisheye_dynamic_track=12 / coupon_feed_banner=13） */
export function getTemplatesByLayout(registry: Registry, layout: LayoutType): TemplateMeta[] {
  return registry.templates.filter((t) => t.layout_type === layout);
}

/** 模板 11 强约束：采集交互需跳过的插槽 */
export function getSkippedSlots(template: TemplateMeta): string[] {
  return template.skip_slots ?? [];
}

/** 氛围词解析：显式值 > 预设 > 模板专属默认 > 全局默认值 */
export function resolveVibeParticles(
  registry: Registry,
  explicit?: string,
  presetName?: string,
  templateId?: number,
): string {
  if (explicit?.trim()) return explicit.trim();
  if (presetName && registry.vibe_particle_presets[presetName]) {
    return registry.vibe_particle_presets[presetName];
  }
  if (templateId && registry.template_vibe_defaults?.[String(templateId)]) {
    return registry.template_vibe_defaults[String(templateId)];
  }
  return registry.default_slots.vibe_particles;
}

/** 拼装提示词（与 Python 版 compose_prompt.py 等价的 TS 实现） */
export function composePrompt(
  registry: Registry,
  template: TemplateMeta,
  slots: Record<string, string>,
): string {
  const missing = REQUIRED_SLOTS.filter(
    (key) => !template.skip_slots?.includes(key) && !slots[key]?.trim(),
  );
  if (missing.length) {
    throw new Error(`缺少必填插槽：${missing.join("、")}`);
  }

  const values: Record<string, string> = { ...slots };
  // 用户层非必填字段缺省：与 Python 版一致，从注册表 default_slots 确定性兜底
  const defaults = registry.default_slots ?? {};
  for (const key of SOFT_SLOTS) {
    if (!values[key]?.trim()) {
      const fallback = (defaults[key] ?? "").replace("{year}", String(new Date().getFullYear()));
      if (fallback) values[key] = fallback;
    }
  }
  values["vibe_particles"] = resolveVibeParticles(
    registry,
    slots["vibe_particles"] || slots["氛围词"],
    undefined,
    template.id,
  );
  values["氛围词"] = values["vibe_particles"];
  values["品牌Logo与Slogan逻辑槽"] = isBlankFooter(values["品牌Logo与Slogan"])
    ? registry.blank_footer_clause
    : `左下角清晰印有“${values["品牌Logo与Slogan"]}”`;

  let prompt = template.template_body;
  for (const [key, value] of Object.entries(values)) {
    prompt = prompt.replaceAll(`{${key}}`, value);
  }

  if (!prompt.slice(0, 120).includes("严格参考")) {
    const guardrail = registry.guardrail_by_layout?.[template.layout_type] ?? registry.guardrail;
    prompt = `${guardrail}\n\n${prompt}`;
  }
  return `${prompt.trimEnd()}\n\n【负向约束】画面中不出现：${registry.global_negative_prompt}`;
}

/** 用户层必填仅两项（与 compose_prompt.py 的 REQUIRED_FIELDS 保持一致） */
const REQUIRED_SLOTS = ["主标题", "核心场景与主角插画"];
/** 缺省时由注册表 default_slots 确定性兜底 */
const SOFT_SLOTS = [
  "角标词",
  "双行副标题",
  "四位数字或短词",
  "前景容器",
  "主题元素与吉祥物",
  "品牌Logo与Slogan",
];

function isBlankFooter(value?: string): boolean {
  const v = (value ?? "").trim().toLowerCase();
  return (
    ["无", "不需要", "不展示", "null", "none", ""].includes(v) ||
    (value ?? "").startsWith("无，")
  );
}

export default { loadRegistry, getTemplate, getTemplatesByLayout, getSkippedSlots, resolveVibeParticles, composePrompt };
