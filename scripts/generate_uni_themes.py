#!/usr/bin/env python3
"""为每所大学生成专属配色方案（渐变色代替图片，效果更专业）。

输出: data/uni_themes.json
"""
import sys, os, json, hashlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.models import University, UniversityPurchased, get_session, AdmissionDataPurchased

OUTPUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "uni_themes.json")

# 院校类型→配色板
TYPE_PALETTES = {
    "综合": [["#1a237e", "#3949ab", "#5c6bc0"], ["#0d47a1", "#1976d2", "#42a5f5"]],
    "理工": [["#bf360c", "#e64a19", "#ff7043"], ["#e65100", "#ef6c00", "#ff9800"]],
    "财经": [["#b71c1c", "#d32f2f", "#e57373"], ["#880e4f", "#c2185b", "#f06292"]],
    "医药": [["#1b5e20", "#388e3c", "#66bb6a"], ["#004d40", "#00796b", "#4db6ac"]],
    "师范": [["#4a148c", "#7b1fa2", "#ab47bc"], ["#311b92", "#4527a0", "#7e57c2"]],
    "农业": [["#33691e", "#689f38", "#aed581"], ["#827717", "#9e9d24", "#d4e157"]],
    "农林": [["#33691e", "#689f38", "#aed581"], ["#004d40", "#00796b", "#26a69a"]],
    "政法": [["#1a237e", "#283593", "#5c6bc0"], ["#0d47a1", "#1565c0", "#42a5f5"]],
    "语言": [["#ad1457", "#d81b60", "#f06292"], ["#4a148c", "#7b1fa2", "#ce93d8"]],
    "艺术": [["#e65100", "#ff6f00", "#ffab00"], ["#bf360c", "#e64a19", "#ff8a65"]],
    "民族": [["#4e342e", "#6d4c41", "#8d6e63"], ["#3e2723", "#5d4037", "#795548"]],
    "军事": [["#37474f", "#546e7a", "#90a4ae"], ["#263238", "#455a64", "#78909c"]],
    "体育": [["#006064", "#00838f", "#26c6da"], ["#004d40", "#00695c", "#26a69a"]],
}
DEFAULT_PALETTE = [["#1a237e", "#3949ab", "#5c6bc0"], ["#0d47a1", "#1976d2", "#42a5f5"]]


def uni_hash(name):
    """用大学名称生成稳定的哈希值，用于挑选配色。"""
    h = hashlib.md5(name.encode()).hexdigest()
    return int(h[:8], 16)


def get_palette(uni_type, name):
    palettes = TYPE_PALETTES.get(uni_type, DEFAULT_PALETTE)
    idx = uni_hash(name) % len(palettes)
    return palettes[idx]


def main():
    session = get_session()
    themes = {}

    # 合并所有大学来源
    uni_map = {}  # name → type

    for u in session.query(University).all():
        uni_map[u.name] = ""  # 占位，后续用购买数据覆盖

    for u in session.query(UniversityPurchased).all():
        uni_map[u.university_name] = u.uni_type or "综合"

    for name, utype in uni_map.items():
        palette = get_palette(utype, name)
        themes[name] = {
            "type": utype or "综合",
            "gradient": f"linear-gradient(135deg, {palette[0][0]} 0%, {palette[0][1]} 50%, {palette[0][2]} 100%)",
            "gradient_dark": f"linear-gradient(135deg, {palette[1][0]} 0%, {palette[1][1]} 50%, {palette[1][2]} 100%)",
            "primary": palette[0][1],
            "dark": palette[1][1],
            "light": palette[0][2],
        }

    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump(themes, f, ensure_ascii=False, indent=2)

    print(f"✅ 已生成 {len(themes)} 所大学的配色方案 → {OUTPUT}")


if __name__ == "__main__":
    main()
