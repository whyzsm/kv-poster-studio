#!/usr/bin/env python3
import sys as _sys
_SAVED_ARGV = list(_sys.argv)
if "--lang" in _sys.argv:
    _i = _sys.argv.index("--lang")
    del _sys.argv[_i:_i+2]
"""海报提示词组合器：从 templates.json 注册表读取，插槽校验 + 清洗 + 防污染注入 + 拼装。

架构字段：
- layout_type: three_tier_plaque（1-10）/ arcade_centerpiece（11）/ fisheye_dynamic_track（12）/ coupon_feed_banner（13）
- 氛围词槽: {氛围词}（vibe_particles），模板 11/12/13 使用；优先级 显式值 > 预设 > 模板专属默认 > 全局默认
- 动态跳过插槽: 模板 11 跳过「主题元素与吉祥物」，强约束严禁吉祥物与人物

必填要素仅「主标题」「核心场景与主角插画」；其余字段缺省由注册表 default_slots 确定性兜底。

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
from datetime import datetime
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
REGISTRY_FILE = SKILL_DIR / "references" / "templates.json"

# 用户层必填仅两项；其余字段缺省时由注册表 default_slots 确定性兜底
REQUIRED_FIELDS = ["主标题", "核心场景与主角插画"]
SOFT_FIELDS = [
    "角标词",
    "双行副标题",
    "四位数字或短词",
    "前景容器",
    "主题元素与吉祥物",
    "品牌Logo与Slogan",
]
OPTIONAL_FIELDS = ["vibe_particles", "氛围词"]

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
                "必须替换为已确认的具体视觉描述（如「橙黄色方块吉祥物，带笑脸与手套」），生图模型无法理解「附件 N」"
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
    # 用户层非必填字段缺省：从注册表 default_slots 确定性兜底（{year} 动态取当前年份）
    defaults = registry.get("default_slots", {})
    for field in SOFT_FIELDS:
        if not str(values.get(field, "")).strip():
            fallback = str(defaults.get(field, ""))
            if fallback == "{year}":
                fallback = str(datetime.now().year)
            if fallback:
                values[field] = fallback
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

    # 规则 5：顶部 guardrail 按 layout_type 选取（模板自身已含「严格参考...」时不重复注入）
    if "严格参考" not in prompt[:120]:
        layout_guardrail = registry.get("guardrail_by_layout", {}).get(
            template["layout_type"], registry["guardrail"]
        )
        prompt = layout_guardrail + "\n\n" + prompt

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

_sys.argv = _SAVED_ARGV


# === TYPOGRAPHY_EXT_PATCHED: 双语迁移与圆徽字数几何平衡检查 ===
def _run_typography_extension():
    import sys, json
    if "--list" in sys.argv or "--show-config" in sys.argv:
        return
    lang = "both"
    if "--lang" in sys.argv:
        idx = sys.argv.index("--lang")
        if idx + 1 < len(sys.argv):
            lang = sys.argv[idx + 1]
    elem_path = None
    if "--elements" in sys.argv:
        idx = sys.argv.index("--elements")
        if idx + 1 < len(sys.argv):
            elem_path = Path(sys.argv[idx + 1])
    tpl_id = "1"
    if "--template" in sys.argv:
        idx = sys.argv.index("--template")
        if idx + 1 < len(sys.argv):
            tpl_id = sys.argv[idx + 1].lstrip("0") or "1"

    if elem_path and elem_path.exists():
        elems = json.loads(elem_path.read_text(encoding="utf-8"))
        title = str(elems.get("主标题", "")).strip()
        badge = str(elems.get("角标词", "")).strip()
        # 规则 6：三圆徽与角标几何字数平衡校验
        if tpl_id in ("1", "01", "style_guochao_grain") and title and len(title) != 3:
            print(
                f"[警告 - 规则6 艺术字排版平衡] 模板 01 顶部牌匾为「三个金边圆徽」结构，建议主标题为 3 个汉字（当前为 {len(title)} 字：「{title}」），"
                f"否则圆徽数量与字数不匹配易导致错字；建议精简为 3 字或改用无圆徽横匾模板。",
                file=sys.stderr
            )
        if badge and not (3 <= len(badge) <= 4):
            print(
                f"[提示 - 角标平衡] 建议角标词保持 3~4 个字符（当前为 {len(badge)} 字符：「{badge}」），以维持左上角云纹标签视觉平衡。",
                file=sys.stderr
            )

        # 若需要输出英文高精迁移提示词（适配 Flux / Midjourney / GPT-Image）
        if lang in ("both", "en"):
            reg_file = Path(__file__).resolve().parent.parent / "references" / "templates.json"
            if reg_file.exists():
                reg = json.loads(reg_file.read_text(encoding="utf-8"))
                tlist = reg if isinstance(reg, list) else reg.get("templates", [])
                target = next((t for t in tlist if str(t.get("id", "")).lstrip("0") == tpl_id or t.get("style_id") == tpl_id), None)
                if target and target.get("prompt_en"):
                    logo_val = str(elems.get("品牌Logo与Slogan", "")).strip()
                    if not logo_val or any(k in logo_val for k in ("无", "不需要", "不展示")):
                        logo_en = "clean negative space at the bottom-left with NO brand logos, watermarks, QR codes, or extra text"
                    else:
                        logo_en = f'"{logo_val}" clearly printed on the bottom-left'
                    en_out = target["prompt_en"].format(
                        角标词=elems.get("角标词", ""),
                        主标题=elems.get("主标题", ""),
                        双行副标题=elems.get("双行副标题", ""),
                        四位数字或短词=elems.get("四位数字或短词", ""),
                        核心场景与主角插画=elems.get("核心场景与主角插画", ""),
                        前景容器=elems.get("前景容器", ""),
                        主题元素与吉祥物=elems.get("主题元素与吉祥物", ""),
                        **{"品牌Logo与Slogan_EN": logo_en}
                    )
                    print("\n---\n### 英文高精迁移提示词（适配 Flux / Midjourney / GPT-Image）\n")
                    print(en_out)
                    print("\n> **生图参数建议**：选择 `Style & Structure Reference` 模式（非 Img2Img）；若仅有垫图权重，建议设为 `0.45 ~ 0.55`。")

_run_typography_extension()
