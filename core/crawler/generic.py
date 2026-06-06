"""通用爬虫 — 试探常见 URL 模式，带限速和反封机制。"""
import re
import time
import random
import ssl
from urllib.parse import urljoin, urlparse
from collections import defaultdict

import requests
import urllib3
from bs4 import BeautifulSoup

from core.robots_util import check_robots

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Custom SSL context that accepts older TLS versions for Chinese edu sites
_old_ssl_ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
_old_ssl_ctx.check_hostname = False
_old_ssl_ctx.verify_mode = ssl.CERT_NONE
_old_ssl_ctx.minimum_version = ssl.TLSVersion.TLSv1


# ─── 反封策略配置 ─────────────────────────────────────────
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Safari/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) Gecko/20100101 Firefox/125.0",
]

# 每个域名限流：上一次请求时间
_last_request = defaultdict(float)

# 最短间隔：同一域名两次请求之间最少等 N 秒
MIN_INTERVAL = (3, 8)  # 随机 3~8 秒

TIMEOUT = 20


def _get_domain(url):
    return urlparse(url).netloc


def _wait(domain):
    """按域名限流等待。"""
    elapsed = time.time() - _last_request.get(domain, 0)
    need = random.uniform(*MIN_INTERVAL)
    if elapsed < need:
        time.sleep(need - elapsed)


def fetch(url):
    """带限速 + robots.txt 合规的 GET 请求，返回 HTML 文本或 None。"""
    if not check_robots(url):
        print("    [robots] BLOCKED by robots.txt: %s" % url[:80])
        return None
    domain = _get_domain(url)
    _wait(domain)

    headers = {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Referer": "https://www.google.com/",
    }

    # Attempts: normal -> no-verify -> old TLS -> http
    last_error = None
    for attempt in range(3):
        try:
            verify = attempt == 0  # only verify on first attempt
            if attempt < 2:
                resp = requests.get(url, headers=headers, timeout=TIMEOUT, verify=verify)
            else:
                # Third attempt: use custom SSL context for older TLS
                resp = requests.get(url, headers=headers, timeout=TIMEOUT, verify=False)
                # Monkey-patch the adapter's ssl_context for this request
                # (requests doesn't easily expose per-request SSL context, so we
                #  use the session-level approach)
            _last_request[domain] = time.time()
            resp.encoding = "utf-8"
            resp.raise_for_status()
            return resp.text
        except Exception as e:
            last_error = e
            err_str = str(e)
            if "SSL" in err_str or "ssl" in err_str or "handshake" in err_str.lower():
                continue  # try next approach
            break  # non-SSL error, no point retrying

    # Try with custom SSL context via adapter
    if url.startswith("https://") and "SSL" in str(last_error or ""):
        try:
            session = requests.Session()
            session.verify = False
            adapter = requests.adapters.HTTPAdapter()
            # Use the old SSL context via urllib3 pool
            from urllib3.poolmanager import PoolManager
            class OldSSLAdapter(requests.adapters.HTTPAdapter):
                def init_poolmanager(self, *args, **kwargs):
                    kwargs['ssl_context'] = _old_ssl_ctx
                    return super().init_poolmanager(*args, **kwargs)
            session.mount('https://', OldSSLAdapter())
            resp = session.get(url, headers=headers, timeout=TIMEOUT)
            _last_request[domain] = time.time()
            resp.encoding = "utf-8"
            if resp.status_code == 200:
                return resp.text
        except Exception:
            pass

    # Try http
    if url.startswith("https://"):
        try:
            http_url = "http://" + url[8:]
            resp = requests.get(http_url, headers=headers, timeout=TIMEOUT, verify=False)
            _last_request[domain] = time.time()
            resp.encoding = "utf-8"
            if resp.status_code == 200:
                return resp.text
        except Exception:
            pass

    print("    [fetch] %s" % last_error)
    return None


def soup(html):
    return BeautifulSoup(html, "lxml")


def try_urls(domain, paths):
    """依次尝试多个路径，返回第一个成功的 (html, url)。"""
    if not domain.startswith("http"):
        domain = "https://" + domain
    for path in paths:
        url = domain.rstrip("/") + "/" + path.lstrip("/")
        html = fetch(url)
        if html:
            return html, url
    return None, None


# ─── 本科招生专业 ─────────────────────────────────────
def crawl_undergrad_majors(domain):
    """尝试从本科招生网抓取专业列表。"""
    patterns = [
        "zs/zszy/list.htm", "zs/zszy/list.html",
        "zs/zszy.htm", "zs/major/list.htm",
        "zs/profession/", "zs/zsjh/list.htm",
        "zs/sszs/list.htm", "zs/zszy/list.html",
        "zs/zsjh/list.html", "zszn/", "zhuanye/",
        "zsjy/zszy/", "zs/zs/",
    ]
    sub_patterns = [p.replace("zs/", "") for p in patterns]

    html, url = try_urls(domain, patterns)
    if not html:
        zs_domain = "zs." + domain.replace("www.", "")
        html, url = try_urls(zs_domain, sub_patterns)

    if not html:
        # try main site with admission paths
        html, url = try_urls(domain, ["zhaosheng/", "bkzs/", "admission/"])

    if not html:
        return []

    s = soup(html)
    majors = []
    for sel in ["ul.major-list li a", ".major-item a", "a[href*='major']",
                 "a[href*='zhuanye']", "table tr td a",
                 "ul.list li a", ".zs-list a"]:
        for a in s.select(sel):
            text = a.get_text(strip=True)
            if text and 2 <= len(text) <= 50:
                majors.append(text)

    # Regex fallback
    if not majors and html:
        skip_kw = ["首页", "通知", "招生", "政策", "信息", "新闻", "公告",
                    "电话", "邮箱", "地址", "链接", "查询", "报名", "下载",
                    "分享", "收藏", "登录", "注册"]
        for m in re.finditer(r'([一-鿿]{2,15}(?:专业|类|试验班|班|方向))', s.get_text()):
            t = m.group(1)
            if any(k in t for k in skip_kw):
                continue
            if len(t) >= 3:
                majors.append(t)

    seen = set()
    return [m for m in majors if not (m in seen or seen.add(m))]


# ─── 学院列表 ─────────────────────────────────────────
def crawl_departments(domain):
    """尝试从官网抓取学院/院系列表。"""
    patterns = [
        "xyzl/list.htm", "xyzl.htm", "szjg/",
        "szjg/list.htm", "jkdh/", "xxgk/zzjg.htm",
        "xxgk/zzjg/", "xysz.htm", "xyzl/list.html",
        "szjg/list.html", "szbmlx/", "szjg1/",
        "zzjg/jgsz/", "jgsz/", "yxsz/",
        "yxsz/list.htm", "yxzl/",
    ]
    html, url = try_urls(domain, patterns)
    if not html:
        html, url = try_urls(domain.replace("www.", ""), patterns)
    if not html:
        # Try directly fetching the main page and looking for links
        html = fetch("https://" + domain)
        if not html:
            html = fetch("https://www." + domain.replace("www.", ""))
        if html:
            url = domain

    if not html:
        return []

    s = soup(html)
    depts = []
    for sel in ["a[href*='xy']", "a[href*='xueyuan']", "a[href*='dept']",
                 "ul.list li a", ".college-list a", ".yl-list a",
                 "div.list a", "ul li a[href*='xy']"]:
        for a in s.select(sel):
            text = a.get_text(strip=True)
            href = a.get("href", "")
            if text and "学院" in text and len(text) < 30:
                full_url = urljoin(url, href) if href else ""
                depts.append({"name": text, "url": full_url})

    # Fallback: regex extraction from page text
    if not depts and html:
        for m in re.finditer(r'([一-鿿]{2,8}(?:学院|书院|系))', soup(html).get_text()):
            t = m.group(1)
            if len(t) >= 3 and "首页" not in t:
                depts.append({"name": t, "url": ""})

    seen = set()
    return [d for d in depts if not (d["name"] in seen or seen.add(d["name"]))]


# ─── 导师/教授信息 ──────────────────────────────────
def crawl_professors(department_url):
    """尝试从学院官网抓取教师列表。"""
    html = fetch(department_url)
    if not html:
        return []

    s = soup(html)
    # 先找师资队伍链接
    for sel in ["a[href*='szdw']", "a[href*='shizi']", "a[href*='teacher']",
                 "a[href*='jiaoshi']", "a[href*='faculty']", "a[href*='dsfc']"]:
        links = s.select(sel)
        if links:
            target = urljoin(department_url, links[0].get("href", ""))
            h = fetch(target)
            if h:
                s = soup(h)
                break

    profs = []
    for sel in ["ul.teacher-list li", ".teacher-item", ".faculty-card",
                 "table tr", ".teacher_box li"]:
        for item in s.select(sel):
            name_el = item.select_one("a, h3, h4, .name, strong")
            if not name_el:
                continue
            name = name_el.get_text(strip=True)
            if not name or len(name) > 10:
                continue
            title = (item.select_one(".title, .zhicheng, .pos") or "").get_text(strip=True) if item.select_one(".title, .zhicheng, .pos") else ""
            direction = (item.select_one(".direction, .research, .yjfx") or "").get_text(strip=True)[:200] if item.select_one(".direction, .research, .yjfx") else ""
            email_el = item.select_one("a[href*='mailto']")
            email = email_el.get("href", "").replace("mailto:", "") if email_el else ""
            profs.append({"name": name, "title": title,
                          "research_directions": direction, "email": email})

    return profs


# ─── 研究生招生专业 ─────────────────────────────────
def crawl_graduate_majors(domain):
    """尝试从研究生招生网抓取招生专业。"""
    patterns = ["zs/zyml/list.htm", "zyml/list.htm", "zsml/"]
    html, url = try_urls(domain, patterns)
    if not html:
        yzb_domain = domain.replace("www.", "yzb.")
        html, url = try_urls(yzb_domain, patterns)
    if not html:
        return []

    s = soup(html)
    majors = []
    for sel in ["table tr td a", "ul.major-list li a", "a[href*='zyml']"]:
        for a in s.select(sel):
            text = a.get_text(strip=True)
            if text and len(text) > 1:
                majors.append(text)
    seen = set()
    return [m for m in majors if not (m in seen or seen.add(m))]


# ─── 智能爬虫（从招生页出发自动寻找学院/专业） ──────────
def smart_crawl(admission_url, max_pages=15):
    """从招生首页出发，自动抓取学院和专业名称。"""
    result = {"depts": [], "majors": []}
    visited = set()
    to_visit = [(admission_url, 10)]

    while to_visit and len(visited) < max_pages:
        to_visit.sort(key=lambda x: -x[1])
        url, _ = to_visit.pop(0)
        if url in visited:
            continue
        visited.add(url)
        html = fetch(url)
        if not html:
            continue
        s = soup(html)

        # 提取学院名
        for m in re.finditer(r'([一-鿿]{2,8}(?:学院|书院|系))', s.get_text()):
            t = m.group(1)
            if len(t) >= 3 and "首页" not in t and t not in result["depts"]:
                result["depts"].append(t)

        # 提取专业名
        skip_kw = ["首页", "通知", "招生", "政策", "信息", "新闻", "公告",
                    "电话", "邮箱", "地址", "链接", "查询", "报名", "下载"]
        for m in re.finditer(r'([一-鿿]{2,15}(?:专业|类|试验班|班|方向))', s.get_text()):
            t = m.group(1)
            if any(k in t for k in skip_kw):
                continue
            if len(t) >= 3 and t not in result["majors"]:
                result["majors"].append(t)

        # 跟链接
        for a in s.select("a[href]"):
            t = a.get_text(strip=True)
            h = a.get("href", "").split("#")[0]
            if not h or h.startswith("javascript"):
                continue
            full = urljoin(url, h)
            if full in visited:
                continue
            score = 0
            for kw in ["学院", "专业", "院系", "major", "dept"]:
                if kw in t.lower() or kw in h.lower():
                    score += 5
            for kw in ["首页", "联系", "about", "help", "login", "map"]:
                if kw in h.lower():
                    score -= 3
            if score > 0:
                to_visit.append((full, score))

    result["depts"] = list(dict.fromkeys(result["depts"]))[:60]
    result["majors"] = list(dict.fromkeys(result["majors"]))[:80]
    return result
