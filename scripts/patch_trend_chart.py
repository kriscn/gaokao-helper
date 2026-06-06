"""Add policy keyword trend chart to dashboard using 147 days of news analysis."""
import sys, os, json, glob
from collections import defaultdict, Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_FILE = os.path.join(ROOT, "app", "app.py")

with open(APP_FILE, "r", encoding="utf-8") as f:
    content = f.read()

# ═══════════════════════════════════════════════════════════════
# INSERT trend chart section after the policy hotspot caption
# ═══════════════════════════════════════════════════════════════
trend_section = '''
    # ── 政策热度趋势 ────────────────────────────────
    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)
    st.markdown("<div class='section-title'>\U0001f4c8 政策热度趋势 · 2026 年</div>", unsafe_allow_html=True)

    # Load all news analysis files
    _analysis_dir = os.path.join(os.path.dirname(__file__), "..", "data", "news_analysis")
    _trend_data = []
    if os.path.exists(_analysis_dir):
        _files = sorted(glob.glob(os.path.join(_analysis_dir, "*.json")))
        for _fp in _files:
            try:
                with open(_fp, "r", encoding="utf-8") as _f:
                    _d = json.load(_f)
                _trend_data.append(_d)
            except:
                pass

    if len(_trend_data) > 5:
        # Count keyword frequency over time
        _kw_daily = defaultdict(int)
        for _d in _trend_data:
            _date = _d.get("date", "")[:8]
            if not _date:
                continue
            for _kw in _d.get("policy_keywords", []):
                _kw_daily[(_date, _kw)] += 1

        # Find top 10 keywords overall
        _kw_total = Counter()
        for (_date, _kw), _cnt in _kw_daily.items():
            _kw_total[_kw] += _cnt
        _top_kws = [kw for kw, _ in _kw_total.most_common(10)]

        # Build time series
        _dates = sorted(set(k[0] for k in _kw_daily.keys()))
        if len(_dates) > 3:
            import plotly.graph_objects as _go
            _fig = _go.Figure()
            _colors = ["#b87a6a","#7a8fa6","#7a9a7a","#b8a070","#9a82b0",
                       "#6a9a9a","#c88a7a","#6a7f96","#9aba9a","#c8a878"]
            for _i, _kw in enumerate(_top_kws):
                _y = [_kw_daily.get((d, _kw), 0) for d in _dates]
                _fig.add_trace(_go.Scatter(
                    x=_dates, y=_y, mode="lines",
                    name=_kw,
                    line=dict(width=2, color=_colors[_i % len(_colors)]),
                    stackgroup="one",
                    hovertemplate="%{x}<br>%{y} 次",
                ))

            _fig.update_layout(
                title=dict(text="政策关键词提及趋势", font=dict(size=14, color="#3d3b35")),
                xaxis=dict(title="", tickangle=-45, tickfont=dict(size=10),
                          tickmode="array",
                          tickvals=_dates[::max(1, len(_dates)//12)]),
                yaxis=dict(title="提及次数", tickfont=dict(size=10)),
                hovermode="x unified",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(250,248,243,0.3)",
                font=dict(family="PingFang SC, Microsoft YaHei, sans-serif", size=11, color="#3d3b35"),
                height=400,
                margin=dict(l=40, r=20, t=40, b=60),
                legend=dict(orientation="h", y=-0.25, font=dict(size=10)),
            )
            _fig.update_xaxes(gridcolor="#e8e4dc")
            _fig.update_yaxes(gridcolor="#e8e4dc")
            st.plotly_chart(_fig, use_container_width=True, key="policy_trend")
            st.caption(f"基于 {len(_trend_data)} 天新闻联播 AI 分析")
    else:
        st.caption("趋势数据不足（请先运行 scripts/analyze_news.py --backfill）")

'''

# Insert before the final caption at the end of show_dashboard()
insert_marker = '    st.caption("\U0001f680 目标是 2029 高考 · 提前三年用数据说话")'
if trend_section in content:
    print("SKIP: Trend chart already exists")
else:
    content = content.replace(insert_marker, trend_section + "\n" + insert_marker)
    print("OK: Trend chart section inserted")

# Also add json import at the top of the function if not already there
# The function already uses json in get_policy_hotspots, so it should be fine

with open(APP_FILE, "w", encoding="utf-8") as f:
    f.write(content)

print("Done! Restart Streamlit to see trend chart.")
