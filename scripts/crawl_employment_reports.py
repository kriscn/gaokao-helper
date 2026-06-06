"""就业质量报告下载器 v7 — 就业链接优先 BFS + 三级 PDF 匹配。

v6 的问题：30 页限制内常被导航页耗尽，没访问到就业报告页。
v7 策略：
  1. 就业相关链接插队（高优先级 BFS）
  2. 三级 PDF 匹配：链接文本 → 父容器 → 文章页全局
  3. 多入口：主页 + xxgk + career + job 子域名
  4. 放宽域名限制：允许 91job/job.*.edu.cn

用法:
  .venv/Scripts/python scripts/crawl_employment_reports.py --batch=5
  .venv/Scripts/python scripts/crawl_employment_reports.py --list
  .venv/Scripts/python scripts/crawl_employment_reports.py --log
  .venv/Scripts/python scripts/crawl_employment_reports.py --verify
"""
import sys, os, json, re, time, random
from datetime import datetime
from urllib.parse import urljoin

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:
    print("请先安装 requests, beautifulsoup4: pip install requests beautifulsoup4")
    sys.exit(1)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORT_DIR = os.path.join(ROOT, "data", "employment_reports")
LOG_DIR = os.path.join(ROOT, "data", "crawl_logs")
META_FILE = os.path.join(REPORT_DIR, "metadata.json")
os.makedirs(REPORT_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"

# 链接文本精确匹配 —— PDF 链接文本必须含其一
LINK_TARGETS = [
    "就业质量年度报告",
    "毕业生就业质量",
    "就业质量报告",
    "就业质量",
]

# 多入口子域名试探
ENTRY_SUBDOMAINS = [
    "",        # 主站
    "xxgk",    # 信息公开
    "gk",      # 公开
    "zsjy",    # 招生就业
    "career",  # 就业指导
    "jy",      # 就业
    "scc",     # 学生职业发展中心
    "job",     # 就业信息网
]

# 可接受的外部就业平台域名（不限制 domain）
ALLOWED_EXTERNAL_DOMAINS = [
    "91job.org.cn",
    "ncss.cn",       # 教育部大学生就业网
    "chsi.com.cn",   # 学信网
]

SKIP_EXT = ('.jpg', '.jpeg', '.png', '.gif', '.css', '.js', '.svg', '.ico', '.woff', '.ttf', '.eot', '.mp4', '.avi', '.zip', '.rar')

# 文章页 URL 特征
ARTICLE_PATTERNS = ['/page.htm', '/info/', '/article/', '/content/', '/archives/', '/show/']


def _log(st, dt=""):
    p = os.path.join(LOG_DIR, "employment_crawl.jsonl")
    e = {"time": datetime.now().isoformat(), "crawler": "就业报告", "status": st, "detail": dt[:200]}
    with open(p, "a", encoding="utf-8") as f:
        f.write(json.dumps(e, ensure_ascii=False) + "\n")
    print(f"  [{st}] {dt}")


def _sfn(s):
    return re.sub(r'[\\/:*?"<>|]', '_', s).strip('._')


def load_meta():
    if os.path.exists(META_FILE):
        with open(META_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_meta(m):
    with open(META_FILE, "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=2)


def fetch(url, timeout=12):
    try:
        r = requests.get(url, headers={"User-Agent": UA}, timeout=timeout)
        r.encoding = "utf-8"
        return r if r.status_code == 200 else None
    except Exception:
        return None


def get_soup(url):
    """Fetch URL and return BeautifulSoup object."""
    r = fetch(url)
    if not r:
        return None
    return BeautifulSoup(r.text, 'html.parser')


def _is_allowed(url, domain):
    """检查 URL 是否在允许的域名范围内（本校域或已知外部就业平台）。"""
    if domain in url:
        return True
    # job.*.edu.cn
    if '.edu.cn' in url and '://job.' in url:
        return True
    for ext_domain in ALLOWED_EXTERNAL_DOMAINS:
        if ext_domain in url:
            return True
    return False


def find_employment_links(soup, base_url, domain):
    """找链接文本含"就业质量年度报告"等关键词的链接（包括 PDF 和 中间页）。"""
    results = []
    seen = set()
    for a in soup.find_all('a', href=True):
        text = a.get_text(strip=True)
        if not text:
            continue
        if not any(kw in text for kw in LINK_TARGETS):
            continue
        href = a['href']
        full = urljoin(base_url, href)
        if not _is_allowed(full, domain):
            continue
        if full.lower().endswith(SKIP_EXT):
            continue
        if full in seen:
            continue
        seen.add(full)
        results.append((text, full))
    return results


def extract_pdf_links(soup, base_url, domain):
    """从页面提取 PDF/Excel 链接。

    三级匹配策略：
      1. 链接文本含就业关键词 → 必收
      2. 链接在含"就业质量"的容器内（父级/祖父级）→ 收
      3. 当前是文章页(page.htm)，且页面标题含就业关键词 → 页面内所有 PDF 都收
    """
    results = []
    seen = set()
    is_article = any(p in base_url for p in ARTICLE_PATTERNS)
    page_has_employment_keyword = False

    for a in soup.find_all('a', href=True):
        href = a['href'].strip()
        hl = href.lower()
        if not (hl.endswith('.pdf') or hl.endswith('.xlsx') or hl.endswith('.xls')):
            continue
        full = urljoin(base_url, href)
        if not _is_allowed(full, domain):
            continue
        if full in seen:
            continue
        seen.add(full)

        text = a.get_text(strip=True)

        # 策略 1: 链接文本含关键词
        if any(kw in text for kw in LINK_TARGETS):
            results.append(full)
            continue

        # 策略 2: 父容器含"就业质量"
        parent = a.parent
        container_text = ""
        for _ in range(3):  # 查三代
            if parent:
                container_text = parent.get_text(strip=True)
                if '就业质量' in container_text:
                    results.append(full)
                    break
                parent = parent.parent
        else:
            # 策略 3: 文章页且页面有关键词
            if is_article:
                # 页面级关键词检查（只做一次）
                if not page_has_employment_keyword:
                    page_text = soup.get_text(strip=True)
                    page_has_employment_keyword = any(kw in page_text for kw in LINK_TARGETS)
                if page_has_employment_keyword:
                    results.append(full)

    return results


def try_entry_points(domain):
    """尝试多个子域名入口，返回最先成功的 soup + url。"""
    for sub in ENTRY_SUBDOMAINS:
        if sub:
            url = f"https://{sub}.{domain}"
        else:
            url = f"https://www.{domain}"
        soup = get_soup(url)
        if soup:
            body = soup.find('body')
            if body and len(body.get_text(strip=True)) > 100:
                return soup, url
    return None, None


def crawl_uni(name, website, meta, force=False):
    domain = website.replace("www.", "").strip("/")
    if not domain:
        return {"status": "fail"}

    uni_dir = os.path.join(REPORT_DIR, _sfn(name))
    os.makedirs(uni_dir, exist_ok=True)
    existing = set(os.listdir(uni_dir))

    if not force and name in meta:
        yd = meta[name].get("years_downloaded", [])
        if all(y in yd for y in ["2024", "2025", "2026"]):
            return {"status": "skip"}

    # 试入口（优先 xxgk 等子域名）
    main_url = f"https://www.{domain}"
    main_soup = get_soup(main_url)

    # BFS 队列: (url, is_employment_priority)
    # priority=True 的链接插队到前面
    q = [(main_url, False)]
    visited = set()
    all_reports = set()
    max_pages = 50

    # 先把 xxgk 等子域名加入队列（高优先级）
    for sub in ENTRY_SUBDOMAINS:
        if sub:
            url = f"https://{sub}.{domain}"
            if url not in visited:
                q.insert(0, (url, True))  # 插队

    while q and len(visited) < max_pages:
        url, is_priority = q.pop(0)
        if url in visited:
            continue
        visited.add(url)

        soup = get_soup(url)
        if not soup:
            continue

        # 找 PDF
        pdfs = extract_pdf_links(soup, url, domain)
        all_reports.update(pdfs)

        # 找就业相关中间页 → 高优先级
        emp_links = find_employment_links(soup, url, domain)
        for text, link in emp_links:
            if link in visited or any(l[0] == link for l in q):
                continue
            # 链接文本含 .pdf → 当作 PDF（即使 href 是 download.jsp）
            if link.lower().endswith('.pdf') or '.pdf' in text.lower():
                all_reports.add(link)
            else:
                q.insert(0, (link, True))  # 插队！

        # 通用链接 → 低优先级（只有从非优先页面才大量添加）
        if not is_priority:
            added = 0
            for a in soup.find_all('a', href=True):
                if added >= 20:
                    break
                full = urljoin(url, a['href'])
                if not _is_allowed(full, domain):
                    continue
                if full.lower().endswith(SKIP_EXT):
                    continue
                if full in visited or any(l[0] == full for l in q):
                    continue
                full = full.split('#')[0]
                q.append((full, False))
                added += 1

        time.sleep(random.uniform(0.5, 1.5))

    # 下载报告
    downloaded = []
    # 预计算文件名，确保唯一
    name_counters = {}
    for f_url in sorted(all_reports):
        ext = ".pdf" if (f_url.lower().endswith('.pdf') or 'download.jsp' in f_url) else ".xlsx"
        base = _sfn(name)
        year = None
        for y in ["2026", "2025", "2024", "2023", "2022"]:
            if y in f_url:
                year = y
                break
        y = year if year else "unknown"
        stem = f"{base}_{y}"
        name_counters[stem] = name_counters.get(stem, 0) + 1

    for f_url in sorted(all_reports):
        ext = ".pdf" if (f_url.lower().endswith('.pdf') or 'download.jsp' in f_url) else ".xlsx"
        base = _sfn(name)
        year = None
        for y in ["2026", "2025", "2024", "2023", "2022"]:
            if y in f_url:
                year = y
                break
        y = year if year else "unknown"
        stem = f"{base}_{y}"
        if name_counters[stem] > 1:
            fname = f"{stem}_{name_counters[stem]}{ext}"
            name_counters[stem] -= 1
        else:
            fname = f"{stem}{ext}"

        dest = os.path.join(uni_dir, fname)
        if os.path.exists(dest) and not force:
            continue

        try:
            headers = {"User-Agent": UA}
            # download.jsp 需要 Referer
            if 'download.jsp' in f_url.lower():
                headers["Referer"] = f_url.split('/system/')[0] + '/'
            r = requests.get(f_url, headers=headers, timeout=30, stream=True)
            r.raise_for_status()
            with open(dest, "wb") as f:
                for chunk in r.iter_content(8192):
                    f.write(chunk)
            kb = os.path.getsize(dest) / 1024
            if kb < 10:
                # 小于 10KB 可能是错误页，删掉
                os.remove(dest)
                print(f"    [跳过] {fname} ({kb:.0f} KB, 可能是空文件)")
                continue
            print(f"    [下载] {fname} ({kb:.0f} KB) — {f_url[:80]}")
            downloaded.append({"file": fname, "year": y, "url": f_url, "size_kb": round(kb, 1)})
            _log("OK", f"{name}: {fname} ({kb:.0f}KB)")
        except Exception as e:
            print(f"    [失败] {fname}: {e}")

        time.sleep(random.uniform(0.5, 1.5))

    yd = list(set(d["year"] for d in downloaded if d["year"] != "unknown"))
    st = "done" if downloaded else "fail"

    meta[name] = {
        "domain": domain,
        "crawled_at": datetime.now().isoformat(),
        "status": st,
        "pages_visited": len(visited),
        "reports_found": len(all_reports),
        "reports_downloaded": len(downloaded),
        "years_downloaded": yd,
        "files": downloaded,
    }
    return {"status": st, "files": downloaded}


def show_summary():
    meta = load_meta()
    if not meta:
        print("暂无数据")
        return
    total = sum(len(m.get("files", [])) for m in meta.values())
    done = sum(1 for m in meta.values() if m.get("status") == "done")
    fail = sum(1 for m in meta.values() if m.get("status") == "fail")
    by_year = {}
    for m in meta.values():
        for f in m.get("files", []):
            by_year[f["year"]] = by_year.get(f["year"], 0) + 1
    print(f"已完成: {done}  无结果: {fail}  已处理: {len(meta)}")
    print(f"总文件: {total}")
    if by_year: print(f"按年份: {dict(sorted(by_year.items()))}")


def verify_downloads():
    """验证下载的文件是否真是就业质量报告（抽检 PDF 文本前 200 字）。"""
    from pypdf import PdfReader
    meta = load_meta()
    if not meta:
        print("暂无数据")
        return
    for name, info in meta.items():
        for f in info.get("files", []):
            fp = os.path.join(REPORT_DIR, _sfn(name), f["file"])
            if not os.path.exists(fp) or not fp.endswith('.pdf'):
                continue
            try:
                r = PdfReader(fp)
                text = ""
                for page in r.pages[:3]:
                    text += page.extract_text()[:300]
                has_employment = any(kw in text for kw in ["就业", "毕业", "质量", "报告"])
                status = "OK" if has_employment else "???"
                print(f"  [{status}] {name}/{f['file']}: {text[:120]}")
            except Exception as e:
                print(f"  [ERR] {name}/{f['file']}: {e}")


def main():
    if "--log" in sys.argv:
        p = os.path.join(LOG_DIR, "employment_crawl.jsonl")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                for l in f.readlines()[-30:]:
                    e = json.loads(l)
                    print(f"  {e['time'][:19]} [{e['status']}] {e['detail']}")
        return
    if "--list" in sys.argv:
        show_summary()
        return
    if "--verify" in sys.argv:
        verify_downloads()
        return

    batch = None
    for a in sys.argv:
        if a.startswith("--batch="):
            batch = int(a.split("=")[1])

    from core.models import get_session, University
    s = get_session()
    unis = s.query(University).order_by(University.level_985.desc(), University.name).all()
    s.close()

    meta = load_meta()
    todo = [u for u in unis if u.name not in meta or meta[u.name].get("status") != "done"]
    if batch:
        todo = todo[:batch]

    print(f"就业报告下载器 v7 | 本次: {len(todo)} 所")

    for i, u in enumerate(todo):
        print(f"\n[{i+1}/{len(todo)}] {u.name} ({u.website})")
        r = crawl_uni(u.name, u.website, meta, "--force" in sys.argv)
        if r["status"] == "skip":
            print("    [跳过]")
        if (i + 1) % 5 == 0:
            save_meta(meta)
        time.sleep(random.uniform(1, 2))

    save_meta(meta)
    total = sum(len(m.get("files", [])) for m in meta.values())
    print(f"\n完成! 总计 {total} 个文件")
    if total > 0:
        print("\n运行 --verify 检查文件质量: python scripts/crawl_employment_reports.py --verify")


if __name__ == "__main__":
    main()
