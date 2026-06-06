"""Dramatic 登科 visual redesign — make changes impossible to miss."""
import sys, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_FILE = os.path.join(ROOT, "app", "app.py")

with open(APP_FILE, "r", encoding="utf-8") as f:
    content = f.read()

# ═══════════════════════════════════════════════════════════════
# 1. FIND CSS BLOCK BOUNDARIES
# ═══════════════════════════════════════════════════════════════
css_start_marker = "# ─── 登科设计系统 — 古典文人美学 · 莫兰迪暖米基调"
css_start = content.find(css_start_marker)
search_from = content.find("</style>", css_start)
css_end = content.find('""", unsafe_allow_html=True)', search_from)
if css_end < 0:
    css_end = content.find('"", unsafe_allow_html=True)', search_from)
css_end += len('""", unsafe_allow_html=True)')

# ═══════════════════════════════════════════════════════════════
# 2. DRAMATIC NEW CSS
# ═══════════════════════════════════════════════════════════════
new_css = '''# ─── 登科设计系统 V2 — 翻天覆地改版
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

""", unsafe_allow_html=True)'''

old_css_block = content[css_start:css_end]
content = content.replace(old_css_block, new_css)

# ═══════════════════════════════════════════════════════════════
# 3. UPDATE SIDEBAR — dark theme with cinnabar accents
# ═══════════════════════════════════════════════════════════════
# Update the nav section label in sidebar
old_nav_label = 'st.markdown("<div style=\'font-size:0.75rem;color:#8a8680;font-weight:500;padding:4px 0;letter-spacing:0.3px;\'>\\u5bfc\\u822a\\u5206\\u7c7b</div>", unsafe_allow_html=True)'
new_nav_label = 'st.markdown("<div class=\'nav-category\'>\\u5bfc\\u822a\\u5206\\u7c7b</div>", unsafe_allow_html=True)'
if old_nav_label in content:
    content = content.replace(old_nav_label, new_nav_label)
    print("OK: Nav category label updated")

# Update sidebar hr style
old_hr = 'st.markdown("<hr style=\'margin:0.5rem 0;border-color:#d8d4cc;\'>", unsafe_allow_html=True)'
new_hr = 'st.markdown("<hr style=\'margin:0.5rem 0;border-color:rgba(255,255,255,0.08);\'>", unsafe_allow_html=True)'
if old_hr in content:
    content = content.replace(old_hr, new_hr)
    print("OK: Sidebar HR updated")

# Update the sidebar logo section to add a subtitle
old_logo_block = """st.markdown('<div style="text-align:center;padding:0.5rem 0;">{_logo_svg}</div>', unsafe_allow_html=True)"""
new_logo_block = """st.markdown('<div style="text-align:center;padding:0.8rem 0;">{_logo_svg}</div>', unsafe_allow_html=True)
        st.markdown('<div style="text-align:center;color:#8a8478;font-size:0.7rem;letter-spacing:3px;margin:-4px 0 6px 0;font-family:\'STKaiti\',\'KaiTi\',serif;">高考志愿 · 未来规划</div>', unsafe_allow_html=True)"""
if old_logo_block in content:
    content = content.replace(old_logo_block, new_logo_block)
    print("OK: Sidebar logo subtitle added")

# Write back
with open(APP_FILE, "w", encoding="utf-8") as f:
    f.write(content)

print(f"OK: CSS replaced ({css_start}->{css_end})")
print("Done! Hard refresh browser (Ctrl+F5) to see dramatic changes.")
