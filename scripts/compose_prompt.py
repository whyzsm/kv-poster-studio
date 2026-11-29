#!/usr/bin/env python3
"""海报提示词组合器：从 templates.json 注册表读取，插槽校验 + 清洗 + 防污染注入 + 拼装。

架构字段：
- layout_type: three_tier_plaque（1-10）/ arcade_centerpiece（11）/ fisheye_dynamic_track（12）/ coupon_feed_banner（13）
- 氛围词槽: {氛围词}（vibe_particles），模板 11/12/13 使用；优先级 显式值 > 预设 > 模板专属默认 > 全局默认
- 动态跳过插槽: 模板 11 跳过「主题元素与吉祥物」，强约束严禁吉祥物与人物

用法：
  python3 compose_prompt.py --list
  python3 compose_prompt.py --list --layout coupon_feed_banner
  python3 compose_prompt.py --elements elements.json --template 13
  python3 compose_prompt.py --elements elements.json --template 13 --vibe-preset fresh_travel
  python3 compose_prompt.py --show-config
"""

import argparse
import json
import re
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
REGISTRY_FILE = SKILL_DIR / "references" / "templates.json"

REQUIRED_FIELDS = [
    "主标题",
    "角标词",
    "核心场景与主角插画",
    "前景容器",
    "主题元素与吉祥物",
    "品牌Logo与Slogan",
]
OPTIONAL_FIELDS = ["双行副标题", "四位数字或短词", "vibe_particles", "氛围词"]

NULL_FOOTER_VALUES = {"无", "不需要", "不展示", "", "null", "none"}

# 规则 3：附件指代正则
ATTACHMENT_RE = re.compile(r"附件\s*[0-9一二三四五六七八九十]+")


def load_registry():
    """读取 JSON 注册表（单一数据源）。"""
    return json.loads(REGISTRY_FILE.read_text(encoding="utf-8"))


def list_templates(registry, layout=None):
    templates = registry["templates"]
    if layout:
        templates = [t for t in templates if t["layout_type"] == layout]
    for t in templates:
        skip = f" [跳过:{'/'.join(t['skip_slots'])}]" if t.get("skip_slots") else ""
        print(f"{t['id']}. {t['name']} [{t['layout_type']}] —— {t['summary']}{skip}")


def show_config(registry):
    print(f"registry_version: {registry['registry_version']}")
    print(f"default_aspect_ratio: {registry['default_aspect_ratio']} / {registry['default_image_size']}")
    print("layout_types:")
    for key, val in registry["layout_types"].items():
        print(f"  - {key}: {val['description']}（模板 {val['templates']}）")
    print("氛围词预设：")
    for name, val in registry["vibe_particle_presets"].items():
        print(f"  - {name}: {val}")


def normalize_stamp(value, warnings):
    """规则 1：stamp_chars 必须严格 4 个字符。"""
    text = str(value).strip()
    if len(text) != 4:
        warnings.append(
            f"四位数字或短词「{text}」为 {len(text)} 字符，应为严格 4 字符（如 2026 / 一路顺风）；"
            "请在 STATE_1 重新确认后再出图"
        )
    return text


def normalize_subtitle(value, warnings):
    """规则 2：双行副标题统一为「上行 / 下行」。"""
    text = str(value).strip()
    parts = [p.strip() for p in re.split(r"[/／]", text) if p.strip()]
    if len(parts) == 2:
        for part in parts:
            if not 4 <= len(part) <= 6:
                warnings.append(f"副标题「{part}」为 {len(part)} 字，建议每行 4-6 字且字数对仗")
        return f"{parts[0]} / {parts[1]}"
    if len(parts) > 2:
        warnings.append(f"副标题「{text}」被斜杠分成 {len(parts)} 段，应为双行")
    else:
        warnings.append(f"副标题「{text}」缺少双行分隔符，应为「上行 / 下行」格式")
    return text


def normalize_footer(value, registry):
    """规则 4：Logo 空值触发留白规则。"""
    text = str(value).strip()
    if text.lower() in NULL_FOOTER_VALUES or text.startswith("无，"):
        return registry["blank_footer_clause"]
    return f'左下角清晰印有“{text}”'


def resolve_attachment_refs(values, warnings):
    """规则 3：附件指代消解，禁止「附件 N」原样进入提示词。"""
    for field in ("前景容器", "主题元素与吉祥物", "核心场景与主角插画"):
        text = str(values.get(field, ""))
        if ATTACHMENT_RE.search(text):
            warnings.append(
                f"字段「{field}」仍含附件指代：{text}；"
                "必须替换为已确认的具体视觉描述（如「橙黄色方块吉祥物运宝，带笑脸」），生图模型无法理解「附件 N」"
            )


def compose(registry, elements, template, vibe_preset=None):
    template_num = template["id"]
    skip = set(template.get("skip_slots", []))
    needed = [f for f in REQUIRED_FIELDS if f not in skip]
    missing = [f for f in needed if not str(elements.get(f, "")).strip()]
    if missing:
        print("错误：缺少必填字段：" + "、".join(missing), file=sys.stderr)
        sys.exit(2)

    # 强约束校验：若模板声明 skip_slots 且用户硬塞该字段则警告（模板 11 严禁吉祥物）
    warnings = []
    if "主题元素与吉祥物" in skip and str(elements.get("主题元素与吉祥物", "")).strip():
        warnings.append(
            f"当前模板 layout_type={template['layout_type']}（模板 {template_num}）强约束严禁吉祥物与人物，"
            "已忽略「主题元素与吉祥物」字段；九宫格矩阵专注展示奖品与核心场景"
        )

    values = dict(elements)
    resolve_attachment_refs(values, warnings)

    # 规则 1 / 2：强校验
    values["四位数字或短词"] = normalize_stamp(
        values.get("四位数字或短词") or values["角标词"], warnings
    )
    values["双行副标题"] = normalize_subtitle(
        values.get("双行副标题") or values["主标题"], warnings
    )

    # 氛围词：显式值 > 预设 > 模板专属默认 > 全局默认（兼容 {氛围词} 与 {vibe_particles} 两种写法）
    vibe = str(values.get("vibe_particles") or values.get("氛围词") or "").strip()
    if not vibe and vibe_preset:
        vibe = registry["vibe_particle_presets"].get(vibe_preset, "")
        if not vibe:
            warnings.append(f"氛围词预设「{vibe_preset}」不存在，可用：{list(registry['vibe_particle_presets'])}")
    if not vibe:
        vibe = registry.get("template_vibe_defaults", {}).get(str(template_num), "")
    if not vibe:
        vibe = registry["default_slots"]["vibe_particles"]
    values["vibe_particles"] = vibe
    values["氛围词"] = vibe

    # 规则 4：空 Logo 留白（模板 11 未提供 Logo 字段时按空值处理）
    footer_value = values.get("品牌Logo与Slogan") or values.get("brand_footer_clause") or "无"
    cleaned = normalize_footer(footer_value, registry)
    values["品牌Logo与Slogan"] = cleaned
    for slot in ("品牌Logo与Slogan逻辑槽", "brand_footer_clause"):
        values[slot] = cleaned

    prompt = template["template_body"]
    for key, value in values.items():
        prompt = prompt.replace("{" + key + "}", str(value))

    unresolved = re.findall(r"\{[^{}]+\}", prompt)
    if unresolved:
        warnings.append("模板中仍有未替换占位符：" + "、".join(unresolved))

    # 规则 5：顶部 guardrail（模板自身已含「严格参考...」时不重复注入）
    if "严格参考" not in prompt[:120]:
        prompt = registry["guardrail"] + "\n\n" + prompt

    prompt = prompt.rstrip() + "\n\n【负向约束】画面中不出现：" + registry["global_negative_prompt"]

    if warnings:
        print("警告：" + " | ".join(warnings), file=sys.stderr)
    return prompt


def main():
    parser = argparse.ArgumentParser(description="海报提示词组合器（JSON 注册表 + 动态插槽）")
    parser.add_argument("--elements", help="要素 JSON 文件路径")
    parser.add_argument("--template", type=int, help="模板编号")
    parser.add_argument("--list", action="store_true", help="列出所有模板")
    parser.add_argument("--layout", help="按 layout_type 过滤模板列表")
    parser.add_argument("--vibe-preset", help="氛围词预设名（节庆默认/冬日新年/电玩高能/春节大促/赛博夜经济/festive_red/fresh_travel）")
    parser.add_argument("--show-config", action="store_true", help="显示注册表架构配置")
    args = parser.parse_args()

    registry = load_registry()

    if args.show_config:
        show_config(registry)
        return

    if args.list:
        list_templates(registry, args.layout)
        return

    if not args.elements or not args.template:
        parser.error("需要 --elements 和 --template（或用 --list / --show-config 查看）")

    template = next((t for t in registry["templates"] if t["id"] == args.template), None)
    if template is None:
        parser.error(f"模板编号 {args.template} 不存在，可用：{[t['id'] for t in registry['templates']]}")

    elements = json.loads(Path(args.elements).read_text(encoding="utf-8"))
    print(f"【模板 {template['id']}：{template['name']} | layout_type={template['layout_type']}】\n")
    print(compose(registry, elements, template, args.vibe_preset))


if __name__ == "__main__":
    main()
