"""重构首页：动态信息流取代静态数据大盘。"""
import os

APP_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app", "app.py")

with open(APP_FILE, "r", encoding="utf-8") as f:
    content = f.read()

# ── 1. 替换：核心指标 + 天津入口 + 规划工具 + 最近更新 → 今日动态 + 快捷入口 ──
old_section = '''    # ── 核心指标 ────────────────────────────────────
    st.markdown("<div class='section-title'>数据大盘</div>", unsafe_allow_html=True)
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.markdown(f"<div class=metric-card><div class='num blue'>{total}</div><div class=label>双一流高校</div></div>", unsafe_allow_html=True)
    col2.markdown(f"<div class=metric-card><div class='num green'>{with_data}</div><div class=label>已采集详情</div></div>", unsafe_allow_html=True)
    col3.markdown(f"<div class=metric-card><div class='num purple'>{dept_count}</div><div class=label>学院/系</div></div>", unsafe_allow_html=True)
    col4.markdown(f"<div class=metric-card><div class='num teal'>{major_count}</div><div class=label>本科专业</div></div>", unsafe_allow_html=True)
    col5.markdown(f"<div class=metric-card><div class='num red'>{prof_count}</div><div class=label>教师/导师</div></div>", unsafe_allow_html=True)

    st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.markdown(f"<div class=metric-card><div class='num gold'>{n985}</div><div class=label>985 高校</div></div>", unsafe_allow_html=True)
    col2.markdown(f"<div class=metric-card><div class='num red'>{n211}</div><div class=label>211 高校</div></div>", unsafe_allow_html=True)
    col3.markdown(f"<div class=metric-card><div class='num green'>{ndual}</div><div class=label>双一流</div></div>", unsafe_allow_html=True)
    col4.markdown(f"<div class=metric-card><div class='num blue'>{eval_count}</div><div class=label>学科评估</div></div>", unsafe_allow_html=True)
    col5.markdown(f"<div class=metric-card><div class='num purple'>{emp_count}</div><div class=label>就业报告</div></div>", unsafe_allow_html=True)

    st.markdown("<div class=section-divider></div>", unsafe_allow_html=True)

    # —— 天津专享入口 ———————————————————
    st.markdown("<div class='section-title'>\U0001f3af 天津专享 · 专业级录取数据</div>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(f'<a href="/?nav=天津推荐" class="feature-card-link"><div class="feature-card"><div class="icon">\U0001f3af</div><div class="title">天津智能推荐</div><div class="desc">输入位次/选科/批次<br>生成冲稳保方案</div></div></a>', unsafe_allow_html=True)
    with col2:
        st.markdown(f'<a href="/?nav=天津数据" class="feature-card-link"><div class="feature-card"><div class="icon">\U0001f4ca</div><div class="title">天津数据浏览器</div><div class="desc">{tj_uni}所大学 x {tj_records}条<br>专业录取记录</div></div></a>', unsafe_allow_html=True)
    with col3:
        st.markdown(f'<a href="/?nav=录取分数" class="feature-card-link"><div class="feature-card"><div class="icon">\U0001f4c8</div><div class="title">录取分数</div><div class="desc">基于2023-2025三年位次<br>的正态分布概率</div></div></a>', unsafe_allow_html=True)

    st.markdown("<div class=section-divider></div>", unsafe_allow_html=True)

    # —— 规划工具入口 ———————————————————
    st.markdown("<div class='section-title'>\U0001f52e 规划工具</div>", unsafe_allow_html=True)
    col1, col2, col3, col4 = st.columns(4)
    career_count = len(MAJOR_CAREERS)
    hot_count = len(HOT_JOBS)
    comp_count = len(COMPANIES)
    with col1:
        st.markdown(f'<a href="/?nav=专业职业" class="feature-card-link"><div class="feature-card"><div class="icon">\U0001f9ed</div><div class="title">专业职业方向</div><div class="desc">{career_count}个专业就业方向/薪资/考公<br>查考研方向与就业去向</div></div></a>', unsafe_allow_html=True)
    with col2:
        st.markdown(f'<a href="/?nav=热门职业" class="feature-card-link"><div class="feature-card"><div class="icon">\U0001f525</div><div class="title">热门职业排行</div><div class="desc">{hot_count}个热门职位<br>BOSS/猎聘/脉脉数据</div></div></a>', unsafe_allow_html=True)
    with col3:
        st.markdown(f'<a href="/?nav=企业库" class="feature-card-link"><div class="feature-card"><div class="icon">\U0001f3e2</div><div class="title">企业库</div><div class="desc">{comp_count}家央企/国企/民企/独角兽<br>校招目标院校与专业</div></div></a>', unsafe_allow_html=True)
    with col4:
        st.markdown(f'<a href="/?nav=生涯规划" class="feature-card-link"><div class="feature-card"><div class="icon">❓</div><div class="title">生涯规划</div><div class="desc">八连问帮你<br>缩小选择范围</div></div></a>', unsafe_allow_html=True)

    st.markdown("<div class=section-divider></div>", unsafe_allow_html=True)

    # —— 最近更新 —————————————————————
    logs = session.execute(_sql("""
        SELECT u.name, c.finished_at, c.majors_count, c.depts_count, c.crawler_name
        FROM crawl_logs c JOIN universities u ON c.university_id=u.id
        WHERE c.status='success' ORDER BY c.finished_at DESC LIMIT 8
    """)).all()

    # 新闻联播统计
    news_days = 0
    news_total = 0
    news_latest = ""
    news_path = os.path.join(os.path.dirname(__file__), "..", "data", "news_transcripts.json")
    if os.path.exists(news_path):
        with open(news_path, "r", encoding="utf-8") as f:
            ndata = _json.load(f)
            news_days = len(ndata)
            news_total = sum(len(d.get("headlines", [])) for d in ndata)
            news_latest = ndata[0]["date"] if ndata else ""

    # 政府工作报告统计
    gov_provs = 0
    gov_total = 0
    gov_path = os.path.join(os.path.dirname(__file__), "..", "data", "gov_reports.json")
    if os.path.exists(gov_path):
        with open(gov_path, "r", encoding="utf-8") as f:
            gdata = _json.load(f)
            gov_total = len(gdata)
            gov_provs = len(set(e.get("province", "") for e in gdata))

    st.markdown("<div class='section-title'>\U0001f504 最近数据采集</div>", unsafe_allow_html=True)
    col1, col2, col3, col4 = st.columns(4)
    col1.markdown(f"<div class=metric-card><div class='num blue'>{news_days}</div><div class=label>新闻联播 · {news_total}条</div></div>", unsafe_allow_html=True)
    col2.markdown(f"<div class=metric-card><div class='num green'>{gov_total}</div><div class=label>政府工作报告 · {gov_provs}省市</div></div>", unsafe_allow_html=True)
    col3.markdown(f"<div class=metric-card><div class='num purple'>{comp_count}</div><div class=label>企业库 · {sum(1 for c in COMPANIES if c.get('description'))}家有简介</div></div>", unsafe_allow_html=True)

    if news_latest:
        col4.markdown(f"<div class=metric-card><div class='num gold'>{news_latest[:4]}-{news_latest[4:6]}-{news_latest[6:8]}</div><div class=label>最新新闻日期</div></div>", unsafe_allow_html=True)

    if logs:
        st.markdown("**大学爬虫日志**")
        for name, ts, mc, dc, cn in logs:
            ts_str = ts.strftime("%m-%d %H:%M") if hasattr(ts, 'strftime') else str(ts)[:16]
            st.markdown(f"- **{name}**  {ts_str}  ({dc}学院 {mc}专业)")
'''

new_section = '''    # ── 今日动态 ────────────────────────────────────
    # 读取各爬虫最新数据
    _news_path2 = os.path.join(os.path.dirname(__file__), "..", "data", "news_transcripts.json")
    _news_days = 0
    _news_latest_date = ""
    if os.path.exists(_news_path2):
        try:
            with open(_news_path2, "r", encoding="utf-8") as _f:
                _nd = _json.load(_f)
                _news_days = len(_nd)
                _news_latest_date = _nd[0]["date"] if _nd else ""
        except: pass

    _moe_signal = 0
    _moe_path2 = os.path.join(os.path.dirname(__file__), "..", "data", "moe_policy.json")
    if os.path.exists(_moe_path2):
        try:
            with open(_moe_path2, "r", encoding="utf-8") as _f:
                _md = _json.load(_f)
                _moe_signal = len(_md[-1].get("results", [])) if _md else 0
        except: pass

    _frontier_kw = set()
    _frontier_path2 = os.path.join(os.path.dirname(__file__), "..", "data", "frontier_tech.json")
    if os.path.exists(_frontier_path2):
        try:
            with open(_frontier_path2, "r", encoding="utf-8") as _f:
                _fd = _json.load(_f)
                if _fd:
                    for r in _fd[-1].get("results", []):
                        _frontier_kw.update(r.get("keywords", []))
        except: pass

    # 热门关键词标签
    _all_hotspots = get_policy_hotspots(3)
    _hot_kws = [h["keyword"] for h in _all_hotspots.get("hotspots", [])[:6]]

    st.markdown("<div class='section-title'>📡 今日动态</div>", unsafe_allow_html=True)
    _summary_parts = []
    if _news_days:
        _summary_parts.append(f"📰 新闻联播 {_news_days}天")
    if _hot_kws:
        _summary_parts.append(f"🔥 {len(_hot_kws)}个政策热点")
    if _moe_signal:
        _summary_parts.append(f"🏛 教育部 {_moe_signal}条信号")
    if _frontier_kw:
        _summary_parts.append(f"🔬 前沿产业 {len(_frontier_kw)}个关键词")

    if _summary_parts:
        st.caption(" · ".join(_summary_parts))

    # 政策热点标签行
    if _hot_kws:
        _tag_html = "".join(
            f'<span style="display:inline-block;background:#e8e4dc;color:#5c5a54;border-radius:4px;'
            f'padding:0.15rem 0.7rem;margin:0.2rem 0.3rem;font-size:0.85rem;font-weight:500;">'
            f'{kw}</span>' for kw in _hot_kws
        )
        st.markdown(f'<div style="margin:0.3rem 0 0.5rem 0;">{_tag_html}</div>', unsafe_allow_html=True)

    # 产业前沿关键词
    if _frontier_kw:
        _ftag = "".join(
            f'<span style="display:inline-block;background:#f0eee8;color:#7a8fa6;border-radius:4px;'
            f'padding:0.1rem 0.5rem;margin:0.15rem 0.2rem;font-size:0.8rem;">'
            f'#{kw}</span>' for kw in sorted(_frontier_kw)[:8]
        )
        st.markdown(f'<div style="font-size:0.8rem;color:#8a8680;">前沿关注：{_ftag}</div>', unsafe_allow_html=True)

    st.markdown("<div class=section-divider></div>", unsafe_allow_html=True)

    # ── 快捷入口（紧凑两行） ────────────────────────
    career_count = len(MAJOR_CAREERS)
    hot_count = len(HOT_JOBS)
    comp_count = len(COMPANIES)
    st.markdown("<div class='section-title'>🎯 快捷入口</div>", unsafe_allow_html=True)
    _cols = st.columns(4)
    with _cols[0]:
        st.markdown(f'<a href="/?nav=天津推荐" class="feature-card-link"><div class="feature-card" style="padding:0.6rem 0.8rem;"><div class="icon" style="font-size:1.1rem;">🎯</div><div class="title" style="font-size:0.85rem;">天津智能推荐</div></div></a>', unsafe_allow_html=True)
    with _cols[1]:
        st.markdown(f'<a href="/?nav=天津数据" class="feature-card-link"><div class="feature-card" style="padding:0.6rem 0.8rem;"><div class="icon" style="font-size:1.1rem;">📊</div><div class="title" style="font-size:0.85rem;">天津数据浏览器</div></div></a>', unsafe_allow_html=True)
    with _cols[2]:
        st.markdown(f'<a href="/?nav=录取分数" class="feature-card-link"><div class="feature-card" style="padding:0.6rem 0.8rem;"><div class="icon" style="font-size:1.1rem;">📈</div><div class="title" style="font-size:0.85rem;">录取分数/概率</div></div></a>', unsafe_allow_html=True)
    with _cols[3]:
        st.markdown(f'<a href="/?nav=智能填报" class="feature-card-link"><div class="feature-card" style="padding:0.6rem 0.8rem;"><div class="icon" style="font-size:1.1rem;">🤖</div><div class="title" style="font-size:0.85rem;">智能填报方案</div></div></a>', unsafe_allow_html=True)

    _cols2 = st.columns(4)
    with _cols2[0]:
        st.markdown(f'<a href="/?nav=专业职业" class="feature-card-link"><div class="feature-card" style="padding:0.6rem 0.8rem;"><div class="icon" style="font-size:1.1rem;">🧭</div><div class="title" style="font-size:0.85rem;">专业职业方向</div></div></a>', unsafe_allow_html=True)
    with _cols2[1]:
        st.markdown(f'<a href="/?nav=企业库" class="feature-card-link"><div class="feature-card" style="padding:0.6rem 0.8rem;"><div class="icon" style="font-size:1.1rem;">🏢</div><div class="title" style="font-size:0.85rem;">企业库({comp_count}家)</div></div></a>', unsafe_allow_html=True)
    with _cols2[2]:
        st.markdown(f'<a href="/?nav=热门职业" class="feature-card-link"><div class="feature-card" style="padding:0.6rem 0.8rem;"><div class="icon" style="font-size:1.1rem;">🔥</div><div class="title" style="font-size:0.85rem;">热门职业排行</div></div></a>', unsafe_allow_html=True)
    with _cols2[3]:
        st.markdown(f'<a href="/?nav=生涯规划" class="feature-card-link"><div class="feature-card" style="padding:0.6rem 0.8rem;"><div class="icon" style="font-size:1.1rem;">❓</div><div class="title" style="font-size:0.85rem;">生涯规划测评</div></div></a>', unsafe_allow_html=True)

    st.markdown("<div class=section-divider></div>", unsafe_allow_html=True)

    # ── 数据大盘（折叠） ────────────────────────────
    with st.expander("📊 数据大盘 — 系统数据全景", expanded=False):
        col1, col2, col3, col4, col5 = st.columns(5)
        col1.markdown(f"<div class=metric-card><div class='num blue' style='font-size:1.3rem;'>{total}</div><div class=label>双一流高校</div></div>", unsafe_allow_html=True)
        col2.markdown(f"<div class=metric-card><div class='num green' style='font-size:1.3rem;'>{with_data}</div><div class=label>已采集详情</div></div>", unsafe_allow_html=True)
        col3.markdown(f"<div class=metric-card><div class='num purple' style='font-size:1.3rem;'>{dept_count}</div><div class=label>学院/系</div></div>", unsafe_allow_html=True)
        col4.markdown(f"<div class=metric-card><div class='num teal' style='font-size:1.3rem;'>{major_count}</div><div class=label>本科专业</div></div>", unsafe_allow_html=True)
        col5.markdown(f"<div class=metric-card><div class='num red' style='font-size:1.3rem;'>{prof_count}</div><div class=label>教师/导师</div></div>", unsafe_allow_html=True)
        col1, col2, col3, col4, col5 = st.columns(5)
        col1.markdown(f"<div class=metric-card><div class='num gold' style='font-size:1.3rem;'>{n985}</div><div class=label>985 高校</div></div>", unsafe_allow_html=True)
        col2.markdown(f"<div class=metric-card><div class='num red' style='font-size:1.3rem;'>{n211}</div><div class=label>211 高校</div></div>", unsafe_allow_html=True)
        col3.markdown(f"<div class=metric-card><div class='num green' style='font-size:1.3rem;'>{ndual}</div><div class=label>双一流</div></div>", unsafe_allow_html=True)
        col4.markdown(f"<div class=metric-card><div class='num blue' style='font-size:1.3rem;'>{eval_count}</div><div class=label>学科评估</div></div>", unsafe_allow_html=True)
        col5.markdown(f"<div class=metric-card><div class='num purple' style='font-size:1.3rem;'>{emp_count}</div><div class=label>就业报告</div></div>", unsafe_allow_html=True)

    st.markdown("<div class=section-divider></div>", unsafe_allow_html=True)
'''

content = content.replace(old_section, new_section)

with open(APP_FILE, "w", encoding="utf-8") as f:
    f.write(content)

print("OK: Dashboard restructured with dynamic feed")
