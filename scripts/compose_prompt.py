#!/usr/bin/env python3
import sys as _sys
_SAVED_ARGV = list(_sys.argv)
if "--lang" in _sys.argv:
    _i = _sys.argv.index("--lang")
    del _sys.argv[_i:_i+2]
"""海报 / Banner / 活动页提示词组合器：从 templates.json 注册表读取，插槽校验 + 清洗 + 防污染注入 + 拼装。

支持产物形态（--deliverable）：
- kv_poster        (1-13): 竖版 KV 海报 (9:16 / 1024x1536)
- banner           (14-16): 横版营销 Banner (16:9 / 21:9 / 3:1 -> 1536x1024)
- banner_page_img  (13, 17): Banner 活动页 · 视觉长图模式 (9:16 / 1024x1536)
- banner_page_html (14, 16, 18): Banner 活动页 · Hero Banner 出图 + 单文件 HTML 联动 (16:9 -> 1536x1024)

用法：
  python3 compose_prompt.py --list
  python3 compose_prompt.py --list --deliverable banner
  python3 compose_prompt.py --elements elements.json --deliverable banner --ratio 16:9 --template 14
  python3 compose_prompt.py --elements elements.json --deliverable banner_page_img --template 17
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

REQUIRED_FIELDS = ["主标题", "核心场景与主角插画"]
SOFT_FIELDS = [
    "角标词",
    "双行副标题",
    "四位数字或短词",
    "前景容器",
    "主题元素与吉祥物",
    "品牌Logo与Slogan",
    "CTA按钮文案",
    "布局方向",
    "活动页核心模块",
]
OPTIONAL_FIELDS = ["vibe_particles", "氛围词", "画幅比例"]

NULL_FOOTER_VALUES = {"无", "不需要", "不展示", "", "null", "none"}
HORIZONTAL_DELIVERABLES = {"banner", "banner_page_html"}

# 规则 3：附件指代正则
ATTACHMENT_RE = re.compile(r"附件\s*[0-9一二三四五六七八九十]+")


def load_registry():
    """读取 JSON 注册表（单一数据源）。"""
    return json.loads(REGISTRY_FILE.read_text(encoding="utf-8"))


def get_template_deliverables(template):
    return template.get("deliverable_types", ["kv_poster"])


def list_templates(registry, layout=None, deliverable=None):
    templates = registry["templates"]
    if layout:
        templates = [t for t in templates if t["layout_type"] == layout]
    if deliverable:
        templates = [t for t in templates if deliverable in get_template_deliverables(t)]
    for t in templates:
        skip = f" [跳过:{'/'.join(t['skip_slots'])}]" if t.get("skip_slots") else ""
        delivs = ",".join(get_template_deliverables(t))
        print(f"{t['id']}. {t['name']} [{t['layout_type']} | {delivs}] — {t['summary']}{skip}")


def show_config(registry):
    print(f"registry_version: {registry['registry_version']}")
    print(f"default_aspect_ratio: {registry['default_aspect_ratio']} / {registry['default_image_size']}")
    if "deliverable_types" in registry:
        print("deliverable_types:")
        for key, val in registry["deliverable_types"].items():
            print(f"  - {key}: {val['description']} (默认 {val['default_ratio']} / {val['default_size']})")
    print("layout_types:")
    for key, val in registry["layout_types"].items():
        print(f"  - {key}: {val['description']} (模板 {val['templates']})")
    print("氛围词预设:")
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


def normalize_subtitle(value, warnings, allow_single_line=False):
    """规则 2：KV 强制双行「上行 / 下行」；横版 Banner 允许单行副标题。"""
    text = str(value).strip()
    parts = [p.strip() for p in re.split(r"[/／]", text) if p.strip()]
    if len(parts) == 2:
        for part in parts:
            if not 4 <= len(part) <= 6:
                warnings.append(f"副标题「{part}」为 {len(part)} 字，建议每行 4-6 字且字数对仗")
        return f"{parts[0]} / {parts[1]}"
    if allow_single_line and len(parts) == 1:
        if len(parts[0]) > 18:
            warnings.append(f"横版副标题「{parts[0]}」为 {len(parts[0])} 字，建议控制在 18 字以内以保证可读性")
        return parts[0]
    if len(parts) > 2:
        warnings.append(f"副标题「{text}」被斜杠分成 {len(parts)} 段，应为双行")
    else:
        warnings.append(f"副标题「{text}」缺少双行分隔符，应为「上行 / 下行」格式")
    return text


def normalize_footer(value, registry, is_horizontal=False):
    """规则 4：Logo 空值触发留白规则（横版与竖版区分）。"""
    text = str(value).strip()
    if text.lower() in NULL_FOOTER_VALUES or text.startswith("无，"):
        if is_horizontal:
            return registry.get("blank_footer_clause_banner", registry["blank_footer_clause"])
        return registry["blank_footer_clause"]
    pos = "角落安全区" if is_horizontal else "左下角"
    return f'{pos}清晰印有“{text}”'


def resolve_attachment_refs(values, warnings):
    """规则 3：附件指代消解，禁止「附件 N」原样进入提示词。"""
    for field in ("前景容器", "主题元素与吉祥物", "核心场景与主角插画"):
        text = str(values.get(field, ""))
        if ATTACHMENT_RE.search(text):
            warnings.append(
                f"字段「{field}」仍含附件指代：{text}；"
                "必须替换为已确认的具体视觉描述（如「橙黄色方块吉祥物，带笑脸与手套」），生图模型无法理解「附件 N」"
            )


def resolve_ratio_and_size(registry, template, deliverable, ratio=None):
    deliverable_cfg = registry.get("deliverable_types", {}).get(deliverable, {})
    resolved_ratio = (
        ratio
        or template.get("default_ratio")
        or deliverable_cfg.get("default_ratio")
        or registry.get("default_aspect_ratio", "9:16")
    )
    ratio_size_map = registry.get("ratio_size_map", {})
    resolved_size = (
        ratio_size_map.get(resolved_ratio)
        or deliverable_cfg.get("default_size")
        or registry.get("default_image_size", "1024x1536")
    )
    return resolved_ratio, resolved_size


def compose(registry, elements, template, vibe_preset=None, deliverable=None, ratio=None):
    template_num = template["id"]
    resolved_deliverable = deliverable or get_template_deliverables(template)[0]
    is_horizontal = resolved_deliverable in HORIZONTAL_DELIVERABLES
    resolved_ratio, resolved_size = resolve_ratio_and_size(
        registry, template, resolved_deliverable, ratio
    )

    skip = set(template.get("skip_slots", []))
    if is_horizontal:
        skip.update({"四位数字或短词", "前景容器"})

    needed = [f for f in REQUIRED_FIELDS if f not in skip]
    missing = [f for f in needed if not str(elements.get(f, "")).strip()]
    if missing:
        print("错误：缺少必填字段：" + "、".join(missing), file=sys.stderr)
        sys.exit(2)

    warnings = []
    if "主题元素与吉祥物" in skip and str(elements.get("主题元素与吉祥物", "")).strip():
        warnings.append(
            f"当前模板 layout_type={template['layout_type']}（模板 {template_num}）强约束不使用吉祥物，"
            "已忽略「主题元素与吉祥物」字段"
        )

    values = dict(elements)
    defaults = registry.get("default_slots", {})
    for field in SOFT_FIELDS:
        if not str(values.get(field, "")).strip():
            fallback = str(defaults.get(field, ""))
            if fallback == "{year}":
                fallback = str(datetime.now().year)
            if fallback:
                values[field] = fallback

    values["画幅比例"] = str(values.get("画幅比例") or resolved_ratio)
    resolve_attachment_refs(values, warnings)

    if "四位数字或短词" not in skip:
        values["四位数字或短词"] = normalize_stamp(
            values.get("四位数字或短词") or values["角标词"], warnings
        )

    values["双行副标题"] = normalize_subtitle(
        values.get("双行副标题") or values["主标题"],
        warnings,
        allow_single_line=is_horizontal,
    )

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

    footer_value = values.get("品牌Logo与Slogan") or values.get("brand_footer_clause") or "无"
    cleaned = normalize_footer(footer_value, registry, is_horizontal=is_horizontal)
    values["品牌Logo与Slogan"] = cleaned
    for slot in ("品牌Logo与Slogan逻辑槽", "brand_footer_clause"):
        values[slot] = cleaned

    prompt = template["template_body"]
    for key, value in values.items():
        prompt = prompt.replace("{" + key + "}", str(value))

    unresolved = re.findall(r"\{[^{}]+\}", prompt)
    if unresolved:
        warnings.append("模板中仍有未替换占位符：" + "、".join(unresolved))

    if "严格参考" not in prompt[:120]:
        layout_guardrail = registry.get("guardrail_by_layout", {}).get(
            template["layout_type"], registry["guardrail"]
        )
        prompt = layout_guardrail + "\n\n" + prompt

    if is_horizontal:
        prompt += (
            f"\n\n【构图与尺寸元数据】目标比例 {resolved_ratio}（ImageGen size={resolved_size}），"
            "保持横版安全区干净留白，严禁竖版边框或主体遮挡文字。"
        )
    else:
        prompt += f"\n\n【构图与尺寸元数据】目标比例 {resolved_ratio}（ImageGen size={resolved_size}）。"

    prompt = prompt.rstrip() + "\n\n【负向约束】画面中不出现：" + registry["global_negative_prompt"]

    if warnings:
        print("警告：" + " | ".join(warnings), file=sys.stderr)
    return prompt, resolved_deliverable, resolved_ratio, resolved_size


def main():
    parser = argparse.ArgumentParser(description="KV 海报 / Banner / 活动页提示词组合器")
    parser.add_argument("--elements", help="要素 JSON 文件路径")
    parser.add_argument("--template", type=int, help="模板编号")
    parser.add_argument("--deliverable", choices=["kv_poster", "banner", "banner_page_img", "banner_page_html"], help="产物形态")
    parser.add_argument("--ratio", choices=["9:16", "16:9", "21:9", "3:1"], help="目标画幅比例")
    parser.add_argument("--list", action="store_true", help="列出所有模板")
    parser.add_argument("--layout", help="按 layout_type 过滤模板列表")
    parser.add_argument("--vibe-preset", help="氛围词预设名")
    parser.add_argument("--show-config", action="store_true", help="显示注册表架构配置")
    args = parser.parse_args()

    registry = load_registry()

    if args.show_config:
        show_config(registry)
        return

    if args.list:
        list_templates(registry, args.layout, args.deliverable)
        return

    if not args.elements or not args.template:
        parser.error("需要 --elements 和 --template（或用 --list / --show-config 查看）")

    template = next((t for t in registry["templates"] if t["id"] == args.template), None)
    if template is None:
        parser.error(f"模板编号 {args.template} 不存在，可用：{[t['id'] for t in registry['templates']]}")

    elements = json.loads(Path(args.elements).read_text(encoding="utf-8"))
    prompt, deliv, ratio, size = compose(
        registry, elements, template, args.vibe_preset, args.deliverable, args.ratio
    )
    print(f"【模板 {template['id']}：{template['name']} | layout={template['layout_type']} | deliverable={deliv} | ratio={ratio} | size={size}】\n")
    print(prompt)


if __name__ == "__main__":
    main()

_sys.argv = _SAVED_ARGV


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
        if tpl_id in ("1", "01", "style_guochao_grain") and title and len(title) != 3:
            print(
                f"[警告 - 规则6 艺术字排版平衡] 模板 01 顶部牌匾为「三个金边圆徽」结构，建议主标题为 3 个汉字（当前为 {len(title)} 字：「{title}」），"
                "否则圆徽数量与字数不匹配易导致错字；建议精简为 3 字或改用无圆徽横匾模板。",
                file=sys.stderr
            )
        if badge and not (3 <= len(badge) <= 4):
            print(
                f"[提示 - 角标平衡] 建议角标词保持 3~4 个字符（当前为 {len(badge)} 字符：「{badge}」），以维持角标视觉平衡。",
                file=sys.stderr
            )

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
                    print("\n---\n### 英文高精迁移提示词 (适配 Flux / Midjourney / GPT-Image) \n")
                    print(en_out)
                    print("\n> **生图参数建议**：选择 `Style & Structure Reference` 模式（非 Img2Img）；若仅有垫图权重，建议设为 `0.45 ~ 0.55`。")


_run_typography_extension()
