"""Patch app.py with comprehensive 登科 classical Chinese aesthetic redesign."""
import sys, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_FILE = os.path.join(ROOT, "app", "app.py")

with open(APP_FILE, "r", encoding="utf-8") as f:
    content = f.read()

# ═══════════════════════════════════════════════════════════════
# 1. REPLACE CSS BLOCK
# ═══════════════════════════════════════════════════════════════
# Find the CSS st.markdown block boundaries
css_start_marker = "# ─── 自定义样式（莫兰迪雅致色调 · frontend-design 重构）"
css_start = content.find(css_start_marker)
if css_start < 0:
    print("ERROR: CSS start marker not found")
    sys.exit(1)

# Find the end: the closing """, unsafe_allow_html=True) after </style>
css_end_marker = '""", unsafe_allow_html=True)'
search_from = content.find("</style>", css_start)
css_end = content.find(css_end_marker, search_from)
if css_end < 0:
    print("ERROR: CSS end marker not found")
    sys.exit(1)

css_end += len(css_end_marker)

# Use single quotes for the CSS string to avoid conflict with """
new_css_content = '''# ─── 登科设计系统 — 古典文人美学 · 莫兰迪暖米基调
st.markdown("""<style>
    :root {
        /* 莫兰迪暖米色盘（保留定稿配色） */
        --bg: #f2efe8;
        --card: #faf8f3;
        --card-hover: #f7f4ee;
        --border: #ded9d0;
        --border-light: #e8e4dc;
        --text-primary: #3d3b35;
        --text-secondary: #6b6760;
        --text-muted: #8a8680;

        /* 登科主题色 — 源自中国传统色 */
        --accent: #7a8fa6;          /* 青灰 — 沉稳知性 */
        --accent-hover: #6a7f96;
        --cinnabar: #b87a6a;        /* 朱砂 — 点睛之色 */
        --cinnabar-light: #c88a7a;
        --jade: #7a9a7a;            /* 青瓷 — 温润如玉 */
        --jade-light: #9aba9a;
        --ink: #2c2a28;             /* 墨色 — 标题专用 */
        --gold: #b8a070;            /* 琥珀 — 点缀 */
        --purple: #9a82b0;
        --teal: #6a9a9a;

        --sidebar-bg: #e8e4dc;
        --shadow-sm: 0 1px 3px rgba(90, 86, 80, 0.06);
        --shadow-md: 0 4px 12px rgba(90, 86, 80, 0.08);
        --shadow-lg: 0 8px 24px rgba(90, 86, 80, 0.10);
        --radius-sm: 8px;
        --radius-md: 12px;
        --radius-lg: 16px;
    }

    /* ── 基础容器 ── */
    [data-testid="stAppViewContainer"] {
        background: var(--bg) url("data:image/svg+xml,%3Csvg width='200' height='200' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.65' numOctaves='5' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='200' height='200' filter='url(%23n)' opacity='0.03'/%3E%3C/svg%3E") !important;
        font-family: 'PingFang SC', 'Microsoft YaHei', 'Noto Sans SC', -apple-system, BlinkMacSystemFont, sans-serif;
        color: var(--text-primary);
    }
    .block-container { padding: 1.5rem 2rem !important; }

    /* ── 排版 ── */
    .element-container, .stMarkdown, .stText, p, li { color: var(--text-primary); }
    h1, h2, h3, h4, h5, h6 {
        color: var(--ink) !important;
        letter-spacing: 0.03em;
    }
    h1 {
        font-family: 'STKaiti', 'KaiTi', 'Noto Serif SC', serif !important;
        font-weight: 700 !important; font-size: 1.75rem !important;
    }
    h2 {
        font-family: 'STKaiti', 'KaiTi', 'Noto Serif SC', serif !important;
        font-weight: 600 !important; font-size: 1.35rem !important;
    }
    h3 { font-weight: 700 !important; font-size: 1.1rem !important; }

    /* ── 板块标题 — 左朱砂装饰条 ── */
    .section-title {
        font-size: 1.05rem; font-weight: 700; color: var(--ink);
        padding: 0 0 2px 14px; margin: 1.5rem 0 1rem 0;
        border-left: 3px solid var(--cinnabar);
        line-height: 1.4;
        font-family: 'STKaiti', 'KaiTi', 'Noto Serif SC', serif;
        letter-spacing: 1px;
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

    /* ── 分隔线 — 淡墨痕 ── */
    .section-divider {
        margin: 1.8rem 0;
        border: none !important;
        height: 1px;
        background: linear-gradient(90deg, transparent, var(--border-light), var(--border), var(--border-light), transparent) !important;
    }

    /* ── 数据看板头部 — 文人书房意境 ── */
    .dashboard-header {
        background: linear-gradient(135deg, #d4dcd0 0%, #dcd8cc 40%, #ded5cc 70%, #e0d8cc 100%);
        border-radius: var(--radius-lg); padding: 2.5rem 3rem; margin-bottom: 2rem;
        position: relative; overflow: hidden;
        box-shadow: 0 2px 8px rgba(90, 86, 80, 0.08);
    }
    .dashboard-header::before {
        content: '';
        position: absolute; top: -60%; right: -5%;
        width: 400px; height: 400px;
        background: radial-gradient(circle, rgba(255,255,255,0.30) 0%, transparent 60%);
        pointer-events: none; z-index: 0;
    }
    .dashboard-header::after {
        content: '';
        position: absolute; bottom: -20%; left: -5%;
        width: 200px; height: 200px;
        background: radial-gradient(circle, rgba(122, 143, 166, 0.10) 0%, transparent 60%);
        pointer-events: none; z-index: 0;
    }
    .dashboard-header h1 {
        color: var(--ink); font-size: 2rem; font-weight: 700; margin: 0;
        letter-spacing: 3px; position: relative; z-index: 1;
        font-family: 'STKaiti', 'KaiTi', 'Noto Serif SC', serif !important;
    }
    .dashboard-header p {
        color: var(--text-secondary); margin: 6px 0 0 0; font-size: 0.95rem;
        position: relative; z-index: 1;
    }

    /* ── 数据卡片 — 简约文雅 ── */
    .metric-card {
        background: var(--card) !important;
        border-radius: var(--radius-md); padding: 1.3rem 0.8rem;
        box-shadow: var(--shadow-sm);
        border: 1px solid var(--border) !important;
        text-align: center; position: relative; overflow: hidden;
        transition: all 0.25s ease;
    }
    .metric-card:hover {
        box-shadow: 0 6px 16px rgba(90, 86, 80, 0.10);
        transform: translateY(-2px);
        border-color: #c8c0b4 !important;
    }
    .metric-card .num { font-size: 1.7rem; font-weight: 800; line-height: 1.1; display: block; }
    .metric-card .num.gold { color: var(--gold); }
    .metric-card .num.green { color: var(--jade); }
    .metric-card .num.blue { color: var(--accent); }
    .metric-card .num.purple { color: var(--purple); }
    .metric-card .num.teal { color: var(--teal); }
    .metric-card .num.red { color: var(--cinnabar); }
    .metric-card .label { font-size: 0.78rem; color: var(--text-muted); margin-top: 6px; font-weight: 500; display: block; }
    .metric-card .sub { font-size: 0.7rem; color: var(--text-muted); margin-top: 2px; display: block; }

    /* ── 功能卡片 — 登科入口 ── */
    .feature-card {
        background: var(--card) !important;
        border-radius: var(--radius-md); padding: 1.5rem 1rem;
        box-shadow: var(--shadow-sm);
        border: 1px solid var(--border) !important;
        text-align: center; cursor: pointer;
        transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
        position: relative; overflow: hidden;
    }
    .feature-card::before {
        content: '';
        position: absolute; top: 0; left: 0; right: 0; height: 3px;
        background: linear-gradient(90deg, var(--cinnabar), var(--gold));
        opacity: 0; transition: opacity 0.25s ease;
    }
    .feature-card:hover {
        box-shadow: var(--shadow-lg);
        transform: translateY(-3px);
        border-color: var(--gold) !important;
    }
    .feature-card:hover::before { opacity: 1; }
    .feature-card-link { text-decoration: none !important; display: block; }
    .feature-card-link:hover, .feature-card-link:visited,
    .feature-card-link:active, .feature-card-link:focus {
        text-decoration: none !important;
    }
    .feature-card .icon { font-size: 2.2rem; display: block; margin-bottom: 8px; }
    .feature-card .title { font-size: 0.95rem; font-weight: 600; color: var(--ink); margin-top: 6px; }
    .feature-card .desc { font-size: 0.75rem; color: var(--text-muted); margin-top: 6px; line-height: 1.5; }

    /* ── 大学标签 ── */
    .tag {
        display: inline-block; padding: 1px 12px; border-radius: 20px;
        font-size: 0.72rem; font-weight: 600; margin-right: 4px;
        letter-spacing: 0.3px;
    }
    .tag-985 { background: #e8d4c8; color: #6a4a3a; }
    .tag-211 { background: #c8d4e0; color: #3a4a6a; }
    .tag-dual { background: #c8d8c8; color: #3a5a3a; }
    .tag-data { background: #d8dce4; color: #4a5a6a; }

    /* ── 大学详情头部 ── */
    .uni-hero {
        border-radius: var(--radius-lg); padding: 2.5rem; margin-bottom: 1.5rem;
        position: relative; overflow: hidden;
        background: linear-gradient(135deg, #e8e4dc 0%, #f0ece4 100%);
    }
    .uni-hero::after {
        content: ''; position: absolute; top: -30%; right: -5%;
        width: 250px; height: 250px;
        background: radial-gradient(circle, rgba(255,255,255,0.2) 0%, transparent 70%);
        pointer-events: none;
    }
    .uni-hero h1 {
        color: var(--ink); font-size: 1.8rem; font-weight: 700; margin: 0;
        position: relative; z-index: 1;
        font-family: 'STKaiti', 'KaiTi', 'Noto Serif SC', serif !important;
    }
    .uni-hero p { color: #5c5a54; margin: 8px 0 0 0; font-size: 0.9rem; position: relative; z-index: 1; }
    .uni-hero .badge {
        display: inline-block; background: rgba(255,255,255,0.5);
        color: var(--text-primary); border-radius: 20px; padding: 3px 14px;
        font-size: 0.78rem; font-weight: 500; margin-right: 6px; margin-bottom: 4px;
        backdrop-filter: blur(4px);
    }

    /* ── 数据表格 ── */
    [data-testid="stDataFrame"] {
        color: var(--text-primary); font-size: 0.85rem;
        border-radius: var(--radius-sm); overflow: hidden;
    }
    [data-testid="stDataFrame"] tr:hover { background-color: #efeae2 !important; }
    .stDataFrame [role="grid"] { background: var(--card); }
    .stDataFrame th {
        color: var(--text-secondary) !important;
        font-weight: 600 !important; font-size: 0.8rem !important;
        letter-spacing: 0.5px;
        background: #f2efe8 !important;
        border-bottom: 2px solid var(--border) !important;
    }
    .stDataFrame td { color: var(--text-primary) !important; }

    .stPopover > div[data-testid="stPopoverBody"] {
        background: var(--card) !important;
        border-color: var(--border) !important;
        border-radius: var(--radius-sm) !important;
        box-shadow: var(--shadow-lg) !important;
    }

    /* ── 侧边栏 — 文人书房配色 ── */
    section[data-testid="stSidebar"] {
        background: var(--sidebar-bg) !important;
        border-right: 1px solid var(--border);
        box-shadow: 2px 0 8px rgba(90, 86, 80, 0.04);
    }
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] span,
    section[data-testid="stSidebar"] label {
        color: var(--text-primary);
    }
    section[data-testid="stSidebar"] .stSelectbox > div > div {
        background: #faf8f3 !important;
        border-color: var(--border) !important;
    }
    section[data-testid="stSidebar"] .stRadio > div { gap: 2px; }
    section[data-testid="stSidebar"] .stRadio label {
        background: transparent !important;
        padding: 6px 12px !important;
        border-radius: 6px !important;
        transition: all 0.15s ease;
        border: none !important;
    }
    section[data-testid="stSidebar"] .stRadio label:hover {
        background: rgba(255,255,255,0.5) !important;
    }
    section[data-testid="stSidebar"] .stRadio div[role="radiogroup"] label {
        border-left: 2px solid transparent;
    }
    section[data-testid="stSidebar"] .stRadio [data-testid="stWidgetLabel"] {
        padding: 6px 12px;
    }
    section[data-testid="stSidebar"] .stButton button {
        background: var(--accent) !important;
        color: white !important;
        border: none !important;
        font-weight: 600;
        letter-spacing: 0.5px;
    }
    section[data-testid="stSidebar"] .stButton button:hover {
        background: var(--accent-hover) !important;
        box-shadow: var(--shadow-md);
    }

    /* ── 通用按钮 ── */
    .stButton > button {
        background: var(--card) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--border) !important;
        border-radius: 8px !important;
        transition: all 0.2s ease;
        font-weight: 500;
        box-shadow: var(--shadow-sm);
    }
    .stButton > button:hover {
        background: var(--card-hover) !important;
        border-color: #c8c0b4 !important;
        box-shadow: var(--shadow-md);
    }
    .stButton > button:active { transform: scale(0.98); }
    [data-testid="baseButton-primary"] {
        background: var(--accent) !important;
        color: white !important;
        border-color: var(--accent) !important;
    }
    [data-testid="baseButton-primary"]:hover {
        background: var(--accent-hover) !important;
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
        gap: 0;
        border-bottom: 1px solid var(--border-light);
    }
    .stTabs [data-baseweb="tab"] {
        color: var(--text-muted);
        font-weight: 500;
        padding: 8px 16px;
        transition: color 0.15s ease;
    }
    .stTabs [data-baseweb="tab"]:hover { color: var(--text-primary); }
    .stTabs [aria-selected="true"] {
        color: var(--cinnabar) !important;
        font-weight: 600;
        box-shadow: inset 0 -2px 0 var(--cinnabar);
    }

    /* ── 下载按钮 ── */
    .stDownloadButton button {
        background: var(--accent) !important;
        color: white !important;
        border: none !important;
        border-radius: 8px !important;
    }
    .stDownloadButton button:hover { background: var(--accent-hover) !important; }

    /* ── 折叠面板 — 古籍书页感 ── */
    .streamlit-expanderHeader {
        background-color: var(--card) !important;
        border: 1px solid var(--border-light) !important;
        border-radius: var(--radius-sm) !important;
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
        border-radius: 0 0 var(--radius-sm) var(--radius-sm) !important;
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
        border-color: var(--accent) !important;
        box-shadow: 0 0 0 2px rgba(122, 143, 166, 0.15) !important;
    }

    /* ── 多选/复选框 ── */
    .stMultiSelect > div > div {
        background: var(--card) !important;
        border-color: var(--border) !important;
    }
    .stCheckbox label { color: var(--text-primary) !important; }
    .stCheckbox [data-testid="stWidgetLabel"] { color: var(--text-primary) !important; }

    /* ── 加粗文字 ── */
    strong { color: var(--ink); font-weight: 700; }
    a { color: var(--accent); transition: color 0.15s ease; }
    a:hover { color: var(--accent-hover); }

    /* ── Code block ── */
    .stCodeBlock { background: var(--card) !important; border: 1px solid var(--border) !important; }

    /* ── Spinner ── */
    .stSpinner > div { border-color: var(--accent) !important; }

    /* ── 响应式 ── */
    @media (max-width: 768px) {
        .block-container { padding: 1rem !important; }
        .dashboard-header { padding: 1.5rem !important; }
        .dashboard-header h1 { font-size: 1.5rem !important; }
    }
</style>

""", unsafe_allow_html=True)'''

# Replace CSS block
old_css_block = content[css_start:css_end]
content = content.replace(old_css_block, new_css_content)

# ═══════════════════════════════════════════════════════════════
# 2. UPDATE DASHBOARD HEADER — 登科 branding badges
# ═══════════════════════════════════════════════════════════════
old_header = """<div class="dashboard-header">
        <h1>\U0001f3db️ 登科</h1>
        <p>数据驱动的志愿填报决策系统 · 为 2029 高考提前准备</p>
    </div>"""

new_header = """<div class="dashboard-header">
        <h1>\U0001f3db️ 登科</h1>
        <p style="font-size:1rem;">数据驱动的志愿填报决策系统 · 为 2029 高考提前准备</p>
        <div style="margin-top:10px;display:flex;gap:8px;flex-wrap:wrap;position:relative;z-index:1;">
            <span class="badge">\U0001f4c8 144 所双一流</span>
            <span class="badge">\U0001f4ca 30 省市政府报告</span>
            <span class="badge">\U0001f50d AI 政策分析</span>
            <span class="badge">\U0001f4cd 天津主力</span>
        </div>
    </div>"""

if old_header in content:
    content = content.replace(old_header, new_header)
    print("OK: Dashboard header updated")
else:
    print("WARN: Dashboard header not found, skipping")

# Write back
with open(APP_FILE, "w", encoding="utf-8") as f:
    f.write(content)

old_len = len(old_css_block)
new_len = len(new_css_content)
print(f"OK: CSS block replaced ({old_len} -> {new_len} chars)")
print("Done! Restart Streamlit to see changes.")
