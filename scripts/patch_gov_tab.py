"""Patch show_news() to add gov report tab."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

APP_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app", "app.py")

with open(APP_FILE, "r", encoding="utf-8") as f:
    content = f.read()

# === Replace function header ===
old_header_marker = 'def show_news():'
old_header_idx = content.find(old_header_marker)
if old_header_idx < 0:
    print("ERROR: function not found")
    sys.exit(1)

# Find the end of the header block (the st.markdown call)
header_end_marker = 'unsafe_allow_html=True)'
header_start = old_header_idx
# The header includes: def line, docstring, import, and the first st.markdown call
# Find the second occurrence of unsafe_allow_html=True (the header's closing)
first_close = content.find(header_end_marker, header_start)
second_close = content.find(header_end_marker, first_close + 1)
if second_close < 0:
    print("ERROR: Could not find header end")
    sys.exit(1)

old_header = content[header_start:second_close + len(header_end_marker)]

# Read old header to understand its structure
print("Old header:")
print(repr(old_header[:200]))

new_header = '''def show_news():
    """政策动态页面 — 新闻联播 + 政府工作报告。"""
    import json, os
    tab1, tab2 = st.tabs(["📰 新闻联播", "📋 政府工作报告"])

    with tab1:
        st.markdown("""
        <div style="background:#faf8f3;border:1px solid #ded9d0;border-radius:8px;padding:1rem 1.5rem;margin-bottom:1.5rem;">
            <h3 style="margin:0 0 0.3rem;color:#5c5a54;">新闻联播文字稿</h3>
            <p style="margin:0;color:#8a8680;font-size:0.9rem;">数据来源：央视网每日新闻联播文字稿，自动采集</p>
        </div>
        """, unsafe_allow_html=True)'''

content = content.replace(old_header, new_header)
print("OK: Replaced header")

# === Replace function tail ===
# Find the end of the function
func_end_marker = '# ════════════════════════════════════════ 主界面 — 导航'
func_end_idx = content.find(func_end_marker)
if func_end_idx < 0:
    print("ERROR: Could not find page header")
    sys.exit(1)

# Find the 'if summary:' block before func_end_marker
summary_marker = 'if summary:'
last_summary = content.rfind(summary_marker, 0, func_end_idx)
if last_summary < 0:
    print("ERROR: Could not find summary block")
    sys.exit(1)

# The tail is from last_summary to func_end_idx
old_tail = content[last_summary:func_end_idx]
print(f"Old tail length: {len(old_tail)} chars")
print(f"Old tail starts: {repr(old_tail[:60])}")

new_tail = '''    if summary:
        with st.expander("📋 内容概要", expanded=False):
            st.markdown(summary)


    with tab2:
        _gov_file = os.path.join(os.path.dirname(__file__), "..", "data", "gov_reports.json")
        _gov_analysis_file = os.path.join(os.path.dirname(__file__), "..", "data", "gov_analysis.json")
        _gov_analysis_map = {}
        if os.path.exists(_gov_analysis_file):
            with open(_gov_analysis_file, "r", encoding="utf-8") as _f:
                for _a in json.load(_f):
                    _gov_analysis_map[f"{_a.get('province','')}_{_a.get('year','')}"] = _a

        if not os.path.exists(_gov_file):
            st.info("暂无政府工作报告数据，请先运行 scripts/crawl_gov_reports_fulltext.py")
        else:
            with open(_gov_file, "r", encoding="utf-8") as _f:
                _reports = json.load(_f)

            st.markdown("<div style='margin-bottom:1rem;color:#8a8680;font-size:0.9rem;'>各省市政府工作报告全文 · AI 分析产业方向与人才需求</div>", unsafe_allow_html=True)

            _provs = sorted(set(r["province"] for r in _reports if r.get("province")))
            _years = sorted(set(str(r["year"]) for r in _reports if r.get("year")), reverse=True)
            col1, col2 = st.columns(2)
            with col1:
                _sel_prov = st.selectbox("省份", ["全部"] + _provs, key="gov_prov")
            with col2:
                _sel_year = st.selectbox("年份", ["全部"] + _years, key="gov_year")

            _filtered = _reports
            if _sel_prov != "全部":
                _filtered = [r for r in _filtered if r.get("province") == _sel_prov]
            if _sel_year != "全部":
                _filtered = [r for r in _filtered if str(r.get("year")) == _sel_year]

            for _r in _filtered:
                _prov = _r.get("province", "?")
                _year = _r.get("year", "?")
                _text = _r.get("full_text", "")
                _analysis = _gov_analysis_map.get(f"{_prov}_{_year}")

                with st.expander(f"📄 {_prov} {_year}年政府工作报告", expanded=False):
                    if _analysis:
                        _inds = _analysis.get("key_industries", [])
                        _talent = _analysis.get("talent_signals", [])
                        _dirs = _analysis.get("policy_directions", [])
                        _regions = _analysis.get("regional_advantages", [])
                        _summary = _analysis.get("summary", "")

                        st.markdown("<div style='font-size:0.9rem;font-weight:600;color:#6b6760;margin:0 0 0.5rem;border-left:3px solid #7a8fa6;padding-left:10px;'>AI 产业分析</div>", unsafe_allow_html=True)

                        if _inds:
                            _html = "<div style='margin:0 0 0.5rem;'>"
                            for _ind in _inds:
                                _name = _ind.get("industry", "")
                                _pri = _ind.get("priority", "")
                                _kws = "、".join(_ind.get("keywords", []))
                                _color = {"核心": "#b87a6a", "重点": "#7a8fa6", "培育": "#7a9a7a"}.get(_pri, "#8a8680")
                                _html += f"<div style='padding:0.15rem 0;font-size:0.88rem;'>▸ <strong>{_name}</strong> <span style='color:{_color};font-size:0.75rem;font-weight:500;'>({_pri})</span>"
                                if _kws:
                                    _html += f" <span style='color:#8a8680;font-size:0.8rem;'>— {_kws}</span>"
                                _html += "</div>"
                            _html += "</div>"
                            st.markdown(_html, unsafe_allow_html=True)

                        if _talent:
                            st.markdown("<div style='font-weight:600;color:#8a8680;margin:0.5rem 0 0.2rem;font-size:0.82rem;'>🎓 人才需求信号</div>", unsafe_allow_html=True)
                            for _t in _talent:
                                _sig = _t.get("signal", "")
                                _majors = "、".join(_t.get("target_majors", []))
                                st.markdown(f"<div style='font-size:0.85rem;padding:0.1rem 0;color:#5c5a54;'>• {_sig} → <strong>{_majors}</strong></div>", unsafe_allow_html=True)

                        if _dirs:
                            _tags = "".join(f"<span style='display:inline-block;background:#e8e4dc;color:#5c5a54;border-radius:4px;padding:0.1rem 0.6rem;margin:0.15rem 0.2rem;font-size:0.78rem;'>{_d}</span>" for _d in _dirs)
                            st.markdown(f"<div style='margin:0.5rem 0;'><span style='color:#8a8680;font-size:0.78rem;'>📌 政策方向：</span>{_tags}</div>", unsafe_allow_html=True)

                        if _regions:
                            _rtags = "".join(f"<span style='display:inline-block;background:#e0e6dc;color:#4a5a44;border-radius:4px;padding:0.1rem 0.6rem;margin:0.15rem 0.2rem;font-size:0.78rem;'>{_r}</span>" for _r in _regions)
                            st.markdown(f"<div style='margin:0.5rem 0;'><span style='color:#8a8680;font-size:0.78rem;'>📍 区域优势：</span>{_rtags}</div>", unsafe_allow_html=True)

                        if _summary:
                            st.markdown(f"<div style='margin-top:0.5rem;padding-top:0.5rem;border-top:1px solid #ded9d0;font-size:0.85rem;color:#6b6760;'><em>{_summary}</em></div>", unsafe_allow_html=True)
                    else:
                        st.markdown("<div style='color:#8a8680;font-size:0.85rem;margin-bottom:0.5rem;'>⏳ 暂无 AI 分析，请先运行 scripts/analyze_gov_reports.py</div>", unsafe_allow_html=True)

                    with st.expander("查看原文", expanded=False):
                        st.markdown(f'<div style="background:#fcfaf7;border-radius:8px;padding:1rem;font-size:0.85rem;line-height:1.8;color:#4a4844;max-height:400px;overflow-y:auto;">{_text}</div>', unsafe_allow_html=True)


'''

content = content.replace(old_tail, new_tail)
print("OK: Replaced tail")

with open(APP_FILE, "w", encoding="utf-8") as f:
    f.write(content)
print("Done! File updated.")
