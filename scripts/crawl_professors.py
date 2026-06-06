#!/usr/bin/env python3
"""教师/教授数据爬虫 — 抓取各高校师资队伍信息及招聘信息。

策略：
  1. 遍历 144 所双一流高校，对每所学校尝试常见师资页面 URL 模式
  2. 解析教师信息（姓名、职称、研究方向、博导/硕导）
  3. 尝试按院系归类（根据页面分组信息）
  4. 同时采集人才招聘信息

用法:
  .venv/Scripts/python scripts/crawl_professors.py              # 全量抓取
  .venv/Scripts/python scripts/crawl_professors.py --force      # 强制重抓
  .venv/Scripts/python scripts/crawl_professors.py --name 天津大学  # 单校
  .venv/Scripts/python scripts/crawl_professors.py --batch 10   # 每批10所
  .venv/Scripts/python scripts/crawl_professors.py --log        # 查看统计
"""
import sys, os, re, time, random, json
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
from bs4 import BeautifulSoup
from urllib.parse import urljoin

from core.models import (
    get_session, University, Professor, Department,
    FacultyRecruitment, CrawlLog,
)

# ─── 配置 ───────────────────────────────────────────
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}
REQUEST_DELAY = (3, 6)
_last_req = 0.0

CRAWL_LOG_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "crawl_logs")
os.makedirs(CRAWL_LOG_DIR, exist_ok=True)

# ─── 师资页面常见 URL 模式（按可能性从高到低）───
FACULTY_PATTERNS = [
    "/szdw/list.htm",
    "/szdw/",
    "/szdw/list.html",
    "/xxgk/szdw.htm",
    "/xxgk/szdw/",
    "/szll/",
    "/szll/list.htm",
    "/xygk/szdw.htm",
    "/szjs/",
    "/szjs/list.htm",
    "/szdw/lljs/",
    "/szdw/js/",
    "/szdw/ml.htm",
    "/szdw/jsml/",
    "/szdw/bsdst/",
    "/szdw/jsxx/",
]

# 子域名模式（按成功率排序）
FACULTY_SUBDOMAINS = [
    "faculty.",
    "teacher.",
    "rsc.",
    "szyg.",
    "szdw.",
]

# ─── 招聘页面常见 URL 模式 ──────────────────────
RECRUIT_PATTERNS = [
    "/rczp/",
    "/rczp/list.htm",
    "/xxgk/zzjg/rsc/zpxx.htm",
    "/zpxx/",
    "/zhaopin/",
    "/info/1057/",  # 常见栏目ID
    "/rczp/gg/",
    "/rczp/bsh/",
]

RECRUIT_SUBDOMAINS = [
    "hr.",
    "rsc.",
    "rczp.",
]


# ─── 速率控制 ────────────────────────────────────
def _rate_limit():
    global _last_req
    elapsed = time.time() - _last_req
    delay = random.uniform(*REQUEST_DELAY)
    if elapsed < delay:
        time.sleep(delay - elapsed)
    _last_req = time.time()


def _fetch(url, timeout=15):
    """GET 请求 + 限速。返回 HTML 文本或 None。"""
    _rate_limit()
    try:
        r = requests.get(url, timeout=timeout, headers=HEADERS, verify=False)
        r.encoding = "utf-8"
        if r.status_code == 200:
            return r.text
        return None
    except requests.exceptions.SSLError:
        # 降级尝试 http
        if url.startswith("https://"):
            try:
                http_url = "http://" + url[8:]
                r = requests.get(http_url, timeout=timeout, headers=HEADERS)
                r.encoding = "utf-8"
                if r.status_code == 200:
                    return r.text
            except Exception:
                pass
        return None
    except Exception:
        return None


def _soup(html):
    return BeautifulSoup(html, "lxml") if html else None


# ─── URL 探测 ────────────────────────────────────
def _try_urls(domain, patterns):
    """在 domain 上依次尝试 paths，返回 (html, url)。"""
    if not domain.startswith("http"):
        domain = "https://" + domain
    for path in patterns:
        url = domain.rstrip("/") + path
        html = _fetch(url)
        if html:
            return html, url
    return None, None


def _try_subdomains(domain, sub_prefixes, path=""):
    """尝试子域名，如 teacher.xxx.edu.cn/szdw/"""
    domain_clean = domain.replace("https://", "").replace("http://", "").replace("www.", "")
    for prefix in sub_prefixes:
        url = f"https://{prefix}{domain_clean}{path}"
        html = _fetch(url)
        if html:
            return html, url
    return None, None


# ─── 教师数据解析 ────────────────────────────────
def _parse_professors_from_table(soup, base_url):
    """从表格中解析教师信息。"""
    profs = []
    for table in soup.find_all("table"):
        rows = table.find_all("tr")
        for row in rows:
            cells = row.find_all(["td", "th"])
            text_cells = [c.get_text(strip=True) for c in cells]
            if len(text_cells) < 2:
                continue
            # 跳过表头行
            header_kw = ["姓名", "职称", "研究方向", "名称", "部门", "院系"]
            if any(k in text_cells[0] for k in header_kw):
                continue

            name = text_cells[0]
            # 姓名一般 2-4 个字
            if not (2 <= len(name) <= 6):
                continue
            if not re.match(r'^[一-鿿·]+$', name):
                continue

            prof = {"name": name, "title": "", "research": "", "department": ""}
            # 尝试判断各列含义
            for i, cell in enumerate(cells):
                text = cell.get_text(strip=True)
                link = cell.find("a")
                personal_page = urljoin(base_url, link["href"]) if link and link.get("href") else ""

                if i == 0:
                    prof["personal_page"] = personal_page
                elif i == 1:
                    prof["title"] = _clean_title(text)
                elif i >= 2:
                    # 第3列往后：可能是研究方向或部门
                    if any(kw in text for kw in ["教授", "研究员", "讲师", "导师", "院士", "工程师"]):
                        prof["title"] = prof["title"] or _clean_title(text)
                    elif any(kw in text for kw in ["学院", "系", "所", "中心", "研究院"]):
                        prof["department"] = text[:50]
                    else:
                        prof["research"] = (prof["research"] + " " + text)[:200]

            if prof["name"]:
                profs.append(prof)
    return profs


def _parse_professors_from_cards(soup, base_url):
    """从卡片式布局中解析教师信息。"""
    profs = []
    # 尝试多种卡片选择器
    for selector in [
        ".teacher-card", ".teacher_item", ".faculty-card",
        ".teacher-list li", ".teacher_box li", ".szdw-list li",
        ".js-list li", ".team-list li", "ul.list li",
        ".teacher-item", ".teacher_info", ".person-card",
        ".js_box li", ".teacher_list li",
    ]:
        items = soup.select(selector)
        if len(items) > 2:
            for item in items:
                name_el = item.select_one("a, h3, h4, .name, strong, .title")
                if not name_el:
                    continue
                name = name_el.get_text(strip=True)
                if not (2 <= len(name) <= 6):
                    continue
                if not re.match(r'^[一-鿿·]+$', name):
                    continue

                link = name_el if name_el.name == "a" else name_el.find("a")
                personal_page = urljoin(base_url, link["href"]) if link and link.get("href") else ""

                title_el = item.select_one(".position, .zhicheng, .pos, .rank, .title-level")
                title = _clean_title(title_el.get_text(strip=True)) if title_el else ""

                dept_el = item.select_one(".dept, .department, .college, .xueyuan")
                dept = dept_el.get_text(strip=True)[:50] if dept_el else ""

                research_el = item.select_one(".research, .direction, .yjfx, .field, .tags")
                research = research_el.get_text(strip=True)[:200] if research_el else ""

                profs.append({
                    "name": name,
                    "title": title,
                    "research": research,
                    "department": dept,
                    "personal_page": personal_page,
                })
            if profs:
                break
    return profs


def _parse_professors_from_links(soup, base_url):
    """从链接列表中解析教师信息（每个教师一个链接）。"""
    profs = []
    seen_names = set()

    for a in soup.find_all("a", href=True):
        text = a.get_text(strip=True)
        href = a["href"]
        # 过滤导航链接
        if any(kw in text for kw in ["首页", "返回", "更多", "全部", "上一页", "下一页", "登录", "注册"]):
            continue

        # 跳过黑名单
        if text in _NAME_BLACKLIST or text.strip() in _NAME_BLACKLIST:
            continue

        # 尝试从链接文本中解析 "姓名+职称+院系" 格式
        parsed = _parse_faculty_link_text(text)
        if parsed:
            if parsed["name"] in seen_names:
                continue
            seen_names.add(parsed["name"])
            full_url = urljoin(base_url, href)
            profs.append({
                "name": parsed["name"],
                "title": parsed["title"],
                "department": parsed["department"],
                "research": "",
                "personal_page": full_url if "/zh_CN/" in href or "/index" in href else "",
            })
            continue

        # 纯姓名链接（2-6字中文，不含职称关键词）
        if re.match(r'^[一-鿿·]{2,6}$', text):
            if text in seen_names:
                continue
            if text in _NAME_BLACKLIST:
                continue
            # 跳过姓名中包含职称关键词的文本（如"邹应萍教授"应由 _parse_faculty_link_text 处理）
            if any(tk in text for tk in ["教授", "研究员", "工程师", "讲师", "导师"]):
                continue
            if any(kw in href for kw in ["list", "index", "main", "home", "page", "login"]):
                continue
            seen_names.add(text)
            full_url = urljoin(base_url, href)
            profs.append({
                "name": text, "title": "", "research": "",
                "department": "", "personal_page": full_url,
            })

    return profs


def _parse_professors_from_sections(soup, base_url):
    """解析按院系分组的师资页面。"""
    profs = []
    current_dept = ""

    for el in soup.find_all(["h2", "h3", "h4", "div", "section"]):
        text = el.get_text(strip=True)
        # 检测院系标题
        if any(kw in text for kw in ["学院", "系", "研究院", "所", "中心"]) and len(text) < 30:
            # 检查是否是标题元素
            if el.name in ["h2", "h3", "h4"] or el.get("class"):
                current_dept = text[:50]
                continue

        # 在院系区块内找教师名
        if current_dept:
            names = el.find_all("a")
            for a in names:
                t = a.get_text(strip=True)
                if re.match(r'^[一-鿿·]{2,6}$', t):
                    href = a.get("href", "")
                    full_url = urljoin(base_url, href) if href else ""
                    profs.append({
                        "name": t,
                        "title": "",
                        "research": "",
                        "department": current_dept,
                        "personal_page": full_url,
                    })

    return profs


def _parse_professor_detail(html, base_url, base_prof):
    """从教师个人页面提取详细信息（支持教师个人主页系统 template）。"""
    s = _soup(html)
    if not s:
        return base_prof

    text = s.get_text()
    title = base_prof.get("title", "")
    research = ""
    email = ""
    is_doctor = 0
    is_master = 0
    profile = {}  # 结构化档案

    # ── 方法1: 解析教师个人主页系统的 div.teacherjj（结构化元数据）──
    teacherjj = s.find("div", class_="teacherjj")
    if teacherjj:
        jj_text = teacherjj.get_text()
        # 职称：在姓名后面找职称词
        for kw in ["教授", "副教授", "讲师", "研究员", "副研究员", "助理教授", "助教", "工程师", "高级工程师"]:
            if kw in jj_text[:100]:
                title = _clean_title(kw)
                break
        # 博导/硕导
        if re.search(r'博士生导师|博导', jj_text): is_doctor = 1
        if re.search(r'硕士生导师|硕导', jj_text): is_master = 1
        # 邮箱
        em = re.search(r'[\w.+-]+@[\w-]+\.[\w.-]+', jj_text)
        if em: email = em.group(0)
        # 所在单位
        dept_match = re.search(r'所在单位[：:\s]*([^\n]{2,30})', jj_text)
        if dept_match:
            profile["department"] = dept_match.group(1).strip()
        # 职务
        pos_match = re.search(r'职务[：:\s]*([^\n]{2,50})', jj_text)
        if pos_match: profile["position"] = pos_match.group(1).strip()
        # 学历/学位
        edu_match = re.search(r'学历[：:\s]*([^\n]{2,20})', jj_text)
        if edu_match: profile["education"] = edu_match.group(1).strip()
        deg_match = re.search(r'学位[：:\s]*([^\n]{2,20})', jj_text)
        if deg_match: profile["degree"] = deg_match.group(1).strip()
        # 毕业院校
        grad_match = re.search(r'毕业院校[：:\s]*([^\n]{2,30})', jj_text)
        if grad_match: profile["graduate_school"] = grad_match.group(1).strip()
        # 学科
        subj_match = re.search(r'学科[：:\s]*([^\n]{2,30})', jj_text)
        if subj_match: profile["discipline"] = subj_match.group(1).strip()
        # 办公地点
        office_match = re.search(r'办公地点[：:\s]*([^\n]{2,50})', jj_text)
        if office_match: profile["office"] = office_match.group(1).strip()
        # 入职时间
        join_match = re.search(r'入职时间[：:\s]*([^\n]{10,20})', jj_text)
        if join_match: profile["join_date"] = join_match.group(1).strip()
        # 性别
        gender_match = re.search(r'性别[：:\s]*([男女])', jj_text)
        if gender_match: profile["gender"] = gender_match.group(1)

    # ── 方法2: 按章节标题提取（通用）──
    # 找到所有h2/h3作为章节标题，提取后续内容
    sections = {}
    current_section = None
    current_text = []
    for el in s.find_all(["h1", "h2", "h3", "h4", "p", "div"]):
        tag = el.name
        el_text = el.get_text(strip=True)
        if tag in ("h1", "h2", "h3", "h4") and 2 <= len(el_text) <= 30:
            if current_section and current_text:
                sections[current_section] = "\n".join(current_text)
            current_section = el_text
            current_text = []
        elif current_section and tag == "p":
            current_text.append(el_text)
        elif current_section and tag == "div" and not el.find(["h1", "h2", "h3", "h4"]):
            # div without sub-headings - could be section content
            if len(el_text) > 30:
                current_text.append(el_text)
    if current_section and current_text:
        sections[current_section] = "\n".join(current_text)

    # 提取关键章节
    section_names = {"个人简介": "bio", "教育经历": "education", "工作经历": "experience",
                     "研究方向": "research", "研究领域": "research",
                     "其他联系方式": "contact", "团队成员": "team",
                     "社会兼职": "social_activities", "学术成果": "publications",
                     "科研项目": "projects", "获奖信息": "awards",
                     "专利成果": "patents", "著作成果": "books",
                     "教学成果": "teaching", "论文成果": "papers",
                     "招生信息": "recruitment"}

    for sec_title, sec_key in section_names.items():
        for h_text, content in sections.items():
            if sec_title in h_text:
                profile[sec_key] = content[:2000]
                if sec_key == "research" and not research:
                    research = content[:200]

    # 如果方法1没找到title，从页面标题或h1找
    if not title:
        h1 = s.find("h1")
        if h1:
            h1t = h1.get_text(strip=True)
            for kw in ["教授", "副教授", "讲师", "研究员", "副研究员", "工程师"]:
                if kw in h1t:
                    title = _clean_title(kw)
                    break

    base_prof["title"] = base_prof["title"] or title
    base_prof["research"] = base_prof["research"] or research
    base_prof["email"] = base_prof.get("email", "") or email
    base_prof["is_doctoral_supervisor"] = base_prof.get("is_doctoral_supervisor", 0) or is_doctor
    base_prof["is_master_supervisor"] = base_prof.get("is_master_supervisor", 0) or is_master
    base_prof["profile_json"] = profile
    return base_prof


def _clean_title(t):
    """清理职称文本。"""
    t = re.sub(r'\s+', '', t)
    for kw in ["教授", "副教授", "讲师", "研究员", "副研究员", "助理研究员",
               "博士生导师", "硕士生导师", "博导", "硕导", "工程师", "高级工程师",
               "教授级高工", "院士", "长江学者", "杰青", "优青", "千人计划",
               "青年千人", "特聘教授", "讲座教授", "荣誉教授", "客座教授",
               "助理教授", "助教", "实验师", "高级实验师"]:
        if kw in t:
            return kw
    return t[:30]


def _parse_faculty_link_text(text):
    """解析教师个人主页系统的链接文本，格式: 姓名职称院系。"""
    # 职称关键词列表（按长度降序，优先匹配长词）
    titles = sorted([
        "特聘教授", "讲座教授", "荣誉教授", "客座教授", "助理教授",
        "副教授", "教授",
        "副研究员", "研究员",
        "博士生导师", "硕士生导师", "博导", "硕导",
        "高级工程师", "工程师",
        "教授级高工", "高级实验师", "实验师",
        "讲师", "助教", "助理研究员",
        "长江学者", "杰出青年", "优青",
    ], key=len, reverse=True)

    dept_kw = ["学院", "系", "研究院", "研究所", "中心", "实验室", "教研室"]

    for title_kw in titles:
        idx = text.find(title_kw)
        if idx <= 0:
            continue
        name = text[:idx]
        if not (2 <= len(name) <= 6):
            continue
        if not re.match(r'^[一-鿿·]+$', name):
            continue

        after_title = text[idx + len(title_kw):]
        dept = ""
        for dk in dept_kw:
            didx = after_title.find(dk)
            if didx >= 0:
                dept = after_title[:didx + len(dk)]
                break

        return {"name": name, "title": title_kw, "department": dept}

    return None


def _parse_recruitment(soup, url):
    """解析招聘页面，提取招聘信息条目。"""
    jobs = []
    # 尝试表格
    for table in soup.find_all("table"):
        rows = table.find_all("tr")
        for row in rows[1:]:  # 跳过表头
            cells = row.find_all(["td", "th"])
            if len(cells) >= 2:
                texts = [c.get_text(strip=True) for c in cells]
                link = cells[0].find("a")
                job_url = urljoin(url, link["href"]) if link and link.get("href") else url
                job_title = texts[0]
                if len(job_title) >= 4 and not any(k in job_title for k in ["首页", "更多", "页码"]):
                    jobs.append({
                        "title": job_title[:200],
                        "department": texts[1] if len(texts) > 1 else "",
                        "date": texts[-1] if len(texts) > 2 else "",
                        "url": job_url,
                    })

    # 尝试列表
    if not jobs:
        for selector in ["ul.list li a", ".news-list li a", ".article-list li a",
                         "ul li a[href*='zhaopin']", "ul li a[href*='rc']"]:
            for a in soup.select(selector):
                text = a.get_text(strip=True)
                href = a.get("href", "")
                if len(text) >= 6 and any(kw in text for kw in ["招聘", "引进", "诚聘", "招贤"]):
                    jobs.append({
                        "title": text[:200],
                        "department": "",
                        "date": "",
                        "url": urljoin(url, href),
                    })
            if jobs:
                break

    return jobs


# ─── 主逻辑 ────────────────────────────────────────

def find_department(session, uni_id, dept_name):
    """按名称在当前大学的院系中查找匹配。"""
    if not dept_name:
        return None
    # 精确匹配
    dept = session.query(Department).filter_by(university_id=uni_id, name=dept_name).first()
    if dept:
        return dept.id
    # 部分匹配
    depts = session.query(Department.id, Department.name).filter_by(university_id=uni_id).all()
    for d_id, d_name in depts:
        if dept_name[:4] in d_name or d_name[:4] in dept_name:
            return d_id
    return None


def _find_teacher_index(soup, base_url):
    """在师资门户页面中找'教师索引'链接，返回完整URL。"""
    keywords = ["教师索引", "教师名录", "师资队伍", "教师列表", "jsjs", "jscx", "teacher"]
    for a in soup.find_all("a", href=True):
        text = a.get_text(strip=True)
        href = a["href"]
        if any(kw in text for kw in ["教师索引", "教师名录", "师资队伍", "教师列表", "全部教师", "教师查询"]):
            return urljoin(base_url, href)
        if any(kw in href.lower() for kw in ["jsjs", "jscx", "teacherlist", "teacher_list", "xylb"]):
            return urljoin(base_url, href)
    return None


# 非教师名称黑名单（导航链接常见文本）
_NAME_BLACKLIST = set([
    "主站", "登录", "注册", "帮助", "网站首页", "首页", "English", "English",
    "返回", "更多", "全部", "上一页", "下一页", "搜索", "查询",
    "机构主页", "团队主页", "科研团队", "教学团队", "自建团队",
    "使用帮助", "院部索引", "学科索引", "教师检索", "团队检索",
    "杰出人才", "单位列表", "教师索引", "按姓名", "按学院",
    "手机版", "设为首页", "加入收藏", "联系我们", "网站地图",
    "教师登录", "学院列表", "学科列表", "教研信息",
])


def crawl_university_faculty(uni_id, uni_name, domain, force=False):
    """爬取单个高校的师资和招聘信息。"""
    session = get_session()

    # 查近期日志
    if not force:
        recent = session.query(CrawlLog).filter_by(
            university_id=uni_id, crawler_name="professor", status="success"
        ).order_by(CrawlLog.started_at.desc()).first()
        if recent and recent.started_at:
            days_since = (datetime.now() - recent.started_at).days
            if days_since < 30:
                session.close()
                return None

    # 创建日志
    log = CrawlLog(
        university_id=uni_id, crawler_name="professor",
        started_at=datetime.now(), status="running",
    )
    session.add(log)
    session.commit()
    log_id = log.id

    try:
        # 清理旧教师数据
        existing_profs = session.query(Professor).filter(Professor.department_id.in_(
            session.query(Department.id).filter_by(university_id=uni_id)
        )).all()
        for p in existing_profs:
            session.delete(p)
        # 清理旧招聘数据
        session.query(FacultyRecruitment).filter_by(university_id=uni_id).delete()
        session.commit()

        # ── 1. 找师资页面 ──
        all_profs = []
        fac_html, fac_url = _try_urls(domain, FACULTY_PATTERNS)
        if not fac_html:
            # 尝试子域名 + 多种路径
            for sd_pattern in FACULTY_SUBDOMAINS:
                for sd_path in ["", "/szdw/", "/szdw/list.htm", "/szll/", "/"]:
                    html, url = _try_subdomains(domain, [sd_pattern], sd_path)
                    if html:
                        fac_html, fac_url = html, url
                        break
                if fac_html:
                    break

        if fac_html and fac_url:
            soup = _soup(fac_html)
            # 合并所有解析器的结果（不级联，各取所长）
            all_candidates = []
            all_candidates += _parse_professors_from_links(soup, fac_url)  # 最优先：链接文本解析
            all_candidates += _parse_professors_from_table(soup, fac_url)
            all_candidates += _parse_professors_from_cards(soup, fac_url)
            all_candidates += _parse_professors_from_sections(soup, fac_url)

            # 去重（按姓名+个人主页）
            seen = set()
            profs = []
            for p in all_candidates:
                key = (p["name"], p.get("personal_page", ""))
                if key not in seen:
                    seen.add(key)
                    profs.append(p)

            # 如果首页没找到教师，尝试找"教师索引"链接并跟进
            if not profs:
                teacher_index_url = _find_teacher_index(soup, fac_url)
                if teacher_index_url:
                    print(f"    [导航] 发现教师索引链接: {teacher_index_url[:60]}")
                    idx_html = _fetch(teacher_index_url)
                    if idx_html:
                        idx_soup = _soup(idx_html)
                        profs = _parse_professors_from_table(idx_soup, teacher_index_url)
                        if not profs:
                            profs = _parse_professors_from_cards(idx_soup, teacher_index_url)
                        if not profs:
                            profs = _parse_professors_from_links(idx_soup, teacher_index_url)

            # 如果有个人页面链接，尝试获取详细信息
            if profs:
                print(f"    [教师] 找到 {len(profs)} 位, 尝试获取详细信息...")
                for i, prof in enumerate(profs):
                    if prof.get("personal_page") and not prof.get("email"):
                        detail_html = _fetch(prof["personal_page"])
                        if detail_html:
                            profs[i] = _parse_professor_detail(detail_html, prof["personal_page"], prof)
                        time.sleep(random.uniform(1, 3))
                    # 批量进度
                    if (i + 1) % 20 == 0:
                        print(f"      ...已处理 {i+1}/{len(profs)} 位")
                all_profs = profs

        # ── 2. 找招聘页面 ──
        recruitments = []
        rec_html, rec_url = _try_urls(domain, RECRUIT_PATTERNS)
        if not rec_html:
            rec_html, rec_url = _try_subdomains(domain, RECRUIT_SUBDOMAINS)
        if rec_html and rec_url:
            soup = _soup(rec_html)
            recruitments = _parse_recruitment(soup, rec_url)
            if recruitments:
                print(f"    [招聘] 找到 {len(recruitments)} 条")

        # ── 3. 入库 ──
        # 先获取当前大学的院系列表
        dept_list = session.query(Department.id, Department.name).filter_by(university_id=uni_id).all()
        dept_map = {d.name: d.id for d in dept_list}

        prof_saved = 0
        for prof in all_profs:
            # 找院系
            dept_id = None
            if prof.get("department"):
                dept_id = find_department(session, uni_id, prof["department"])
                if not dept_id and dept_map:
                    # 尝试关键词匹配
                    for d_name, d_id in dept_map.items():
                        kw = prof["department"][:4]
                        if kw and (kw in d_name or d_name[:4] in kw):
                            dept_id = d_id
                            break

            # 查重
            existing = session.query(Professor).filter_by(
                department_id=dept_id, name=prof["name"]
            ).first()
            if existing:
                continue

            obj = Professor(
                department_id=dept_id,
                name=prof["name"],
                title=prof.get("title", "")[:50] or None,
                is_doctoral_supervisor=prof.get("is_doctoral_supervisor", 0),
                is_master_supervisor=prof.get("is_master_supervisor", 0),
                research_directions=prof.get("research", "")[:500] or None,
                email=prof.get("email", "") or None,
                personal_page=prof.get("personal_page", "") or None,
                profile_json=prof.get("profile_json") or None,
            )
            session.add(obj)
            prof_saved += 1

        # 入库招聘
        rec_saved = 0
        for job in recruitments:
            obj = FacultyRecruitment(
                university_id=uni_id,
                title=job["title"],
                department=job.get("department", "")[:100] or None,
                position=None,
                requirements=None,
                published_at=job.get("date", "")[:50] or None,
                url=job.get("url", ""),
            )
            session.add(obj)
            rec_saved += 1

        session.commit()

        # 更新日志
        l = session.query(CrawlLog).get(log_id)
        l.status = "success"
        l.finished_at = datetime.now()
        l.profs_count = prof_saved
        session.commit()

        print(f"    [OK] {prof_saved} 位教师, {rec_saved} 条招聘")
        session.close()
        return {"professors": prof_saved, "recruitments": rec_saved, "total_found": len(all_profs)}

    except Exception as e:
        l = session.query(CrawlLog).get(log_id)
        l.status = "failed"
        l.finished_at = datetime.now()
        l.error_message = str(e)
        session.commit()
        session.close()
        print(f"    [ERROR] {e}")
        return None


def _log_result(crawler, status, detail=""):
    path = os.path.join(CRAWL_LOG_DIR, "professor_crawl.jsonl")
    entry = {"time": datetime.now().isoformat(), "crawler": crawler, "status": status, "detail": detail}
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


# ─── CLI 入口 ─────────────────────────────────────

def main():
    args = sys.argv[1:]
    force = "--force" in args
    name = None
    batch = None

    for a in args:
        if a.startswith("--name="):
            name = a.split("=", 1)[1]
        elif a.startswith("--batch="):
            batch = int(a.split("=", 1)[1])

    session = get_session()

    if name:
        uni = session.query(University).filter_by(name=name).first()
        if not uni:
            print(f"未找到: {name}")
            session.close()
            return
        unis = [(uni.id, uni.name, uni.website)]
    else:
        query = session.query(University).order_by(University.level_985.desc(), University.name)
        unis = [(u.id, u.name, u.website) for u in query.all() if u.website]
        if batch:
            unis = unis[:batch]

    session.close()

    print(f"{'='*60}")
    print(f"教师信息爬虫 — {'强制' if force else '增量'} 模式")
    print(f"目标: {len(unis)} 所高校")
    print(f"{'='*60}")

    total_profs = 0
    total_recs = 0
    ok_count = 0
    empty_count = 0

    for i, (uid, uname, domain) in enumerate(unis, 1):
        print(f"\n[{i}/{len(unis)}] {uname} ({domain})")
        domain = domain.replace("http://", "").replace("https://", "").strip("/")
        if not domain.startswith("www."):
            domain = "www." + domain

        result = crawl_university_faculty(uid, uname, domain, force=force)
        if result:
            total_profs += result["professors"]
            total_recs += result["recruitments"]
            ok_count += 1
            if result["professors"] == 0:
                empty_count += 1
        else:
            empty_count += 1

        # 校间间隔
        if i < len(unis):
            time.sleep(random.uniform(2, 4))

        sys.stdout.flush()

    print(f"\n{'='*60}")
    print(f"完成! {ok_count}/{len(unis)} 所抓到数据")
    print(f"总计: {total_profs} 位教师, {total_recs} 条招聘")
    print(f"无数据: {empty_count} 所")
    print(f"{'='*60}")
    _log_result("调度器", "DONE", f"{total_profs}profs/{total_recs}recs from {ok_count}unis")


def show_log(lines=30):
    path = os.path.join(CRAWL_LOG_DIR, "professor_crawl.jsonl")
    if not os.path.exists(path):
        print("暂无日志")
        return
    with open(path, "r", encoding="utf-8") as f:
        entries = [json.loads(line) for line in f if line.strip()]

    print(f"\n最近 {min(lines, len(entries))} 条:")
    for entry in entries[-lines:]:
        t = entry["time"][:19]
        c = entry["crawler"][:20]
        s = entry["status"][:8]
        d = entry["detail"][:60]
        print(f"  {t}  {c:<20} {s:<8} {d}")

    ok = sum(1 for e in entries if e["status"] == "OK")
    fail = sum(1 for e in entries if e["status"] in ("FAIL", "TIMEOUT", "ERROR"))
    print(f"\n总计 {len(entries)} 次, 成功 {ok}, 未找到 {sum(1 for e in entries if e['status']=='EMPTY')}, 失败 {fail}")


def count_stats():
    """统计当前数据库中的教师/招聘数据。"""
    session = get_session()
    profs = session.query(Professor).count()
    profs_with_title = session.query(Professor).filter(Professor.title != None, Professor.title != "").count()
    profs_with_dept = session.query(Professor).filter(Professor.department_id != None).count()
    unis_with_profs = session.query(Professor.department_id).distinct().count()
    recs = session.query(FacultyRecruitment).count()
    unis_with_recs = session.query(FacultyRecruitment.university_id).distinct().count()
    session.close()

    print(f"\n=== 教师数据统计 ===")
    print(f"教师总数: {profs}")
    print(f"有职称: {profs_with_title}")
    print(f"有院系归属: {profs_with_dept}")
    print(f"覆盖院系: {unis_with_profs}")
    print(f"\n招聘信息: {recs} 条 ({unis_with_recs} 所高校)")


if __name__ == "__main__":
    if "--log" in sys.argv:
        show_log()
    elif "--stats" in sys.argv:
        count_stats()
    else:
        main()
