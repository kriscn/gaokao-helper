"""Apply frontend-design redesign to app.py.
Reads CSS from data/new_style.html and replaces the old CSS block.
Also patches dashboard and sidebar sections.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

APP_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app", "app.py")
CSS_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "new_style.html")

with open(CSS_FILE, "r", encoding="utf-8") as f:
    new_css = f.read()

with open(APP_FILE, "r", encoding="utf-8") as f:
    content = f.read()

# 1. Replace CSS block
old_start = "# ─── 自定义样式（莫兰迪雅致色调）"
start_idx = content.find(old_start)
close_marker = 'unsafe_allow_html=True)'
# Find the end of the old CSS block
end_idx = content.find('</style>', start_idx)
close_idx = content.find(close_marker, end_idx)
close_end = close_idx + len(close_marker)

old_css_block = content[start_idx:close_end]

new_css_block = '# ─── 自定义样式（莫兰迪雅致色调 · frontend-design 重构）\nst.markdown("""' + new_css + '\n""", unsafe_allow_html=True)'

content = content.replace(old_css_block, new_css_block)
print(f"Replaced CSS: {len(old_css_block)} -> {len(new_css_block)} chars")

# 2. Replace dashboard header h2
content = content.replace(
    'st.markdown("### 📊 数据大盘")',
    "st.markdown(\"<h2 style='font-size:1.15rem;font-weight:700;margin-bottom:0.8rem;color:#3d3b35;'>数据大盘</h2>\", unsafe_allow_html=True)"
)
print("Updated dashboard heading")

# 3. Add spacer between metric rows
old_metrics_gap = "col5.markdown(f\"<div class=metric-card><div class='num red'>{prof_count}</div><div class=label>教师/导师</div></div>\", unsafe_allow_html=True)\n\n    col1, col2, col3, col4, col5 = st.columns(5)"
if old_metrics_gap in content:
    content = content.replace(
        old_metrics_gap,
        "col5.markdown(f\"<div class=metric-card><div class='num red'>{prof_count}</div><div class=label>教师/导师</div></div>\", unsafe_allow_html=True)\n\n    st.markdown(\"<div style='height:6px'></div>\", unsafe_allow_html=True)\n    col1, col2, col3, col4, col5 = st.columns(5)"
    )
    print("Added spacer between metric rows")
else:
    print("WARNING: Could not add metric spacer")

# 4. Improve sidebar brand area
old_brand = '<div style="text-align:center;padding:1rem 0;">\n        <span style="font-size:2rem;">🎓</span>\n        <h3 style="margin:0;font-weight:700;">高考选校助手</h3>\n        <p style="font-size:0.8rem;color:#999;margin:0;">2029 志愿规划</p>\n    </div>'
new_brand = '<div style="text-align:center;padding:1.2rem 0 0.8rem 0;">\n        <div style="font-size:2.2rem;line-height:1;">🎓</div>\n        <h3 style="margin:6px 0 2px 0;font-weight:800;font-size:1.05rem;letter-spacing:0.5px;color:#3d3b35;">高考选校助手</h3>\n        <p style="font-size:0.72rem;color:#8a8680;margin:0;letter-spacing:1px;">2029 志愿规划</p>\n    </div>'
if old_brand in content:
    content = content.replace(old_brand, new_brand)
    print("Updated sidebar brand area")
else:
    print("WARNING: Could not update sidebar brand")

# 5. Change sidebar separator
content = content.replace(
    "st.markdown(\"---\")\n\n    # 首页快捷按钮",
    "st.markdown(\"<hr style='margin:0.5rem 0;border-color:#d8d4cc;'>\", unsafe_allow_html=True)\n\n    # 首页快捷按钮"
)
print("Updated sidebar separator")

# 6. Add label above nav section selector
old_nav_label = 'nav_section = st.selectbox("导航分类", list(NAV_SECTIONS.keys()), label_visibility="collapsed")'
new_nav_label = (
    'st.markdown("<div style='
    "'font-size:0.75rem;color:#8a8680;font-weight:500;padding:4px 0;letter-spacing:0.3px;'"
    '>导航分类</div>", unsafe_allow_html=True)\n    '
    'nav_section = st.selectbox("导航分类", list(NAV_SECTIONS.keys()), label_visibility="collapsed")'
)
if old_nav_label in content:
    content = content.replace(old_nav_label, new_nav_label)
    print("Added nav section label")
else:
    print("WARNING: Could not add nav label")

# Write
with open(APP_FILE, "w", encoding="utf-8") as f:
    f.write(content)

print(f"\nDone! App file updated.")
