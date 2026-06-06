#!/usr/bin/env python3
"""登科 — 高考志愿规划平台 (Gaokao Navigator)"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
import pandas as pd
from collections import defaultdict, Counter
from sqlalchemy import func, text as _sql
from core.models import (
    University, Department, SubjectEvaluation, Professor,
    EmploymentReport, AdmissionScore, UniversityTag, get_session, init_db,
    UniversityPurchased, MajorPurchased, AdmissionDataPurchased,
    PURCHASED_COLUMNS_CN,
)
from core.purchased_analysis import tianjin_plan, get_stats, load_admission_records, load_career_tags, get_career_path_summary
from core.career_indicators import get_indicators, get_data_freshness
from core.policy_trends import get_analyzer as get_policy_analyzer
from core.outlook_index import get_index
import plotly.graph_objects as go
import numpy as np
import glob

# ─── 页面配置 ────────────────────────────────────────────
st.set_page_config(page_title="登科 | 高考志愿规划", layout="wide", page_icon="🎓")

# ─── 登科设计系统 V2 — 翻天覆地改版
st.markdown("""<style>
    :root {
        --bg: #f2efe8;
        --card: #faf8f3;
        --card-hover: #f5f0e8;
        --border: #ded9d0;
        --border-light: #e8e4dc;
        --text-primary: #3d3b35;
        --text-secondary: #6b6760;
        --text-muted: #8a8680;
        --accent: #7a8fa6;
        --accent-hover: #6a7f96;
        --cinnabar: #b87a6a;
        --cinnabar-light: #d49a8a;
        --cinnabar-bg: rgba(184, 122, 106, 0.08);
        --jade: #7a9a7a;
        --ink: #2c2a28;
        --gold: #b8a070;
        --sidebar-bg: #e8e4dc;
        --shadow-sm: 0 1px 3px rgba(90, 86, 80, 0.06);
        --shadow-md: 0 4px 12px rgba(90, 86, 80, 0.08);
        --shadow-lg: 0 8px 24px rgba(90, 86, 80, 0.10);
        --radius-sm: 8px;
        --radius-md: 12px;
        --radius-lg: 16px;
    }

    /* ── 全局底色 — 宣纸纹理 ── */
    [data-testid="stAppViewContainer"] {
        background: var(--bg) url("data:image/svg+xml,%3Csvg width='300' height='300' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='paper'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.04' numOctaves='5' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='300' height='300' filter='url(%23paper)' opacity='0.06'/%3E%3C/svg%3E") !important;
        color: var(--text-primary);
    }
    .block-container { padding: 1.8rem 2.5rem !important; max-width: 1400px; margin: 0 auto; }

    /* ── 侧边栏 — 朱砂墨色 ── */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #2c2a28 0%, #3d3b35 100%) !important;
        border-right: none !important;
        box-shadow: 4px 0 20px rgba(0,0,0,0.15);
    }
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] span,
    section[data-testid="stSidebar"] label {
        color: #d4d0c8 !important;
    }
    section[data-testid="stSidebar"] .stSelectbox > div > div {
        background: rgba(255,255,255,0.08) !important;
        border-color: rgba(255,255,255,0.15) !important;
        color: #e8e4dc !important;
    }
    section[data-testid="stSidebar"] .stSelectbox svg { fill: #d4d0c8 !important; }
    section[data-testid="stSidebar"] .stRadio label {
        background: transparent !important;
        padding: 8px 14px !important;
        border-radius: 6px !important;
        transition: all 0.2s ease;
        border: none !important;
        color: #b0aaa0 !important;
        font-size: 0.88rem !important;
    }
    section[data-testid="stSidebar"] .stRadio label:hover {
        background: rgba(184, 122, 106, 0.15) !important;
        color: #e8e4dc !important;
    }
    section[data-testid="stSidebar"] .stRadio div[role="radiogroup"] label[data-testid*="stWidgetLabel"] {
        border-left: 3px solid transparent;
    }
    section[data-testid="stSidebar"] .stRadio div[role="radiogroup"] label[data-testid*="active"] {
        border-left: 3px solid var(--cinnabar) !important;
        background: rgba(184, 122, 106, 0.12) !important;
        color: #f0ece4 !important;
    }
    section[data-testid="stSidebar"] .stButton button {
        background: var(--cinnabar) !important;
        color: white !important;
        border: none !important;
        font-weight: 700;
        border-radius: 4px !important;
        letter-spacing: 1px;
        transition: all 0.2s ease;
    }
    section[data-testid="stSidebar"] .stButton button:hover {
        background: #c88a7a !important;
        box-shadow: 0 4px 12px rgba(184, 122, 106, 0.3);
        transform: translateY(-1px);
    }
    section[data-testid="stSidebar"] hr {
        border-color: rgba(255,255,255,0.08) !important;
        margin: 0.8rem 0 !important;
    }

    /* ── 导航分类标签 ── */
    section[data-testid="stSidebar"] .nav-category {
        font-size: 0.7rem;
        color: #8a8478;
        letter-spacing: 2px;
        padding: 8px 14px 4px;
        font-weight: 600;
        text-transform: uppercase;
    }

    /* ── 排版 ── */
    h1, h2, h3, h4 { color: var(--ink) !important; }
    h1 {
        font-family: 'STKaiti', 'KaiTi', 'Noto Serif SC', 'SimSun', serif !important;
        font-weight: 700 !important;
        font-size: 1.8rem !important;
        letter-spacing: 4px !important;
        border-bottom: 2px solid var(--cinnabar);
        padding-bottom: 8px;
        display: inline-block;
    }
    h2 {
        font-family: 'STKaiti', 'KaiTi', 'Noto Serif SC', 'SimSun', serif !important;
        font-weight: 600 !important;
        font-size: 1.4rem !important;
        letter-spacing: 2px !important;
    }
    h3 {
        font-weight: 700 !important;
        font-size: 1.1rem !important;
        letter-spacing: 0.5px !important;
    }
    .element-container, .stMarkdown, .stText, p, li { color: var(--text-primary); }

    /* ── 板块标题 ── */
    .section-title {
        font-size: 1.05rem; font-weight: 700; color: var(--ink);
        padding: 0 0 2px 16px; margin: 1.8rem 0 1rem 0;
        border-left: 4px solid var(--cinnabar);
        line-height: 1.5;
        font-family: 'STKaiti', 'KaiTi', 'Noto Serif SC', serif;
        letter-spacing: 2px;
    }

    /* ── 隐藏 Streamlit 默认元素 ── */
    header {visibility: hidden; height: 0;}
    #MainMenu {visibility: hidden; display: none;}
    footer {visibility: hidden; display: none;}
    [data-testid="stToolbar"] {display: none !important;}
    [data-testid="stDeployButton"] {display: none !important;}
    .stDeployButton {display: none !important;}

    /* ── Tooltip ── */
    .tip {
        position: relative; display: inline-block;
        border-bottom: 1px dashed var(--border); cursor: help; color: inherit;
    }
    .tip .tip-text {
        visibility: hidden; width: 260px;
        background: #5a5650; color: #f5f2eb;
        text-align: left; border-radius: 6px; padding: 8px 12px;
        position: absolute; z-index: 100; bottom: 130%; left: 50%;
        transform: translateX(-50%); opacity: 0;
        transition: opacity 0.3s; font-size: 0.8rem; line-height: 1.4;
        font-weight: normal; box-shadow: var(--shadow-md); pointer-events: none;
    }
    .tip:hover .tip-text { visibility: visible; opacity: 1; }

    .xref { color: var(--accent); text-decoration: none; border-bottom: 1px dashed var(--accent); cursor: pointer; }
    .xref:hover { color: var(--cinnabar); border-bottom-color: var(--cinnabar); }

    .section-divider {
        margin: 2rem 0; border: none !important;
        height: 1px;
        background: linear-gradient(90deg, transparent, var(--border-light), var(--cinnabar), var(--border-light), transparent) !important;
        opacity: 0.5;
    }

    /* ── 数据看板头部 ── */
    .dashboard-header {
        background: linear-gradient(135deg, #d4dcd0 0%, #dcd8cc 30%, #ded5cc 60%, #e0d8cc 100%);
        border-radius: var(--radius-lg); padding: 2.5rem 3rem; margin-bottom: 2rem;
        position: relative; overflow: hidden;
        box-shadow: 0 2px 12px rgba(90, 86, 80, 0.10);
        border: 1px solid rgba(184, 122, 106, 0.15);
    }
    .dashboard-header::before {
        content: ''; position: absolute; top: -60%; right: -3%;
        width: 450px; height: 450px;
        background: radial-gradient(circle, rgba(184, 122, 106, 0.08) 0%, transparent 60%);
        pointer-events: none; z-index: 0;
    }
    .dashboard-header::after {
        content: ''; position: absolute; bottom: -30%; left: -8%;
        width: 300px; height: 300px;
        background: radial-gradient(circle, rgba(122, 143, 166, 0.08) 0%, transparent 60%);
        pointer-events: none; z-index: 0;
    }
    .dashboard-header h1 {
        color: var(--ink); font-size: 2.2rem; font-weight: 700; margin: 0;
        letter-spacing: 6px; position: relative; z-index: 1;
        font-family: 'STKaiti', 'KaiTi', 'Noto Serif SC', serif !important;
        border-bottom: none; display: block; padding-bottom: 0;
    }
    .dashboard-header p {
        color: var(--text-secondary); margin: 8px 0 0 0; font-size: 0.95rem;
        position: relative; z-index: 1;
    }
    .dashboard-header .badge {
        display: inline-block;
        background: rgba(255,255,255,0.6);
        color: var(--text-primary);
        border-radius: 20px;
        padding: 4px 16px;
        font-size: 0.8rem;
        font-weight: 600;
        margin-right: 8px;
        margin-bottom: 4px;
        backdrop-filter: blur(8px);
        border: 1px solid rgba(184, 122, 106, 0.15);
        transition: all 0.2s ease;
    }
    .dashboard-header .badge:hover {
        background: rgba(255,255,255,0.85);
        border-color: var(--cinnabar);
    }

    /* ── 数据卡片 ── */
    .metric-card {
        background: var(--card) !important;
        border-radius: var(--radius-md); padding: 1.4rem 0.8rem;
        box-shadow: var(--shadow-sm);
        border: 1px solid var(--border) !important;
        text-align: center; position: relative; overflow: hidden;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }
    .metric-card::after {
        content: '';
        position: absolute; bottom: 0; left: 15%; right: 15%;
        height: 3px;
        background: linear-gradient(90deg, transparent, var(--cinnabar), transparent);
        opacity: 0;
        transition: opacity 0.3s ease;
    }
    .metric-card:hover {
        box-shadow: 0 8px 24px rgba(90, 86, 80, 0.12);
        transform: translateY(-4px);
        border-color: var(--cinnabar-light) !important;
    }
    .metric-card:hover::after { opacity: 0.4; }
    .metric-card .num { font-size: 1.8rem; font-weight: 800; line-height: 1.1; display: block; }
    .metric-card .num.gold { color: var(--gold); }
    .metric-card .num.green { color: var(--jade); }
    .metric-card .num.blue { color: var(--accent); }
    .metric-card .num.purple { color: #9a82b0; }
    .metric-card .num.teal { color: #6a9a9a; }
    .metric-card .num.red { color: var(--cinnabar); }
    .metric-card .label { font-size: 0.78rem; color: var(--text-muted); margin-top: 6px; font-weight: 500; display: block; }
    .metric-card .sub { font-size: 0.7rem; color: var(--text-muted); margin-top: 2px; display: block; }

    /* ── 功能卡片 ── */
    .feature-card {
        background: var(--card) !important;
        border-radius: var(--radius-md); padding: 1.8rem 1rem;
        box-shadow: var(--shadow-sm);
        border: 1px solid var(--border) !important;
        text-align: center; cursor: pointer;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        position: relative; overflow: hidden;
    }
    .feature-card::before {
        content: ''; position: absolute; top: 0; left: 0; right: 0; height: 4px;
        background: linear-gradient(90deg, var(--cinnabar), var(--gold));
        opacity: 0; transition: opacity 0.3s ease;
    }
    .feature-card:hover {
        box-shadow: 0 12px 32px rgba(90, 86, 80, 0.12);
        transform: translateY(-6px);
        border-color: var(--cinnabar-light) !important;
    }
    .feature-card:hover::before { opacity: 1; }
    .feature-card-link { text-decoration: none !important; display: block; }
    .feature-card .icon { font-size: 2.4rem; display: block; margin-bottom: 10px; }
    .feature-card .title { font-size: 1rem; font-weight: 700; color: var(--ink); margin-top: 8px; letter-spacing: 0.5px; }
    .feature-card .desc { font-size: 0.75rem; color: var(--text-muted); margin-top: 8px; line-height: 1.6; }

    /* ── 大学标签 ── */
    .tag { display: inline-block; padding: 2px 14px; border-radius: 20px; font-size: 0.72rem; font-weight: 600; margin-right: 4px; letter-spacing: 0.3px; }
    .tag-985 { background: #e8d4c8; color: #6a4a3a; }
    .tag-211 { background: #c8d4e0; color: #3a4a6a; }
    .tag-dual { background: #c8d8c8; color: #3a5a3a; }
    .tag-data { background: #d8dce4; color: #4a5a6a; }

    /* ── 大学详情头部 ── */
    .uni-hero {
        border-radius: var(--radius-lg); padding: 2.5rem; margin-bottom: 1.5rem;
        position: relative; overflow: hidden;
    }
    .uni-hero h1 {
        color: white !important; font-size: 2rem; font-weight: 700; margin: 0;
        position: relative; z-index: 1;
        font-family: 'STKaiti', 'KaiTi', 'Noto Serif SC', serif !important;
        border-bottom: none; display: block;
    }
    .uni-hero p { margin: 8px 0 0 0; font-size: 0.9rem; position: relative; z-index: 1; }
    .uni-hero .badge {
        display: inline-block; background: rgba(255,255,255,0.2);
        color: white; border-radius: 20px; padding: 3px 14px;
        font-size: 0.78rem; font-weight: 500; margin-right: 6px; margin-bottom: 4px;
        backdrop-filter: blur(4px);
    }

    /* ── 数据表格 ── */
    [data-testid="stDataFrame"] {
        color: var(--text-primary); font-size: 0.85rem;
        border-radius: var(--radius-sm); overflow: hidden;
        border: 1px solid var(--border-light);
    }
    [data-testid="stDataFrame"] tr:hover { background-color: #efeae2 !important; }
    .stDataFrame [role="grid"] { background: var(--card); }
    .stDataFrame th {
        color: var(--ink) !important;
        font-weight: 700 !important; font-size: 0.8rem !important;
        letter-spacing: 0.5px;
        background: #eae6dc !important;
        border-bottom: 2px solid var(--cinnabar) !important;
    }
    .stDataFrame td { color: var(--text-primary) !important; }
    .stPopover > div[data-testid="stPopoverBody"] {
        background: var(--card) !important;
        border-color: var(--border) !important;
        border-radius: var(--radius-sm) !important;
        box-shadow: var(--shadow-lg) !important;
    }

    /* ── 通用按钮 ── */
    .stButton > button {
        background: var(--card) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--border) !important;
        border-radius: 6px !important;
        transition: all 0.2s ease;
        font-weight: 500;
        letter-spacing: 0.3px;
    }
    .stButton > button:hover {
        background: var(--cinnabar-bg) !important;
        border-color: var(--cinnabar-light) !important;
        color: var(--cinnabar) !important;
        box-shadow: 0 2px 8px rgba(184, 122, 106, 0.15);
    }
    .stButton > button:active { transform: scale(0.98); }
    [data-testid="baseButton-primary"] {
        background: var(--cinnabar) !important;
        color: white !important;
        border-color: var(--cinnabar) !important;
    }
    [data-testid="baseButton-primary"]:hover {
        background: #c88a7a !important;
    }

    /* ── 警告/信息框 ── */
    .stAlert {
        background: var(--card) !important;
        border-color: var(--border) !important;
        color: var(--text-primary);
        border-radius: var(--radius-sm) !important;
    }
    .stAlert p { color: var(--text-primary); }

    /* ── Tabs ── */
    .stTabs [data-baseweb="tab-list"] {
        background: transparent;
        gap: 0; padding: 0;
        border-bottom: 2px solid var(--border-light);
    }
    .stTabs [data-baseweb="tab"] {
        color: var(--text-muted);
        font-weight: 500;
        padding: 10px 20px;
        transition: all 0.2s ease;
        font-size: 0.9rem;
    }
    .stTabs [data-baseweb="tab"]:hover { color: var(--ink); }
    .stTabs [aria-selected="true"] {
        color: var(--cinnabar) !important;
        font-weight: 700;
        background: var(--cinnabar-bg) !important;
        box-shadow: inset 0 -3px 0 var(--cinnabar);
    }

    /* ── 下载按钮 ── */
    .stDownloadButton button {
        background: var(--accent) !important;
        color: white !important;
        border: none !important;
        border-radius: 6px !important;
    }
    .stDownloadButton button:hover { background: var(--accent-hover) !important; }

    /* ── 折叠面板 ── */
    .streamlit-expanderHeader {
        background-color: var(--card) !important;
        border: 1px solid var(--border-light) !important;
        border-radius: 6px !important;
        font-size: 0.88rem !important;
        padding: 0.5rem 0.8rem !important;
        margin: 0 0 2px 0 !important;
        transition: background 0.15s ease;
    }
    .streamlit-expanderHeader:hover { background-color: var(--card-hover) !important; }
    .streamlit-expanderHeader p { margin: 0 !important; }
    .streamlit-expanderContent {
        background-color: #fcfaf7 !important;
        border: none !important;
        border-bottom: 1px solid var(--border-light) !important;
        border-radius: 0 0 6px 6px !important;
        padding: 0.5rem 0.8rem 0.8rem !important;
        font-size: 0.88rem !important;
    }

    /* ── 输入框 ── */
    .stTextInput input, .stTextArea textarea, .stSelectbox select {
        background: var(--card) !important;
        border-color: var(--border) !important;
        color: var(--text-primary) !important;
        border-radius: 6px !important;
    }
    .stTextInput input:focus, .stTextArea textarea:focus {
        border-color: var(--cinnabar-light) !important;
        box-shadow: 0 0 0 3px rgba(184, 122, 106, 0.1) !important;
    }
    .stMultiSelect > div > div {
        background: var(--card) !important;
        border-color: var(--border) !important;
    }
    .stCheckbox label { color: var(--text-primary) !important; }
    .stCheckbox [data-testid="stWidgetLabel"] { color: var(--text-primary) !important; }

    strong { color: var(--ink); font-weight: 700; }
    a { color: var(--cinnabar); transition: color 0.15s ease; }
    a:hover { color: #c88a7a; }

    .stSpinner > div { border-color: var(--cinnabar) !important; }

    @media (max-width: 768px) {
        .block-container { padding: 1rem !important; }
        .dashboard-header { padding: 1.5rem !important; }
        .dashboard-header h1 { font-size: 1.5rem !important; }
    }
</style>

""", unsafe_allow_html=True)

init_db()
session = get_session()

# 加载大学配色主题
import json as _json
_THEMES_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "uni_themes.json")
UNI_THEMES = {}
if os.path.exists(_THEMES_PATH):
    with open(_THEMES_PATH, "r", encoding="utf-8") as _f:
        UNI_THEMES = _json.load(_f)

# 加载专业-职业方向知识库
_MAJOR_CAREERS_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "major_careers.json")
MAJOR_CAREERS = {}
if os.path.exists(_MAJOR_CAREERS_PATH):
    with open(_MAJOR_CAREERS_PATH, "r", encoding="utf-8") as _f:
        MAJOR_CAREERS = _json.load(_f)

# 加载热门职业数据
_HOT_JOBS_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "hot_jobs.json")
HOT_JOBS = []
if os.path.exists(_HOT_JOBS_PATH):
    with open(_HOT_JOBS_PATH, "r", encoding="utf-8") as _f:
        HOT_JOBS = _json.load(_f)

# 加载企业数据库
_COMPANIES_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "companies.json")
COMPANIES = []
if os.path.exists(_COMPANIES_PATH):
    with open(_COMPANIES_PATH, "r", encoding="utf-8") as _f:
        COMPANIES = _json.load(_f)

# 校招目标企业反向索引 {大学名: [{name, type, category}]}
UNI_RECRUITERS = {}
for _c in COMPANIES:
    _rec = _c.get("recruitment", {}) if isinstance(_c.get("recruitment"), dict) else {}
    for _s in _rec.get("schools", []):
        _s_name = _s.strip()
        if not _s_name:
            continue
        UNI_RECRUITERS.setdefault(_s_name, []).append({
            "name": _c.get("name", ""),
            "type": _c.get("type", ""),
            "category": _c.get("category", ""),
        })


# ── UI 辅助函数 ────────────────────────────────
def tip(text, explanation):
    """返回带浮窗解释的 HTML 文本。"""
    return f'<span class="tip">{text}<span class="tip-text">{explanation}</span></span>'


def xref(text, page_name):
    """返回可点击跳转的交叉引用超链接。"""
    return f'<a href="/?nav={page_name}" class="xref">{text}</a>'


# ── 在页面加载时处理导航跳转 ──────────────────
if "_nav_to" not in st.session_state:
    st.session_state["_nav_to"] = ""
_nav_param = st.query_params.get("nav")
if _nav_param:
    st.session_state["_nav_to"] = _nav_param
    _search_q = st.query_params.get("q")
    if _search_q:
        st.session_state["_search_q"] = _search_q
    st.query_params.clear()


def get_uni_theme(name):
    t = UNI_THEMES.get(name, {})
    grad = t.get("gradient", "linear-gradient(135deg, #1a237e 0%, #3949ab 50%, #5c6bc0 100%)")
    primary = t.get("primary", "#3949ab")
    utype = t.get("type", "综合")
    # 查找本地缓存图片
    img = None
    safe = name.replace('/', '_').replace('\\', '_').replace(':', '_').replace('*', '_').replace('?', '_').replace('"', '_').replace('<', '_').replace('>', '_').replace('|', '_')
    img_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "uni_images")
    for ext in (".jpg", ".jpeg", ".png"):
        p = os.path.join(img_dir, safe + ext)
        if os.path.exists(p):
            with open(p, "rb") as f:
                import base64 as b64
                img = b64.b64encode(f.read()).decode()
            break
    return grad, primary, utype, img

# ════════════════════════════════════════ 数据看板

def get_policy_hotspots(days=7):
    """读取最近 N 天新闻分析，聚合政策热点及匹配的优势学科。"""
    import json, os
    from collections import Counter
    analysis_dir = os.path.join(os.path.dirname(__file__), "..", "data", "news_analysis")
    map_path = os.path.join(os.path.dirname(__file__), "..", "data", "policy_discipline_map.json")
    if not os.path.exists(analysis_dir) or not os.path.exists(map_path):
        return {"hotspots": [], "matched_subjects": [], "window": days}

    with open(map_path, "r", encoding="utf-8") as f:
        kw_map = _json.load(f)

    from datetime import datetime as _dt, timedelta
    cutoff = (_dt.now() - timedelta(days=days)).strftime("%Y%m%d")
    files = sorted(os.listdir(analysis_dir))
    recent = [f for f in files if f.endswith(".json") and f[:8] >= cutoff]

    kw_counter = Counter()
    for fn in recent:
        fp = os.path.join(analysis_dir, fn)
        try:
            with open(fp, "r", encoding="utf-8") as f:
                data = _json.load(f)
            for k in data.get("policy_keywords", []):
                kw_counter[k] += 1
        except: pass

    total = max(len(recent), 1)
    hotspots = [{"keyword": k, "count": v, "ratio": round(v / total * 100)} for k, v in kw_counter.most_common(10)]

    # 匹配学科
    subjects = set()
    kw_sources = {}
    for kw in kw_counter:
        if kw in kw_map:
            subjects.update(kw_map[kw])
            for s in kw_map[kw]:
                kw_sources.setdefault(s, []).append(kw)

    # 查询 A/A+ 高校
    from core.models import SubjectEvaluation, University, get_session
    s = get_session()
    matched = []
    for sub in subjects:
        top = s.query(SubjectEvaluation).filter(
            SubjectEvaluation.subject_name == sub,
            SubjectEvaluation.grade.in_(["A+", "A", "A-"])
        ).all()
        if top:
            unis = []
            for ev in top:
                u = s.query(University).filter(University.id == ev.university_id).first()
                if u:
                    unis.append({"id": u.id, "name": u.name, "eval": ev.grade, "round": ev.round_number})
            if unis:
                matched.append({"subject": sub, "keywords": kw_sources.get(sub, []), "universities": sorted(unis, key=lambda x: x["eval"])})
    s.close()

    matched.sort(key=lambda m: len(m["universities"]), reverse=True)
    return {"hotspots": hotspots, "matched_subjects": matched, "window": days}



def show_dashboard():
    # data freshness banner
    from core.data_freshness import get_stale_crawlers
    _stale = get_stale_crawlers()
    if _stale:
        _stale_msgs = []
        for name, info in _stale:
            age = info.get("age", -1)
            if age > 0:
                _stale_msgs.append(f"{name}({age:.0f}天)")
            else:
                _stale_msgs.append(f"{name}(无数据)")
        _banner_text = " 、".join(_stale_msgs)
        st.markdown(
            "<div style='background:#fef3e2;border:1px solid #e6c9a8;border-radius:var(--radius-sm);"
            "padding:0.5rem 1rem;margin-bottom:1rem;font-size:0.88rem;color:#8a6a3a;'>"
            "<span style='font-weight:600;'>⚠️ 数据更新提醒</span> "
            + _banner_text
            + " <a href='/?nav=爬虫管理' style='color:#b87a6a;text-decoration:underline;'>去更新</a>"
            "</div>",
            unsafe_allow_html=True)

    total = session.query(University).count()
    n985 = session.query(University).filter_by(level_985=1).count()
    n211 = session.query(University).filter_by(level_211=1).count()
    ndual = session.query(University).filter_by(level_dual=1).count()
    dept_count = session.execute(_sql("SELECT COUNT(*) FROM departments")).scalar() or 0
    major_count = session.execute(_sql("SELECT COUNT(*) FROM undergrad_majors")).scalar() or 0
    prof_count = session.execute(_sql("SELECT COUNT(*) FROM professors")).scalar() or 0
    eval_count = session.query(SubjectEvaluation).count()
    emp_count = session.query(EmploymentReport).count()
    with_data = session.execute(_sql("""
        SELECT COUNT(*) FROM universities u
        WHERE EXISTS (SELECT 1 FROM departments d WHERE d.university_id=u.id)
           OR EXISTS (SELECT 1 FROM undergrad_majors m WHERE m.university_id=u.id)
    """)).scalar() or 0

    # 购买数据统计
    tj_uni = session.query(UniversityPurchased).count()
    tj_records = session.query(AdmissionDataPurchased).count()

    # ── 头部 ────────────────────────────────────────
    st.markdown("""
    <div class="dashboard-header">
        <h1>🏛️ 登科</h1>
        <p style="font-size:1rem;">数据驱动的志愿填报决策系统 · 为 2029 高考提前准备</p>
        <div style="margin-top:10px;display:flex;gap:8px;flex-wrap:wrap;position:relative;z-index:1;">
            <span class="badge">📈 144 所双一流</span>
            <span class="badge">📊 30 省市政府报告</span>
            <span class="badge">🔍 AI 政策分析</span>
            <span class="badge">📍 天津主力</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── 今日动态 ────────────────────────────────────
    # 读取各爬虫最新输出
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

    if _hot_kws:
        _tag_html = "".join(
            f'<a href="/?nav=搜索&q={kw}" style="display:inline-block;background:#e8e4dc;color:#5c5a54;border-radius:4px;'
            f'padding:0.15rem 0.7rem;margin:0.2rem 0.3rem;font-size:0.85rem;font-weight:500;text-decoration:none;'
            f'cursor:pointer;">'
            f'{kw}</a>' for kw in _hot_kws
        )
        st.markdown(f'<div style="margin:0.3rem 0 0.5rem 0;">{_tag_html}</div>', unsafe_allow_html=True)

    if _frontier_kw:
        _ftag = "".join(
            f'<a href="/?nav=搜索&q={kw}" style="display:inline-block;background:#f0eee8;color:#7a8fa6;border-radius:4px;'
            f'padding:0.1rem 0.5rem;margin:0.15rem 0.2rem;font-size:0.8rem;text-decoration:none;cursor:pointer;">'
            f'#{kw}</a>' for kw in sorted(_frontier_kw)[:8]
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
        st.markdown(f'<a href="/?nav=录取分析" class="feature-card-link"><div class="feature-card" style="padding:0.6rem 0.8rem;"><div class="icon" style="font-size:1.1rem;">📈</div><div class="title" style="font-size:0.85rem;">录取分数/概率</div></div></a>', unsafe_allow_html=True)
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

    _cols3 = st.columns(4)
    with _cols3[0]:
        st.markdown(f'<a href="/?nav=毕业去向" class="feature-card-link"><div class="feature-card" style="padding:0.6rem 0.8rem;"><div class="icon" style="font-size:1.1rem;">🎯</div><div class="title" style="font-size:0.85rem;">毕业去向全景</div></div></a>', unsafe_allow_html=True)
    with _cols3[1]:
        st.markdown(f'<a href="/?nav=前景预测" class="feature-card-link"><div class="feature-card" style="padding:0.6rem 0.8rem;"><div class="icon" style="font-size:1.1rem;">🔮</div><div class="title" style="font-size:0.85rem;">专业前景预测</div></div></a>', unsafe_allow_html=True)
    with _cols3[2]:
        st.markdown(f'<a href="/?nav=保研就业" class="feature-card-link"><div class="feature-card" style="padding:0.6rem 0.8rem;"><div class="icon" style="font-size:1.1rem;">🎓</div><div class="title" style="font-size:0.85rem;">保研就业数据</div></div></a>', unsafe_allow_html=True)
    with _cols3[3]:
        st.markdown(f'<a href="/?nav=参考文章" class="feature-card-link"><div class="feature-card" style="padding:0.6rem 0.8rem;"><div class="icon" style="font-size:1.1rem;">📚</div><div class="title" style="font-size:0.85rem;">参考文章</div></div></a>', unsafe_allow_html=True)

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

    # ── 政策热点 ──
    st.markdown("<div class=section-divider></div>", unsafe_allow_html=True)
    st.markdown("<div class='section-title'>🔥 政策热点 · 优势学科匹配</div>", unsafe_allow_html=True)
    hotspots_7d = get_policy_hotspots(7)
    if hotspots_7d["hotspots"]:
        tags = "".join(
            f'<a href="/?nav=搜索&q={h["keyword"]}" style="display:inline-block;background:#e8e4dc;color:#5c5a54;border-radius:4px;'
            f'padding:0.15rem 0.7rem;margin:0.2rem 0.3rem;font-size:0.85rem;font-weight:500;text-decoration:none;cursor:pointer;">'
            f'{h["keyword"]} <span style="color:#8a8680;font-weight:400;">{h["count"]}次</span></a>'
            for h in hotspots_7d["hotspots"]
        )
        st.markdown(f'<div style="margin:0.5rem 0;"><strong>当前热点：</strong>{tags}</div>', unsafe_allow_html=True)

        if hotspots_7d["matched_subjects"]:
            with st.expander("查看匹配的优势学科和高校", expanded=False):
                for m in hotspots_7d["matched_subjects"][:8]:
                    uni_str = " / ".join(f'{u["name"]}({u["eval"]})' for u in m["universities"][:5])
                    kw_tags = " ".join(f'<span style="color:#8a8680;font-size:0.75rem;">#{k}</span>' for k in m["keywords"])
                    st.markdown(
                        f'<div style="background:#faf8f3;border:1px solid #ded9d0;border-radius:6px;'
                        f'padding:0.4rem 0.7rem;margin:0.3rem 0;font-size:0.85rem;">'
                        f'<strong>{m["subject"]}</strong> — {uni_str}<br>'
                        f'<span style="font-size:0.75rem;color:#8a8680;">{kw_tags}</span></div>',
                        unsafe_allow_html=True
                    )
        st.caption("基于近7天新闻联播 AI 分析，数据自动更新")
    else:
        st.caption("暂无热点数据（请先运行 scripts/analyze_news.py --backfill）")

    
    # ── 综合前景指数（企业需求 + 政策热度 + 考公友好）──
    st.markdown("<div class=section-divider></div>", unsafe_allow_html=True)
    st.markdown("<div class='section-title'>📊 综合就业前景指数</div>", unsafe_allow_html=True)
    st.caption("企业校招需求量 + 新闻联播政策热度 + 考公岗位数 三重信号加权融合（企业 50% / 政策 30% / 考公 20%）")
    _outlook = get_index()
    _oi_result = _outlook.compute()
    _view_mode = st.radio("查看方式", ["综合前景排行", "仅企业需求", "仅政策热度"], horizontal=True, label_visibility="collapsed", key="outlook_view")
    if _view_mode == "仅企业需求":
        _oi_sorted = sorted(_oi_result, key=lambda x: x["企业需求"], reverse=True)
    elif _view_mode == "仅政策热度":
        _oi_sorted = sorted(_oi_result, key=lambda x: x["政策热度"], reverse=True)
    else:
        _oi_sorted = _oi_result
    _oi_rows = []
    for _i, _r in enumerate(_oi_sorted[:], 1):
        _sig = _r.get("信号", "")
        _oi_rows.append({"序号": _i, "专业": _r["专业"], "综合前景": _r["综合前景"], "企业需求": _r["企业需求"], "政策热度": _r["政策热度"], "考公友好": _r["考公友好"], "信号": _sig})
    if _oi_rows:
        st.dataframe(pd.DataFrame(_oi_rows), use_container_width=True, hide_index=True,
                     column_config={
                         "综合前景": st.column_config.NumberColumn(width="small", format="%.1f"),
                         "企业需求": st.column_config.NumberColumn(width="small", format="%.1f"),
                         "政策热度": st.column_config.NumberColumn(width="small", format="%.1f"),
                         "考公友好": st.column_config.NumberColumn(width="small", format="%.1f"),
                         "信号": st.column_config.TextColumn(width="medium"),
                     })
    st.caption("数据来源：299家企业校招需求 / 新闻联播AI分析(147天) / 国家公务员专业目录")

    # ── 政策热点标签 → 点击跳转 ──
    _trend_a = get_policy_analyzer()
    _trend_r = _trend_a.analyze()
    if _trend_r["discipline_trends"]:
        st.markdown("<div class='section-title' style='margin-top:1rem;'>🎯 政策热点学科 · 点击查看详情</div>", unsafe_allow_html=True)
        _hot_discs = list(_trend_r["discipline_trends"].items())[:12]
        _tags_html = "<div style='display:flex;flex-wrap:wrap;gap:6px;margin-bottom:8px;'>"
        for _disc, _tv in _hot_discs:
            _icon3 = {"升温": "🔥", "降温": "💨", "稳定": "➕"}.get(_tv["trend"], "❓")
            _tags_html += f"<span style='background:#e8e4dc;padding:4px 12px;border-radius:12px;font-size:13px;color:#3d3b35;'>{_icon3} {_disc}</span>"
        _tags_html += "</div>"
        st.markdown(_tags_html, unsafe_allow_html=True)
        st.caption("基于新闻联播政策关键词频次变化映射到 86 个学科 | 🔥升温 💨降温 ➕稳定")

    # ── 行业风向标：招聘市场需求 ──
    st.markdown("<div class=section-divider></div>", unsafe_allow_html=True)
    st.markdown("<div class='section-title'>🧭 行业风向标 · 招聘市场需求</div>", unsafe_allow_html=True)
    st.caption("应届生薪资参考 × 企业校招需求 × 保研就业质量 三源融合")
    _jm_path = os.path.join(os.path.dirname(__file__), "..", "data", "job_market.json")
    if os.path.exists(_jm_path):
        with open(_jm_path, "r", encoding="utf-8") as _f:
            _jm = _json.load(_f)
        _tab_s, _tab_e, _tab_q = st.tabs(["💰 应届生薪资排行", "🏢 企业需求岗位", "🎓 就业质量"])
        with _tab_s:
            _sr = _jm.get("salary_reference", {})
            _top_salaries = _sr.get("top_majors", [])
            if _top_salaries:
                _sdf = pd.DataFrame([{
                    "排名": i + 1,
                    "专业": r["major"],
                    "平均月薪(元)": r["salary"],
                    "所属领域": r["category"],
                } for i, r in enumerate(_top_salaries)])
                st.caption(f"数据来源：{_sr.get('source', '')} · {_sr.get('note', '')} · 全国本科应届生平均 {_sr.get('national_avg', 0)} 元/月")
                st.dataframe(_sdf, use_container_width=True, hide_index=True,
                             column_config={
                                 "平均月薪(元)": st.column_config.NumberColumn(width="small", format="%d"),
                             })
                # Industry salary
                _by_ind = _sr.get("by_industry", [])
                if _by_ind:
                    st.markdown("##### 行业平均起薪")
                    _idf = pd.DataFrame([{
                        "行业": r["industry"],
                        "平均月薪(元)": r["avg_salary"],
                        "增长前景": r["growth"],
                    } for r in _by_ind])
                    st.dataframe(_idf, use_container_width=True, hide_index=True,
                                 column_config={
                                     "平均月薪(元)": st.column_config.NumberColumn(width="small", format="%d"),
                                     "增长前景": st.column_config.TextColumn(width="small"),
                                 })
        with _tab_e:
            _ed = _jm.get("enterprise_demand", {})
            _top_majors = _ed.get("top_majors", [])
            if _top_majors:
                _edf = pd.DataFrame([{
                    "序号": i + 1,
                    "专业": m["major"],
                    "需求企业数": m["company_count"],
                    "占比": f"{m['company_count'] / _ed.get('total_companies', 0) * 100:.1f}%",
                } for i, m in enumerate(_top_majors[:20])])
                st.caption(f"基于 {_ed.get('total_companies', 0)} 家企业校招专业需求统计")
                st.dataframe(_edf, use_container_width=True, hide_index=True)
        with _tab_q:
            _eq = _jm.get("employment_quality", {})
            if _eq:
                _baoyan = _eq.get("top_baoyan_rates", [])
                if _baoyan:
                    _bdf = pd.DataFrame([{
                        "排名": i + 1,
                        "大学": r["school"],
                        "保研率": f"{r['rate']:.1f}%",
                    } for i, r in enumerate(_baoyan[:15])])
                    st.caption(f"涵盖 {_eq.get('schools_with_baoyan', 0)} 所高校 · A类学科 {_eq.get('a_class_disciplines', 0)} 个")
                    st.dataframe(_bdf, use_container_width=True, hide_index=True)
    else:
        st.caption("暂无招聘市场数据（请先运行 scripts/crawl_job_market.py）")

    # ── 数据时效 ──
    _fresh = get_data_freshness()
    _fresh_parts = []
    for _k, _v in sorted(_fresh.items()):
        _d = _v.get("date", "")
        _age = _v.get("days_old", 0)
        if isinstance(_age, (int, float)) and _age > 0:
            _fresh_parts.append(f"{_k}: {_d}({_age:.0f}天前)")
        else:
            _fresh_parts.append(f"{_k}: {_d}")
    if _fresh_parts:
        st.caption("📅 数据时效 " + " | ".join(_fresh_parts))

st.caption("🚀 目标是 2029 高考 · 提前三年用数据说话")


# ════════════════════════════════════════ 大学库
def show_universities():
    st.markdown("## 大学库")
    df = _load_universities()

    col_search, col_level, col_prov, col_type, col_sort = st.columns([2, 1.5, 1.5, 1.5, 1])
    with col_search:
        search = st.text_input("🔍", placeholder="搜索大学名称 / 简称…", label_visibility="collapsed")
    with col_level:
        level_filter = st.selectbox("层次", ["全部", "985", "211", "双一流", "本科", "专科"], label_visibility="collapsed")
    with col_prov:
        provinces = sorted(df["省份"].unique())
        prov_filter = st.selectbox("省份", ["全部"] + provinces, label_visibility="collapsed")
    with col_type:
        types = sorted([t for t in df["类型"].unique() if t])
        type_filter = st.selectbox("类型", ["全部"] + types, label_visibility="collapsed")
    with col_sort:
        sort_by = st.selectbox("排序", ["默认", "名称", "省份", "软科排名", "A+学科"], label_visibility="collapsed")

    def _match(row):
        if level_filter == "全部": pass
        elif level_filter == "985" and row["level_985"]: pass
        elif level_filter == "211" and row["level_211"]: pass
        elif level_filter == "双一流" and row["level_dual"]: pass
        elif level_filter == "本科" and row["层次"] == "本科": pass
        elif level_filter == "专科" and row["层次"] == "专科": pass
        else: return False
        if type_filter != "全部" and row["类型"] != type_filter:
            return False
        return True

    filtered = df[df.apply(_match, axis=1)]
    if search:
        filtered = filtered[filtered["name"].str.contains(search, na=False) | filtered["alias"].str.contains(search, na=False)]
    if prov_filter != "全部":
        filtered = filtered[filtered["省份"] == prov_filter]

    if sort_by == "名称":
        filtered = filtered.sort_values("name")
    elif sort_by == "省份":
        filtered = filtered.sort_values(["省份", "name"])
    elif sort_by == "软科排名":
        filtered = filtered[filtered["软科排名"] != ""].sort_values("软科排名", ascending=True) if filtered["软科排名"].nunique() > 1 else filtered
    elif sort_by == "A+学科":
        filtered = filtered.sort_values("A+学科", ascending=False)

    filtered["数据"] = filtered["has_data"].apply(lambda x: "已采集" if x else "待采集")
    # 院校质量评级
    from core.school_rating import get_school_rating_name
    def _fmt_rating(n):
        r = get_school_rating_name(n)
        icon = {"优质": "🟢", "中等": "🟡", "需留意": "🔴"}.get(r["level"], "⚪")
        return f"{icon} {r['level']}({r['score']})"
    filtered["质量评级"] = filtered["name"].apply(_fmt_rating)

    cols = ["name", "alias", "标签", "省份", "类型", "保研率", "软科排名", "质量评级", "数据"]
    labels = ["大学名称", "简称", "标签", "省份", "类型", "保研率", "软科排名", "质量评级", "数据"]
    display = filtered[cols].copy()
    display.columns = labels
    display.insert(0, "序号", range(1, len(display) + 1))

    sel = st.dataframe(display, use_container_width=True, hide_index=True, height=380,
                       on_select="rerun", selection_mode="single-row",
                       column_config={
                           "质量评级": st.column_config.TextColumn(
                               help="基于就业率+保研率+学科实力三项加权: ≥70优质 | 50-69中等 | <50需留意"),
                       })
    st.caption("共 %d 所（点击行查看详情）" % len(filtered))

    if sel.get("selection", {}).get("rows"):
        idx = sel["selection"]["rows"][0]
        detail = filtered.iloc[idx]
        uid = int(detail["id"])
        u = session.query(University).get(uid)

        # 获取主题色+背景图
        gradient, primary, utype, bg_img = get_uni_theme(u.name)
        baoyan = detail["保研率"] if detail["保研率"] != "-" else "暂无"

        # 院校质量评级
        from core.school_rating import get_school_rating_name
        _srating = get_school_rating_name(u.name)
        _sicon = {"优质": "🟢", "中等": "🟡", "需留意": "🔴"}.get(_srating["level"], "⚪")
        _sbadge = f"{_sicon} {_srating['level']} {_srating['score']}分"
        # 构建 tooltip 详情
        _stips = []
        for _k, _v in _srating.get("detail", {}).items():
            _raw = _v.get("raw", "")
            _sc = _v.get("score", 0)
            _mx = _v.get("max", 0)
            if isinstance(_raw, dict):
                _raw_str = ", ".join(f"{kk}:{vv}" for kk, vv in _raw.items())
            else:
                _raw_str = str(_raw)
            _stips.append(f"{_k}:{_sc}/{_mx}({_raw_str})")
        _stooltip = " | ".join(_stips)

        # ── 英雄区 ────────────────────────────────
        bg_style = f"background: {gradient};"
        if bg_img:
            bg_style = f"background: linear-gradient(rgba(0,0,0,0.4), rgba(0,0,0,0.4)), url(data:image/jpeg;base64,{bg_img}) center/cover;"

        st.markdown(f"""
        <div class="uni-hero" style="{bg_style}">
            <h1>{u.name}</h1>
            <p>
                <span class="badge">{detail['标签']}</span>
                <span class="badge">{detail.get('类型', '')}</span>
                <span class="badge">{detail['省份']}</span>
                <span class="badge">A+ {detail['A+学科']}</span>
                <span class="badge">保研 {baoyan}</span>
                {f'<span class="badge">软科 {detail["软科排名"]}</span>' if detail.get('软科排名') else ''}
                {f'<span class="badge">{detail["城市等级"]}</span>' if detail.get('城市等级') else ''}
                {f'<span class="badge">{detail["办学性质"]}</span>' if detail.get('办学性质') else ''}
                <span class="badge" title="{_stooltip}">{_sbadge}</span>
            </p>
        </div>
        """, unsafe_allow_html=True)

        # ── 核心指标 ──────────────────────────────
        ruanke_str = str(u.ruanke_rank) if u.ruanke_rank else "-"
        col1, col2, col3, col4, col5 = st.columns(5)
        col1.metric("A+学科", detail["A+学科"])
        col2.metric("A类学科", detail["A类学科"])
        col3.metric("保研率", baoyan)
        col4.metric("软科排名", ruanke_str)
        col5.metric("成立年份", u.established_year or "-")

        # ── 链接 ──────────────────────────────────
        col1, col2, col3 = st.columns(3)
        if u.website: col1.markdown(f"🌐 [官网](https://{u.website})")
        if u.enrollment_website: col2.markdown(f"📚 [本科招生](https://{u.enrollment_website})")
        if u.graduate_website: col3.markdown(f"🎓 [研究生招生](https://{u.graduate_website})")

        # ── 简介 ──────────────────────────────────
        if u.intro:
            with st.expander("📖 学校简介"):
                st.write(u.intro)

        # ── 购买数据增强信息 ──────────────────────────
        extra_info = []
        if u.affiliation: extra_info.append(("隶属", u.affiliation))
        if u.uni_type: extra_info.append(("类型", u.uni_type))
        if u.city_level: extra_info.append(("城市等级", u.city_level))
        if u.ownership: extra_info.append(("办学性质", u.ownership))
        if u.edu_level: extra_info.append(("学历层次", u.edu_level))
        if u.university_code: extra_info.append(("院校代码", u.university_code))
        if u.master_count: extra_info.append(("硕士点", f"{u.master_count}个"))
        if u.doctor_count: extra_info.append(("博士点", f"{u.doctor_count}个"))
        if u.history_renamed: extra_info.append(("更名历史", u.history_renamed))
        if extra_info:
            st.markdown("<div class=detail-section><h4>院校信息</h4></div>", unsafe_allow_html=True)
            info_html = " | ".join(f"<strong>{k}:</strong> {v}" for k, v in extra_info)
            st.markdown(f"<div style='font-size:0.85rem;color:#555;'>{info_html}</div>", unsafe_allow_html=True)

        # 转专业政策
        if u.transfer_policy:
            with st.expander("📋 转专业政策"):
                st.write(u.transfer_policy)

        # 硕博专业
        if u.master_majors:
            with st.expander(f"🎓 硕士专业（{u.master_count}个）"):
                st.write(u.master_majors)
        if u.doctor_majors:
            with st.expander(f"🔬 博士专业（{u.doctor_count}个）"):
                st.write(u.doctor_majors)

            # 特色标签
            tags = session.query(UniversityTag).filter_by(university_id=uid).all()
            if tags:
                tag_html = "".join([
                    f"<span class='tag tag-data'>{t.tag}</span>" for t in tags
                ])
                st.markdown(f"<div style='margin:8px 0'>{tag_html}</div>", unsafe_allow_html=True)

            # 政策热点匹配标签
            hots = get_policy_hotspots(30)
            if hots["matched_subjects"]:
                uni_evals = session.query(SubjectEvaluation).filter(
                    SubjectEvaluation.university_id == uid,
                    SubjectEvaluation.grade.in_(["A+", "A", "A-"])
                ).all()
                uni_subjects = {e.subject_name for e in uni_evals}
                policy_tags = []
                for m in hots["matched_subjects"]:
                    if m["subject"] in uni_subjects:
                        for kw in m["keywords"]:
                            policy_tags.append(kw)
                if policy_tags:
                    unique_tags = list(dict.fromkeys(policy_tags))[:5]
                    tag_html2 = "".join(
                        f'<span class="tag" style="background:#e0e6dc;color:#3d5a3d;border-color:#b8c9b0;">{t}</span>'
                        for t in unique_tags
                    )
                    st.markdown(f"<div style='margin:8px 0'><span style='font-size:0.75rem;color:#8a8680;margin-right:6px;'>政策热点</span>{tag_html2}</div>", unsafe_allow_html=True)

            # 校招目标企业
            _recruiters = UNI_RECRUITERS.get(u.name, [])
            if _recruiters:
                st.markdown("<div class='section-title' style='font-size:0.95rem;margin-top:1rem;'>🏢 校招目标企业</div>", unsafe_allow_html=True)
                st.caption(f"已加载 {len(_recruiters)} 家校招企业数据")
                # 按类型逐个展示（并列关系）
                _type_order = {"央企": 0, "国企": 1, "民企": 2, "独角兽": 3, "合资": 4, "外企": 5}
                _recruiters.sort(key=lambda x: (_type_order.get(x["type"], 9), x["name"]))
                _type_groups = {}
                for _r in _recruiters:
                    _type_groups.setdefault(_r["type"], []).append(_r["name"])
                for _t in ["央企", "国企", "民企", "独角兽", "合资", "外企"]:
                    if _t not in _type_groups:
                        continue
                    _names = "、".join(_type_groups[_t][:15])
                    _more = len(_type_groups[_t]) - 15
                    _suffix = f" …等{_more}家" if _more > 0 else ""
                    st.markdown(f"**{_t}** {_names}{_suffix}")
                    st.caption(f"共 {len(_recruiters)} 家企业将 {u.name} 列为校招目标院校")

            # 学院列表（有数据才展示）
            depts = session.query(Department).filter_by(university_id=uid).order_by(Department.name).all()
            majors = session.execute(_sql("SELECT name, category FROM undergrad_majors WHERE university_id=:uid ORDER BY name"), {"uid": uid}).all()
            if depts:
                st.markdown("<div class=detail-section><h4>学院列表</h4></div>", unsafe_allow_html=True)
                st.write("、".join([d.name for d in depts[:20]]))
                if len(depts) > 20:
                    st.caption("…共%d个学院" % len(depts))
            if majors:
                st.markdown("<div class=detail-section><h4>本科专业</h4></div>", unsafe_allow_html=True)
                # 展示专业列表 + 就业指标（前25个）
                ind_sys = get_indicators()
                major_rows = []
                for m in majors[:25]:
                    ind = ind_sys.all_indicators(m[0])
                    risk_icon = {"low": "🟢", "medium": "🟡", "high": "🔴"}.get(ind["risk_level"], "⚪")
                    risk_label = {"low": "低风险", "medium": "中等", "high": "高风险"}.get(ind["risk_level"], "")
                    major_rows.append({
                        "专业": m[0], "门类": m[1] or "",
                        "企业需求": ind["enterprise_demand"], "考公岗位": ind["civil_service_posts"],
                        "深造压力": f"{ind['grad_pressure']}/100",
                        "风险等级": f"{risk_icon} {risk_label}",
                    })
                if major_rows:
                    st.dataframe(pd.DataFrame(major_rows), use_container_width=True, hide_index=True,
                                 column_config={
                                     "企业需求": st.column_config.NumberColumn(width="small"),
                                     "考公岗位": st.column_config.NumberColumn(width="small"),
                                     "深造压力": st.column_config.TextColumn(width="small"),
                                     "风险等级": st.column_config.TextColumn(width="small"),
                                 })
                if len(majors) > 25:
                    st.caption("…共%d个专业，仅显示前25个" % len(majors))

            # 学科评估
            evals = session.query(SubjectEvaluation).filter_by(university_id=uid).order_by(SubjectEvaluation.grade).all()
            if evals:
                st.markdown("<div class=detail-section><h4>学科评估</h4></div>", unsafe_allow_html=True)
                eval_df = pd.DataFrame([{"学科": e.subject_name, "评级": e.grade, "轮次": "第%d轮" % e.round_number} for e in evals])
                st.dataframe(eval_df, use_container_width=True, hide_index=True)

            # 天津录取数据
            scores = session.execute(_sql("""
                SELECT year, min_score, min_rank, major_name FROM admission_scores
                WHERE university_id=:uid AND province='天津'
                ORDER BY year DESC, min_rank
            """), {"uid": uid}).all()
            if scores:
                st.markdown("<div class=detail-section><h4>天津录取数据</h4></div>", unsafe_allow_html=True)
                score_df = pd.DataFrame([{
                    "年份": s[0], "最低分": s[1] or "-", "最低位次": s[2] or "-", "专业组": s[3] or "-"
                } for s in scores])
                st.dataframe(score_df, use_container_width=True, hide_index=True)


def _load_universities():
    rows = session.query(University.id, University.name, University.alias,
        University.level_985, University.level_211, University.level_dual,
        University.province, University.city, University.intro,
        University.baoyan_rate, University.uni_type, University.ownership,
        University.edu_level, University.ruanke_rank, University.ruanke_grade,
        University.city_level, University.university_code).all()
    data = []
    for r in rows:
        tags = []
        if r.level_985: tags.append("985")
        if r.level_211: tags.append("211")
        if r.level_dual: tags.append("双一流")
        if r.ownership == "民办": tags.append("民办")
        top_a = session.execute(_sql("""
            SELECT COUNT(*) FROM (
                SELECT subject_name, MAX(round_number) as max_round
                FROM subject_evaluations WHERE university_id=:uid AND grade='A+'
                GROUP BY subject_name
            )
        """), {"uid": r.id}).scalar() or 0
        a_count = session.execute(_sql("""
            SELECT COUNT(*) FROM (
                SELECT subject_name, MAX(round_number) as max_round
                FROM subject_evaluations WHERE university_id=:uid AND grade IN ('A+','A','A-')
                GROUP BY subject_name
            )
        """), {"uid": r.id}).scalar() or 0
        # 保研率：优先用 University.baoyan_rate，无则查 EmploymentReport
        baoyan_val = r.baoyan_rate
        if baoyan_val is None:
            baoyan_val = session.query(func.max(EmploymentReport.baoyan_rate)).filter_by(university_id=r.id).scalar()
        baoyan_str = "%.1f%%" % baoyan_val if baoyan_val is not None else "-"
        dc = session.execute(_sql("SELECT COUNT(*) FROM departments WHERE university_id=:uid"), {"uid": r.id}).scalar() or 0
        mc = session.execute(_sql("SELECT COUNT(*) FROM undergrad_majors WHERE university_id=:uid"), {"uid": r.id}).scalar() or 0
        lc = session.execute(_sql("SELECT finished_at FROM crawl_logs WHERE university_id=:uid AND status='success' ORDER BY finished_at DESC LIMIT 1"), {"uid": r.id}).scalar()
        # 从购买数据取标签增强
        tag_parts = tags.copy()
        if r.edu_level:
            tag_parts.append("本科" if r.edu_level == "本科" else "专科")
        data.append({"id": r.id, "name": r.name, "alias": r.alias or "",
            "level_985": r.level_985, "level_211": r.level_211, "level_dual": r.level_dual,
            "标签": "、".join(tag_parts), "省份": r.province or "", "城市": r.city or "",
            "A+学科": top_a, "A类学科": a_count, "保研率": baoyan_str,
            "类型": r.uni_type or "", "办学性质": r.ownership or "",
            "层次": r.edu_level or "", "软科排名": r.ruanke_rank or "",
            "城市等级": r.city_level or "",
            "简介": (r.intro or "")[:80], "has_data": dc > 0 or mc > 0,
            "dept_count": dc, "major_count": mc,
            "last_crawl": (lc.strftime("%m-%d") if hasattr(lc, 'strftime') else str(lc or "")[:5])})
    return pd.DataFrame(data)


# ════════════════════════════════════════ 学科对比
def show_subjects():
    st.markdown("## 学科对比")
    subjects = [r[0] for r in session.query(SubjectEvaluation.subject_name).distinct().order_by(SubjectEvaluation.subject_name).all()]
    if not subjects:
        st.info("暂无学科评估数据")
        return
    selected = st.selectbox("选择学科", subjects)
    if selected:
        # 政策热度趋势
        _pt = get_policy_analyzer().get_discipline_trend(selected)
        if _pt["trend"] != "未知":
            _icon = {"升温": "\U0001f525", "降温": "\U0001f4a8", "稳定": "➖"}.get(_pt["trend"], "❓")
            st.markdown(
                f'<div style="display:flex;gap:16px;margin:8px 0;padding:8px 14px;background:var(--card);'
                f'border:1px solid var(--border-light);border-radius:var(--radius-sm);font-size:0.85rem;">'
                f'<span><b>政策热度</b> {_icon} {_pt["trend"]}</span>'
                f'<span><b>变化值</b> {_pt["score"]}</span>'
                f'<span><b>提及次数</b> {_pt["total_mentions"]}次</span>'
                f'</div>', unsafe_allow_html=True)

        rows = session.query(University.name, SubjectEvaluation).join(University, SubjectEvaluation.university_id == University.id).filter(SubjectEvaluation.subject_name == selected).order_by(SubjectEvaluation.grade).all()
        data = []
        for uname, ev in rows:
            baoyan = session.query(func.max(EmploymentReport.baoyan_rate)).filter_by(university_id=ev.university_id).scalar()
            data.append({"大学": uname, "评级": ev.grade, "轮次": "第%d轮" % ev.round_number, "保研率": "%.1f%%" % baoyan if baoyan else "-"})
        st.dataframe(pd.DataFrame(data), use_container_width=True, hide_index=True)


# ════════════════════════════════════════ 保研与就业
def show_employment():
    st.markdown("## 保研与就业")
    unis = session.query(University.name).order_by(University.name).all()
    names = [u[0] for u in unis]
    selected = st.multiselect("选择大学对比", names, default=names[:3] if len(names) >= 3 else names)
    if selected:
        rows = session.query(University.name, EmploymentReport).join(University, EmploymentReport.university_id == University.id).filter(University.name.in_(selected)).order_by(EmploymentReport.year.desc()).all()
        if rows:
            data = [{"大学": n, "年份": e.year, "保研率": "%.1f%%" % e.baoyan_rate if e.baoyan_rate else "-",
                "保研人数": e.baoyan_count or "-", "国内深造": "%.1f%%" % e.domestic_graduate_rate if e.domestic_graduate_rate else "-",
                "就业落实率": "%.1f%%" % e.employment_rate if e.employment_rate else "-"} for n, e in rows]
            st.dataframe(pd.DataFrame(data), use_container_width=True, hide_index=True)

            trend_rows = session.query(University.name, EmploymentReport.year, EmploymentReport.baoyan_rate).join(University, EmploymentReport.university_id == University.id).filter(University.name.in_(selected), EmploymentReport.baoyan_rate.isnot(None)).order_by(EmploymentReport.year).all()
            if trend_rows:
                import plotly.express as px
                fig = px.line(pd.DataFrame(trend_rows, columns=["大学", "年份", "保研率"]), x="年份", y="保研率", color="大学", title="保研率趋势", markers=True)
                st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("暂无就业数据。目前只有天津大学有就业报告。")


# ════════════════════════════════════════ 院系与导师
def show_depts():
    st.markdown("## 院系与导师")
    unis = session.query(University.id, University.name).order_by(University.name).all()
    names = [u.name for u in unis]
    sel_uni = st.selectbox("选择大学", names)
    if sel_uni:
        uid = [u.id for u in unis if u.name == sel_uni][0]
        depts = session.query(Department).filter_by(university_id=uid).order_by(Department.name).all()
        if not depts:
            st.info("暂无院系数据")
            return
        sel_dept = st.selectbox("选择学院", [d.name for d in depts])
        if sel_dept:
            dept = [d for d in depts if d.name == sel_dept][0]
            st.markdown("### %s" % dept.name)
            if dept.intro: st.markdown(dept.intro)
            profs = session.query(Professor).filter_by(department_id=dept.id).all()
            if profs:
                st.markdown("**教师共 %d 人**" % len(profs))
                for p in profs:
                    tags = []
                    if p.is_doctoral_supervisor: tags.append("博导")
                    if p.is_master_supervisor: tags.append("硕导")
                    with st.expander("%s  %s" % (p.name, "/".join(tags))):
                        if p.research_directions: st.write("研究方向：" + p.research_directions)
                        if p.industry_cooperation: st.write("产业合作：" + p.industry_cooperation)
                        if p.email: st.write("邮箱：" + p.email)
            else:
                st.info("暂无教师数据")


def show_professors():
    st.markdown("## 师资与招聘信息")
    st.caption("已收录 %d 所高校的教师数据" % session.query(Professor).count())

    tab1, tab2 = st.tabs(["👨‍🏫 教师名录", "📋 招聘信息"])

    with tab1:
        col1, col2 = st.columns([1, 2])
        # Get universities that have professors
        uni_ids = [r[0] for r in session.query(Department.university_id)
            .join(Professor, Professor.department_id == Department.id)
            .distinct().all()]
        unis_with_profs = session.query(University).filter(University.id.in_(uni_ids)).order_by(University.name).all()
        uni_names = ["全部"] + [u.name for u in unis_with_profs]
        sel_uni = col1.selectbox("筛选大学", uni_names, key="prof_uni_filter")
        search_q = col2.text_input("搜索教师/研究方向", "", key="prof_search")

        # Build query — LEFT JOIN 以包含无院系归属的教师
        q = session.query(Professor, Department, University)\
            .outerjoin(Department, Professor.department_id == Department.id)\
            .outerjoin(University, Department.university_id == University.id)

        if sel_uni != "全部":
            q = q.filter(University.name == sel_uni)
        if search_q:
            q = q.filter(
                Professor.name.ilike(f"%{search_q}%") |
                Professor.title.ilike(f"%{search_q}%") |
                Professor.research_directions.ilike(f"%{search_q}%")
            )
        q = q.order_by(University.name, Department.name, Professor.name)
        rows = q.all()

        if not rows:
            st.info("暂无教师数据")
            return

        st.markdown(f"共 **{len(rows)}** 位教师")
        for prof, dept, uni in rows:
            tags = []
            if prof.is_doctoral_supervisor: tags.append("博导")
            if prof.is_master_supervisor: tags.append("硕导")
            tag_str = " · ".join(tags) if tags else ""
            title_str = f" **{prof.title}**" if prof.title else ""
            _uni_name = uni.name if uni else "(未知大学)"
            _dept_name = dept.name if dept else "(未知院系)"
            with st.expander(f"**{prof.name}**{title_str}　{tag_str}　`{_uni_name} / {_dept_name}`"):
                # 如果有 profile_json，展示丰富档案
                pj = getattr(prof, 'profile_json', None)
                if pj and isinstance(pj, dict):
                    # 基本信息行
                    meta = []
                    if pj.get("gender"): meta.append(pj["gender"])
                    if pj.get("degree"): meta.append(pj["degree"])
                    if pj.get("graduate_school"): meta.append(f"毕业于{pj['graduate_school']}")
                    if pj.get("join_date"): meta.append(f"入职{pj['join_date']}")
                    if pj.get("discipline"): meta.append(f"学科:{pj['discipline']}")
                    if pj.get("position"): meta.append(f"职务:{pj['position']}")
                    if pj.get("office"): meta.append(f"📍{pj['office']}")
                    if meta:
                        st.markdown(" | ".join(meta))

                    # 各章节
                    section_map = {
                        "bio": "个人简介", "research": "研究领域",
                        "education": "教育经历", "experience": "工作经历",
                        "projects": "科研项目", "papers": "论文成果",
                        "awards": "获奖信息", "patents": "专利成果",
                        "books": "著作成果", "teaching": "教学成果",
                        "social_activities": "社会兼职", "team": "团队成员",
                        "contact": "联系方式", "recruitment": "招生信息",
                    }
                    for key, label in section_map.items():
                        val = pj.get(key)
                        if val and len(str(val)) > 5:
                            with st.expander(f"📄 {label}", expanded=False):
                                st.markdown(val)
                else:
                    # 无 profile_json，显示简化信息
                    cols = st.columns([2, 1])
                    with cols[0]:
                        if prof.research_directions:
                            st.markdown(f"**研究方向：** {prof.research_directions}")
                        if prof.industry_cooperation:
                            st.markdown(f"**产业合作：** {prof.industry_cooperation}")
                    with cols[1]:
                        if prof.email:
                            st.markdown(f"**邮箱：** {prof.email}")
                        if prof.personal_page:
                            st.markdown(f"**主页：** [{prof.personal_page}]({prof.personal_page})")
                        if prof.research_keywords:
                            kws = prof.research_keywords if isinstance(prof.research_keywords, list) else []
                            if kws:
                                st.markdown("**关键词：** " + " ".join(f"`{k}`" for k in kws[:8]))

    with tab2:
        from core.models import FacultyRecruitment
        recs = session.query(FacultyRecruitment, University)\
            .join(University, FacultyRecruitment.university_id == University.id)\
            .order_by(University.name, FacultyRecruitment.published_at.desc()).all()

        if not recs:
            st.info("暂无招聘信息")
            return

        st.markdown(f"共 **{len(recs)}** 条招聘信息")
        # Group by university
        from itertools import groupby
        for (uid, uname), group in groupby(recs, key=lambda x: (x[0].university_id, x[1].name)):
            items = list(group)
            with st.expander(f"**{uname}** ({len(items)} 条)", expanded=False):
                for rec, _ in items:
                    st.markdown(f"""
                    <div style="padding:0.5rem;margin:0.3rem 0;background:#faf8f3;border-radius:8px;border:1px solid #e8e4dc;">
                        <div style="font-weight:600;">{rec.title}</div>
                        <div style="color:#6b6760;font-size:0.85rem;">
                            {'部门：' + rec.department if rec.department else ''}
                            {' | 学科：' + rec.discipline if rec.discipline else ''}
                            {' | 截止：' + rec.published_at[:10] if rec.published_at else ''}
                        </div>
                    </div>
                    """, unsafe_allow_html=True)


# ════════════════════════════════════════ 录取分数 + 冲稳保分析
def show_scores():
    st.markdown("## 录取分数与冲稳保分析")

    provs = [r[0] for r in session.execute(_sql("SELECT DISTINCT province FROM admission_scores ORDER BY province")).all()]
    unis = [u[0] for u in session.query(University.name).order_by(University.name).all()]

    tab1, tab2, tab3 = st.tabs(["📊 录取数据查询", "🎯 冲稳保分析", "🔄 分数换算"])

    with tab1:
        st.markdown("### 录取分数查询")
        c1, c2 = st.columns(2)
        sel_prov = c1.selectbox("省份", ["全部"] + provs)
        sel_uni = c2.selectbox("大学", ["全部"] + unis)

        q = """
            SELECT u.name, a.province, a.year, a.category, a.batch,
                   a.min_score, a.min_rank, a.avg_score, a.major_name
            FROM admission_scores a JOIN universities u ON a.university_id=u.id WHERE 1=1
        """
        params = {}
        if sel_prov != "全部": q += " AND a.province=:p"; params["p"] = sel_prov
        if sel_uni != "全部": q += " AND u.name=:n"; params["n"] = sel_uni
        q += " ORDER BY a.year DESC, u.name LIMIT 500"
        rows = session.execute(_sql(q), params).all()
        if rows:
            data = [{"大学": r[0], "省份": r[1], "年份": r[2], "类別": r[3] or "-",
                "批次": r[4] or "-", "最低分": r[5] or "-", "最低位次": r[6] or "-",
                "专业": r[8] or "-"} for r in rows]
            st.dataframe(pd.DataFrame(data), use_container_width=True, hide_index=True)
        else:
            st.info("暂无录取分数数据")

    with tab2:
        st.markdown("### 🎯 冲稳保分析")
        st.caption("输入你的预估位次（天津），系统自动推荐冲刺/稳妥/保底院校")

        col_rank, col_range = st.columns([1, 2])
        with col_rank:
            user_rank = st.number_input("你的预估位次 (全市排名)", min_value=1, max_value=80000, value=5000, step=100)
        with col_range:
            st.markdown("##### 策略说明")
            st.caption("冲刺: 位次相近±10% | 稳妥: 位次低10%-30% | 保底: 位次低30%+")

        # Query admission scores for Tianjin (all years)
        score_rows = session.execute(_sql("""
            SELECT u.name, a.year, a.min_rank, a.min_score
            FROM admission_scores a JOIN universities u ON a.university_id=u.id
            WHERE a.province='天津' AND a.min_rank IS NOT NULL
            ORDER BY a.year DESC, a.min_rank
        """)).all()

        if not score_rows:
            st.info("暂无天津录取位次数据，无法进行分析。")
        else:
            # Group by university (use most recent year per uni)
            uni_scores = {}
            for name, year, rank, score in score_rows:
                if name not in uni_scores or year > uni_scores[name][1]:
                    uni_scores[name] = (name, year, rank, score)

            # Categorize
            reach, match, safety = [], [], []
            for name, year, rank, score in uni_scores.values():
                if rank <= 0:
                    continue
                ratio = user_rank / rank if rank > 0 else 99
                if ratio < 0.7:
                    safety.append((name, year, rank, score, ratio))
                elif ratio < 0.9:
                    match.append((name, year, rank, score, ratio))
                else:
                    reach.append((name, year, rank, score, ratio))

            reach.sort(key=lambda x: x[4])  # closest first
            match.sort(key=lambda x: x[4], reverse=True)
            safety.sort(key=lambda x: x[4], reverse=True)

            c1, c2, c3 = st.columns(3)
            with c1:
                st.markdown(f"##### 🔴 冲刺 ({len(reach)})")
                if reach:
                    rows = []
                    for name, year, rank, score, ratio in reach[:10]:
                        diff_pct = (ratio - 1.0) * 100
                        rows.append({"大学": name, "年份": str(year), "最低位次": rank, "最低分": score or "-", "差距": f"+{diff_pct:.0f}%" if diff_pct > 0 else f"{diff_pct:.0f}%"})
                    for r in rows:
                        st.markdown(f"**{r['大学']}** 位次{r['最低位次']} ({r['差距']})")
                else:
                    st.caption("无匹配院校")
            with c2:
                st.markdown(f"##### 🟡 稳妥 ({len(match)})")
                if match:
                    for name, year, rank, score, ratio in match[:10]:
                        st.markdown(f"**{name}** 位次{rank}")
                else:
                    st.caption("无匹配院校")
            with c3:
                st.markdown(f"##### 🟢 保底 ({len(safety)})")
                if safety:
                    for name, year, rank, score, ratio in safety[:10]:
                        st.markdown(f"**{name}** 位次{rank}")
                else:
                    st.caption("无匹配院校")

            st.markdown("---")
            st.markdown("##### 完整数据")
            all_data = []
            for name, year, rank, score, cat in ([(n, y, rk, sc, "冲刺") for n, y, rk, sc, _ in reach]
                 + [(n, y, rk, sc, "稳妥") for n, y, rk, sc, _ in match]
                 + [(n, y, rk, sc, "保底") for n, y, rk, sc, _ in safety]):
                all_data.append({"大学": name, "最低位次": rank, "最低分": score or "-", "年份": year, "建议": cat})
            if all_data:
                st.dataframe(pd.DataFrame(all_data), use_container_width=True, hide_index=True)

    with tab3:
        st.markdown("### 🔄 分数/位次换算")
        st.caption("利用天津市一分一段表，在不同年份间换算分数和位次")

        import json as _json
        yfyd_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "yifenyiduan.json")
        if os.path.exists(yfyd_path):
            with open(yfyd_path, encoding="utf-8") as f:
                yfyd = _json.load(f)

            from core.analysis import ScoreConverter
            # 原始数据格式: {分数: 位次}，转换为 {位次: 分数}
            rank_score_data = {}
            for year, items in yfyd.items():
                rank_score_data[int(year)] = {int(r): int(s) for s, r in items.items()}
            converter = ScoreConverter(rank_score_data)

            conv_type = st.radio("换算方向", ["位次→分数", "分数→位次"], horizontal=True)

            if conv_type == "位次→分数":
                c1, c2 = st.columns(2)
                rank_input = c1.number_input("输入位次", min_value=1, max_value=80000, value=5000, step=100)
                year_input = c2.selectbox("目标年份", ["2025", "2024"])
                if st.button("换算", key="r2s"):
                    score = converter.rank_to_score(rank_input, int(year_input))
                    if score:
                        st.success(f"{int(year_input)}年 位次 **{rank_input}** → 等效分数 **{score}分**")
                    else:
                        st.warning("该位次在%s年一分一段表中未找到" % year_input)
            else:
                c1, c2 = st.columns(2)
                score_input = c1.number_input("输入分数", min_value=200, max_value=750, value=650, step=1)
                year_input = c2.selectbox("目标年份", ["2025", "2024"])
                if st.button("换算", key="s2r"):
                    rank = converter.score_to_rank(score_input, int(year_input))
                    if rank:
                        st.success(f"{int(year_input)}年 分数 **{score_input}分** → 等效位次 **{rank}**")
                    else:
                        st.warning("该分数在%s年一分一段表中未找到" % year_input)

            # Show the table
            with st.expander("查看一分一段表数据"):
                for year in ["2025", "2024"]:
                    st.markdown(f"**{year}年**")
                    items = sorted(yfyd.get(year, {}).items(), key=lambda x: int(x[0]), reverse=True)
                    df = pd.DataFrame([{"分数": s, "位次": r} for s, r in items])
                    st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.warning("一分一段表数据文件未找到")


# ════════════════════════════════════════ 专业搜索（以专业为中心）
def show_major_search():
    st.markdown("## 专业搜索")
    st.caption("以专业为中心，查看哪些大学开设、录取分数多少")

    # 获取可选的专业列表（热门专业有限）
    all_majors = session.execute(_sql("""
        SELECT DISTINCT a.major_name FROM admission_scores a
        WHERE a.major_name IS NOT NULL AND a.major_name != ''
        ORDER BY a.major_name
    """)).scalars().all()
    all_majors = list(all_majors)

    col_s, col_y, col_l = st.columns([3, 1, 1])
    with col_s:
        search = st.text_input("🔍", placeholder="输入专业名称，如：计算机、临床医学、法学…",
                                label_visibility="collapsed")
    with col_y:
        year_filter = st.selectbox("年份", ["全部", "2025", "2024", "2023"])
    with col_l:
        level_filter = st.multiselect("层次", ["985", "211", "双一流"], default=[])

    # 热门专业快捷入口
    hot_majors = ["计算机科学与技术", "临床医学", "法学", "软件工程", "电气工程及其自动化",
                   "数学与应用数学", "自动化", "电子信息工程", "口腔医学", "人工智能"]
    hot_html = "".join(
        f'<a href="/?nav=专业搜索&q={m}" style="display:inline-block;background:#e8e4dc;'
        f'color:#5c5a54;border-radius:4px;padding:0.1rem 0.5rem;margin:0.15rem 0.2rem;'
        f'font-size:0.8rem;text-decoration:none;cursor:pointer;">{m}</a>'
        for m in hot_majors
    )
    st.markdown(f'<div style="margin:0.3rem 0 0.8rem 0;font-size:0.8rem;color:#8a8680;">热门：{hot_html}</div>',
                unsafe_allow_html=True)

    # 从 query params 读取搜索关键词
    _sq = st.session_state.get("_search_q", "")
    if _sq and not search:
        search = _sq
        st.session_state["_search_q"] = ""

    if not search:
        # 显示所有专业的概览（按出现次数排序）
        st.markdown("##### 专业一览（按数据量排序）")
        major_counts = session.execute(_sql("""
            SELECT major_name, COUNT(*) as cnt,
                   COUNT(DISTINCT university_id) as uni_count
            FROM admission_scores
            WHERE major_name IS NOT NULL AND major_name != ''
            GROUP BY major_name
            ORDER BY cnt DESC
            LIMIT 50
        """)).all()

        cols = st.columns(3)
        for i, (mn, cnt, uc) in enumerate(major_counts):
            cols[i % 3].markdown(
                f'<a href="/?nav=专业搜索&q={mn}" style="color:#5c5a54;text-decoration:none;'
                f'display:block;padding:0.15rem 0.3rem;font-size:0.85rem;">'
                f'{mn} <span style="color:#8a8680;font-size:0.75rem;">{uc}校 {cnt}条</span></a>',
                unsafe_allow_html=True)
        return

    # ── 搜索结果 ──
    st.markdown(f"### 专业：{search}")

    # ── 专业百科（来自 major_careers.json） ──
    _career_info = MAJOR_CAREERS.get(search)
    if _career_info:
        with st.container(border=True):
            st.markdown(f"**{search}** — {_career_info.get('门类', '')} / {_career_info.get('专业类', '')}")
            st.markdown(f"{_career_info.get('简介', '')}")
            _skills = _career_info.get('核心技能', [])
            if _skills:
                st.markdown("**核心课程/技能：** " + "、".join(_skills[:6]))
            _suitable = _career_info.get('适合人群', '')
            if _suitable:
                st.markdown(f"**适合人群：** {_suitable}")
            # 就业方向
            _careers = _career_info.get('就业方向', [])
            if _careers:
                st.markdown("**毕业去向：**")
                for c in _careers[:4]:
                    _posts = "、".join(c.get('岗位', [])[:3])
                    _companies = "、".join(c.get('典型公司', [])[:3])
                    _salary = c.get('薪资范围', '')
                    _degree = c.get('学历要求', '')
                    st.markdown(f"- **{c['方向']}**：{_posts} | {_salary} | {_degree}")
            # 考研方向
            _gs = _career_info.get('考研方向', {})
            if _gs:
                _parts = []
                for _k, _v in _gs.items():
                    _label = {"学硕": "学硕", "专硕": "专硕"}.get(_k, _k)
                    if _v:
                        _parts.append(f"{_label}: {'、'.join(_v[:4])}")
                if _parts:
                    st.markdown("**考研方向：** " + " | ".join(_parts))
            _gs = _career_info.get('考公岗位', '')
            if _gs:
                st.markdown(f"**考公方向：** {_gs}")
            _path = _career_info.get('学习路径', '')
            if _path:
                st.markdown(f"**学习建议：** {_path}")
            # 标签
            _tags = _career_info.get('标签', [])
            if _tags:
                _tag_html = "".join(
                    f'<span class="tag tag-data">{t}</span>' for t in _tags[:8]
                )
                st.markdown(f"<div style='margin:4px 0'>{_tag_html}</div>", unsafe_allow_html=True)

    q = """
        SELECT u.id, u.name, u.level_985, u.level_211, u.level_dual,
               a.year, a.min_score, a.min_rank, a.avg_score, a.batch,
               a.subject_requirement, a.major_name, a.group_min_score, a.group_min_rank,
               a.notes
        FROM admission_scores a
        JOIN universities u ON a.university_id = u.id
        WHERE a.major_name LIKE :kw AND a.province='天津'
    """
    params = {"kw": f"%{search}%"}
    if year_filter != "全部":
        q += " AND a.year = :year"
        params["year"] = int(year_filter)
    q += " ORDER BY u.name, a.year DESC"

    rows = session.execute(_sql(q), params).all()

    if not rows:
        st.warning(f"未找到与「{search}」相关的专业数据")
        return

    # 按大学分组展示
    from collections import defaultdict
    uni_groups = defaultdict(list)
    for r in rows:
        uni_groups[(r[0], r[1])].append(r)

    st.caption(f"找到 {len(rows)} 条记录，涉及 {len(uni_groups)} 所大学")

    # 过滤器：院校层次
    if level_filter:
        filtered_groups = {}
        for (uid, uname), recs in uni_groups.items():
            info = recs[0]
            match = False
            if "985" in level_filter and info[2]: match = True
            if "211" in level_filter and info[3]: match = True
            if "双一流" in level_filter and info[4]: match = True
            if match:
                filtered_groups[(uid, uname)] = recs
        uni_groups = filtered_groups

    for (uid, uname), recs in uni_groups.items():
        info = recs[0]
        tags = []
        if info[2]: tags.append("985")
        if info[3]: tags.append("211")
        if info[4]: tags.append("双一流")
        tag_str = "".join(f'<span class="badge">{t}</span>' for t in tags)

        with st.expander(f"**{uname}** {tag_str} ({len(recs)}条记录)", expanded=False):
            data = []
            for r in recs:
                _notes = r[14] or ""
                data.append({
                    "专业名称": r[11] or "-",
                    "方向/备注": _notes,
                    "年份": r[5],
                    "最低分": r[6] if r[6] else "-",
                    "最低位次": r[7] if r[7] else "-",
                    "平均分": r[8] if r[8] else "-",
                    "选科要求": r[10] or "-",
                })
            df = pd.DataFrame(data)
            st.dataframe(df, use_container_width=True, hide_index=True,
                         column_config={
                             "方向/备注": st.column_config.TextColumn(width="medium", max_chars=35),
                             "最低分": st.column_config.NumberColumn(format="%d"),
                             "最低位次": st.column_config.NumberColumn(format="%d"),
                             "平均分": st.column_config.NumberColumn(format="%.0f"),
                         })

            # 同校录取概率快速计算
            from core.analysis import ProbabilityCalculator, AdmissionRecord
            rank_input = st.number_input("你的位次", min_value=1, max_value=80000,
                                          value=5000, step=100, key=f"rank_{uid}")
            if st.button("计算概率", key=f"prob_{uid}"):
                records = [AdmissionRecord(
                    university=uname, university_id=uid,
                    major=r[11] or search, major_id=0,
                    year=r[5], min_rank=r[7], min_score=r[6],
                    avg_score=r[8], avg_rank=None, max_score=None, max_rank=None,
                    subject_requirement=r[10] or "", batch=r[9] or "",
                    province="天津",
                ) for r in recs if r[7] is not None]
                if records:
                    calc = ProbabilityCalculator()
                    prob = calc.calculate(rank_input, records)
                    level_icon = {"冲刺": "🚀", "稳妥": "✅", "保底": "🛡️"}
                    icon = level_icon.get(prob["level"], "❓")
                    st.success(f"{icon} {prob['level']} (概率{prob['probability']}%, "
                              f"近{prob['years_used']}年均位次{prob['mu']})")
                else:
                        st.warning("无有效位次数据")


    # ── 综合前景评估 + AI 分析 ──
    st.divider()
    st.markdown("### \U0001f4ca 综合前景评估")
    from core.future_outlook import get_outlook as _fo
    _fo_inst = _fo()
    _fr = _fo_inst.compute(search)
    if _fr:
        # 顶部概览
        _trend_label = {"up": "\u4e0a\u5347\u8d8b\u52bf", "down": "\u4e0b\u964d\u8d8b\u52bf", "stable": "\u5e73\u7a33"}
        c1, c2, c3 = st.columns([1, 1, 1])
        c1.metric("\u7efc\u5408\u524d\u666f\u6307\u6570", f"{_fr['overall']:.1f}", delta=_trend_label.get(_fr["trend"], ""))
        c2.metric("\u8bc4\u7ea7", _fr["level"])

        # 雷达图（七维）
        _labels = list(_fr["factors"].keys())
        _scores = [_fr["factors"][k]["score"] for k in _labels]
        try:
            import plotly.graph_objects as _go2
            _fig = _go2.Figure(data=_go2.Scatterpolar(
                r=_scores + [_scores[0]], theta=_labels + [_labels[0]],
                fill="toself", line_color="#b87a6a",
            ))
            _fig.update_layout(
                polar=dict(radialaxis=dict(visible=True, range=[0, 100]), angularaxis=dict(tickfont=dict(size=12))),
                height=400, margin=dict(l=80, r=80, t=30, b=30),
                paper_bgcolor="rgba(0,0,0,0)", font_color="#5c5a54",
            )
            st.plotly_chart(_fig, use_container_width=True)
        except Exception:
            pass

        # 各因子横条
        for _k, _v in _fr["factors"].items():
            _pct = int(_v["score"])
            _bar_color = "#2e7d32" if _pct >= 60 else "#e65100" if _pct >= 40 else "#c62828"
            st.markdown(
                f"<div style='display:flex;align-items:center;justify-content:space-between;font-size:0.85rem;'>"
                f"<span>{_k}</span><span style='color:{_bar_color};font-weight:600;'>{_pct}/100</span></div>"
                f"<div style='background:#e8e4dc;border-radius:4px;height:6px;margin:2px 0 6px 0;'>"
                f"<div style='background:{_bar_color};border-radius:4px;height:6px;width:{_pct}%;'></div></div>",
                unsafe_allow_html=True,
            )

    st.markdown("### \U0001f916 AI 专业前景分析")
    st.caption("调用 AI \u5bf9\u4e13\u4e1a\u524d\u666f\u8fdb\u884c\u7efc\u5408\u7814\u5224\uff0c\u6bcf\u6b21\u70b9\u51fb\u91cd\u65b0\u751f\u6210\uff0c\u7ed3\u679c\u53ef\u80fd\u4e0d\u540c\u3002")
    if st.button("\U0001f916 AI \u5206\u6790", type="primary", use_container_width=True):
        from core.ai_advisor import call_deepseek as _ai_ds
        import time as _ti
        _ft = "\n".join([
            f"- {k}: {v['score']}/100 (\u6743\u91cd {v['weight']*100:.0f}%)"
            for k, v in _fr["factors"].items()
        ])
        _prompt = f"""\u8bf7\u4ee5\u9ad8\u8003\u5fd7\u613f\u89c4\u5212\u4e13\u5bb6\u7684\u8eab\u4efd\uff0c\u5206\u6790\u4ee5\u4e0b\u4e13\u4e1a\u5728\u672a\u67657-10\u5e74\u7684\u524d\u666f\u3002

\u4e13\u4e1a\u540d\u79f0\uff1a{search}
\u7efc\u5408\u524d\u666f\u6307\u6570\uff1a{_fr['overall']}/100\uff08\u8bc4\u7ea7\uff1a{_fr['level']}\uff0c\u8d8b\u52bf\uff1a{_fr['trend']}\uff09

\u4e03\u7ef4\u8bc4\u5206\u8be6\u60c5\uff1a
{_ft}

\u8bf7\u4ece\u4ee5\u4e0b\u89d2\u5ea6\u8fdb\u884c\u6df1\u5165\u5206\u6790\uff08300-500\u5b57\uff09\uff1a
1. \u8be5\u4e13\u4e1a\u7684\u6838\u5fc3\u4f18\u52bf\u548c\u4e3b\u8981\u77ed\u677f
2. \u672a\u67657-10\u5e74\u7684\u5c31\u4e1a\u5e02\u573a\u53d8\u5316\u8d8b\u52bf
3. \u5bf9\u5b66\u751f\u80fd\u529b\u548c\u5174\u8da3\u7684\u8981\u6c42
4. \u7ed9\u6b63\u5728\u51c6\u5907\u9ad8\u8003\u7684\u9ad8\u4e8c\u5b66\u751f\u7684\u5177\u4f53\u5efa\u8bae"""
        with st.spinner(f"AI \u6b63\u5728\u5206\u6790 {search}..."):
            _result = _ai_ds(
                "\u4f60\u662f\u4e00\u4f4d\u8d44\u6df1\u9ad8\u8003\u5fd7\u613f\u89c4\u5212\u4e13\u5bb6\uff0c\u719f\u6089\u4e2d\u56fd\u9ad8\u6821\u4e13\u4e1a\u8bbe\u7f6e\u3001\u5c31\u4e1a\u5e02\u573a\u548c\u884c\u4e1a\u8d8b\u52bf\u3002\u8bf7\u7ed9\u51fa\u5ba2\u89c2\u3001\u6709数据\u652f\u6491\u7684\u5206\u6790\u3002",
                _prompt
            )
        if "error" in _result:
            st.error(_result["error"])
        else:
            st.markdown("---")
            st.markdown(_result["text"])
            st.caption(f"\u2014\u2014 AI \u5206\u6790 \u00b7 {_result.get('provider', 'deepseek')} \u00b7 {_ti.strftime('%Y-%m-%d %H:%M')}")
    else:
        st.info("\U0001f446 \u70b9\u51fb\u4e0a\u65b9\u6309\u94ae\uff0cAI \u5c06\u7ed3\u5408\u4e03\u7ef4\u7b97\u6cd5\u8bc4\u5206 + \u81ea\u8eab\u77e5\u8bc6\u5206\u6790\u8be5\u4e13\u4e1a\u524d\u666f")


def show_admission_detail():
    st.markdown("## 招生录取明细表")
    st.caption("仿高考志愿填报大数据Excel格式 — 展示各大学专业录取数据")

    unis = [u[0] for u in session.query(University.name).order_by(University.name).all()]
    provs = [r[0] for r in session.execute(_sql("SELECT DISTINCT province FROM admission_scores ORDER BY province")).all()]

    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        sel_uni = st.selectbox("大学", ["全部"] + unis)
    with col2:
        sel_year = st.selectbox("年份", ["全部", "2025", "2024"])
    with col3:
        show_all = st.checkbox("显示所有专业", value=True, help="关闭后只显示有录取数据的专业")

    # Build query 参数
    query_parts = ["a.province = '天津'"]
    query_params = {}
    if sel_uni != "全部":
        query_parts.append("u.name = :uni")
        query_params["uni"] = sel_uni
    if sel_year != "全部":
        query_parts.append("a.year = :year")
        query_params["year"] = int(sel_year)
    where_clause = " AND ".join(query_parts)

    majors_query = _sql(f"""
        SELECT u.name AS 大学, a.major_name AS 专业名称, a.year AS 年份,
               a.min_score AS 最低分, a.min_rank AS 最低位次, a.avg_score AS 平均分,
               a.group_min_score AS 专业组最低分, a.group_min_rank AS 专业组最低位次,
               a.subject_requirement AS 选科要求, a.batch AS 批次,
               a.notes AS 方向备注
        FROM admission_scores a
        JOIN universities u ON a.university_id = u.id
        WHERE {where_clause}
        ORDER BY u.name, a.year DESC, a.min_rank
        LIMIT 5000
    """)

    try:
        rows = session.execute(majors_query, query_params).all()
    except Exception as e:
        st.error(f"查询出错: {e}")
        return

    if not rows:
        st.info("暂无数据")
        return

    data = []
    for r in rows:
        _notes = r[10] or ""
        row_data = {
            "大学": r[0],
            "专业名称": r[1] or "-",
            "方向/备注": _notes,
            "年份": r[2],
            "最低分": r[3] if r[3] is not None else "-",
            "最低位次": r[4] if r[4] is not None else "-",
            "平均分": r[5] if r[5] is not None else "-",
            "选科要求": r[8] or "-",
            "批次": r[9] or "-",
        }
        if not show_all and row_data["最低分"] == "-":
            continue
        data.append(row_data)

    if not data:
        st.info("无匹配数据")
        return

    df = pd.DataFrame(data)

    cols = ["大学", "专业名称", "方向/备注", "年份", "批次", "选科要求",
            "最低分", "最低位次", "平均分"]
    display_cols = [c for c in cols if c in df.columns]
    df_display = df[display_cols]

    st.dataframe(df_display, use_container_width=True, hide_index=True,
                 column_config={
                     "最低分": st.column_config.NumberColumn(format="%d"),
                     "最低位次": st.column_config.NumberColumn(format="%d"),
                     "平均分": st.column_config.NumberColumn(format="%.0f"),
                     "选科要求": st.column_config.TextColumn(width="small"),
                     "方向/备注": st.column_config.TextColumn(width="medium", max_chars=35),
                 })
    st.caption(f"共 {len(df_display)} 条记录 | 数据持续更新中")

    # ── Per-university breakdown when a specific uni is selected ──
    if sel_uni != "全部":
        uid_q = session.execute(_sql("SELECT id FROM universities WHERE name=:n"), {"n": sel_uni}).first()
        if uid_q:
            uid = uid_q[0]
            st.markdown("---")
            st.markdown(f"### {sel_uni} 各专业录取详情")

            all_scores = session.execute(_sql("""
                SELECT year, major_name, min_score, min_rank, avg_score
                FROM admission_scores
                WHERE university_id=:uid AND province='天津'
                ORDER BY year DESC, major_name
            """), {"uid": uid}).all()

            if all_scores:
                score_data = {}
                for year, major, mins, rank, avg in all_scores:
                    k = major or "统一录取"
                    if k not in score_data:
                        score_data[k] = {}
                    score_data[k][year] = {"min_score": mins, "min_rank": rank, "avg_score": avg}

                rows = []
                for major_name, years_data in sorted(score_data.items()):
                    row = {"专业": major_name}
                    for eyear in [2025, 2024, 2023]:
                        if eyear in years_data:
                            d = years_data[eyear]
                            row[f"{eyear}最低分"] = d["min_score"] or "-"
                            row[f"{eyear}最低位次"] = d["min_rank"] or "-"
                            row[f"{eyear}平均分"] = d["avg_score"] or "-"
                        else:
                            row[f"{eyear}最低分"] = "-"
                            row[f"{eyear}最低位次"] = "-"
                            row[f"{eyear}平均分"] = "-"
                    rows.append(row)

                if rows:
                    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
            else:
                uni_majors = session.execute(_sql("""
                    SELECT m.name, m.category, d.name as dept
                    FROM undergrad_majors m
                    LEFT JOIN departments d ON m.department_id = d.id
                    WHERE m.university_id=:uid
                    ORDER BY m.name
                """), {"uid": uid}).all()
                if uni_majors:
                    rows = [{"专业名称": m[0], "类别": m[1] or "-", "所属学院": m[2] or "-"} for m in uni_majors]
                    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
                    st.caption(f"共 {len(rows)} 个专业（录取分数数据待补充）")

    # Download button
    if st.button("📥 导出当前视图为CSV"):
        st.session_state["_admission_csv"] = df_display.to_csv(index=False, encoding="utf-8-sig")
    if st.session_state.get("_admission_csv"):
        st.download_button("点击下载", data=st.session_state["_admission_csv"],
                           file_name="招生录取明细.csv", mime="text/csv")


# ════════════════════════════════════════ 生涯规划（八连问）
def show_plan():
    st.markdown("## 生涯规划")
    st.info("回答几个问题，帮你缩小专业和院校选择范围。")

    # ── 霍兰德职业兴趣测评 ────────────────────────────
    with st.expander("🧠 霍兰德职业兴趣测评 — 发现你的兴趣类型", expanded=False):
        st.markdown("""
        <div style="font-size:0.9rem;color:var(--text-secondary);margin-bottom:0.8rem;">
        霍兰德六型（RIASEC）帮你定位职业兴趣方向。拖动滑块评估每项特质的符合程度（0=完全不符合 → 10=完全符合）。
        </div>
        """, unsafe_allow_html=True)

        if "holland" not in st.session_state:
            st.session_state.holland = {"R": 5, "I": 5, "A": 5, "S": 5, "E": 5, "C": 5}

        cols = st.columns(3)
        labels = [
            ("R", "🔧 现实型", "动手操作、机械制造、户外工作", "R"),
            ("I", "🔭 研究型", "科学探索、分析推理、独立思考", "I"),
            ("A", "🎨 艺术型", "创意表达、审美设计、自我展现", "A"),
            ("S", "🤝 社会型", "助人合作、教育培训、沟通协调", "S"),
            ("E", "💼 企业型", "领导决策、商业拓展、说服影响", "E"),
            ("C", "📊 常规型", "数据处理、条理规范、执行力强", "C"),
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
        categories = ["现实型\nR", "研究型\nI", "艺术型\nA", "社会型\nS", "企业型\nE", "常规型\nC"]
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

    # 用session_state保存答案
    if "plan" not in st.session_state:
        st.session_state.plan = {}

    qa = [
        ("q1", "想学医吗？", [
            ("临床医学", "需要长期投入，学历要求高，但越老越值钱"),
            ("口腔/眼视光", "性价比高，本科可就业，工作强度相对低"),
            ("不想学医", "排除医学类专业"),
        ]),
        ("q2", "想当老师吗？", [
            ("公费师范生", "包编包岗，适合求稳，但有服务期"),
            ("普通师范", "大城市公立学校普遍要硕士，竞争激烈"),
            ("不当老师", "排除师范类"),
        ]),
        ("q3", "物理成绩怎么样？", [
            ("好，尤其是电学好", "可选电子信息、电气工程（高薪，进电网机会大）"),
            ("好，尤其是力学好", "可选土木、机械（国企多，稳定但起薪低）"),
            ("物理一般或不想学", "排除大部分工科专业"),
        ]),
        ("q4", "能接受化学/生物相关吗？", [
            ("能接受，也愿意读博", "生化环材需读到博士才有好出路"),
            ("能接受本科就业", "化工、制药、食品等，本科可就业但薪资不高"),
            ("完全不想碰", "排除化学/生物相关专业"),
        ]),
        ("q5", "数学成绩怎么样？", [
            ("好，想搞计算机/AI", "计算机、软件工程、人工智能（高薪但竞争大）"),
            ("好，想搞统计/金融", "统计学、金融学、数据科学"),
            ("一般", "避开对数学要求高的专业"),
        ]),
        ("q6", "未来倾向什么方向？", [
            ("体制内（考公/考编）", "推荐法学、汉语言、计算机（考公岗位最多）"),
            ("市场化就业（企业）", "推荐工科、计算机、金融"),
            ("还不确定", "建议选基础宽的专业，留转行余地"),
        ]),
        ("q7", "家庭经济条件如何？", [
            ("普通家庭，需要早赚钱", "选工科、计算机、医学等就业确定性高的"),
            ("条件尚可，支持深造", "可选方向更多，支持读研读博"),
            ("条件紧张", "关注公费师范生、军校、定向招生等"),
        ]),
        ("q8", "能接受去外地读书吗？", [
            ("优先天津", "聚焦天津本地高校"),
            ("一线城市优先", "北京、上海、深圳的高校"),
            ("都可以", "全国范围内选择"),
        ]),
    ]

    for key, question, options in qa:
        with st.container(border=True):
            st.markdown(f"**{question}**")
            for val, desc in options:
                if st.button(desc[:40] + ("…" if len(desc) > 40 else ""), key=f"{key}_{val}", use_container_width=True):
                    st.session_state.plan[key] = val
                    st.rerun()
            if key in st.session_state.plan:
                st.success("已选择：" + st.session_state.plan[key])

    if len(st.session_state.plan) >= 3:
        st.markdown("---")
        st.markdown("### 初步建议")

        # 根据回答推荐学科门类
        rec_major_names = []  # 具体专业名（用于查知识库）
        rec_categories = []   # 专业类名
        plan = st.session_state.plan

        if plan.get("q1") == "临床医学": rec_major_names.append("临床医学")
        if plan.get("q1") == "口腔/眼视光": rec_major_names.append("口腔医学")
        if plan.get("q2") in ("公费师范生", "普通师范"):
            rec_categories.append("师范类")
            rec_major_names.append("汉语言文学")
        if plan.get("q3") == "好，尤其是电学好":
            rec_major_names.extend(["电子信息工程", "电气工程及其自动化", "通信工程"])
        if plan.get("q3") == "好，尤其是力学好":
            rec_major_names.extend(["机械工程", "土木工程"])
        if plan.get("q5") == "好，想搞计算机/AI":
            rec_major_names.extend(["计算机科学与技术", "软件工程", "人工智能", "数据科学与大数据技术"])
        if plan.get("q5") == "好，想搞统计/金融":
            rec_major_names.extend(["统计学", "金融学", "经济学"])
        if plan.get("q6") == "体制内（考公/考编）":
            rec_major_names.extend(["法学", "汉语言文学", "会计学", "计算机科学与技术"])
        if plan.get("q6") == "市场化就业（企业）":
            rec_major_names.extend(["计算机科学与技术", "电子信息工程", "金融学", "统计学"])

        if rec_major_names:
            # 去重
            rec_major_names = list(dict.fromkeys(rec_major_names))
            st.markdown("**推荐关注专业方向：**" + "、".join(rec_major_names))

            # 额外渠道推荐
            tips = []
            if plan.get("q6") == "体制内（考公/考编）":
                tips.append("国考岗位最多: 财政学(10834个岗)、经济学(9940)、计算机(7079)、法学(5748)")
            if plan.get("q3") == "好，尤其是电学好":
                tips.append("国家电网校招大户: 华北电力、西交、三峡大学、东北电力、上海电力")
            if plan.get("q5") == "好，想搞计算机/AI":
                tips.append("人工智能行业需供比3.5:1，应届年薪50-120万。华为/腾讯校招参考: 浙大、华科、成电、北邮、西电")
            if plan.get("q7") == "条件紧张":
                tips.append("推荐关注: 公费师范生(包编包岗)、军校(免学费包分配)、军队文职(月薪9000-12000)")
            for t in tips:
                st.info(t)

            # ── 专业-职业展示 ────────────────────────────
            with st.expander("📖 查看各专业职业方向详情", expanded=True):
                for major_name in rec_major_names:
                    info = MAJOR_CAREERS.get(major_name)
                    if not info:
                        continue
                    st.markdown(f"##### {major_name}  ({info['门类']} · {info['专业类']})")
                    st.markdown(f"*{info['概述']}*")
                    for d in info["就业方向"]:
                        st.markdown(f"""
**{d['方向']}** — {d['薪资范围']} ({d['学历要求']})
岗位: {'、'.join(d['岗位'][:4])}
典型雇主: {'、'.join(d['典型雇主'][:4])}
""")
                    # 考公/考研
                    cols = st.columns(2)
                    cols[0].caption(f"📋 考公情况: {info['考公情况']}")
                    grad = info.get('考研方向', [])
                    if isinstance(grad, dict):
                        xs_list = grad.get('学硕', [])[:3]
                        zs_list = grad.get('专硕', [])[:3]
                        xs = f"{tip('学硕', '学术学位，侧重科研论文，学制3年，适合想读博/进高校的')}: {'、'.join(xs_list)}" if xs_list else ""
                        zs = f"{tip('专硕', '专业学位，侧重实务应用，学制2-3年，适合想直接就业的')}: {'、'.join(zs_list)}" if zs_list else ""
                        grad_str = f"{xs} | {zs}" if xs and zs else xs or zs
                    else:
                        grad_str = '、'.join(grad[:3]) if grad else ""
                    cols[1].markdown(f"<div style='font-size:0.85rem;color:#6b6760;line-height:1.6;'>🎓 <strong>考研方向</strong>: {grad_str}</div>", unsafe_allow_html=True)
                    st.caption(f"💡 建议: {info['建议路径']}")
                    st.divider()

            # 一站式推荐
            if st.button("查看推荐院校", use_container_width=True):
                # 1. 选调生资格
                if plan.get("q6") == "体制内（考公/考编）":
                    st.markdown("### 有中央选调生资格的院校")
                    xd_unis = session.execute(_sql(
                        "SELECT name FROM universities WHERE intro LIKE '%选调生%' ORDER BY name")).fetchmany(15)
                    if xd_unis:
                        st.write("、".join([r[0] for r in xd_unis]))

                # 3. 天津录取位次
                if plan.get("q8") == "优先天津" or plan.get("q8") == "":
                    st.markdown("### 天津录取参考（2024-2025）")
                    scores = session.execute(_sql(
                        "SELECT u.name, a.min_rank, a.year FROM admission_scores a JOIN universities u ON a.university_id=u.id WHERE a.province='天津' AND a.min_rank IS NOT NULL AND a.year=2025 ORDER BY a.min_rank LIMIT 20"
                    )).all()
                    if scores:
                        st.dataframe(
                            pd.DataFrame([{"大学": s[0], "位次": s[1], "年份": s[2]} for s in scores]),
                            use_container_width=True, hide_index=True
                        )

                # 4. 保研率
                st.markdown("### 保研率参考（2024届）")
                br_rows = session.execute(_sql(
                    "SELECT u.name, e.baoyan_rate FROM employment_reports e JOIN universities u ON e.university_id=u.id WHERE e.baoyan_rate>30 ORDER BY e.baoyan_rate DESC LIMIT 15"
                )).all()
                if br_rows:
                    st.dataframe(
                        pd.DataFrame([{"大学": r[0], "保研率": f"{r[1]:.1f}%"} for r in br_rows]),
                        use_container_width=True, hide_index=True
                    )

        else:
            st.markdown("*继续回答问题，建议会更精准。*")

        if st.button("重新开始", use_container_width=True, key="reset_plan"):
            st.session_state.plan = {}
            st.rerun()


# ════════════════════════════════════════ 专业职业方向探索
def show_careers():
    st.markdown("## 🧭 专业职业方向探索")
    st.caption("查看各专业毕业后做什么、薪资多少、考公前景如何")

    if not MAJOR_CAREERS:
        st.warning("暂无专业职业数据")
        return

    # 按门类分组
    categories = sorted(set(v["门类"] for v in MAJOR_CAREERS.values()))
    sel_cat = st.selectbox("选择学科门类", ["全部"] + categories)

    # 筛选
    filtered = {k: v for k, v in MAJOR_CAREERS.items()
                if sel_cat == "全部" or v["门类"] == sel_cat}

    # 搜索（支持别名/岗位/雇主）
    search = st.text_input("🔍 搜索专业或职业", placeholder="例如：程序员、兽医、修车、会计、当老师…")
    if search:
        def match(major_name, info):
            if search in major_name:
                return True
            if search in info.get("概述", ""):
                return True
            for alias in info.get("别名", []):
                if search in alias:
                    return True
            for d in info.get("就业方向", []):
                for job in d.get("岗位", []):
                    if search in job:
                        return True
                for emp in d.get("典型雇主", []):
                    if search in emp:
                        return True
            return False
        filtered = {k: v for k, v in filtered.items() if match(k, v)}

    st.caption(f"共 {len(filtered)} 个专业")

    # 政策学科热度分析器（缓存单例）
    from core.policy_trends import get_analyzer as _get_pa2
    _pa2 = _get_pa2()
    _pa2.analyze()

    for major_name in sorted(filtered.keys()):
        info = filtered[major_name]
        _risk_tag = {"high": "\U0001f534", "medium": "\U0001f7e1", "low": "\U0001f7e2", "unknown": "\u26aa"}.get(
            get_indicators().all_indicators(major_name)["risk_level"], "\u26aa")
        # 政策热度趋势
        _pt = _pa2.guess_major_trend(major_name)
        _pt_icon = {"升温": "🔥", "降温": "❄️", "稳定": "✅", "未知": ""}.get(_pt["trend"], "")
        _pt_label = _pt["trend"]
        _pt_str = f"{_pt_icon} {_pt_label}" if _pt_label != "未知" else ""

        with st.expander(f"{_risk_tag} **{major_name}**  {_pt_str}  ({info['门类']} · {info['专业类']})"):
            st.markdown(f"*{info['概述']}*")

            # 就业方向表格
            rows = []
            for d in info["就业方向"]:
                rows.append({
                    "方向": d['方向'],
                    "薪资范围": d['薪资范围'],
                    "学历要求": d['学历要求'],
                    "典型岗位": '、'.join(d['岗位'][:3]),
                    "典型雇主": '、'.join(d['典型雇主'][:3]),
                })
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

            cols = st.columns(3)
            cols[0].info(f"📋 考公\n{info['考公情况']}")
            grad = info.get('考研方向', [])
            if isinstance(grad, dict):
                xs_list = grad.get('学硕', [])[:3]
                zs_list = grad.get('专硕', [])[:3]
                xs = f"{tip('学硕', '学术学位，侧重科研论文，学制3年，适合想读博/进高校的')}: {'、'.join(xs_list)}" if xs_list else ""
                zs = f"{tip('专硕', '专业学位，侧重实务应用，学制2-3年，适合想直接就业的')}: {'、'.join(zs_list)}" if zs_list else ""
                grad_str = f"{xs}\n{zs}" if xs and zs else xs or zs
            else:
                grad_str = '、'.join(grad[:3]) if grad else ""
            cols[1].markdown(f"<div style='background:var(--card);border:1px solid var(--border-light);border-radius:8px;padding:0.5rem 0.7rem;font-size:0.85rem;line-height:1.6;'>🎓 <strong>考研</strong><br>{grad_str}</div>", unsafe_allow_html=True)
            cols[2].info(f"💡 建议\n{info['建议路径']}")

            # 核心技能标签
            if "核心技能" in info:
                tags = "".join(f"<span class='tag tag-data'>{s}</span>" for s in info["核心技能"])
                st.markdown(f"<div style='margin-top:6px'>{tags}</div>", unsafe_allow_html=True)

            # ── 就业风险指标 ──
            ind = get_indicators().all_indicators(major_name)
            ent = ind["enterprise_demand"]
            civ = ind["civil_service_posts"]
            grad = ind["grad_pressure"]
            risk = ind["risk_level"]

            risk_icon = {"low": "🟢", "medium": "🟡", "high": "🔴"}.get(risk, "⚪")
            risk_label = {"low": "低风险", "medium": "中等", "high": "需留意"}.get(risk, "未知")

            civ_pct = ""
            try:
                from core.career_indicators import load_civil_service_scores
                _cs, _total = load_civil_service_scores()
                if civ and _total:
                    civ_pct = f"({civ*100//_total}%)"
            except Exception:
                pass

            # 学科热度趋势
            _trend_data = get_policy_analyzer()
            _disc_trend = _trend_data.get_discipline_trend(major_name)
            _trend_icon = {"升温": "🔥", "降温": "💨", "稳定": "➖"}.get(_disc_trend["trend"], "")
            _trend_str = f"{_trend_icon} {_disc_trend['trend']}" if _disc_trend["trend"] != "未知" else ""

            st.markdown(f"""
            <div style="display:flex;gap:12px;flex-wrap:wrap;margin-top:10px;padding:8px 12px;background:var(--card);border:1px solid var(--border-light);border-radius:var(--radius-sm);font-size:0.82rem;">
                <span title="招聘该专业的公司数量，越高越好"><b>🏢 企业需求</b> {ent}家</span>
                <span title="该专业可报考的公务员岗位数，越高越友好"><b>📋 考公可报</b> {civ}岗{civ_pct}</span>
                <span title="深造压力 0-100，越高越需要读到硕博"><b>🎓 深造压力</b> {grad}/100</span>
                <span title="基于新闻联播政策关键词频次变化的学科热度趋势"><b>📊 政策热度</b> {_trend_str}</span>
                <span style="margin-left:auto;font-weight:600;"
                      title="{risk_label}：企业需求{ent}家，考公{civ}岗，深造{grad}/100">综合 {risk_icon} {risk_label}</span>
            </div>
            """, unsafe_allow_html=True)


            # 数据时效
            _fresh = get_data_freshness()
            _fresh_parts = []
            for _k, _v in sorted(_fresh.items()):
                _d = _v.get("date", "")
                _age = _v.get("days_old", 0)
                if isinstance(_age, (int, float)) and _age > 0:
                    _fresh_parts.append(f"{_k}: {_d}({_age:.0f}天前)")
                else:
                    _fresh_parts.append(f"{_k}: {_d}")
            if _fresh_parts:
                st.caption("📅 数据时效 " + " | ".join(_fresh_parts))


def show_grad_paths():
    """毕业去向全景图 — 大四后所有可能路径及对应数据。"""
    import json as _json, os as _os

    _fp = _os.path.join(_os.path.dirname(__file__), "..", "data", "grad_paths.json")
    if not _os.path.exists(_fp):
        st.warning("暂无毕业去向数据")
        return
    with open(_fp, "r", encoding="utf-8") as _f:
        CATEGORIES = _json.load(_f)

    st.markdown("# 毕业去向全景图")
    st.caption("大学毕业后有哪些路可以走？每条路适合什么人、需要准备什么、哪些专业/大学有优势")

    # ── 快速定位标签 ──
    all_tags = [(p["name"], p["id"], cat["icon"]) for cat in CATEGORIES for p in cat["paths"]]
    tag_cols = st.columns(len(all_tags))
    for i, (name, pid, icon) in enumerate(all_tags):
        if tag_cols[i].button(f"{icon} {name}", key=f"gtag_{pid}", use_container_width=True):
            st.session_state[f"_gp_expand_{pid}"] = not st.session_state.get(f"_gp_expand_{pid}", False)
            st.rerun()

    st.divider()

    for cat in CATEGORIES:
        st.markdown(f"## {cat['icon']} {cat['category']}")
        st.caption(cat["description"])

        for p in cat["paths"]:
            expanded = st.session_state.get(f"_gp_expand_{p['id']}", False)
            with st.expander(f"**{p['name']}**", expanded=expanded):
                st.markdown(f"*{p['description']}*")

                cols = st.columns([3, 2])
                with cols[0]:
                    gz = p.get("适合人群", [])
                    if gz:
                        st.markdown("**适合什么样的人：**")
                        for g in gz:
                            st.markdown(f"- {g}")
                    adv = p.get("优势专业", "")
                    if adv:
                        st.markdown("**优势专业：**")
                        if isinstance(adv, list):
                            st.markdown("、".join(adv))
                        else:
                            st.markdown(adv)

                with cols[1]:
                    if p.get("薪资范围"):
                        st.markdown(f"**💰 薪资参考：**{p['薪资范围']}")
                    if p.get("学历要求"):
                        st.markdown(f"**📋 学历要求：**{p['学历要求']}")
                    if p.get("需要提前准备"):
                        st.markdown(f"**📌 现在就要准备：**{p['需要提前准备']}")
                    if p.get("注意事项"):
                        st.markdown(f"**⚠️ 注意：**{p['注意事项']}")
                    if p.get("限制"):
                        st.markdown(f"**🔒 限制条件：**{p['限制']}")

                # ── 关联现有数据 ──
                dq = p.get("data_query", "")
                if dq == "baoyan_rate":
                    with st.container(border=True):
                        st.markdown("📊 **保研率数据（系统中已有）**")
                        _br = session.execute(_sql(
                            "SELECT u.name, e.baoyan_rate FROM employment_reports e "
                            "JOIN universities u ON e.university_id=u.id "
                            "WHERE e.baoyan_rate IS NOT NULL ORDER BY e.baoyan_rate DESC LIMIT 15"
                        )).all()
                        if _br:
                            st.dataframe(
                                pd.DataFrame([{"大学": r[0], "保研率": f"{r[1]:.1f}%"} for r in _br]),
                                use_container_width=True, hide_index=True
                            )
                        if st.button("查看全部保研数据 →", key=f"gp_br_{p['id']}"):
                            goto("保研就业")

                elif dq == "civil_service":
                    with st.container(border=True):
                        st.markdown("📊 **考公专业目录（系统中已有）**")
                        from core.career_indicators import load_civil_service_scores as _lcs
                        _cs_scores, _cs_total = _lcs()
                        if _cs_scores:
                            _cs_rows = sorted(_cs_scores.items(), key=lambda x: -x[1]["posts"])[:20]
                            st.dataframe(
                                pd.DataFrame([{"专业": k, "国考岗位数": v["posts"]} for k, v in _cs_rows]),
                                use_container_width=True, hide_index=True
                            )
                            st.caption(f"2025年国考总岗位: {_cs_total}个 | 热门专业: 财政学(10834个岗)、经济学(9940)、计算机(7079)、法学(5748)")

                elif dq == "enterprise_target":
                    _etype = p.get("data_params", {}).get("type", "")
                    with st.container(border=True):
                        st.markdown(f"📊 **校招企业数据（系统中已有）**")
                        _ents = [c for c in COMPANIES if c.get("type") == _etype and c.get("recruitment")]
                        if _ents:
                            st.markdown(f"有校招数据的{_etype} (**{len(_ents)}家**)：{'、'.join(c['name'] for c in _ents[:10])}" + ("..." if len(_ents) > 10 else ""))
                        if st.button("查看全部企业 →", key=f"gp_ent_{p['id']}"):
                            goto("企业库")

                elif dq == "xuan_diao":
                    with st.container(border=True):
                        st.markdown("📊 **选调生资格院校（系统中已有）**")
                        _xd = session.execute(_sql(
                            "SELECT name FROM universities WHERE intro LIKE '%选调生%' ORDER BY name"
                        )).all()
                        if _xd:
                            st.markdown(f"有选调生资格的院校：**{len(_xd)}所**")
                            st.markdown("、".join(r[0] for r in _xd))
                            st.caption("中央选调34所（全部985），各省定向选调范围更大（含部分211）")

                elif dq == "special_paths":
                    _sp = p.get("data_params", {}).get("path", "")
                    with st.container(border=True):
                        st.markdown(f"📊 **{_sp}数据（系统中已有）**")
                        _sp_path = _os.path.join(_os.path.dirname(__file__), "..", "data", "special_paths.json")
                        if _os.path.exists(_sp_path):
                            _sp_data = _json.load(open(_sp_path, "r", encoding="utf-8")).get(_sp, {})
                            if _sp_data:
                                for k, v in _sp_data.items():
                                    st.markdown(f"- **{k}：**{v}")

                elif dq == "employment_report":
                    _field = p.get("data_params", {}).get("field", "")
                    _label = {"domestic_graduate_rate": "国内深造率", "overseas_rate": "出国率"}
                    with st.container(border=True):
                        st.markdown(f"📊 **{_label.get(_field, _field)}数据（系统中已有）**")
                        _er = session.execute(_sql(
                            f"SELECT u.name, e.{_field} FROM employment_reports e "
                            f"JOIN universities u ON e.university_id=u.id "
                            f"WHERE e.{_field} IS NOT NULL ORDER BY e.{_field} DESC LIMIT 15"
                        )).all()
                        if _er:
                            st.dataframe(
                                pd.DataFrame([{"大学": r[0], _label.get(_field, _field): f"{r[1]:.1f}%"} for r in _er]),
                                use_container_width=True, hide_index=True
                            )

                elif dq == "special_data":
                    _file = p.get("data_params", {}).get("file", "")
                    with st.container(border=True):
                        st.markdown(f"📊 **{p['name']}相关数据（系统中已有）**")
                        _sd_path = _os.path.join(_os.path.dirname(__file__), "..", "data", f"{_file}.json")
                        if _os.path.exists(_sd_path):
                            _sd = _json.load(open(_sd_path, "r", encoding="utf-8"))
                            st.markdown(f"数据已加载（{len(_sd) if isinstance(_sd, list) else len(_sd)}条记录）")
                            if st.button(f"查看详细数据 →", key=f"gp_sd_{p['id']}"):
                                st.info(f"数据文件: data/{_file}.json")

    # ── 综合建议 ──
    st.divider()
    st.markdown("## 💡 给高二家长的几点建议")
    st.markdown("""
1. **路径决定专业，专业决定学校** — 先想清楚孩子大概适合哪条路，再倒推选什么专业、什么层次的学校
2. **不要把所有鸡蛋放一个篮子** — 建议选"进可攻退可守"的专业（计算机、电子、法学等），无论考研考公就业都有出路
3. **保研是性价比最高的路径** — 如果孩子能在大一到大三自律学习，保研比考研轻松太多，而且可以保外校
4. **学历贬值是真实趋势** — 30年前中专=铁饭碗，20年前本科=好工作，现在硕士=入场券，未来博士可能常态化
5. **选城市就是选机会** — 北京上海的资源密度是其他城市的3-5倍，实习机会、校招数量、信息获取都有明显优势
    """)

    st.caption("数据来源：教育部、各高校就业质量报告、国考/省考招录公告、校招企业数据库综合整理 | 仅供参考")



def show_future_outlook():
    """专业前景预测 — 综合多源数据对未来7-10年专业前景的量化评估。"""
    from core.future_outlook import get_outlook as _go, refresh_outlook as _ro

    st.markdown("# 专业前景预测")

    _col_r1, _col_r2 = st.columns([4, 1])
    with _col_r2:
        if st.button("\U0001f504 \u5237\u65b0数据", use_container_width=True):
            _ro()
            st.rerun()
    with _col_r1:
        st.caption(
            "基于企业校招需求 + 政策信号 + 行业趋势 + 考公岗位 + 深造压力 + AI替代风险 + 薪资潜力 七维加权评估。"
            "数据来源于新闻联播AI分析(147天)、企业校招库(299家)、行业趋势报告、考公目录等。"
            "切换场景查看不同时间线的权重配置。"
        )

    # ── 场景选择 ──
    from core.future_outlook import SCENARIOS as _SCENARIOS, WEIGHT_COLORS as _WC
    _scenario = st.session_state.get("fo_scenario", "3年后上(2029)")
    _sc_keys = list(_SCENARIOS.keys())
    _sc_cols = st.columns(len(_sc_keys))
    for _i, _sk in enumerate(_sc_keys):
        _sv = _SCENARIOS[_sk]
        with _sc_cols[_i]:
            st.button(
                f"{_sv['badge']} {_sk}",
                use_container_width=True,
                key=f"fo_sc_{_i}",
                on_click=lambda s=_sk: st.session_state.update(fo_scenario=s),
            )
            st.caption(_sv["desc"])

    # 场景说明
    if _scenario in _SCENARIOS:
        st.info(_SCENARIOS[_scenario]["note"])

    # 权重展示（动态）
    _cur_weights = _SCENARIOS[_scenario]["weights"]
    _wh = f"<div style='display:flex;flex-wrap:wrap;gap:0.4rem;margin-bottom:0.8rem;'>"
    _wh += f"<span style='background:#e8e4dc;color:#5c5a54;border-radius:4px;padding:0.2rem 0.6rem;font-size:0.8rem;'>{_scenario} 权重: </span>"
    for _wn, _wv in _cur_weights.items():
        _wbg = _WC.get(_wn, "#888")
        _wh += f"<span style='background:{_wbg};color:white;border-radius:4px;padding:0.2rem 0.6rem;font-size:0.8rem;'>{_wn} {_wv*100:.0f}%</span>"
    _wh += "</div>"
    st.markdown(_wh, unsafe_allow_html=True)
    _outlook = _go()

    _all_majors = list(MAJOR_CAREERS.keys())
    if not _all_majors:
        st.warning("\u6682\u65e0\u4e13\u4e1a数据")
        return

    col1, col2, col3 = st.columns([2, 2, 1])
    with col1:
        _cats = sorted(set(v.get("门类", "") for v in MAJOR_CAREERS.values()))
        _sel_cat = st.selectbox("\u5b66\u79d1门类", ["\u5168\u90e8"] + _cats, key="fo_cat")
    with col2:
        _search = st.text_input("\u641c\u7d22\u4e13\u4e1a", placeholder="\u8f93\u5165\u4e13\u4e1a\u540d\u79f0", label_visibility="collapsed")
    with col3:
        _top_n = st.selectbox("\u663e\u793a\u6570\u91cf", [30, 50, 100, 200], index=1, key="fo_top")

    _filtered = _all_majors
    if _sel_cat != "\u5168\u90e8":
        _filtered = [m for m in _filtered if MAJOR_CAREERS.get(m, {}).get("门类") == _sel_cat]
    if _search:
        _filtered = [m for m in _filtered if _search in m]

    with st.spinner(f"\u6b63\u5728\u8ba1\u7b97 {min(len(_filtered), _top_n)} \u4e2a\u4e13\u4e1a\u7684\u524d\u666f\u6307\u6570..."):
        _results = _outlook.compute_all(_filtered[:_top_n], scenario=_scenario)

    if not _results:
        st.info("\u65e0\u5339\u914d\u7ed3\u679c")
        return

    _trend_icon_map = {"up": "\U0001f53a", "down": "\U0001f53b", "stable": "\u2192"}
    _rows = []
    for r in _results:
        _ti = _trend_icon_map.get(r["trend"], "")
        _rows.append({
            "\u4e13\u4e1a": r["major"],
            "\u524d\u666f\u6307\u6570": r["overall"],
            "\u8bc4\u7ea7": r["level"],
            "\u8d8b\u52bf": _ti,
            "\u4f01\u4e1a\u9700\u6c42": r["factors"]["\u4f01\u4e1a\u9700\u6c42"]["score"],
            "\u653f\u7b56\u70ed\u5ea6": r["factors"]["\u653f\u7b56\u70ed\u5ea6"]["score"],
            "\u884c\u4e1a\u589e\u957f": r["factors"]["\u884c\u4e1a\u589e\u957f"]["score"],
            "\u8003\u516c\u53cb\u597d": r["factors"]["\u8003\u516c\u53cb\u597d"]["score"],
            "\u6df1\u9020\u538b\u529b": r["factors"]["\u6df1\u9020\u538b\u529b"]["score"],
            "AI\u98ce\u9669": r["factors"]["AI\u66ff\u4ee3\u98ce\u9669"]["score"],
            "\u85aa\u8d44\u6f5c\u529b": r["factors"]["\u85aa\u8d44\u6f5c\u529b"]["score"],
        })
    _df = pd.DataFrame(_rows)

    _sel_ev = st.dataframe(_df, use_container_width=True, hide_index=True,
                           on_select="rerun", selection_mode="single-row",
                           column_config={
                               "\u524d\u666f\u6307\u6570": st.column_config.NumberColumn(format="%.1f"),
                               "\u4f01\u4e1a\u9700\u6c42": st.column_config.NumberColumn(format="%d"),
                               "\u653f\u7b56\u70ed\u5ea6": st.column_config.NumberColumn(format="%d"),
                               "\u884c\u4e1a\u589e\u957f": st.column_config.NumberColumn(format="%d"),
                               "\u8003\u516c\u53cb\u597d": st.column_config.NumberColumn(format="%d"),
                               "\u6df1\u9020\u538b\u529b": st.column_config.NumberColumn(format="%d"),
                               "AI\u98ce\u9669": st.column_config.NumberColumn(format="%d"),
                               "\u85aa\u8d44\u6f5c\u529b": st.column_config.NumberColumn(format="%d"),
                           })
    try:
        _sel_rows = _sel_ev["selection"]["rows"]
        if _sel_rows:
            st.session_state["fo_detail"] = _df.iloc[_sel_rows[0]]["\u4e13\u4e1a"]
    except (TypeError, KeyError, AttributeError, IndexError):
        pass

    st.caption(f"\u663e\u793a {len(_results)} \u4e2a\u4e13\u4e1a | \u7efc\u5408\u524d\u666f\u6307\u6570=\u4e03\u7ef4\u52a0\u6743\u603b\u5206(0-100) | \u8bc4\u7ea7\u8bf4\u660e: \u226575\u4f18\u79c0, \u226560\u826f\u597d, \u226545\u4e2d\u7b49, <45\u9700\u8c28\u614e")

    st.divider()

    st.markdown("## \u4e13\u4e1a\u8be6\u60c5\u5206\u6790")
    _sel = st.selectbox("\u4e5f\u53ef\u4ece\u4e0b\u62c9\u9009\u62e9", [""] + _filtered, key="fo_detail")
    if _sel:
        r = _outlook.compute(_sel, scenario=_scenario)
        if r:
            _trend_label = {"up": "\u4e0a\u5347\u8d8b\u52bf", "down": "\u4e0b\u964d\u8d8b\u52bf", "stable": "\u5e73\u7a33"}
            c1, c2, c3 = st.columns([1, 1, 1])
            c1.metric("\u524d\u666f\u6307\u6570", f"{r['overall']:.1f}", delta=_trend_label.get(r["trend"], ""))
            c2.metric("\u8bc4\u7ea7", r["level"])
            c3.markdown(f"<div style='font-size:2rem;text-align:center;padding:0.5rem;'>{_trend_icon_map.get(r['trend'], '')}</div>", unsafe_allow_html=True)

            _labels = list(r["factors"].keys())
            _scores = [r["factors"][k]["score"] for k in _labels]
            try:
                import plotly.graph_objects as _go2
                _fig = _go2.Figure(data=_go2.Scatterpolar(
                    r=_scores + [_scores[0]], theta=_labels + [_labels[0]],
                    fill="toself", line_color="#b87a6a",
                ))
                _fig.update_layout(
                    polar=dict(radialaxis=dict(visible=True, range=[0, 100]), angularaxis=dict(tickfont=dict(size=12))),
                    height=450, margin=dict(l=80, r=80, t=50, b=50),
                    paper_bgcolor="rgba(0,0,0,0)", font_color="#5c5a54",
                )
                st.plotly_chart(_fig, use_container_width=True)
            except Exception:
                pass

            for _k, _v in r["factors"].items():
                _pct = int(_v["score"])
                _bar_color = "#2e7d32" if _pct >= 60 else "#e65100" if _pct >= 40 else "#c62828"
                _raw = _v["raw"]
                _detail = ""
                if isinstance(_raw, dict):
                    if "keywords" in _raw:
                        _detail = ", ".join(_raw["keywords"])
                        _raw = f"{_raw.get('mentions', 0)}\u6b21\u63d0\u53ca"
                    elif "trend" in _raw:
                        _detail = _raw["trend"]
                elif isinstance(_raw, str):
                    _detail = _raw
                with st.container(border=True):
                    st.markdown(
                        f"<div style='display:flex;align-items:center;justify-content:space-between;'>"
                        f"<span style='font-weight:600;'>{_k}</span>"
                        f"<span style='color:{_bar_color};font-weight:600;'>{_pct}/100</span></div>",
                        unsafe_allow_html=True,
                    )
                    st.markdown(
                        f"<div style='background:#e8e4dc;border-radius:4px;height:8px;margin:4px 0;'>"
                        f"<div style='background:{_bar_color};border-radius:4px;height:8px;width:{_pct}%;'></div></div>",
                        unsafe_allow_html=True,
                    )
                    if _detail:
                        st.caption(f"数据: {_detail}")

            # ── 就业风险检测 ──
            from core.career_indicators import get_indicators as _gci
            _gci_data = _gci().all_indicators(_sel)
            if _gci_data["risk_level"] != "unknown":
                st.divider()
                st.markdown("### \u26a0\ufe0f \u5c31\u4e1a\u98ce\u9669\u68c0\u6d4b")
                _c1, _c2, _c3 = st.columns(3)
                with _c1:
                    _ent = _gci_data["enterprise_demand"]
                    _ecolor = "#2e7d32" if _ent > 10 else "#e65100" if _ent > 0 else "#c62828"
                    _edetail = f"{_ent}\u5bb6\u62db\u8058"
                    _elabel = "\u5145\u8db3" if _ent > 10 else "\u4e00\u822c" if _ent > 0 else "\u504f\u4f4e"
                    st.markdown(f"<div style='background:white;border-radius:8px;padding:0.8rem;text-align:center;border:1px solid #ded9d0'><div style='color:{_ecolor};font-size:1.5rem;font-weight:700;'>{_edetail}</div><div style='color:#888;font-size:0.8rem;margin-top:0.2rem;'>\u4f01\u4e1a\u9700\u6c42</div><div style='color:{_ecolor};font-size:0.7rem;'>{_elabel}</div></div>", unsafe_allow_html=True)
                with _c2:
                    _civ = _gci_data["civil_service_posts"]
                    _ccolor = "#2e7d32" if _civ > 5000 else "#e65100" if _civ > 0 else "#c62828"
                    _cdetail = f"{_civ}\u4e2a" if _civ > 0 else "\u65e0"
                    _clabel = "\u53cb\u597d" if _civ > 5000 else "\u6709\u5c97\u4f4d" if _civ > 0 else "\u504f\u51b7"
                    st.markdown(f"<div style='background:white;border-radius:8px;padding:0.8rem;text-align:center;border:1px solid #ded9d0'><div style='color:{_ccolor};font-size:1.5rem;font-weight:700;'>{_cdetail}</div><div style='color:#888;font-size:0.8rem;margin-top:0.2rem;'>\u8003\u516c\u5c97\u4f4d</div><div style='color:{_ccolor};font-size:0.7rem;'>{_clabel}</div></div>", unsafe_allow_html=True)
                with _c3:
                    _gp = _gci_data["grad_pressure"]
                    _gpcolor = "#2e7d32" if _gp < 40 else "#e65100" if _gp < 70 else "#c62828"
                    _gplabel = "\u538b\u529b\u5c0f" if _gp < 40 else "\u9002\u4e2d" if _gp < 70 else "\u538b\u529b\u5927"
                    st.markdown(f"<div style='background:white;border-radius:8px;padding:0.8rem;text-align:center;border:1px solid #ded9d0'><div style='color:{_gpcolor};font-size:1.5rem;font-weight:700;'>{_gp}</div><div style='color:#888;font-size:0.8rem;margin-top:0.2rem;'>\u6df1\u9020\u538b\u529b</div><div style='color:{_gpcolor};font-size:0.7rem;'>{_gplabel}</div></div>", unsafe_allow_html=True)
                # \u7efc\u5408\u8bc4\u7ea7
                _risk_map = {"low": ("\u4f4e\u98ce\u9669", "#2e7d32", "\u2705 \u5c31\u4e1a\u6e20\u9053\u591a\uff0c\u8f83\u5b89\u5168"),
                                 "medium": ("\u4e2d\u7b49\u98ce\u9669", "#e65100", "\u26a0\ufe0f \u9700\u5173\u6ce8\u5c31\u4e1a\u60c5\u51b5"),
                                 "high": ("\u9ad8\u98ce\u9669", "#c62828", "\u274c \u5efa\u8bae\u6df1\u5165\u4e86\u89e3\u5c31\u4e1a\u524d\u666f")}
                _rl = _gci_data["risk_level"]
                _rlabel, _rcolor, _rdesc = _risk_map.get(_rl, ("\u672a\u77e5", "#888", ""))
                st.markdown(
                    f"<div style='background:{_rcolor}15;border:1px solid {_rcolor}40;border-radius:8px;padding:0.6rem 1rem;margin-top:0.5rem;display:flex;align-items:center;justify-content:space-between;'">
                    f"<span style='font-weight:600;color:{_rcolor};'>{_rdesc}</span>"
                    f"<span style='background:{_rcolor};color:white;border-radius:12px;padding:0.2rem 0.8rem;font-size:0.8rem;font-weight:600;'>{_rlabel}</span>"
                    f"</div>",
                    unsafe_allow_html=True,
                )
                st.caption("\u57fa\u4e8e\u4f01\u4e1a\u6821\u62db\u5e93(\u4f01\u4e1a\u9700\u6c42) + \u8003\u516c\u5f55\u7528\u76ee\u5f55(\u5c97\u4f4d\u6570) + \u5b66\u79d1\u8bc4\u4f30/\u4fdd\u7814\u7387(\u6df1\u9020\u538b\u529b) \u7efc\u5408\u8bc4\u4f30")
            _ci = MAJOR_CAREERS.get(_sel, {})
            if _ci:
                st.divider()
                st.markdown(f"**{_ci.get('门类', '')} | {_ci.get('专业类', '')}**")
                if _ci.get("概述"):
                    st.markdown(_ci["概述"])
                if _ci.get("考公情况"):
                    st.markdown(f"考公情况: {_ci['考公情况']}")

            st.divider()
            if r["overall"] >= 75:
                st.success("\u2705 **\u7efc\u5408\u5efa\u8bae**：\u524d\u666f\u4f18\u79c0\uff0c\u503c\u5f97\u91cd\u70b9\u8003\u8651。\u8be5\u4e13\u4e1a\u5728\u591a\u4e2a\u7ef4\u5ea6\u8868\u73b0\u7a81\u51fa\uff0c\u672a\u67654-7\u5e74\u9700\u6c42\u786e\u5b9a\u6027\u9ad8。")
            elif r["overall"] >= 60:
                st.info("\u2139\ufe0f **\u7efc\u5408\u5efa\u8bae**：\u524d\u666f\u826f\u597d\uff0c\u53ef\u4f5c\u4e3a\u5907\u9009。\u8be5\u4e13\u4e1a\u5728\u90e8\u5206\u7ef4\u5ea6\u8868\u73b0\u4e0d\u9519\uff0c\u4f46\u9700\u5173\u6ce8\u5176\u5f31\u9879。")
            elif r["overall"] >= 45:
                st.warning("\u26a0\ufe0f **\u7efc\u5408\u5efa\u8bae**：\u524d\u666f\u4e2d\u7b49\uff0c\u9700\u7ed3\u5408\u4e2a\u4eba\u5174\u8da3\u548c\u7279\u957f\u6743\u8861。\u5efa\u8bae\u5148\u60f3\u6e05\u695a\u6bd5\u4e1a\u540e\u8d70\u54ea\u6761\u8def。")
            else:
                st.error("\u274c **\u7efc\u5408\u5efa\u8bae**：\u9700\u8c28\u614e\u9009\u62e9。\u8be5\u4e13\u4e1a\u5728\u591a\u4e2a\u7ef4\u5ea6\u5f97\u5206\u504f\u4f4e\uff0c\u5efa\u8bae\u6df1\u5165\u4e86\u89e3\u5c31\u4e1a\u60c5\u51b5\u540e\u518d\u51b3\u5b9a。")


            # ── AI 专业前景分析 ──
            st.divider()
            st.markdown("### 🤖 AI 专业前景分析")
            st.caption("调用 AI 对专业前景进行综合研判，每次点击重新生成，结果可能不同。")
            if st.button("🤖 AI 分析该专业前景", type="primary", use_container_width=True):
                from core.ai_advisor import call_deepseek as _ai_ds
                import time as _tti
                _ft_ai = "\n".join([
                    f"- {k}: {v['score']}/100 (权重 {v['weight']*100:.0f}%)"
                    for k, v in r["factors"].items()
                ])
                _prompt_ai = f"""请以高考志愿规划专家的身份，分析以下专业在「{_scenario}」场景下的前景。
        
        专业名称：{_sel}
        分析场景：{_scenario} — {_SCENARIOS[_scenario]["desc"]}
        综合前景指数：{r['overall']}/100（评级：{r['level']}，趋势：{r['trend']}）
        
        七维评分详情（当前场景权重）：
        {_ft_ai}
        
        请从以下角度进行深入分析（300-500字）：
        1. 该专业的核心优势和主要短板，在当前时间线下哪些维度最值得关注
        2. 未来7-10年的就业市场变化趋势（结合当前场景的时间窗口）
        3. 对学生能力和兴趣的要求
        4. 给正在准备高考的高二学生的具体建议"""
                with st.spinner(f"AI 正在分析 {_sel}..."):
                    _result_ai = _ai_ds(
                        "你是一位资深高考志愿规划专家，熟悉中国高校专业设置、就业市场和行业趋势。请给出客观、有数据支撑的分析。",
                        _prompt_ai
                    )
                if "error" in _result_ai:
                    st.error(_result_ai["error"])
                else:
                    st.markdown("---")
                    st.markdown(_result_ai["text"])
                    st.caption(f"—— AI 分析 · {_result_ai.get('provider', 'deepseek')} · {_tti.strftime('%Y-%m-%d %H:%M')}")
            else:
                st.info("👆 点击上方按钮，AI 将结合七维算法评分 + 自身知识分析该专业前景")



def show_references():
    '''参考文章 — 用户提供的行业趋势/政策收集文章。'''
    import os as _os, glob as _glob

    _ref_dir = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "references")
    if not _os.path.isdir(_ref_dir):
        st.warning("暂无参考文章")
        return

    st.markdown("# 参考文章")
    st.caption("收集的行业趋势、政策分析、职业规划参考文章")

    _files = sorted(_glob.glob(_os.path.join(_ref_dir, "*.md")))
    _articles = []
    for _fp in _files:
        _basename = _os.path.basename(_fp)
        if _basename == "README.md":
            continue
        with open(_fp, "r", encoding="utf-8") as _f:
            _raw = _f.read()
        # Parse frontmatter (split by ---)
        _body = _raw.strip()
        _fm = {"title": _basename.replace(".md", ""), "tags": []}
        if _raw.startswith("---"):
            _parts = _raw.split("---", 2)
            if len(_parts) >= 3:
                for _line in _parts[1].strip().split("\n"):
                    _kv = _line.split(":", 1)
                    if len(_kv) == 2:
                        _k = _kv[0].strip()
                        _v = _kv[1].strip()
                        if _v.startswith("[") and _v.endswith("]"):
                            _v = [t.strip().strip("'") for t in _v[1:-1].split(",")]
                        _fm[_k] = _v
                _body = _parts[2].strip()

        _articles.append({
            "file": _basename,
            "title": _fm.get("title", _basename),
            "date": _fm.get("date", ""),
            "source": _fm.get("source", ""),
            "tags": _fm.get("tags", []),
            "body": _body,
        })

    if not _articles:
        st.info("暂无参考文章")
        return

    for _a in _articles:
        _tags = _a["tags"] if isinstance(_a["tags"], list) else [_a["tags"]]
        _tag_html = ""
        for t in _tags:
            _tag_html += (
                '<span style="display:inline-block;background:#e8e4dc;color:#5c5a54;border-radius:4px;'
                'padding:0.1rem 0.5rem;margin:0.1rem 0.2rem;font-size:0.78rem;">' + str(t) + '</span>'
            )
        with st.container(border=True):
            c1, c2 = st.columns([1, 20])
            with c1:
                st.markdown(":page_facing_up:")
            with c2:
                st.markdown("**" + _a["title"] + "**")
                _meta = []
                if _a["date"]:
                    _meta.append(":calendar: " + _a["date"])
                if _a["source"]:
                    _meta.append(":pushpin: " + _a["source"])
                if _meta:
                    st.caption(" | ".join(_meta))
                if _tag_html:
                    st.markdown(_tag_html, unsafe_allow_html=True)

            with st.expander("阅读全文", expanded=False):
                st.markdown(_a["body"])
                st.caption("文章来源: " + _a["file"])


def goto(page_name):
    st.session_state["_nav_to"] = page_name
    st.rerun()


# ================ 热门职业排行
def show_hot_jobs():
    import pandas as _pd
    st.markdown("## \U0001f525 热门职业排行")
    st.caption("基于BOSS直聘、猎聘、脉脉等平台2025年数据综合整理")

    if not HOT_JOBS:
        st.warning("暂无热门职业数据")
        return

    col1, col2, col3 = st.columns([2, 2, 1])
    cats = sorted(set(j["category"] for j in HOT_JOBS))
    with col1:
        cf = st.selectbox("职业类别", ["全部"] + cats, key="hj_cat")
    with col2:
        src = st.text_input("搜索职位", placeholder="算法、AI、电工...", label_visibility="collapsed")
    with col3:
        top = st.selectbox("显示数量", [30, 50, 100], index=1)

    f = HOT_JOBS
    if cf != "全部":
        f = [j for j in f if j["category"] == cf]
    if src:
        f = [j for j in f if src in j["job"] or src in ",".join(j.get("skills", []))]
    f = f[:top]
    st.caption(f"显示 {len(f)} 个热门职位")

    for j in f:
        with st.container():
            cols = st.columns([0.5, 2.5, 1.5, 1, 2.5])
            rc = "#e74c3c" if j["rank"] <= 3 else "#f39c12" if j["rank"] <= 10 else "#666"
            cols[0].markdown(f"<span style='font-size:1.4rem;font-weight:800;color:{rc};'>{j['rank']}</span>", unsafe_allow_html=True)
            cols[1].markdown(f"**{j['job']}**<br><span style='font-size:0.8rem;color:#999;'>{j['category']}</span>", unsafe_allow_html=True)
            cols[2].markdown(f"<span style='font-weight:600;color:#27ae60;'>{j['salary']}</span>", unsafe_allow_html=True)
            cols[3].markdown(f"<span style='color:#e67e22;'>{j['demand_growth']}</span>", unsafe_allow_html=True)
            mh = "".join(f"<span class='tag tag-data'>{m}</span>" for m in j["related_majors"][:3])
            cols[4].markdown(mh, unsafe_allow_html=True)

            with st.popover("查看关联专业详情", use_container_width=True):
                st.markdown(f"**{j['job']}** 推荐报考专业：")
                for m in j["related_majors"]:
                    if m in MAJOR_CAREERS:
                        if st.button(f"查看{m}专业详情", key=f"hj_{j['rank']}_{m}", use_container_width=True):
                            goto("专业职业")

            try:
                sv = j["salary"].split("-")
                sk = int(sv[0].replace("K", ""))
            except:
                sk = 15
            pct = min(sk / 80, 1.0)
            bc = "#27ae60" if pct > 0.5 else "#f39c12" if pct > 0.3 else "#95a5a6"
            st.markdown(f"<div style='height:4px;background:#eee;border-radius:2px;'><div style='width:{pct*100}%;height:4px;background:{bc};border-radius:2px;'></div></div>", unsafe_allow_html=True)
            st.markdown("---")

    st.info("数据来源：脉脉《2025年度人才迁徙报告》、BOSS直聘2025年报、猎聘《2025人才供需洞察报告》")


# ================ 企业库
def show_companies():
    import pandas as _pd
    st.markdown("## 🏢 企业库")
    st.caption("央企 · 国企 · 民企 · 独角兽 · 天津重点企业 — 含校招目标院校和专业")

    if not COMPANIES:
        st.warning("暂无企业数据")
        return

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        type_filter = st.selectbox("企业类型", ["全部", "国企", "央企", "民企", "独角兽", "合资"], key="comp_type")
    with col2:
        cats = sorted(set(c["category"] for c in COMPANIES if c.get("category")))
        cat_filter = st.selectbox("行业分类", ["全部"] + cats, key="comp_cat")
    with col3:
        search = st.text_input("搜索企业", placeholder="中核、华为、国家电网...", label_visibility="collapsed")
    with col4:
        only_recruit = st.checkbox("仅有校招信息", value=False)

    filtered = COMPANIES
    if type_filter != "全部":
        filtered = [c for c in filtered if c["type"] == type_filter]
    if cat_filter != "全部":
        filtered = [c for c in filtered if c.get("category") == cat_filter]
    if search:
        filtered = [c for c in filtered if search in c["name"] or search in (c.get("description") or "")]
    if only_recruit:
        filtered = [c for c in filtered if c.get("recruitment")]

    st.caption(f"显示 {len(filtered)} 家企业（共 {len(COMPANIES)} 家）")

    for c in filtered:
        with st.container():
            col1, col2 = st.columns([1, 5])
            tmap = {"国企": "🏛️", "央企": "🏛️", "民企": "💼", "独角兽": "🦄", "合资": "🤝", "其他": "📌"}
            icon = tmap.get(c["type"], "📌")
            col1.markdown(f"<div style='font-size:2rem;text-align:center;'>{icon}</div>", unsafe_allow_html=True)
            col2.markdown(f"**{c['name']}**  <span class='tag tag-data'>{c['type']}</span>  <span style='color:#8a8680;font-size:0.85rem;'>{c.get('category','')}</span>", unsafe_allow_html=True)

            rec = c.get("recruitment")
            if rec and (rec.get("schools") or rec.get("majors")):
                col2.markdown(f"🎯 **校招目标院校**: {'、'.join(rec['schools'][:8])}{'...' if len(rec['schools'])>8 else ''}")
                col2.markdown(f"📚 **招聘专业**: {'、'.join(rec['majors'][:6])}{'...' if len(rec['majors'])>6 else ''}")

            desc = c.get("description", "")
            if desc:
                col2.markdown(f"<span style='color:#8a8680;font-size:0.85rem;'>{desc[:200]}{'...' if len(desc)>200 else ''}</span>", unsafe_allow_html=True)

            st.markdown("---")


# ================ 爬虫管理
def show_crawler_mgmt():
    """爬虫管理页面 — 与 auto_crawl.py 注册表真正绑定。"""
    import subprocess, json, os, sys as _sys
    from datetime import datetime

    st.markdown("## 🤖 爬虫管理")
    st.caption("查看爬虫状态、运行日志和定时任务配置——与 auto_crawl.py 注册表实时同步")

    # data freshness summary
    from core.data_freshness import get_stale_crawlers
    _stale2 = get_stale_crawlers()
    if _stale2:
        _parts = []
        for _n, _i in _stale2:
            _a = _i.get("age", -1)
            if _a > 0:
                _parts.append(f"{_n}({_a:.0f}天)")
            else:
                _parts.append(f"{_n}(无数据)")
        st.warning("⚠️ " + "、".join(_parts) + " 已过期，请及时更新")
    else:
        st.info("✅ 所有数据均在有效期内")


    # 加载爬虫注册表
    _auto_crawl_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "scripts", "auto_crawl.py")
    _registry = []
    try:
        import importlib.util as _iu
        _spec = _iu.spec_from_file_location("_crawler_registry", _auto_crawl_path)
        _mod = _iu.module_from_spec(_spec)
        _spec.loader.exec_module(_mod)
        _registry = getattr(_mod, "CRAWLER_REGISTRY", [])
    except Exception:
        pass

    _sched_label = {"daily": "每日", "weekly": "每周", "on_demand": "手动"}

    # 读取最新运行日志
    _log_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "crawl_logs", "summary.jsonl")
    _last_run = {}
    if os.path.exists(_log_path):
        with open(_log_path, "r", encoding="utf-8") as _f:
            for _line in _f:
                if _line.strip():
                    _e = json.loads(_line)
                    _cname = _e.get("crawler", "")
                    _last_run[_cname] = _e  # keep last (most recent)

    tab1, tab2, tab3 = st.tabs(["\U0001f4cb 概览", "\U0001f4dc 运行日志", "\u2699️ 定时任务"])

    with tab1:
        st.markdown("### 爬虫一览")
        st.markdown(
            "<div style='display:grid;grid-template-columns:1fr 2fr 0.7fr 1.2fr 1.5fr 1fr;gap:4px;padding:6px 0;"
            "border-bottom:1px solid var(--border-light);font-size:0.8rem;color:#8a8680;font-weight:600;'>"
            "<span>名称</span><span>说明</span><span>频率</span>"
            "<span>上次运行</span><span>状态</span><span>操作</span></div>",
            unsafe_allow_html=True)

        for c in _registry:
            name = c["name"]
            desc = c["desc"]
            sched = _sched_label.get(c["schedule"], c["schedule"])
            script = c["script"]
            last = _last_run.get(name, {})
            last_time = last.get("time", "")[:16] if last else ""
            last_status = last.get("status", "") if last else ""
            last_detail = last.get("detail", "")[:30] if last else ""
            # data freshness
            from core.data_freshness import check_crawler_freshness
            _fresh = check_crawler_freshness(name)
            _fresh_icon = "🔴" if _fresh["stale"] else "🟢"
            _fresh_age = _fresh.get("age", -1)
            if _fresh_age > 0:
                _fresh_tag = f'<span style="font-size:0.7rem;color:{"#b87a6a" if _fresh["stale"] else "#7a9a7a"};">{_fresh_icon} {_fresh_age:.0f}天</span>'
            else:
                _fresh_tag = f'<span style="font-size:0.7rem;color:#b87a6a;">🔴 无数据</span>'

            # 状态颜色
            if last_status in ("OK", "DONE", "success"):
                status_html = f"<span style='color:#7a9a7a;font-weight:500;'>✅ {last_time}</span>"
            elif last_status in ("FAIL", "ERROR", "TIMEOUT", "fetch_failed"):
                status_html = f"<span style='color:#b87a6a;font-weight:500;'>❌ {last_time}<br><span style='font-size:0.75rem;'>{last_detail}</span></span>"
            elif last_status in ("SKIP", "INFO"):
                status_html = f"<span style='color:#b0a898;'>{last_status} {last_time}</span>"
            else:
                status_html = "<span style='color:#b0a898;'>—</span>"

            st.markdown(
                f"<div style='display:grid;grid-template-columns:1fr 2fr 0.7fr 1.2fr 1.5fr 1fr;gap:4px;padding:8px 0;"
                f"border-bottom:1px solid var(--border-light);align-items:center;font-size:0.88rem;'>"
                f"<span style='font-weight:600;'>{name}</span> {_fresh_tag}"
                f"<span style='color:#5c5a54;font-size:0.82rem;'>{desc}</span>"
                f"<span style='font-size:0.8rem;'>{sched}</span>"
                f"<span style='font-size:0.8rem;color:#8a8680;'>{last_time}</span>"
                f"{status_html}"
                f"<span></span></div>",
                unsafe_allow_html=True)

        st.markdown("")
        st.markdown("### \U0001f680 手动触发爬虫")
        st.warning("单击按钮立即运行对应爬虫，可能耗时数分钟。请勿频繁操作。")
        _scripts_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "scripts")

        # 按日常/定时/手动分组显示按钮
        for sched_type in ["daily", "weekly", "on_demand"]:
            _group = [c for c in _registry if c["schedule"] == sched_type]
            if not _group:
                continue
            st.markdown(f"<div style='margin:0.5rem 0 0.2rem;font-size:0.85rem;font-weight:600;color:#6b6760;'>{_sched_label[sched_type]}</div>", unsafe_allow_html=True)
            _cols = st.columns(min(len(_group), 4))
            for i, c in enumerate(_group):
                with _cols[i % 4]:
                    _btn_key = f"run_{c['name']}"
                    if st.button(f"\u25b6 {c['name']}", key=_btn_key, use_container_width=True):
                        _script_path = os.path.join(_scripts_dir, c["script"])
                        _args = [c["script"]] + [str(a) for a in c.get("default_args", [])]
                        if os.path.exists(_script_path):
                            try:
                                subprocess.Popen(
                                    [_sys.executable, _script_path] + [str(a) for a in c.get("default_args", [])],
                                    cwd=os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
                                st.toast(f"\u5df2触发 {c['name']}", icon="\U0001f680")
                            except Exception as _e:
                                st.error(f"\u89e6发失败: {_e}")
                        else:
                            st.warning(f"脚本不存在: {c['script']}")

        st.markdown("---")
        st.markdown("### 运行全部")
        _all_cols = st.columns(3)
        with _all_cols[0]:
            if st.button("\u25b6 运行日常爬虫 (daily)", use_container_width=True):
                subprocess.Popen([_sys.executable, _auto_crawl_path], cwd=os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
                st.toast("\u5df2触发日常调度", icon="\U0001f680")
        with _all_cols[1]:
            if st.button("\u25b6 运行全量爬虫 (--full)", use_container_width=True):
                subprocess.Popen([_sys.executable, _auto_crawl_path, "--full"], cwd=os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
                st.toast("\u5df2触发全量调度", icon="\U0001f680")

    with tab2:
        st.markdown("### 最新运行日志")
        if os.path.exists(_log_path):
            with open(_log_path, "r", encoding="utf-8") as f:
                _entries = [json.loads(l) for l in f if l.strip()]
            # 过滤器
            _filter_crawler = st.selectbox(
                "爬虫过滤", ["全部"] + sorted(set(e["crawler"] for e in _entries)),
                key="log_filter")
            _filtered = _entries if _filter_crawler == "全部" else [e for e in _entries if e["crawler"] == _filter_crawler]
            _filtered.reverse()
            for e in _filtered[:50]:
                t = e["time"][:19]
                _c = e.get("crawler", "?").ljust(20)
                _s = e["status"]
                _d = e.get("detail", "")[:80]
                _emoji = {"OK": "\u2705", "FAIL": "\u274c", "ERROR": "\u274c", "TIMEOUT": "\u23f0",
                          "START": "\U0001f680", "DONE": "\u2705", "INFO": "\u2139️",
                          "success": "\u2705", "fetch_failed": "\u274c", "no_table": "\u26a0️",
                          "partial": "\u26a0️"}.get(_s, "\u2753")
                st.markdown(f"{_emoji} `{t}` **{_c}** [{_s}] {_d}")
        else:
            st.info("暂无日志")

    with tab3:
        st.markdown("### 定时任务配置")
        st.markdown(
            "<div style='font-size:0.85rem;color:#5c5a54;margin-bottom:1rem;'>"
            "以下任务由 auto_crawl.py 自动生成 VBS 安装脚本</div>",
            unsafe_allow_html=True)

        # 动态显示注册表信息
        _daily_count = len([c for c in _registry if c["schedule"] == "daily"])
        _weekly_count = len([c for c in _registry if c["schedule"] == "weekly"])
        _on_demand_count = len([c for c in _registry if c["schedule"] == "on_demand"])

        st.markdown(f"""
| 任务 | 时间 | 频率 | 运行内容 |
|---|---|---|---|
| GaokaoHelperDaily | 20:30 | 每天 | {_daily_count} 个 daily 类爬虫 |
| GaokaoHelperWeekly | 周日 02:00 | 每周 | {_daily_count + _weekly_count} 个爬虫（daily + weekly） |
""")

        st.markdown("**各任务包含的爬虫明细**")
        for sched_type in ["daily", "weekly"]:
            _group = [c for c in _registry if c["schedule"] == sched_type]
            if not _group:
                continue
            _task_name = "GaokaoHelperDaily" if sched_type == "daily" else "GaokaoHelperWeekly"
            st.markdown(f"**{_task_name}** → {_sched_label[sched_type]}类 ({len(_group)} 个)")
            for c in _group:
                st.markdown(
                    f"<div style='padding:0.05rem 1.5rem;font-size:0.82rem;color:#5c5a54;'>"
                    f"• {c['name']} — {c['desc']}"
                    f"</div>", unsafe_allow_html=True)

        # on_demand 不归定时任务
        _od = [c for c in _registry if c["schedule"] == "on_demand"]
        if _od:
            st.markdown(f"**手动运行** ({len(_od)} 个，未加入定时任务)")
            for c in _od:
                st.markdown(
                    f"<div style='padding:0.05rem 1.5rem;font-size:0.82rem;color:#8a8680;'>"
                    f"• {c['name']} — {c['desc']}"
                    f"</div>", unsafe_allow_html=True)

        st.markdown("---")
        st.markdown("**安装方法**: 以管理员身份运行")
        st.code("wscript scripts\\install_tasks.vbs", language="bash")
        st.markdown(
            "<div style='font-size:0.8rem;color:#b0a898;'>"
            "生成 VBS: .venv/Scripts/python scripts/auto_crawl.py --setup-task</div>",
            unsafe_allow_html=True)

        if st.button("\U0001f50d 查询定时任务状态", use_container_width=True):
            try:
                r = subprocess.run(["schtasks", "/QUERY", "/TN", "GaokaoHelperDaily", "/FO", "LIST"],
                                   capture_output=True, text=True, timeout=5)
                if r.returncode == 0:
                    st.markdown("**GaokaoHelperDaily**")
                    st.code(r.stdout)
                else:
                    st.warning("GaokaoHelperDaily 未安装")
                r2 = subprocess.run(["schtasks", "/QUERY", "/TN", "GaokaoHelperWeekly", "/FO", "LIST"],
                                   capture_output=True, text=True, timeout=5)
                if r2.returncode == 0:
                    st.markdown("**GaokaoHelperWeekly**")
                    st.code(r2.stdout)
                else:
                    st.warning("GaokaoHelperWeekly 未安装")
            except Exception:
                st.warning("无法查询定时任务状态")


def show_input():
    st.markdown("## 数据录入")
    t1, t2, t3 = st.tabs(["添加大学", "添加学科评估", "添加就业数据"])
    with t1:
        with st.form("add_uni"):
            c1, c2 = st.columns(2)
            name = c1.text_input("大学名称*"); alias = c2.text_input("简称")
            prov = c1.text_input("省份"); city = c2.text_input("城市")
            web = st.text_input("官网网址")
            cr = st.columns(4)
            is985, is211, isdual = cr[0].checkbox("985"), cr[1].checkbox("211"), cr[2].checkbox("双一流")
            intro = st.text_area("简介")
            if st.form_submit_button("保存"):
                if not name: st.error("名称为空")
                else:
                    session.add(University(name=name, alias=alias, level_985=int(is985), level_211=int(is211), level_dual=int(isdual), province=prov, city=city, website=web, intro=intro))
                    session.commit(); st.success("已添加 %s" % name)
    with t2:
        with st.form("add_eval"):
            unis = [u[0] for u in session.query(University.name).order_by(University.name).all()]
            if unis:
                un = st.selectbox("大学", unis); sub = st.text_input("学科名称")
                g = st.selectbox("评级", ["A+","A","A-","B+","B","B-","C+","C","C-"])
                if st.form_submit_button("保存"):
                    uid = session.query(University.id).filter_by(name=un).scalar()
                    session.add(SubjectEvaluation(university_id=uid, subject_name=sub, round_number=5, grade=g))
                    session.commit(); st.success("已添加")
    with t3:
        with st.form("add_emp"):
            unis = [u[0] for u in session.query(University.name).order_by(University.name).all()]
            if unis:
                un = st.selectbox("大学", unis, key="emp_uni")
                yr = st.number_input("年份", 2020, 2030, 2024)
                br = st.number_input("保研率(%)", 0.0, 100.0, 30.0, 0.1)
                if st.form_submit_button("保存"):
                    uid = session.query(University.id).filter_by(name=un).scalar()
                    session.add(EmploymentReport(university_id=uid, year=yr, baoyan_rate=br))
                    session.commit(); st.success("已添加")


# ════════════════════════════════════════ Excel 导出
def export_excel():
    """生成全部数据的 Excel 文件，返回 bytes。"""
    import io, openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

    wb = openpyxl.Workbook()

    # 样式
    header_font = Font(bold=True, color="FFFFFF", size=11)
    header_fill = PatternFill("solid", fgColor="1a73e8")
    thin_border = Border(
        left=Side(style='thin'), right=Side(style='thin'),
        top=Side(style='thin'), bottom=Side(style='thin')
    )

    def _style_header(ws, cols):
        for i, col in enumerate(cols, 1):
            cell = ws.cell(row=1, column=i, value=col)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal='center')
            cell.border = thin_border

    def _auto_width(ws):
        for col in ws.columns:
            max_len = max(len(str(c.value or "")) for c in col)
            ws.column_dimensions[col[0].column_letter].width = min(max_len + 3, 40)

    # ── Sheet 1: 大学基本信息 ──
    ws1 = wb.active
    ws1.title = "大学基本信息"
    ws1.delete_rows(1, ws1.max_row)
    cols1 = ["大学名称", "简称", "层次标签", "省份", "城市", "是否985", "是否211", "是否双一流",
             "官网", "本科招生网", "研究生招生网", "成立年份"]
    _style_header(ws1, cols1)
    for i, u in enumerate(session.query(University).order_by(University.name).all(), 2):
        tags = []
        if u.level_985: tags.append("985")
        if u.level_211: tags.append("211")
        if u.level_dual: tags.append("双一流")
        vals = [u.name, u.alias or "", "、".join(tags), u.province or "", u.city or "",
                "是" if u.level_985 else "", "是" if u.level_211 else "", "是" if u.level_dual else "",
                u.website or "", u.enrollment_website or "", u.graduate_website or "",
                u.established_year or ""]
        for j, v in enumerate(vals, 1):
            cell = ws1.cell(row=i, column=j, value=v)
            cell.border = thin_border
    _auto_width(ws1)

    # ── Sheet 2: 本科专业 ──
    ws2 = wb.create_sheet("本科专业")
    cols2 = ["大学名称", "专业名称", "类别"]
    _style_header(ws2, cols2)
    majors = session.execute(_sql("""
        SELECT u.name, m.name, m.category
        FROM undergrad_majors m JOIN universities u ON m.university_id=u.id
        ORDER BY u.name, m.name
    """)).all()
    for i, (uname, mname, cat) in enumerate(majors, 2):
        for j, v in enumerate([uname, mname, cat or "专业"], 1):
            cell = ws2.cell(row=i, column=j, value=v)
            cell.border = thin_border
    _auto_width(ws2)

    # ── Sheet 3: 学科评估 ──
    ws3 = wb.create_sheet("学科评估")
    cols3 = ["大学名称", "学科名称", "评级", "轮次"]
    _style_header(ws3, cols3)
    evals = session.execute(_sql("""
        SELECT u.name, e.subject_name, e.grade, e.round_number
        FROM subject_evaluations e JOIN universities u ON e.university_id=u.id
        ORDER BY e.grade, u.name
    """)).all()
    for i, (uname, subj, grade, rnd) in enumerate(evals, 2):
        for j, v in enumerate([uname, subj, grade, "第%d轮" % rnd], 1):
            cell = ws3.cell(row=i, column=j, value=v)
            cell.border = thin_border
    _auto_width(ws3)

    # ── Sheet 4: 录取数据 ──
    ws4 = wb.create_sheet("录取数据")
    cols4 = ["大学名称", "省份", "年份", "类别", "批次", "专业", "最低分", "最低位次"]
    _style_header(ws4, cols4)
    scores = session.execute(_sql("""
        SELECT u.name, a.province, a.year, a.category, a.batch, a.major_name,
               a.min_score, a.min_rank
        FROM admission_scores a JOIN universities u ON a.university_id=u.id
        ORDER BY a.year DESC, a.min_rank
    """)).all()
    for i, row in enumerate(scores, 2):
        for j, v in enumerate(row, 1):
            cell = ws4.cell(row=i, column=j, value=v or "-")
            cell.border = thin_border
    _auto_width(ws4)

    # ── Sheet 5: 就业/保研 ──
    ws5 = wb.create_sheet("就业与保研")
    cols5 = ["大学名称", "年份", "保研率(%)", "保研人数", "国内深造率(%)", "出国率(%)", "就业落实率(%)"]
    _style_header(ws5, cols5)
    emps = session.execute(_sql("""
        SELECT u.name, e.year, e.baoyan_rate, e.baoyan_count,
               e.domestic_graduate_rate, e.overseas_rate, e.employment_rate
        FROM employment_reports e JOIN universities u ON e.university_id=u.id
        ORDER BY e.year DESC, e.baoyan_rate DESC
    """)).all()
    for i, row in enumerate(emps, 2):
        for j, v in enumerate(row, 1):
            cell = ws5.cell(row=i, column=j, value=v if v is not None else "-")
            cell.border = thin_border
    _auto_width(ws5)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


# ════════════════════════════════════════ 智能填报（分析引擎）
def _show_item_tags(items):
    """在 plan tabs 下方显示院校特色标签。"""
    uni_names = list(set(i.university for i in items))
    if uni_names:
        tag_rows = session.execute(_sql("""
            SELECT u.name, t.tag FROM university_tags t
            JOIN universities u ON t.university_id = u.id
            WHERE u.name IN :names ORDER BY u.name, t.tag
        """), {"names": tuple(uni_names)}).all()
    else:
        tag_rows = []
    if tag_rows:
        tag_map = {}
        for name, tag in tag_rows:
            tag_map.setdefault(name, []).append(tag)
        html_parts = []
        for name in sorted(tag_map.keys()):
            tags_html = "".join(f"<span class='tag tag-data'>{t}</span>" for t in tag_map[name])
            html_parts.append(f"<span style='margin-right:12px'><b>{name}</b> {tags_html}</span>")
        st.markdown("<div style='margin:8px 0;font-size:13px'>" + "".join(html_parts) + "</div>", unsafe_allow_html=True)

def _show_item_risk_tags(items):
    """在 plan tabs 下方显示专业的就业风险指标。"""
    major_names = list(set(i.major for i in items if i.major and i.major != "统一录取"))
    if not major_names:
        return
    ind_sys = get_indicators()
    parts = []
    for m in sorted(major_names)[:8]:  # 最多显示8个
        ind = ind_sys.all_indicators(m)
        risk_icon = {"low": "🟢", "medium": "🟡", "high": "🔴"}.get(ind["risk_level"], "⚪")
        _tip = f"企业需求{ind['enterprise_demand']}家 | 考公{ind['civil_service_posts']}岗 | 深造{ind['grad_pressure']}/100"
        parts.append(f"<span title='{_tip}' style='margin-right:10px;font-size:0.82rem;'><b>{m[:8]}</b> {risk_icon} 企业{ind['enterprise_demand']} 考公{ind['civil_service_posts']} 深造{ind['grad_pressure']}</span>")
    if parts:
        st.markdown(f"<div style='margin:6px 0;padding:6px 10px;background:var(--card);border:1px solid var(--border-light);border-radius:var(--radius-sm);font-size:0.82rem;'>📊 就业指标 {' '.join(parts)}</div>", unsafe_allow_html=True)
def show_smart():
    st.markdown("## 🤖 智能志愿填报")
    st.caption("输入你的位次和选科，系统自动分析录取概率、生成冲稳保方案")

    # 导入分析引擎
    from core.analysis import (
        PlanGenerator, match_subject_requirement
    )

    # ── 输入区 ──
    with st.container(border=True):
        st.markdown("##### 考生信息")
        c1, c2, c3 = st.columns([1, 1, 2])
        with c1:
            user_rank = st.number_input("预估位次 (全市排名)", min_value=1, max_value=80000, value=5000, step=100)
        with c2:
            subjects = st.multiselect("选科组合", ["物理", "化学", "生物", "历史", "政治", "地理", "技术"],
                                       default=["物理", "化学"])
        with c3:
            st.markdown("##### 筛选条件")
            major_search = st.text_input("专业关键词", placeholder="如：计算机、临床医学…")
            prov_filter = st.selectbox("偏好省份", ["全部", "北京", "上海", "天津", "江苏", "浙江", "广东", "湖北", "四川", "陕西"])
            level_filter = st.multiselect("院校层次", ["985", "211", "双一流"], default=["985", "211"])
            tag_filter = st.multiselect("特色标签", ["选调生", "国家电网校招", "华为校招"])
            pragmatic = st.checkbox("🔨 务实模式", value=False,
                                    help="开启后自动过滤就业风险高的专业，优先推荐企业需求大、考公友好、深造压力低的专业")

        col_a, col_b, col_c = st.columns(3)
        with col_a:
            reach_n = st.number_input("冲刺数量", min_value=0, max_value=30, value=6)
        with col_b:
            match_n = st.number_input("稳妥数量", min_value=0, max_value=30, value=12)
        with col_c:
            safety_n = st.number_input("保底数量", min_value=0, max_value=30, value=6)

        analyze_btn = st.button("🚀 开始分析", type="primary", use_container_width=True)

    if not analyze_btn:
        st.info("输入信息后点击「开始分析」")
        return

    # ── 获取数据 ──
    with st.spinner("正在分析…"):
        # 加载天津录取数据
        score_rows = session.execute(_sql("""
            SELECT u.id, u.name, u.level_985, u.level_211, u.level_dual,
                   u.province, a.year, a.min_rank, a.min_score, a.avg_score,
                   a.major_name, a.major_group, a.subject_requirement, a.batch
            FROM admission_scores a
            JOIN universities u ON a.university_id = u.id
            WHERE a.province='天津' AND a.min_rank IS NOT NULL
            ORDER BY u.name, a.year DESC
        """)).all()

        if not score_rows:
            st.warning("暂无天津录取数据，无法分析。请先导入录取数据。")
            return

        # Build AdmissionRecord list
        records = []
        for r in score_rows:
            from core.analysis import AdmissionRecord
            records.append(AdmissionRecord(
                university=r[1], university_id=r[0],
                major=r[10] or "统一录取", major_id=0,
                year=r[6], min_rank=r[7], min_score=r[8],
                avg_score=r[9], avg_rank=None, max_score=None, max_rank=None,
                subject_requirement=r[12] or "", batch=r[13] or "",
                province="天津",
            ))

        # Filter by level
        uni_info = {r[0]: r for r in score_rows}

        # Apply filters
        filtered = []
        for rec in records:
            info = uni_info.get(rec.university_id)
            if not info:
                continue
            # Level filter
            if level_filter:
                match_level = False
                if "985" in level_filter and info[2]: match_level = True
                if "211" in level_filter and info[3]: match_level = True
                if "双一流" in level_filter and info[4]: match_level = True
                if not match_level:
                    continue
            # Province filter
            if prov_filter != "全部" and (info[5] or "") != prov_filter:
                continue
            # Subject requirement filter
            if subjects and rec.subject_requirement:
                if not match_subject_requirement(set(subjects), rec.subject_requirement):
                    continue
            # Major keyword filter
            if major_search and rec.major:
                if major_search not in rec.major:
                    continue
            filtered.append(rec)

        if not filtered:
            st.warning("没有符合筛选条件的专业。请放宽筛选条件。")
            return

        # ── 生成方案 ──
        generator = PlanGenerator(user_rank, "".join(subjects))
        plan = generator.generate(filtered, reach_n, match_n, safety_n)

        # 根据特色标签过滤方案
        if tag_filter:
            tag_unis = session.query(UniversityTag.university_id).filter(UniversityTag.tag.in_(tag_filter)).distinct().all()
            tag_uni_ids = set(r[0] for r in tag_unis)
            tagged_universities = set()
            for item in plan.items:
                uid_q = session.execute(_sql("SELECT id FROM universities WHERE name=:n"), {"n": item.university}).first()
                if uid_q and uid_q[0] in tag_uni_ids:
                    tagged_universities.add(item.university)
            # Keep only plan items from tagged universities
            plan.items = [i for i in plan.items if i.university in tagged_universities]
            if not plan.items:
                st.warning("所选标签下没有匹配的院校，请调整筛选条件。")
                return

        # ── 务实模式：过滤高风险专业，优选就业友好专业 ──
        _pragmatic_filtered = 0
        _pragmatic_boosted = 0
        if pragmatic and plan.items:
            _ind_sys = get_indicators()
            _filtered_items = []
            for _item in plan.items:
                _ind = _ind_sys.all_indicators(_item.major)
                if _ind["risk_level"] == "high":
                    _pragmatic_filtered += 1
                    continue  # 过滤掉高风险专业
                _filtered_items.append(_item)
            plan.items = _filtered_items
            if not plan.items:
                st.warning("务实模式下所有专业均被过滤，请关闭务实模式或放宽筛选条件。")
                return

    # ── 结果展示 ──
    st.markdown("---")

    # 方案总览
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("冲刺", plan.reach_count)
    c2.metric("稳妥", plan.match_count)
    c3.metric("保底", plan.safety_count)
    c4.metric("总计", len(plan.items))
    if pragmatic and _pragmatic_filtered > 0:
        c4.markdown(f"<div style='text-align:center;font-size:0.75rem;color:#8a8680;'>过滤 {_pragmatic_filtered} 个高风险</div>", unsafe_allow_html=True)
    risk_color = "🔴" if plan.risk_level == "high" else "🟡" if plan.risk_level == "normal" else "🟢"
    c5.markdown(f"<div style='text-align:center'><div style='font-size:24px'>{risk_color}</div><div>风险: {plan.risk_level}</div></div>", unsafe_allow_html=True)

    # 警告
    for w in plan.warnings:
        st.warning(w)

    # ── 冲稳保三栏 ──
    tab_reach, tab_match, tab_safety = st.tabs(["🔴 冲刺院校", "🟡 稳妥院校", "🟢 保底院校"])
    with tab_reach:
        reach_items = [i for i in plan.items if i.level == "冲刺"]
        if reach_items:
            data = [{"大学": i.university, "专业": i.major, "概率": f"{i.probability:.1f}%",
                     "趋势": i.trend, "2025位次": i.rank_2025 or "-"} for i in reach_items]
            st.dataframe(pd.DataFrame(data), use_container_width=True, hide_index=True)
            # 显示标签
            _show_item_tags(reach_items)
            _show_item_risk_tags(reach_items)
        else:
            st.caption("无冲刺推荐")

    with tab_match:
        match_items = [i for i in plan.items if i.level == "稳妥"]
        if match_items:
            data = [{"大学": i.university, "专业": i.major, "概率": f"{i.probability:.1f}%",
                     "趋势": i.trend, "2025位次": i.rank_2025 or "-"} for i in match_items]
            st.dataframe(pd.DataFrame(data), use_container_width=True, hide_index=True)
            _show_item_tags(match_items)
            _show_item_risk_tags(match_items)
        else:
            st.caption("无稳妥推荐")

    with tab_safety:
        safety_items = [i for i in plan.items if i.level == "保底"]
        if safety_items:
            data = [{"大学": i.university, "专业": i.major, "概率": f"{i.probability:.1f}%",
                     "趋势": i.trend, "2025位次": i.rank_2025 or "-"} for i in safety_items]
            st.dataframe(pd.DataFrame(data), use_container_width=True, hide_index=True)
            _show_item_tags(safety_items)
            _show_item_risk_tags(safety_items)
        else:
            st.caption("无保底推荐")

    # ── 完整结果表格 ──
    st.markdown("---")
    st.markdown("##### 所有专业分析结果")
    if plan.items:
        # Get tags for all universities in plan
        all_uni_names = list(set(i.university for i in plan.items))
        if all_uni_names:
            tag_rows = session.execute(_sql("""
                SELECT u.name, t.tag FROM university_tags t
                JOIN universities u ON t.university_id = u.id
                WHERE u.name IN :names ORDER BY u.name, t.tag
            """), {"names": tuple(all_uni_names)}).all()
        else:
            tag_rows = []
        uni_tags = {}
        for name, tag in tag_rows:
            uni_tags.setdefault(name, []).append(tag)

        from core.school_rating import get_school_rating_name
        results_data = [{
            "大学": i.university,
            "专业": i.major,
            "2025位次": i.rank_2025 or "-",
            "录取概率": f"{i.probability:.1f}%",
            "企业需求": get_indicators().enterprise_score(i.major),
            "考公岗位": get_indicators().civil_service_score(i.major),
            "深造压力": get_indicators().graduate_pressure(i.major),
            "院校评级": get_school_rating_name(i.university)["level"],
            "建议": i.level,
            "特色标签": "、".join(uni_tags.get(i.university, [])),
            "热度趋势": i.trend_detail,
        } for i in plan.items]
        df = pd.DataFrame(results_data)
        st.dataframe(df, use_container_width=True, hide_index=True,
                     column_config={
                         "录取概率": st.column_config.TextColumn(width="small"),
                         "企业需求": st.column_config.NumberColumn(width="small", help="招聘该专业的企业数"),
                         "考公岗位": st.column_config.NumberColumn(width="small", help="该专业可报考的公务员岗位数"),
                         "深造压力": st.column_config.NumberColumn(width="small", help="0-100，越高越需要深造"),
                         "院校评级": st.column_config.TextColumn(width="small", help="基于就业/保研/学科实力的综合评级"),
                         "建议": st.column_config.TextColumn(width="small"),
                         "特色标签": st.column_config.TextColumn(width="medium"),
                         "热度趋势": st.column_config.TextColumn(width="medium"),
                     })
        csv = df.to_csv(index=False, encoding="utf-8-sig")
        st.download_button("📥 导出分析结果 (CSV)", data=csv, file_name="志愿分析结果.csv", mime="text/csv")

        # ── AI 选校顾问 ──
        st.markdown("---")
        st.markdown("##### 🤖 AI 选校顾问")
        st.caption("基于张雪峰式分析框架，用 AI 点评你的志愿方案")
        _ai_col1, _ai_col2 = st.columns([3, 1])
        with _ai_col1:
            _ai_extra = st.text_input("补充偏好（可选）", placeholder="例如：想留天津、不想学医、家庭条件一般…",
                                       label_visibility="collapsed")
        with _ai_col2:
            _ai_btn = st.button("🎯 开始 AI 分析", type="primary", use_container_width=True)

        if _ai_btn:
            # 构建方案摘要
            _plan_lines = []
            for _item in plan.items[:20]:
                _plan_lines.append(f"- {_item.university} | {_item.major} | {_item.level} | 概率{_item.probability:.0f}% | 位次{_item.rank_2025}")
            _plan_summary = "\n".join(_plan_lines)

            # 政策热点
            _ai_hotspots = get_policy_hotspots(7)
            _ai_policy_text = "、".join([h["keyword"] for h in _ai_hotspots.get("hotspots", [])[:8]])

            # 用户补充信息
            if _ai_extra.strip():
                _plan_summary += f"\n\n用户补充：{_ai_extra.strip()}"

            with st.spinner("AI 正在分析你的志愿方案…"):
                from core.ai_advisor import ask_advisor
                _ai_result = ask_advisor(
                    rank=user_rank,
                    subjects="、".join(subjects),
                    plan_summary=_plan_summary,
                    policy_hotspots=_ai_policy_text,
                    provider="deepseek",
                )

            if "error" in _ai_result:
                st.error(_ai_result["error"])
            else:
                _ai_text = _ai_result["text"]
                st.markdown(f"""
                <div style="background:var(--card);border:1px solid var(--border);border-radius:var(--radius-md);
                            padding:1.2rem 1.5rem;margin:0.5rem 0;font-size:0.92rem;line-height:1.7;
                            box-shadow:var(--shadow-sm);">
                    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.5rem;">
                        <span style="font-weight:600;color:var(--text-primary);">🎓 张雪峰式选校分析</span>
                        <span style="font-size:0.75rem;color:var(--text-muted);">AI · {_ai_result.get("provider", "deepseek")}</span>
                    </div>
                    <div style="color:var(--text-secondary);white-space:pre-wrap;">{_ai_text}</div>
                </div>
                """, unsafe_allow_html=True)
                st.caption("AI 分析仅供参考，最终志愿填报请结合自身情况谨慎决策")

# ════════════════════════════════════════ 天津智能填报（购买数据）
def show_tj_smart():
    """天津考生专业级智能填报（基于购买数据，5070条专业位次记录）。"""
    stats = get_stats()

    # ── 顶部概览 ────────────────────────────────────
    st.subheader("🎯 天津专业级智能推荐")
    st.caption(
        f"基于 {stats['with_2025']} 条2025专业位次、"
        f"{stats['with_3year']} 条三年全有数据、"
        f"{stats['universities']} 所大学、{stats['majors']} 个招生专业"
    )

    with st.expander("ℹ️ 数据说明", expanded=False):
        st.markdown("""
        - **数据来源**: 购买的专业级天津录取数据集（2023-2025）
        - **覆盖**: {} 所大学 × {} 个专业，{} 条录取记录
        - **批次**: {}
        - **概率模型**: 正态分布CDF + Abramowitz&Stegun近似
        - **趋势分析**: 三年位次波动判断升温/降温/稳定
        """.format(
            stats['universities'], stats['majors'], stats['records'],
            "、".join(stats['batches'])
        ))

    # ── 输入参数 ────────────────────────────────────
    with st.container():
        col1, col2, col3, col4 = st.columns([1, 1, 1, 1])
        with col1:
            candidate_rank = st.number_input(
                "考生位次（全市排名）", min_value=1, max_value=50000,
                value=10000, step=100,
                help="天津高考全市排名，数字越小成绩越好"
            )
        with col2:
            subject_choice = st.text_input(
                "选科组合", value="物理+化学+生物",
                placeholder="如: 物理+化学+生物",
                help="用+连接，如 物理+化学+生物 或 历史+政治+地理"
            )
        with col3:
            batch_options = stats['batches']
            selected_batch = st.multiselect(
                "批次", batch_options, default=["本科批A阶段"],
                help="可多选批次"
            )
        with col4:
            _type_session = get_session()
            try:
                type_list = ["全部"] + [
                    r[0] for r in _type_session.query(
                        UniversityPurchased.uni_type
                    ).distinct().order_by(UniversityPurchased.uni_type).all() if r[0]
                ]
            finally:
                _type_session.close()
            # 用独立session避免冲突
            from core.models import get_session as gs2
            type_options = ["全部", "综合", "理工", "财经", "医药", "师范", "农林", "语言", "政法", "艺术"]
            selected_types = st.multiselect(
                "院校类型", type_options, default=["综合", "理工"],
                help="限制推荐院校类型"
            )

        uni_types = None if "全部" in selected_types or not selected_types else selected_types

    # ── 职业路径筛选 ────────────────────────────────────
    with st.container(border=True):
        st.markdown("##### 职业路径偏好")
        career_path = st.radio(
            "选择职业方向后，推荐结果将自动过滤为有相应标签的院校",
            ["不限", "选调生(体制内)", "国家电网", "华为/互联网", "深造(保研率≥20%)"],
            horizontal=True, label_visibility="collapsed",
        )
        st.caption("数据来源：选调生34所、国家电网校招19所、华为校招25所、保研率数据353所")

    # ── 高级选项 ────────────────────────────────────
    with st.expander("⚙️ 高级选项"):
        col1, col2, col3 = st.columns(3)
        with col1:
            reach_n = st.number_input("冲刺数量", 0, 30, 10)
        with col2:
            match_n = st.number_input("稳妥数量", 0, 30, 15)
        with col3:
            safety_n = st.number_input("保底数量", 0, 30, 10)

        pragmatic = st.checkbox("🔨 务实模式", value=False,
                                help="开启后自动过滤就业风险高的专业，优先推荐企业需求大、考公友好、深造压力低的专业")

        # 选科 二级筛选
        st.markdown("**选科二次过滤**（不勾选则使用全部匹配数据）")
        xk_list = ["不限", "物理", "化学", "物理+化学", "物理+化学+生物", "历史", "政治"]
        selected_xk_filter = st.multiselect(
            "仅显示以下选科要求的专业", xk_list, default=[],
            help="留空则不过滤"
        )

    # ── 生成方案 ────────────────────────────────────
    if st.button("🚀 生成推荐方案", type="primary", use_container_width=True):
        if not selected_batch:
            st.warning("请至少选择一个批次")
            st.stop()

        with st.spinner(f"正在分析 {candidate_rank} 位次，生成专业级推荐方案..."):
            uni_type_arg = None
            if selected_types and "全部" not in selected_types:
                uni_type_arg = selected_types

            plan = tianjin_plan(
                candidate_rank=candidate_rank,
                subject_choice=subject_choice,
                batch=selected_batch,
                uni_types=uni_type_arg,
                reach_n=reach_n,
                match_n=match_n,
                safety_n=safety_n,
            )

            # ── 用职业标签丰富推荐结果 ──
            uni_names = set(item.university for item in plan.items)
            career_data = load_career_tags(uni_names)

            # 按职业路径过滤
            _career_path_tag = {
                "选调生(体制内)": "选调生",
                "国家电网": "国家电网校招",
                "华为/互联网": "华为校招",
            }
            if career_path in _career_path_tag:
                tag_needed = _career_path_tag[career_path]
                plan.items = [
                    i for i in plan.items
                    if tag_needed in career_data.get(i.university, {}).get("tags", [])
                ]
            elif career_path == "深造(保研率>=20%)":
                plan.items = [
                    i for i in plan.items
                    if career_data.get(i.university, {}).get("baoyan_rate", 0) >= 0.20
                ]

            # ── 务实模式：过滤高风险专业 ──
            _pragmatic_filtered = 0
            if pragmatic and plan.items:
                _ind_sys = get_indicators()
                _filtered_items = []
                for _item in plan.items:
                    _ind = _ind_sys.all_indicators(_item.major)
                    if _ind["risk_level"] == "high":
                        _pragmatic_filtered += 1
                        continue
                    _filtered_items.append(_item)
                plan.items = _filtered_items
                if not plan.items:
                    st.warning("务实模式下所有专业均被过滤，请关闭务实模式或放宽筛选条件。")
                    st.stop()

        # ── 结果显示 ────────────────────────────────
        st.markdown("---")
        total = len(plan.items)
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("推荐总数", total)
        col2.metric("🎯 冲刺", plan.reach_count, delta_color="inverse")
        col3.metric("✅ 稳妥", plan.match_count)
        col4.metric("🛡️ 保底", plan.safety_count)
        if pragmatic and _pragmatic_filtered > 0:
            col4.markdown(f"<div style='text-align:center;font-size:0.75rem;color:#8a8680;'>过滤 {_pragmatic_filtered} 个高风险</div>", unsafe_allow_html=True)

        if plan.warnings:
            for w in plan.warnings:
                st.warning(w)

        if plan.items:
            # 组装表格（含职业发展标签）
            uni_names = set(item.university for item in plan.items)
            career_data = load_career_tags(uni_names)

            rows = []
            ind_sys = get_indicators()
            for item in plan.items:
                cd = career_data.get(item.university, {})
                tags = cd.get("tags", [])
                br = cd.get("baoyan_rate")
                br_str = f"{br*100:.1f}%" if br else "—"
                uni_level = cd.get("uni_level", "")

                tag_badges = []
                if "选调生" in tags: tag_badges.append("选调生")
                if "国家电网校招" in tags: tag_badges.append("电网")
                if "华为校招" in tags: tag_badges.append("华为")
                tag_str = ", ".join(tag_badges) if tag_badges else ""

                level_short = ""
                if uni_level:
                    parts = uni_level.split("/")
                    level_short = "/".join(parts[:2])

                # 就业风险指标
                ind = ind_sys.all_indicators(item.major) if item.major else {}
                ent_demand = ind.get("enterprise_demand", 0)
                civ_posts = ind.get("civil_service_posts", 0)
                grad_p = ind.get("grad_pressure", 0)
                risk = ind.get("risk_level", "unknown")
                risk_icon = {"low": "🟢", "medium": "🟡", "high": "🔴"}.get(risk, "⚪")
                risk_label = {"low": "低风险", "medium": "中风险", "high": "高风险"}.get(risk, "未知")

                rows.append({
                    "层次": item.level,
                    "院校": item.university,
                    "专业": item.major,
                    "概率%": item.probability,
                    "2025最低位次": item.rank_2025,
                    "2025最低分": item.score_2025,
                    "趋势": {"heating": "🔥热门", "cooling": "❄️降温", "stable": "✅稳定", "unknown": "—"}.get(item.trend, item.trend),
                    "选科要求": item.subject_req,
                    "就业标签": tag_str,
                    "保研率": br_str,
                    "院校水平": level_short,
                    "企业需求": ent_demand,
                    "考公岗位": civ_posts,
                    "深造压力": grad_p,
                    "风险": f"{risk_icon} {risk_label}",
                })

            df = pd.DataFrame(rows)

            # 选科二次过滤
            if selected_xk_filter:
                df = df[df["选科要求"].isin(selected_xk_filter)]

            st.markdown(f"**筛选后: {len(df)} 项**")

            # 排序
            sort_col = st.selectbox(
                "排序方式",
                ["按推荐顺序", "概率↑", "概率↓", "2025位次↑", "2025位次↓", "2025分数↓"],
                index=0,
            )
            if sort_col == "概率↑":
                df = df.sort_values("概率%")
            elif sort_col == "概率↓":
                df = df.sort_values("概率%", ascending=False)
            elif sort_col == "2025位次↑":
                df = df.sort_values("2025最低位次", na_position="last")
            elif sort_col == "2025位次↓":
                df = df.sort_values("2025最低位次", ascending=False, na_position="last")
            elif sort_col == "2025分数↓":
                df = df.sort_values("2025最低分", ascending=False, na_position="last")

            st.dataframe(
                df,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "概率%": st.column_config.NumberColumn(width="small", format="%.1f"),
                    "2025最低位次": st.column_config.NumberColumn(width="small"),
                    "2025最低分": st.column_config.NumberColumn(width="small"),
                    "院校": st.column_config.TextColumn(width="medium"),
                    "专业": st.column_config.TextColumn(width="large"),
                    "趋势": st.column_config.TextColumn(width="small"),
                    "就业标签": st.column_config.TextColumn(width="small"),
                    "保研率": st.column_config.TextColumn(width="small"),
                    "院校水平": st.column_config.TextColumn(width="medium"),
                    "企业需求": st.column_config.NumberColumn(width="small"),
                    "考公岗位": st.column_config.NumberColumn(width="small"),
                    "深造压力": st.column_config.NumberColumn(width="small"),
                    "风险": st.column_config.TextColumn(width="small"),
                },
            )


            # ── 多因子加权评分 ────────────────────────────
            with st.expander("⚙️ 多因子加权评分 — 自定义偏好排序", expanded=False):
                st.markdown('<div style="font-size:0.85rem;color:var(--text-secondary);margin-bottom:0.5rem;">\u8c03\u6574\u5404\u56e0\u5b50\u6743\u91cd\uff0c\u7cfb\u7edf\u5c06\u6839\u636e\u60a8\u7684\u504f\u597d\u91cd\u65b0\u6392\u5e8f\u63a8\u8350\u7ed3\u679c\u3002</div>', unsafe_allow_html=True)

                w_cols = st.columns(5)
                w_prob = w_cols[0].slider("\u5f55\u53d6\u6982\u7387", 0, 100, 40, 5, help="\u5f55\u53d6\u6982\u7387\u8d8a\u9ad8\u8d8a\u597d")
                w_tier = w_cols[1].slider("\u9662\u6821\u5c42\u6b21", 0, 100, 25, 5, help="985/211/\u53cc\u4e00\u6d41\u4f18\u5148")
                w_baoyan = w_cols[2].slider("\u4fdd\u7814\u7387", 0, 100, 15, 5, help="\u4fdd\u7814\u7387\u8d8a\u9ad8\u8d8a\u597d")
                w_career = w_cols[3].slider("\u5c31\u4e1a\u6807\u7b7e", 0, 100, 15, 5, help="\u9009\u8c03\u751f/\u56fd\u7f51/\u534e\u4e3a\u6821\u62db\u4f18\u5148")
                w_rank = w_cols[4].slider("\u4f4d\u6b21\u6c34\u5e73", 0, 100, 5, 5, help="\u5f55\u53d6\u4f4d\u6b21\u8d8a\u9ad8(\u6570\u5b57\u8d8a\u5c0f)\u8d8a\u597d")

                total_w = w_prob + w_tier + w_baoyan + w_career + w_rank
                if total_w > 0:
                    # Calculate scores
                    score_rows = []
                    for _, row in df.iterrows():
                        score = 0.0
                        # Probability score (0-100 normalized)
                        prob_val = row["\u6982\u7387%"] if pd.notna(row["\u6982\u7387%"]) else 0
                        score += w_prob * (prob_val / 100.0)

                        # Tier score
                        tier_val = row.get("\u9662\u6821\u6c34\u5e73", "")
                        tier_score = 0
                        if "985" in str(tier_val): tier_score = 1.0
                        elif "211" in str(tier_val): tier_score = 0.7
                        elif "\u53cc\u4e00\u6d41" in str(tier_val): tier_score = 0.5
                        else: tier_score = 0.3
                        score += w_tier * tier_score / 100.0

                        # Baoyan score
                        br_str = row.get("\u4fdd\u7814\u7387", "\u2014")
                        br_val = 0
                        if br_str != "\u2014":
                            try: br_val = float(br_str.replace("%", "")) / 100.0
                            except: pass
                        score += w_baoyan * min(br_val, 1.0)

                        # Career tag score
                        tag_str = row.get("\u5c31\u4e1a\u6807\u7b7e", "")
                        tag_count = len([t for t in ["\u9009\u8c03\u751f", "\u7535\u7f51", "\u534e\u4e3a"] if t in str(tag_str)])
                        tag_score = min(tag_count / 3.0, 1.0)
                        score += w_career * tag_score / 100.0

                        # Rank score (lower rank = better)
                        rank_val = row.get("2025\u6700\u4f4e\u4f4d\u6b21", None)
                        if pd.notna(rank_val) and rank_val > 0:
                            rank_score = max(0, 1.0 - (rank_val / 50000.0))
                        else:
                            rank_score = 0.5
                        score += w_rank * rank_score / 100.0

                        score_rows.append(score)

                    df["\u7efc\u5408\u5f97\u5206"] = [f"{s:.2f}" for s in score_rows]
                    df_sorted = df.sort_values("\u7efc\u5408\u5f97\u5206", ascending=False).reset_index(drop=True)
                    df_sorted["\u6392\u5e8f"] = range(1, len(df_sorted) + 1)

                    st.dataframe(
                        df_sorted[["\u6392\u5e8f", "\u9662\u6821", "\u4e13\u4e1a", "\u6982\u7387%", "\u4fdd\u7814\u7387", "\u5c31\u4e1a\u6807\u7b7e", "\u7efc\u5408\u5f97\u5206"]],
                        use_container_width=True, hide_index=True,
                        column_config={"\u7efc\u5408\u5f97\u5206": st.column_config.NumberColumn(format="%.2f")},
                    )

                    csv2 = df_sorted.to_csv(index=False, encoding="utf-8-sig")
                    st.download_button("\u2b07 \u5bfc\u51fa\u6743\u91cd\u6392\u5e8f\u7ed3\u679c", data=csv2,
                                       file_name=f"\u6743\u91cd\u6392\u5e8f_{candidate_rank}\u4f4d\u6b21.csv",
                                       mime="text/csv", use_container_width=True)
                else:
                    st.info("\u8bf7\u81f3\u5c11\u8c03\u6574\u4e00\u4e2a\u56e0\u5b50\u7684\u6743\u91cd\u5927\u4e8e0")


            # 统计摘要
            st.markdown("#### 📊 方案速览")
            summary = df.groupby("层次").agg(
                院校数=("院校", "nunique"),
                专业数=("专业", "count"),
                平均概率=("概率%", "mean"),
            ).round(1)
            st.dataframe(summary, use_container_width=True)

            # 导出
            csv = df.to_csv(index=False, encoding="utf-8-sig")
            st.download_button(
                "📥 导出方案 (CSV)", data=csv,
                file_name=f"天津志愿方案_{candidate_rank}位次.csv",
                mime="text/csv", use_container_width=True,
            )

            # 热门趋势
            # 职业路径概览
            st.markdown("#### 职业路径概览")
            path_summary = get_career_path_summary(uni_names, career_data)
            pc1, pc2, pc3, pc4 = st.columns(4)
            pc1.metric("选调生资格", len(path_summary["选调生"]),
                       help="有中央选调生/定向选调生资格的院校")
            pc2.metric("国家电网校招", len(path_summary["国家电网"]),
                       help="国家电网校园招聘重点院校")
            pc3.metric("华为校招", len(path_summary["华为"]),
                       help="华为校园招聘重点院校")
            pc4.metric("高保研率(>=20%)", len(path_summary["高保研率"]),
                       help="保研率20%以上的院校，适合深造规划")

            with st.expander("查看各路径院校列表"):
                for path_name, unis in path_summary.items():
                    if unis:
                        uni_list = "、".join(list(unis)[:15])
                        suffix = "…" if len(unis) > 15 else ""
                        st.markdown(f"**{path_name}** ({len(unis)}所): {uni_list}{suffix}")

            st.markdown("#### 🔥 热门专业TOP10（三年位次持续上升）")
            heating = df[df["趋势"] == "🔥热门"].head(10)
            if len(heating) > 0:
                st.dataframe(heating, use_container_width=True, hide_index=True)
            else:
                st.caption("当前筛选范围内无明显的热门专业")

            # ── AI 选校顾问 ──
            st.markdown("---")
            st.markdown("##### 🤖 AI 选校顾问")
            st.caption("基于张雪峰式分析框架，用 AI 点评你的志愿方案")
            _ai_col1, _ai_col2 = st.columns([3, 1])
            with _ai_col1:
                _ai_extra = st.text_input("补充偏好（可选）", placeholder="例如：想留天津、不想学医、家庭条件一般…",
                                           label_visibility="collapsed", key="tj_ai_extra")
            with _ai_col2:
                _ai_btn = st.button("🎯 开始 AI 分析", type="primary", use_container_width=True, key="tj_ai_btn")

            if _ai_btn:
                _plan_lines = []
                for _, _r in df.head(20).iterrows():
                    _plan_lines.append(f"- {_r['院校']} | {_r['专业']} | {_r['层次']} | 概率{_r['概率%']:.1f}% | 位次{_r.get('2025最低位次', '—')} | 风险{_r.get('风险', '—')}")
                _plan_summary = "\n".join(_plan_lines)

                _ai_hotspots = get_policy_hotspots(7)
                _ai_policy_text = "、".join([h["keyword"] for h in _ai_hotspots.get("hotspots", [])[:8]])

                if _ai_extra.strip():
                    _plan_summary += f"\n\n用户补充：{_ai_extra.strip()}"

                with st.spinner("AI 正在分析你的志愿方案…"):
                    from core.ai_advisor import ask_advisor
                    _ai_result = ask_advisor(
                        rank=candidate_rank,
                        subjects=subject_choice,
                        plan_summary=_plan_summary,
                        policy_hotspots=_ai_policy_text,
                        provider="deepseek",
                    )

                if "error" in _ai_result:
                    st.error(_ai_result["error"])
                else:
                    _ai_text = _ai_result["text"]
                    st.markdown(f"""
                    <div style="background:var(--card);border:1px solid var(--border);border-radius:var(--radius-md);
                                padding:1.2rem 1.5rem;margin:0.5rem 0;font-size:0.92rem;line-height:1.7;
                                box-shadow:var(--shadow-sm);">
                        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.5rem;">
                            <span style="font-weight:600;color:var(--text-primary);">🎓 张雪峰式选校分析</span>
                            <span style="font-size:0.75rem;color:var(--text-muted);">AI · {_ai_result.get("provider", "deepseek")}</span>
                        </div>
                        <div style="color:var(--text-secondary);white-space:pre-wrap;">{_ai_text}</div>
                    </div>
                    """, unsafe_allow_html=True)
                    st.caption("AI 分析仅供参考，最终志愿填报请结合自身情况谨慎决策")

        else:
            st.info("没有生成任何推荐，请检查位次范围或放宽筛选条件")

    else:
        # ── 初始状态：显示数据概览 ──────────────────
        st.markdown("---")
        st.markdown("##### 📈 购买数据概览")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("大学总数", stats['universities'])
        c2.metric("招生专业", stats['majors'])
        c3.metric("有2025位次", stats['with_2025'])
        c4.metric("三年全有", stats['with_3year'])

        st.markdown("---")
        st.markdown("##### 🎯 职业路径覆盖（已购买数据集内）")
        _all_uni_names = set(
            r[0] for r in
            get_session().query(UniversityPurchased.university_name).filter(
                UniversityPurchased.university_name.isnot(None)
            ).all()
        )
        _career_data = load_career_tags(_all_uni_names)
        _path_summary = get_career_path_summary(_all_uni_names, _career_data)
        pc1, pc2, pc3, pc4 = st.columns(4)
        pc1.metric("选调生资格", f"{len(_path_summary['选调生'])}所",
                   help="有中央选调生/定向选调生资格的院校数量")
        pc2.metric("国家电网校招", f"{len(_path_summary['国家电网'])}所",
                   help="国家电网校园招聘重点院校数量")
        pc3.metric("华为校招", f"{len(_path_summary['华为'])}所",
                   help="华为校园招聘重点院校数量")
        pc4.metric("保研率>=20%", f"{len(_path_summary['高保研率'])}所",
                   help="保研率20%以上的院校数量")

        # 位次分布预览
        st.markdown("##### 📊 2025最低位次分布（本科批A阶段）")
        session = get_session()
        ranks = session.query(AdmissionDataPurchased.y2025_min_rank).filter(
            AdmissionDataPurchased.batch == "本科批A阶段",
            AdmissionDataPurchased.y2025_min_rank.isnot(None),
        ).all()
        session.close()
        if ranks:
            ranks = [r[0] for r in ranks]
            import numpy as np
            if ranks:
                bins = [0, 2000, 5000, 10000, 15000, 20000, 30000, 50000]
                labels = ["0-2k", "2k-5k", "5k-10k", "10k-15k", "15k-20k", "20k-30k", "30k-50k"]
                hist = np.histogram(ranks, bins=bins)[0]
                dist_df = pd.DataFrame({"位次区间": labels, "专业数": hist})
                st.bar_chart(dist_df.set_index("位次区间"))


# ════════════════════════════════════════ 购买数据浏览器
def show_purchased_data():
    """购买的天津录取数据浏览器（类Excel）。"""
    # ── 统计概览 ─────────────────────────────────────
    uni_count = session.query(UniversityPurchased).count()
    major_count = session.query(MajorPurchased).count()
    adm_count = session.query(AdmissionDataPurchased).count()
    batch_list = [r[0] for r in session.query(AdmissionDataPurchased.batch).distinct().order_by(AdmissionDataPurchased.batch).all()]

    # 顶部指标
    cols = st.columns(5)
    cols[0].metric("大学数", uni_count)
    cols[1].metric("专业数", major_count)
    cols[2].metric("录取记录", adm_count)
    cols[3].metric("覆盖批次", len(batch_list))
    cols[4].metric("数据年份", "2023-2025")

    st.markdown("---")

    # ── 侧栏筛选 ─────────────────────────────────────
    with st.sidebar:
        st.markdown("### 🔍 数据筛选")

        # 院校名称搜索（模糊）
        uni_search = st.text_input("院校名称（关键词）", placeholder="例如：天津大学")

        # 专业搜索
        major_search = st.text_input("专业名称（关键词）", placeholder="例如：计算机")

        # 批次（多选）
        selected_batches = st.multiselect("批次", batch_list, default=[])

        # 选科要求
        xk_list = [r[0] for r in session.query(MajorPurchased.subject_requirement).distinct().order_by(MajorPurchased.subject_requirement).all() if r[0]]
        selected_xk = st.multiselect("选科要求", xk_list, default=[])

        # 院校类型
        type_list = [r[0] for r in session.query(UniversityPurchased.uni_type).distinct().order_by(UniversityPurchased.uni_type).all() if r[0]]
        selected_type = st.multiselect("院校类型", type_list, default=[])

        # 公私性质
        own_list = [r[0] for r in session.query(UniversityPurchased.ownership).distinct().order_by(UniversityPurchased.ownership).all() if r[0]]
        selected_own = st.multiselect("公私性质", own_list, default=[])

        # 城市水平
        city_level_list = [r[0] for r in session.query(UniversityPurchased.city_level).distinct().order_by(UniversityPurchased.city_level).all() if r[0]]
        selected_city_level = st.multiselect("城市水平", city_level_list, default=[])

        # 本科/专科
        edu_list = [r[0] for r in session.query(UniversityPurchased.edu_level).distinct().order_by(UniversityPurchased.edu_level).all() if r[0]]
        selected_edu = st.multiselect("层次", edu_list, default=[])

        # 位次范围（2025）
        st.markdown("**2025最低位次范围**")
        rank_min = st.number_input("最低位次 ≥", min_value=0, value=0, step=1000)
        rank_max = st.number_input("最低位次 ≤", min_value=0, value=0, step=1000)

        # 仅显示有位次数据的
        only_with_data = st.checkbox("仅显示有2025位次数据的", value=True)

        # 重置按钮
        if st.button("🔄 重置筛选", use_container_width=True):
            st.rerun()

    # ── 构建查询 ─────────────────────────────────────
    q = session.query(AdmissionDataPurchased).join(
        UniversityPurchased, AdmissionDataPurchased.university_id == UniversityPurchased.id
    ).join(
        MajorPurchased, AdmissionDataPurchased.major_id == MajorPurchased.id
    )

    if uni_search:
        q = q.filter(UniversityPurchased.university_name.like(f"%{uni_search}%"))
    if major_search:
        q = q.filter(MajorPurchased.major_full_name.like(f"%{major_search}%"))
    if selected_batches:
        q = q.filter(AdmissionDataPurchased.batch.in_(selected_batches))
    if selected_xk:
        q = q.filter(MajorPurchased.subject_requirement.in_(selected_xk))
    if selected_type:
        q = q.filter(UniversityPurchased.uni_type.in_(selected_type))
    if selected_own:
        q = q.filter(UniversityPurchased.ownership.in_(selected_own))
    if selected_city_level:
        q = q.filter(UniversityPurchased.city_level.in_(selected_city_level))
    if selected_edu:
        q = q.filter(UniversityPurchased.edu_level.in_(selected_edu))
    if rank_min > 0:
        q = q.filter(AdmissionDataPurchased.y2025_min_rank >= rank_min)
    if rank_max > 0:
        q = q.filter(AdmissionDataPurchased.y2025_min_rank <= rank_max)
    if only_with_data:
        q = q.filter(AdmissionDataPurchased.y2025_min_rank.isnot(None))

    total_filtered = q.count()
    st.caption(f"筛选结果：{total_filtered} 条记录")

    # ── 每页行数 ─────────────────────────────────────
    per_page = st.selectbox("每页行数", [50, 100, 200, 500], index=0)
    total_pages = max(1, (total_filtered + per_page - 1) // per_page)
    page_num = st.number_input("页码", min_value=1, max_value=total_pages, value=1)
    offset = (page_num - 1) * per_page

    # ── 查询数据 ─────────────────────────────────────
    rows = q.order_by(
        AdmissionDataPurchased.y2025_min_rank.asc().nullslast()
    ).offset(offset).limit(per_page).all()

    # ── 组装DataFrame ─────────────────────────────────
    data = []
    for r in rows:
        uni = r.university
        major = r.major
        data.append({
            "院校名称": uni.university_name if uni else "",
            "专业名称": major.major_full_name if major else "",
            "批次": r.batch,
            "选科要求": major.subject_requirement if major else "",
            "计划人数": r.planned_count,
            "学制": r.years,
            "学费": r.tuition,
            "2025最低分": r.y2025_min_score,
            "2025最低位次": r.y2025_min_rank,
            "2025平均分": r.y2025_avg_score,
            "2025平均位次": r.y2025_avg_rank,
            "2025最高分": r.y2025_max_score,
            "2024最低分": r.y2024_min_score,
            "2024最低位次": r.y2024_min_rank,
            "2023最低分": r.y2023_min_score,
            "2023最低位次": r.y2023_min_rank,
            "城市": uni.uni_city if uni else "",
            "城市水平": uni.city_level if uni else "",
            "院校类型": uni.uni_type if uni else "",
            "公私性质": uni.ownership if uni else "",
            "保研率": f"{uni.baoyan_rate*100:.1f}%" if uni and uni.baoyan_rate else "",
            "软科排名": uni.ruanke_rank if uni else "",
            "院校标签": uni.uni_tags if uni else "",
        })

    if data:
        df = pd.DataFrame(data)
        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "2025最低分": st.column_config.NumberColumn(width="small"),
                "2025最低位次": st.column_config.NumberColumn(width="small"),
                "2024最低分": st.column_config.NumberColumn(width="small"),
                "2024最低位次": st.column_config.NumberColumn(width="small"),
                "2023最低分": st.column_config.NumberColumn(width="small"),
                "2023最低位次": st.column_config.NumberColumn(width="small"),
                "院校名称": st.column_config.TextColumn(width="medium"),
                "专业名称": st.column_config.TextColumn(width="large"),
            },
        )

        # 导出
        csv = df.to_csv(index=False, encoding="utf-8-sig")
        st.download_button("📥 导出CSV", data=csv, file_name="天津录取数据.csv", mime="text/csv")
    else:
        st.info("没有匹配的数据，请调整筛选条件")

    # ── 院校详情 ─────────────────────────────────────
    st.markdown("---")
    st.subheader("🏛️ 院校速查")
    uni_names = [r[0] for r in session.query(UniversityPurchased.university_name).order_by(UniversityPurchased.university_name).all()]
    sel_uni = st.selectbox("选择查看院校详情", [""] + uni_names)
    if sel_uni:
        uni = session.query(UniversityPurchased).filter_by(university_name=sel_uni).first()
        if uni:
            col1, col2, col3 = st.columns(3)
            col1.metric("城市", uni.uni_city)
            col2.metric("类型", uni.uni_type)
            col3.metric("层次", uni.edu_level)
            col1.metric("公私", uni.ownership)
            col2.metric("院校标签", uni.uni_tags or "—")
            col3.metric("保研率", f"{uni.baoyan_rate*100:.1f}%" if uni.baoyan_rate else "—")
            if uni.ruanke_rank:
                st.metric("软科排名", uni.ruanke_rank)
            if uni.transfer_policy:
                with st.expander("转专业政策"):
                    st.write(uni.transfer_policy)
            if uni.uni_level:
                with st.expander("院校水平"):
                    st.write(uni.uni_level)

            # 该校的专业列表
            st.markdown("**该校招生专业**")
            majors = session.query(MajorPurchased).filter_by(university_id=uni.id).order_by(MajorPurchased.major_code).all()
            major_df = pd.DataFrame([{
                "专业代码": m.major_code,
                "专业全称": m.major_full_name,
                "选科要求": m.subject_requirement,
                "门类": m.discipline,
                "专业类": m.major_category,
                "专业水平": m.major_level_tag,
            } for m in majors])
            st.dataframe(major_df, use_container_width=True, hide_index=True)




def show_news():
    """政策动态页面 — 新闻联播 + 政府工作报告 + 国务院报告。"""
    import json, os
    from datetime import datetime as _dt

    # 加载新闻联播数据
    _news_file = os.path.join(os.path.dirname(__file__), "..", "data", "news_transcripts.json")
    _news_data = []
    if os.path.exists(_news_file):
        with open(_news_file, "r", encoding="utf-8") as _f:
            _news_data = _json.load(_f)

    tab1, tab2, tab3, tab4 = st.tabs(["📰 新闻联播", "📋 政府工作报告", "🏛️ 国务院报告", "🔬 学科热度趋势"])

    with tab1:
        st.markdown("""
        <div style="background:#faf8f3;border:1px solid #ded9d0;border-radius:8px;padding:1rem 1.5rem;margin-bottom:1.5rem;">
            <h3 style="margin:0 0 0.3rem;color:#5c5a54;">新闻联播文字稿</h3>
            <p style="margin:0;color:#8a8680;font-size:0.9rem;">数据来源：央视网每日新闻联播文字稿，自动采集</p>
        </div>
        """, unsafe_allow_html=True)

        # 日期选择 — 日历控件
        date_objs = [_dt.strptime(d["date"], "%Y%m%d") for d in _news_data]
        if not date_objs:
            st.info("暂无新闻联播数据")
            return
        min_date, max_date = min(date_objs), max(date_objs)
        default_date = max_date
        selected_date = st.date_input(
            "选择日期",
            value=default_date,
            min_value=min_date,
            max_value=max_date,
            format="YYYY-MM-DD",
        )
        selected = selected_date.strftime("%Y%m%d")

        entry = next((d for d in _news_data if d["date"] == selected), None)
        if not entry:
            return

        headlines = entry.get("headlines", [])
        key_points = entry.get("key_points", [])
        summary = entry.get("summary", "")

        # AI 分析结果
        analysis_dir = os.path.join(os.path.dirname(__file__), "..", "data", "news_analysis")
        analysis_file = os.path.join(analysis_dir, f"{selected}.json")
        analysis = None
        if os.path.exists(analysis_file):
            with open(analysis_file, "r", encoding="utf-8") as _f:
                analysis = _json.load(_f)

        if analysis:
            kw = analysis.get("policy_keywords", [])
            areas = analysis.get("hot_areas", [])
            meetings = analysis.get("key_meetings", [])
            summary_text = analysis.get("summary", "")
            industries = analysis.get("industry_signals", [])

            html = '<div style="background:#faf8f3;border:1px solid #ded9d0;border-radius:8px;padding:1rem 1.2rem;margin-bottom:1.2rem;">'
            html += '<div style="font-size:0.85rem;font-weight:600;color:#8a8680;margin-bottom:0.6rem;">AI 政策信号分析</div>'

            if kw:
                tags = "".join(f'<span style="display:inline-block;background:#e8e4dc;color:#5c5a54;border-radius:4px;padding:0.1rem 0.6rem;margin:0.15rem 0.3rem;font-size:0.8rem;font-weight:500;">{k}</span>' for k in kw)
                html += f'<div style="margin-bottom:0.3rem;">政策关键词：{tags}</div>'

            if areas:
                area_tags = "".join(f'<span style="display:inline-block;background:#e0e6dc;color:#4a5a44;border-radius:4px;padding:0.1rem 0.6rem;margin:0.15rem 0.3rem;font-size:0.8rem;">{a}</span>' for a in areas)
                html += f'<div style="margin-bottom:0.3rem;">热点区域：{area_tags}</div>'

            if meetings:
                html += f'<div style="margin-bottom:0.3rem;font-size:0.85rem;color:#5c5a54;">📌 重要会议：{" | ".join(meetings)}</div>'

            if industries:
                html += '<div style="margin-top:0.4rem;font-size:0.8rem;font-weight:500;color:#8a8680;">产业信号</div>'
                for ind in industries[:3]:
                    name = ind.get("方向", "")
                    cnt = ind.get("提及次数", "")
                    news_list = ind.get("相关新闻", [])
                    news_str = "、".join(news_list[:3])
                    html += f'<div style="font-size:0.82rem;color:#5c5a54;padding:0.1rem 0;">▸ {name}（{cnt}次）— {news_str}</div>'

            if summary_text:
                html += f'<div style="margin-top:0.4rem;padding-top:0.4rem;border-top:1px solid #ded9d0;font-size:0.82rem;color:#6b6760;"><em>{summary_text}</em></div>'

            html += "</div>"
            st.markdown(html, unsafe_allow_html=True)

        # 新闻列表
        st.markdown(f"<h4>📰 {selected[:4]}-{selected[4:6]}-{selected[6:8]} 新闻联播</h4>", unsafe_allow_html=True)
        st.markdown(f"<p style='color:#8a8680;font-size:0.85rem;'>共 {len(headlines)} 条新闻 | 抓取时间: {entry.get('crawled_at','')[:19]}</p>", unsafe_allow_html=True)

        # 详情 map
        detail_map = {}
        for d in entry.get("details", []):
            detail_map[d["title"]] = d.get("content", "")

        for i, h in enumerate(headlines, 1):
            detail = detail_map.get(h, "")
            with st.expander(f"{i:02d}. {h}", expanded=False):
                if detail:
                    st.markdown(f"""
    <div style="background:#fcfaf7;font-size:0.9rem;line-height:1.8;color:#4a4844;">
    {detail}
    </div>
    """, unsafe_allow_html=True)

        # 要点摘要
        if key_points:
            with st.expander("📌 关键要点", expanded=False):
                for kp in key_points:
                    st.markdown(f"- {kp}")

            if summary:
                with st.expander("📋 内容概要", expanded=False):
                    st.markdown(summary)

    with tab2:
        _gov_file = os.path.join(os.path.dirname(__file__), "..", "data", "gov_reports.json")
        _gov_analysis_file = os.path.join(os.path.dirname(__file__), "..", "data", "gov_analysis.json")
        _gov_analysis_map = {}
        if os.path.exists(_gov_analysis_file):
            with open(_gov_analysis_file, "r", encoding="utf-8") as _f:
                for _a in _json.load(_f):
                    _gov_analysis_map[f"{_a.get('province','')}_{_a.get('year','')}"] = _a

        if not os.path.exists(_gov_file):
            st.info("暂无政府工作报告数据，请先运行 scripts/crawl_gov_reports_fulltext.py")
        else:
            with open(_gov_file, "r", encoding="utf-8") as _f:
                _reports = _json.load(_f)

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


    with tab3:
        _nat_file = os.path.join(os.path.dirname(__file__), "..", "data", "national_gov_analysis.json")
        if not os.path.exists(_nat_file):
            st.info("暂无国务院报告分析数据，请先运行 scripts/analyze_national_gov.py")
        else:
            with open(_nat_file, "r", encoding="utf-8") as _f:
                _nat_data = _json.load(_f)

            st.markdown("<div style='margin-bottom:1rem;color:#8a8680;font-size:0.9rem;'>国务院政府工作报告 (2023-2026) + 十五五规划纲要 · AI 分析产业方向与人才需求</div>", unsafe_allow_html=True)

            for _item in _nat_data:
                _title = _item.get("title", "?")
                _type = _item.get("type", "annual")
                _summary = _item.get("summary", "")

                with st.expander(f"📄 {_title}", expanded=False):
                    _inds = _item.get("key_industries", [])
                    _talent = _item.get("talent_signals", [])
                    _dirs = _item.get("policy_directions", [])
                    _targets = _item.get("key_targets", [])

                    st.markdown(f"<div style='font-size:0.85rem;color:#6b6760;margin-bottom:0.5rem;'><em>{_summary}</em></div>", unsafe_allow_html=True)

                    if _targets:
                        st.markdown("<div style='font-weight:600;color:#8a8680;margin:0.5rem 0 0.2rem;font-size:0.82rem;'>🎯 关键目标</div>", unsafe_allow_html=True)
                        for _t in _targets:
                            st.markdown(f"<div style='font-size:0.85rem;padding:0.1rem 0;color:#5c5a54;'>• {_t}</div>", unsafe_allow_html=True)

                    if _inds:
                        st.markdown("<div style='font-weight:600;color:#8a8680;margin:0.5rem 0 0.2rem;font-size:0.82rem;'>🏭 重点产业</div>", unsafe_allow_html=True)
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

                    if _type == "five_year_plan":
                        _emerging = _item.get("emerging_sectors", [])
                        if _emerging:
                            _etags = "".join(f"<span style='display:inline-block;background:#e0e6dc;color:#4a5a44;border-radius:4px;padding:0.1rem 0.6rem;margin:0.15rem 0.2rem;font-size:0.78rem;'>{_e}</span>" for _e in _emerging)
                            st.markdown(f"<div style='margin:0.5rem 0;'><span style='color:#8a8680;font-size:0.78rem;'>🚀 未来产业：</span>{_etags}</div>", unsafe_allow_html=True)


    with tab4:
        """🔬 学科热度趋势 — 基于新闻联播AI分析的政策信号聚合"""
        from core.policy_trends import get_analyzer as _get_pa
        import plotly.express as px

        _pa = _get_pa()
        _result = _pa.analyze()
        _trends = _result.get("discipline_trends", {})

        if not _trends:
            st.info("暂无学科热度数据，请确认 news_analysis 目录有数据")
        else:
            st.markdown("""
            <div style="background:#faf8f3;border:1px solid #ded9d0;border-radius:8px;padding:1rem 1.5rem;margin-bottom:1.5rem;">
                <h3 style="margin:0 0 0.3rem;color:#5c5a54;">学科热度趋势分析</h3>
                <p style="margin:0;color:#8a8680;font-size:0.9rem;">
                    基于 {} 天新闻联播AI分析数据 · 政策关键词→学科映射 · 自动判断升温/降温/稳定
                </p>
            </div>
            """.format(len([f for f in os.listdir(os.path.join(os.path.dirname(__file__),"..","data","news_analysis")) if f.endswith(".json")])), unsafe_allow_html=True)

            # 统计指标
            rising = [v for v in _trends.values() if v["trend"] == "升温"]
            cooling = [v for v in _trends.values() if v["trend"] == "降温"]
            stable = [v for v in _trends.values() if v["trend"] == "稳定"]
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("追踪学科", len(_trends))
            c2.metric("🔥 升温", len(rising), delta=len(rising), delta_color="normal")
            c3.metric("❄️ 降温", len(cooling), delta_color="inverse")
            c4.metric("✅ 稳定", len(stable))

            # ── 泡泡图：政策高频词气泡云（news_analysis + gov_analysis + national_gov） ──
            _analysis_dir = os.path.join(os.path.dirname(__file__), "..", "data", "news_analysis")
            _kw_counter = Counter()
            _DATA_ROOT = os.path.join(os.path.dirname(__file__), "..", "data")

            def _add_kws(kw_list):
                for _kw in kw_list:
                    if _kw and len(_kw) > 1:
                        _kw_counter[_kw] += 1

            # 1. 新闻联播AI分析
            if os.path.exists(_analysis_dir):
                for _fn in os.listdir(_analysis_dir):
                    if not _fn.endswith(".json"):
                        continue
                    try:
                        with open(os.path.join(_analysis_dir, _fn), "r", encoding="utf-8") as _f:
                            _ad = json.load(_f)
                        _add_kws(_ad.get("policy_keywords", []))
                    except Exception:
                        continue

            # 2. 各省政府工作报告AI分析
            _gov_file = os.path.join(_DATA_ROOT, "gov_analysis.json")
            if os.path.exists(_gov_file):
                try:
                    with open(_gov_file, "r", encoding="utf-8") as _f:
                        for _g in json.load(_f):
                            for _ind in _g.get("key_industries", []):
                                _add_kws([_ind.get("industry", "")])
                                _add_kws(_ind.get("keywords", []))
                            _add_kws(_g.get("policy_directions", []))
                            for _t in _g.get("talent_signals", []):
                                _add_kws([_t.get("signal", "")])
                                _add_kws(_t.get("target_majors", []))
                except Exception:
                    pass

            # 3. 国务院报告+十五五规划AI分析
            _nat_file = os.path.join(_DATA_ROOT, "national_gov_analysis.json")
            if os.path.exists(_nat_file):
                try:
                    with open(_nat_file, "r", encoding="utf-8") as _f:
                        for _n in json.load(_f):
                            for _ind in _n.get("key_industries", []):
                                _add_kws([_ind.get("industry", "")])
                                _add_kws(_ind.get("keywords", []))
                            _add_kws(_n.get("policy_directions", []))
                            _add_kws(_n.get("emerging_sectors", []))
                            for _t in _n.get("talent_signals", []):
                                _add_kws([_t.get("signal", "")])
                                _add_kws(_t.get("target_majors", []))
                except Exception:
                    pass

            if _kw_counter:
                _kw_items = _kw_counter.most_common(60)
                _kw_max = _kw_items[0][1]

                # ── SVG 泡泡打包 ──
                import math as _math
                _W, _H = 900, 500
                _circles = []
                _placed = []
                _PAD = 4

                for _name, _val in _kw_items:
                    _r = max(18, 16 + (_val / _kw_max) * 52)
                    if not _placed:
                        _placed.append((_W/2, _H/2, _r, _name, _val))
                        _circles.append(_placed[-1])
                        continue
                    _best_p = None
                    _best_d = float('inf')
                    for _cx, _cy, _cr, _, _ in _placed:
                        _td = _cr + _r + _PAD
                        for _a in range(0, 360, 2):
                            _t = _math.radians(_a)
                            _nx = _cx + _td * _math.cos(_t)
                            _ny = _cy + _td * _math.sin(_t)
                            if _nx < _r or _nx > _W - _r or _ny < _r or _ny > _H - _r:
                                continue
                            _collide = False
                            for _ex, _ey, _er, _, _ in _placed:
                                if (_nx - _ex)**2 + (_ny - _ey)**2 < (_er + _r + _PAD)**2:
                                    _collide = True
                                    break
                            if not _collide:
                                _d = (_nx - _W/2)**2 + (_ny - _H/2)**2
                                if _d < _best_d:
                                    _best_d = _d
                                    _best_p = (_nx, _ny)
                    if _best_p:
                        _placed.append((_best_p[0], _best_p[1], _r, _name, _val))
                        _circles.append(_placed[-1])

                # 生成 SVG
                _svg_parts = [
                    f'<svg width="{_W}" height="{_H}" viewBox="0 0 {_W} {_H}" xmlns="http://www.w3.org/2000/svg" '
                    f'style="background:transparent;width:100%;height:auto;max-height:{_H}px;">',
                ]
                for _cx, _cy, _cr, _cn, _cv in _circles:
                    _ratio = _cv / _kw_max
                    _fill = f'rgb({155 + int(100 * _ratio)},{150 - int(50 * _ratio)},{130 - int(50 * _ratio)})'
                    _fsize = max(9, min(16, _cr * 0.38))
                    _clen = len(_cn)
                    if _clen > 6:
                        _fsize = max(8, _fsize * 6 / _clen)

                    _svg_parts.append(
                        f'<g transform="translate({_cx:.1f},{_cy:.1f})">'
                        f'<circle cx="0" cy="0" r="{_cr:.1f}" fill="{_fill}" opacity="0.85" '
                        f'stroke="rgba(255,255,255,0.5)" stroke-width="1.5"/>'
                        f'<text x="0" y="0" text-anchor="middle" dominant-baseline="central" '
                        f'fill="white" font-size="{_fsize}" font-weight="600" '
                        f'font-family="\'Microsoft YaHei\',\'PingFang SC\',sans-serif">{_cn}</text>'
                        f'</g>'
                    )
                _svg_parts.append('</svg>')
                st.markdown('\n'.join(_svg_parts), unsafe_allow_html=True)
                st.caption("泡泡越大 = 提及频次越高 | 来源：新闻联播 + 各省政府工作报告 + 国务院报告 + 十五五规划")

            # 筛选排序
            _filter_trend = st.radio("趋势筛选", ["全部", "🔥 升温", "✅ 稳定", "❄️ 降温"],
                                     horizontal=True, label_visibility="collapsed")

            # 学科热度表格
            _trend_rows = []
            for _dname, _d in _trends.items():
                if _filter_trend == "🔥 升温" and _d["trend"] != "升温": continue
                if _filter_trend == "✅ 稳定" and _d["trend"] != "稳定": continue
                if _filter_trend == "❄️ 降温" and _d["trend"] != "降温": continue

                _icon = {"升温": "🔥", "降温": "❄️", "稳定": "✅"}.get(_d["trend"], "—")
                _score_str = f"+{_d['score']}" if _d['score'] > 0 else str(_d['score'])
                _trend_rows.append({
                    "学科": _dname,
                    "趋势": f"{_icon} {_d['trend']}",
                    "得分": _d['score'],
                    "总提及": _d['total_mentions'],
                    "最新月均": _d.get('monthly_avg', 0),
                    "近期": {"升温": "🔥", "降温": "❄️", "稳定": "✅"}.get(_d.get('last_month', ''), '—'),
                })

            if _trend_rows:
                _tdf = pd.DataFrame(_trend_rows)
                _tdf = _tdf.sort_values("得分", ascending=False).reset_index(drop=True)

                # 柱状图
                _chart_df = _tdf.head(15).copy()
                _chart_df["颜色"] = _chart_df["得分"].apply(lambda x: "#b87a6a" if x > 0 else "#7a8fa6")
                fig = px.bar(
                    _chart_df.sort_values("得分"),
                    x="得分", y="学科", orientation="h",
                    color="得分",
                    color_continuous_scale=["#7a8fa6", "#ded9d0", "#b87a6a"],
                    title="TOP15 学科热度变化（得分 > 0 表示升温）",
                )
                fig.update_layout(
                    height=400, margin=dict(l=0, r=0, t=30, b=0),
                    plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                    xaxis=dict(gridcolor="#e8e4dc"), yaxis=dict(gridcolor="#e8e4dc"),
                )
                st.plotly_chart(fig, use_container_width=True)

                # 表格
                st.dataframe(
                    _tdf,
                    use_container_width=True, hide_index=True,
                    column_config={
                        "学科": st.column_config.TextColumn(width="large"),
                        "趋势": st.column_config.TextColumn(width="small"),
                        "得分": st.column_config.NumberColumn(width="small", format="%.1f"),
                        "总提及": st.column_config.NumberColumn(width="small"),
                        "最新月均": st.column_config.NumberColumn(width="small"),
                        "近期": st.column_config.TextColumn(width="small"),
                    },
                )

                st.caption("得分 = 后半月均提及 - 前半月的差值。正数表示该学科在新闻联播中热度上升，负数表示下降。")

                # 受政策利好影响的学科评估
                st.markdown("### 🏛️ 受政策利好的A级学科")
                _impact = _pa.get_subject_eval_impact("A")
                if _impact:
                    _impact_rows = []
                    for _iname, _idata in sorted(_impact.items(), key=lambda x: x[1].get("score", 0), reverse=True)[:30]:
                        _a_count = sum(1 for e in _idata["evaluations"] if e["grade"] in ("A+", "A", "A-"))
                        _icon2 = {"升温": "🔥", "降温": "❄️", "稳定": "✅"}.get(_idata["trend"], "—")
                        _impact_rows.append({
                            "学科": _iname,
                            "趋势": f"{_icon2} {_idata['trend']}",
                            "热度得分": _idata.get("score", 0),
                            "A级院校数": _a_count,
                        })
                    _idf = pd.DataFrame(_impact_rows)
                    _idf = _idf.sort_values("热度得分", ascending=False).reset_index(drop=True)
                    st.dataframe(_idf, use_container_width=True, hide_index=True)
                    st.caption("同时满足「新闻联播高频提及 + 学科评估A级」的学科，是政策+学术实力双重确认的方向。")


# ════════════════════════════════════════ 搜索
def show_search_results():
    """搜索结果页：跨所有数据源搜索关键词。"""
    _q = st.session_state.get("_search_q", "").strip()
    if not _q:
        st.info("请输入关键词搜索")
        return

    st.markdown(f"## 🔍 搜索：{_q}")
    _results = []
    _DATA = os.path.join(os.path.dirname(__file__), "..", "data")

    # 1. 新闻分析（policy_keywords 匹配）
    _analysis_dir = os.path.join(_DATA, "news_analysis")
    if os.path.exists(_analysis_dir):
        for _fn in sorted(os.listdir(_analysis_dir), reverse=True)[:30]:
            try:
                with open(os.path.join(_analysis_dir, _fn), "r", encoding="utf-8") as _f:
                    _d = _json.load(_f)
                _text = _json.dumps(_d, ensure_ascii=False)
                if _q in _text:
                    _date = _d.get("date", _fn[:8])
                    _kws = [k for k in _d.get("policy_keywords", []) if _q in k]
                    _summary = _d.get("summary", "") or _d.get("headline", "") or ""
                    _results.append({
                        "source": "📰 新闻AI分析",
                        "date": _date,
                        "title": f"{_date} 新闻分析",
                        "snippet": _summary[:200],
                        "keywords": _kws,
                        "url": f"/?nav=政策动态",
                    })
            except: pass

    # 2. 政府工作报告
    _gp = os.path.join(_DATA, "gov_reports.json")
    if os.path.exists(_gp):
        try:
            with open(_gp, "r", encoding="utf-8") as _f:
                _gdata = _json.load(_f)
            for _entry in _gdata:
                _text = _entry.get("full_text", "") or _json.dumps(_entry, ensure_ascii=False)
                if _q in _text:
                    _results.append({
                        "source": "🏛 政府工作报告",
                        "date": str(_entry.get("year", "")),
                        "title": f'{_entry.get("province", "")} {_entry.get("year", "")}',
                        "snippet": _text[:200],
                        "keywords": [],
                        "url": "/?nav=政策动态",
                    })
        except: pass

    # 3. 教育部政策
    _mp = os.path.join(_DATA, "moe_policy.json")
    if os.path.exists(_mp):
        try:
            with open(_mp, "r", encoding="utf-8") as _f:
                _mdata = _json.load(_f)
            for _batch in reversed(_mdata[-3:]):
                for _r in _batch.get("results", []):
                    if _q in _r.get("preview", "") or _q in _json.dumps(_r.get("keywords", []), ensure_ascii=False):
                        _results.append({
                            "source": "🏛 教育部政策",
                            "date": _batch.get("crawled_at", "")[:10],
                            "title": f'{_r.get("source", "")} — {_r.get("url", "")}',
                            "snippet": _r.get("preview", "")[:200],
                            "keywords": [k for k in _r.get("keywords", []) if _q in k],
                            "url": _r.get("url", ""),
                        })
        except: pass

    # 4. 产业前沿
    _fp = os.path.join(_DATA, "frontier_tech.json")
    if os.path.exists(_fp):
        try:
            with open(_fp, "r", encoding="utf-8") as _f:
                _fdata = _json.load(_f)
            for _batch in reversed(_fdata[-3:]):
                for _r in _batch.get("results", []):
                    if _q in _r.get("preview", "") or _q in _json.dumps(_r.get("keywords", []), ensure_ascii=False):
                        _results.append({
                            "source": "🔬 产业前沿",
                            "date": _batch.get("crawled_at", "")[:10],
                            "title": _r.get("source", ""),
                            "snippet": _r.get("preview", "")[:200],
                            "keywords": [k for k in _r.get("keywords", []) if _q in k],
                            "url": _r.get("url", ""),
                        })
        except: pass

    # 5. 高考情报
    _gp2 = os.path.join(_DATA, "gaokao_intel.json")
    if os.path.exists(_gp2):
        try:
            with open(_gp2, "r", encoding="utf-8") as _f:
                _gdata = _json.load(_f)
            for _batch in reversed(_gdata[-3:]):
                for _r in _batch.get("results", []):
                    if _q in _r.get("preview", "") or _q in _json.dumps(_r.get("keywords", []), ensure_ascii=False):
                        _results.append({
                            "source": "🎓 高考情报",
                            "date": _batch.get("crawled_at", "")[:10],
                            "title": _r.get("source", ""),
                            "snippet": _r.get("preview", "")[:200],
                            "keywords": [k for k in _r.get("keywords", []) if _q in k],
                            "url": _r.get("url", ""),
                        })
        except: pass

    if not _results:
        st.info(f"未找到包含「{_q}」的内容")
        return

    st.caption(f"共 {len(_results)} 条结果")
    st.markdown("<div class=section-divider></div>", unsafe_allow_html=True)

    # 按来源分组展示
    from itertools import groupby
    _results.sort(key=lambda x: x["source"])
    for _src, _group in groupby(_results, key=lambda x: x["source"]):
        _items = list(_group)
        with st.expander(f"{_src} ({len(_items)} 条)", expanded=True):
            for _r in _items:
                _kw_badge = ""
                if _r["keywords"]:
                    _kw_badge = " " + " ".join(
                        f'<span style="background:#d4cfc6;color:#3d3b35;border-radius:3px;padding:0 0.4rem;font-size:0.7rem;">{k}</span>'
                        for k in _r["keywords"]
                    )
                st.markdown(
                    f'<div style="background:#faf8f3;border:1px solid #ded9d0;border-radius:6px;'
                    f'padding:0.4rem 0.7rem;margin:0.3rem 0;font-size:0.85rem;">'
                    f'<strong>{_r["title"]}</strong> {_kw_badge}<br>'
                    f'<span style="color:#8a8680;font-size:0.8rem;">{_r["date"]} · {_r["source"]}</span><br>'
                    f'{_r["snippet"]}</div>',
                    unsafe_allow_html=True,
                )


# ════════════════════════════════════════ 数据路线图
def show_data_roadmap():
    """数据采集路线图 — 告诉用户去哪找什么数据。"""
    st.markdown("## 🗺️ 数据采集路线图")
    st.markdown("""
    <div style="background:#faf8f3;border:1px solid #ded9d0;border-radius:8px;padding:1rem 1.5rem;margin-bottom:1.5rem;">
        <p style="margin:0;color:#6b6760;font-size:0.9rem;">
        高考还有三年，数据可以慢慢攒。下面列出各类数据的来源、获取方式和优先级，
        你可以按图索骥手动收集。人工判断比爬虫更可靠。
        </p>
    </div>
    """, unsafe_allow_html=True)

    _DATA = os.path.join(os.path.dirname(__file__), "..", "data")
    _DB = os.path.join(os.path.dirname(__file__), "..", "data", "gaokao.db")

    # 进度概览
    def _count_db(sql):
        try:
            import sqlite3
            c = sqlite3.connect(_DB)
            r = c.execute(sql).fetchone()[0]
            c.close()
            return r
        except: return 0

    _has_purchased = _count_db("SELECT COUNT(*) FROM admission_data_purchased")

    st.markdown("<div class=section-divider></div>", unsafe_allow_html=True)

    sections = [
        {
            "emoji": "🎯",
            "title": "一、录取数据（最核心）",
            "items": [
                {"name": "各省一分一段表", "priority": "⭐⭐⭐", "status": "✅ 天津(2024/2025)", "source": "各省教育考试院官网", "url": "天津: www.zhaokao.net", "note": "每年6月24日左右发布，Excel/PDF格式。直接下载保存到 data/ 目录"},
                {"name": "大学投档线（专业级）", "priority": "⭐⭐⭐", "status": f"✅ 天津 {_has_purchased} 条(2023-2025)", "source": "拼多多~70元购买/各省考试院", "url": '搜索「高考录取数据 专业位次 天津」', "note": "这是最有价值的数据，含每个专业3年位次/分数/选科要求/学费"},
                {"name": "大学投档线（院校级）", "priority": "⭐⭐", "status": "✅ 已有44所天津数据", "source": "gk100.com / 各省考试院", "url": "各省考试院官网、高考志愿填报系统", "note": "院校级数据不如专业级精细，但覆盖更全"},
                {"name": "招生计划", "priority": "⭐⭐", "status": "❌ 未收集", "source": "阳光高考(gaokao.chsi.com.cn)", "url": "https://gaokao.chsi.com.cn", "note": "每年4-6月发布，含招生人数、专业方向、学费"},
                {"name": "选科要求对照表", "priority": "⭐⭐⭐", "status": "✅ 已含在录取数据中", "source": "各省考试院", "url": "https://www.zhaokao.net", "note": "新高考选科要求（物理+化学/不限等），购买数据集中已包含"},
                {"name": "强基计划招生简章", "priority": "⭐", "status": "✅ 已有历史数据", "source": "各大学官网 / 阳光高考", "url": "https://gaokao.chsi.com.cn/gkbm/", "note": "每年3-4月发布，关注清北华五等顶尖高校"},
            ]
        },
        {
            "emoji": "💼",
            "title": "二、就业数据",
            "items": [
                {"name": "大学就业质量年度报告", "priority": "⭐⭐⭐", "status": "⚠️ 爬虫仅成功 4/20 所", "source": "各大学就业指导中心/信息公开栏目", "url": "各大学官网 → 招生就业/信息公开", "note": '每年12月发布。包含毕业生去向、薪资、行业分布。手动搜索「XXX大学就业质量年度报告」PDF'},
                {"name": "保研率", "priority": "⭐⭐⭐", "status": "✅ 52所", "source": "各大学教务处/博雅数据库", "url": '搜索「XXX大学202X届保研率」', "note": "博雅数据(www.boaidata.com) 每年9月整理发布，可直接参考"},
                {"name": "企业校招目标院校", "priority": "⭐⭐", "status": "✅ 华为/国网/选调生(78条)", "source": "各企业校招官网/宣讲行程", "url": "各企业官网 → 校园招聘", "note": "央企宣讲城市=目标院校。例如国家电网总部→华北电力、清华、西交"},
                {"name": "应届生薪资数据", "priority": "⭐⭐", "status": "✅ 有二手汇总", "source": "麦可思研究院/智联招聘/薪酬网", "url": "搜索「中国本科生就业报告」麦可思", "note": "麦可思每年出版《中国本科生就业报告》，有各专业薪资排名"},
                {"name": "公务员岗位目录", "priority": "⭐⭐", "status": "✅ 已导入", "source": "国家公务员局", "url": "http://bm.scs.gov.cn", "note": "每年国考/省考职位表，分析各专业可报岗位数"},
                {"name": "行业薪酬报告", "priority": "⭐", "status": "⚠️ 有人社部最缺工数据", "source": "智联招聘/猎聘/BOSS直聘", "url": "智联: www.zhaopin.com/research", "note": "智联招聘季度《就业市场景气报告》、猎聘《人才趋势报告》"},
            ]
        },
        {
            "emoji": "🏛️",
            "title": "三、院校数据",
            "items": [
                {"name": "大学基本信息", "priority": "⭐⭐⭐", "status": "✅ 144所双一流", "source": "教育部官网", "url": "http://www.moe.gov.cn", "note": "双一流名单、985/211、主管部门、地址等"},
                {"name": "学科评估结果", "priority": "⭐⭐⭐", "status": "✅ 530+条(第四轮+第五轮部分)", "source": "教育部学位中心", "url": "www.cdgdc.edu.cn", "note": "第四轮(2017)完整，第五轮(2022)未公开发布但有零散数据"},
                {"name": "软科排名", "priority": "⭐⭐", "status": "✅ 已含在购买数据中", "source": "软科(www.shanghairanking.cn)", "url": "https://www.shanghairanking.cn", "note": "每年更新，购买数据集已包含软科评分和排名"},
                {"name": "转专业政策", "priority": "⭐⭐", "status": "✅ 已含在购买数据中", "source": "各大学教务处", "url": "各大学官网 → 教务处", "note": "购买数据集已包含转专业政策原文"},
                {"name": "硕博点/重点学科", "priority": "⭐⭐", "status": "✅ 已含在购买数据中", "source": "各大学官网", "url": "各大学官网 → 学校概况", "note": "购买数据集已包含硕士/博士点列表"},
                {"name": "教师队伍数据", "priority": "⭐", "status": "⚠️ 592条(含院系128条)", "source": "各大学教师个人主页", "url": "各大学 → 师资队伍", "note": "已爬取，但大部分解析质量不高，手动补充更有价值"},
            ]
        },
        {
            "emoji": "📰",
            "title": "四、政策与趋势数据",
            "items": [
                {"name": "新闻联播文字稿", "priority": "⭐⭐", "status": "✅ 147天全覆盖", "source": "央视网(news.cctv.com)", "url": "https://news.cctv.com", "note": "已实现自动采集，每日运行。反映国家政策导向"},
                {"name": "新闻AI政策分析", "priority": "⭐⭐", "status": "✅ 147天全量回填", "source": "DeepSeek API", "url": "每日分析新闻联播提取政策关键词", "note": "已完全覆盖，但关键词→学科映射有噪音，仅供参考"},
                {"name": "政府工作报告", "priority": "⭐⭐", "status": "✅ 10省×2024-2026年", "source": "各省政府官网", "url": "各省政府官网 → 政府工作报告", "note": "每年两会（1-3月）发布，含各省产业规划"},
                {"name": "国务院报告+十五五规划", "priority": "⭐⭐", "status": "✅ 已分析", "source": "中国政府网", "url": "www.gov.cn", "note": "十五五(2026-2030)规划纲要，国家战略方向"},
                {"name": "教育部学科专业调整", "priority": "⭐", "status": "✅ 有爬虫数据", "source": "教育部官网", "url": "www.moe.gov.cn", "note": "每年公布新增/撤销专业、急需学科清单"},
            ]
        },
        {
            "emoji": "🔧",
            "title": "五、你可以手动收集（推荐）",
            "desc": "以下这些，人工找比爬虫更靠谱——三年时间足够慢慢积累",
            "items": [
                {"name": "目标大学保研率（完整版）", "priority": "⭐⭐⭐", "status": "❌ 待补充", "source": "各大学教务处/博雅数据", "url": "搜索「XXX大学推免生公示」", "note": "搜索「XXX大学推免生公示」，每年9-10月发布"},
                {"name": "目标大学就业去向明细", "priority": "⭐⭐⭐", "status": "❌ 待补充", "source": "就业质量报告PDF", "url": "搜索「XXX大学就业质量年度报告」", "note": "重点看: 就业率、升学率、就业行业TOP3、就业单位TOP10、平均薪资"},
                {"name": "目标大学转专业成功率", "priority": "⭐⭐", "status": "❌ 待补充", "source": "各大学教务处", "url": "搜索「XXX大学转专业公示」", "note": "看转出限制和转入考核方式，这关系到「先进校再转专业」策略是否可行"},
                {"name": "目标专业培养方案", "priority": "⭐⭐", "status": "❌ 待补充", "source": "各大学教务系统", "url": "搜索「XXX大学 XXX专业培养方案」", "note": "了解学什么课、有没有强制实习、考研对口方向"},
                {"name": "各省录取数据（非天津）", "priority": "⭐⭐", "status": "❌ 待补充", "source": "各省教育考试院", "url": "各省考试院官网", "note": "如果考虑去外省上学，需要收集目标省份的录取数据"},
            ]
        },
    ]

    for sec in sections:
        emoji = sec["emoji"]
        title = sec["title"]
        desc = sec.get("desc", "")
        st.markdown(f"<h3 style='color:#3d3b35;margin-top:1.2rem;'>{emoji} {title}</h3>", unsafe_allow_html=True)
        if desc:
            st.markdown(f"<p style='color:#8a8680;font-size:0.88rem;margin:-0.3rem 0 0.5rem;'>{desc}</p>", unsafe_allow_html=True)

        rows = []
        for item in sec["items"]:
            rows.append({
                "优先级": item["priority"],
                "数据项": item["name"],
                "状态": item["status"],
                "来源": item["source"],
                "指引": item.get("url", ""),
                "说明": item.get("note", ""),
            })
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True,
                     column_config={
                         "优先级": st.column_config.TextColumn(width="small"),
                         "数据项": st.column_config.TextColumn(width="medium"),
                         "状态": st.column_config.TextColumn(width="large"),
                         "来源": st.column_config.TextColumn(width="small"),
                         "指引": st.column_config.TextColumn(width="medium"),
                         "说明": st.column_config.TextColumn(width="large"),
                     })

    st.markdown("<div class=section-divider></div>", unsafe_allow_html=True)
    st.markdown("""
    <div style="background:#faf8f3;border:1px solid #ded9d0;border-radius:8px;padding:1rem 1.5rem;">
        <h4 style="margin:0 0 0.5rem;color:#5c5a54;">💡 建议策略</h4>
        <ol style="margin:0;color:#6b6760;font-size:0.88rem;line-height:1.7;">
            <li><strong>先把天津录取数据用透</strong> — 这是目前最靠谱的数据，专业级3年位次，足够做精准概率计算和方案推荐</li>
            <li><strong>每年6月盯考试院</strong> — 分数出来后第一时间下载最新一分一段表和录取数据，手动补充到系统</li>
            <li><strong>每年12月盯就业报告</strong> — 目标大学的就业质量报告在年底密集发布，一个一个手动下载</li>
            <li><strong>按需积累</strong> — 孩子选科、感兴趣的方向定了之后，有针对性地收集对应专业/学校的数据</li>
        </ol>
    </div>
    """, unsafe_allow_html=True)

    st.caption("数据采集路线图 v1 · 最后更新 2026-06-01")


# ════════════════════════════════════════ 主界面 — 导航
PAGES = {
    "数据看板": show_dashboard,
    "搜索": show_search_results,
    "大学库": show_universities,
    "学科对比": show_subjects,
    "保研就业": show_employment,
    "教师信息": show_professors,
    "院系导师": show_depts,
    "录取分析": show_scores,
    "录取明细": show_admission_detail,
    "专业搜索": show_major_search,
    "智能填报": show_smart,
    "天津推荐": show_tj_smart,
    "天津数据": show_purchased_data,
    "政策动态": show_news,
    "毕业去向": show_grad_paths,
    "前景预测": show_future_outlook,
    "参考文章": show_references,
    "专业职业": show_careers,
    "热门职业": show_hot_jobs,
    "企业库": show_companies,
    "生涯规划": show_plan,
    "数据录入": show_input,
    "爬虫管理": show_crawler_mgmt,
    "数据路线图": show_data_roadmap,
}

NAV_SECTIONS = {
    "📊 总览": ["数据看板"],
    "🏛️ 院校数据": ["大学库", "学科对比", "保研就业", "教师信息", "院系导师"],
    "📈 录取分析": ["录取分析", "录取明细", "专业搜索", "智能填报"],
    "🎯 天津专享": ["天津推荐", "天津数据"],
    "🔮 规划工具": ["政策动态", "毕业去向", "前景预测", "参考文章", "专业职业", "热门职业", "企业库", "生涯规划"],
    "🛠️ 系统工具": ["数据录入", "爬虫管理", "数据路线图"],
}

# 处理从dashboard卡片跳转的导航（必须在 selectbox/radio 之前）
if "_nav_to" in st.session_state and st.session_state["_nav_to"]:
    target = st.session_state["_nav_to"]
    for sect, pages in NAV_SECTIONS.items():
        if target in pages:
            st.session_state["nav_sect"] = sect
            st.session_state["nav_page"] = target
            break
    st.session_state["_nav_to"] = ""

with st.sidebar:
    _logo_path = os.path.join(os.path.dirname(__file__), "static", "logo.svg")
    if os.path.exists(_logo_path):
        with open(_logo_path, "r", encoding="utf-8") as _f:
            _logo_svg = _f.read()
        st.markdown(f'<div style="text-align:center;padding:0.8rem 0 0.2rem;">{_logo_svg}</div>', unsafe_allow_html=True)
        st.markdown('<div style="text-align:center;color:#8a8478;font-size:0.7rem;letter-spacing:3px;margin:0 0 8px 0;font-family:\'STKaiti\',\'KaiTi\',serif;">高考志愿 · 未来规划</div>', unsafe_allow_html=True)
    else:
        st.markdown("""
        <div style="text-align:center;padding:1.2rem 0 0.8rem 0;">
            <h3 style="margin:6px 0 2px 0;font-weight:800;font-size:1.05rem;letter-spacing:0.5px;color:#3d3b35;">登科</h3>
        </div>
        """, unsafe_allow_html=True)
    st.markdown("<hr style='margin:0.5rem 0;border-color:rgba(255,255,255,0.08);'>", unsafe_allow_html=True)

    # 首页快捷按钮
    if st.button("🏠 首页", use_container_width=True, type="primary"):
        st.session_state.pop("nav_sect", None)
        st.session_state.pop("nav_page", None)
        st.rerun()

    # 分类选择（用 key 保持状态一致）
    st.markdown("<div class='nav-category'>导航分类</div>", unsafe_allow_html=True)
    nav_section = st.selectbox("导航分类", list(NAV_SECTIONS.keys()), key="nav_sect", label_visibility="collapsed")
    section_pages = NAV_SECTIONS[nav_section]

    if len(section_pages) == 1:
        page = section_pages[0]
    else:
        page = st.radio("", section_pages, key="nav_page", label_visibility="collapsed")

    st.markdown("---")
    # 导出按钮
    if st.button("📥 导出全部数据", use_container_width=True):
        with st.spinner("正在生成数据…"):
            try:
                st.session_state["_export_data"] = export_excel()
            except Exception as e:
                st.error(f"导出失败: {e}")
    if st.session_state.get("_export_data"):
        st.download_button(
            label="✅ 点击下载 Excel",
            data=st.session_state["_export_data"],
            file_name="高考选校数据_2025.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

    st.caption(f"{page} · 数据持续更新")

# ════════════════════════════════════════ 页面渲染
PAGES[page]()
