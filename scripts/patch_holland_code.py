"""Add Holland Code (RIASEC) career assessment with radar chart to show_plan()."""
import sys, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_FILE = os.path.join(ROOT, "app", "app.py")

with open(APP_FILE, "r", encoding="utf-8") as f:
    content = f.read()

# ═══════════════════════════════════════════════════════════════
# 1. ADD plotly import after existing imports
# ═══════════════════════════════════════════════════════════════
old_import = "from core.purchased_analysis import tianjin_plan, get_stats, load_admission_records, load_career_tags, get_career_path_summary\n"
if "import plotly.graph_objects" not in content:
    content = content.replace(old_import, old_import + "import plotly.graph_objects as go\nimport numpy as np\n")
    print("OK: Added plotly + numpy imports")
else:
    print("SKIP: plotly already imported")

# ═══════════════════════════════════════════════════════════════
# 2. ADD Holland Code section after the st.info line in show_plan()
# ═══════════════════════════════════════════════════════════════
holland_section = '''
    # ── 霍兰德职业兴趣测评 ────────────────────────────
    with st.expander("\U0001f9e0 霍兰德职业兴趣测评 — 发现你的兴趣类型", expanded=False):
        st.markdown("""
        <div style="font-size:0.9rem;color:var(--text-secondary);margin-bottom:0.8rem;">
        霍兰德六型（RIASEC）帮你定位职业兴趣方向。拖动滑块评估每项特质的符合程度（0=完全不符合 → 10=完全符合）。
        </div>
        """, unsafe_allow_html=True)

        if "holland" not in st.session_state:
            st.session_state.holland = {"R": 5, "I": 5, "A": 5, "S": 5, "E": 5, "C": 5}

        cols = st.columns(3)
        labels = [
            ("R", "\U0001f527 现实型", "动手操作、机械制造、户外工作", "R"),
            ("I", "\U0001f52d 研究型", "科学探索、分析推理、独立思考", "I"),
            ("A", "\U0001f3a8 艺术型", "创意表达、审美设计、自我展现", "A"),
            ("S", "\U0001f91d 社会型", "助人合作、教育培训、沟通协调", "S"),
            ("E", "\U0001f4bc 企业型", "领导决策、商业拓展、说服影响", "E"),
            ("C", "\U0001f4ca 常规型", "数据处理、条理规范、执行力强", "C"),
        ]
        for i, (key, title, desc, _) in enumerate(labels):
            with cols[i % 3]:
                prev = st.session_state.holland[key]
                val = st.slider(f"{title}", 0, 10, prev, key=f"hol_{key}", help=desc)
                st.session_state.holland[key] = val

        # Calculate top 3 codes
        scores = st.session_state.holland
        sorted_codes = sorted(scores.items(), key=lambda x: -x[1])
        top3 = "".join([c[0] for c in sorted_codes[:3]])

        # Holland code → Chinese descriptions
        code_names = {
            "R": "现实型", "I": "研究型", "A": "艺术型",
            "S": "社会型", "E": "企业型", "C": "常规型",
        }

        # ── Radar Chart ──
        categories = ["现实型\\nR", "研究型\\nI", "艺术型\\nA", "社会型\\nS", "企业型\\nE", "常规型\\nC"]
        values = [scores["R"], scores["I"], scores["A"], scores["S"], scores["E"], scores["C"]]
        values += values[:1]
        theta = categories + categories[:1]

        fig = go.Figure()
        fig.add_trace(go.Scatterpolar(
            r=values,
            theta=theta,
            fill="toself",
            fillcolor="rgba(184, 122, 106, 0.15)",
            line=dict(color="#b87a6a", width=2.5),
            name="兴趣倾向",
        ))
        fig.update_layout(
            polar=dict(
                radialaxis=dict(visible=True, range=[0, 10], tickfont=dict(size=11)),
                bgcolor="rgba(250, 248, 243, 0.6)",
            ),
            paper_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=60, r=60, t=20, b=40),
            height=380,
            showlegend=False,
            font=dict(family="PingFang SC, Microsoft YaHei, sans-serif", size=12, color="#3d3b35"),
        )
        st.plotly_chart(fig, use_container_width=True, key="holland_radar")

        # ── Result interpretation ──
        st.markdown(f"**你的霍兰德代码: {top3}** ({', '.join(code_names[c] for c in top3[:3])})")

        # Major mapping
        holland_major_map = {
            "R": ["机械工程", "电气工程及其自动化", "土木工程", "车辆工程", "船舶与海洋工程"],
            "I": ["数学与应用数学", "物理学", "化学", "生物科学", "计算机科学与技术", "临床医学"],
            "A": ["汉语言文学", "新闻学", "广告学", "环境设计", "工业设计", "音乐表演"],
            "S": ["教育学", "心理学", "社会工作", "护理学", "学前教育", "法学"],
            "E": ["金融学", "工商管理", "市场营销", "国际经济与贸易", "经济学"],
            "C": ["会计学", "审计学", "行政管理", "财务管理", "档案学"],
        }

        # Recommend based on top 3 (weighted)
        rec_majors = []
        seen = set()
        for code, _ in sorted_codes[:3]:
            for m in holland_major_map.get(code, []):
                if m not in seen:
                    rec_majors.append(m)
                    seen.add(m)

        if rec_majors:
            st.markdown("**推荐专业方向:**")
            cols2 = st.columns(3)
            for i, m in enumerate(rec_majors[:9]):
                info_icon = ""
                if m in MAJOR_CAREERS:
                    t = MAJOR_CAREERS[m].get("门类", "")
                    info_icon = f"<br><span style='font-size:0.7rem;color:var(--text-muted);'>{t}</span>"
                cols2[i % 3].markdown(
                    f"<div style='padding:6px 10px;background:var(--card);border-radius:8px;"
                    f"border:1px solid var(--border-light);text-align:center;margin:4px 0;'>"
                    f"<span style='font-weight:600;font-size:0.9rem;'>{m}</span>{info_icon}</div>",
                    unsafe_allow_html=True,
                )

        st.caption("霍兰德代码仅供参考，建议结合下方八连问综合判断。")
'''

# Insert after the st.info line
insert_marker = '    st.info("回答几个问题，帮你缩小专业和院校选择范围。")\n'
if holland_section not in content:
    content = content.replace(insert_marker, insert_marker + holland_section)
    print("OK: Holland Code section inserted")
else:
    print("SKIP: Holland Code already exists")

# Write back
with open(APP_FILE, "w", encoding="utf-8") as f:
    f.write(content)

print("Done! Restart Streamlit to see Holland Code feature.")
