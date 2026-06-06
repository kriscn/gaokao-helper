"""国务院政府工作报告爬虫 — 采集全国两会政府工作报告全文。

每年3月全国两会（全国人大）由总理作政府工作报告，这是最高层级的政策信号。
本爬虫从中国政府网 (www.gov.cn) 采集历年全文。

用法:
  .venv/Scripts/python scripts/crawl_national_gov_report.py              # 增量
  .venv/Scripts/python scripts/crawl_national_gov_report.py --force      # 强制重抓
  .venv/Scripts/python scripts/crawl_national_gov_report.py --log        # 查看日志
  .venv/Scripts/python scripts/crawl_national_gov_report.py --dry-run    # 只检查不抓

输出: data/national_gov_reports.json
"""
import sys, os, json, random, time, re, hashlib
from datetime import datetime
from urllib.robotparser import RobotFileParser
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import requests
except ImportError:
    print("请先安装 requests: pip install requests")
    sys.exit(1)

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
LOG_DIR = os.path.join(DATA_DIR, "crawl_logs")
os.makedirs(LOG_DIR, exist_ok=True)

OUTPUT_FILE = os.path.join(DATA_DIR, "national_gov_reports.json")

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
REQUEST_TIMEOUT = 30
REQUEST_DELAY = (4, 9)

# ─── 国务院政府工作报告 URL 映射 ────────────────────────────
# 来源：中国政府网 (www.gov.cn) / 省级政府网站（新华社授权转载）
# 每年两会（3月）总理作报告，会后发布全文
NATIONAL_REPORT_URLS = {
    2023: "https://baisha.hainan.gov.cn/baisha/ywdt/ttxw/202303/t20230315_3378358.html",
    2024: "https://www.gov.cn/yaowen/liebiao/202403/content_6939153.htm",
    2025: "https://www.gov.cn/yaowen/liebiao/202503/content_7010168.htm",
    2026: "https://mzt.guizhou.gov.cn/xwzx/mzyw/202603/t20260313_89871701.html",
}

# 十五五规划纲要 — 在 main() 结束后单独提示


def _log(status: str, detail: str = ""):
    path = os.path.join(LOG_DIR, "national_gov_crawl.jsonl")
    entry = {
        "time": datetime.now().isoformat(),
        "crawler": "国务院政府工作报告",
        "status": status,
        "detail": detail[:200],
    }
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print(f"  [{status}] {detail}")


def check_robots(url: str) -> bool:
    try:
        parsed = urlparse(url)
        rp = RobotFileParser(f"{parsed.scheme}://{parsed.netloc}/robots.txt")
        rp.read()
        return rp.can_fetch(USER_AGENT, url)
    except Exception:
        return True


def load_existing() -> dict[int, dict]:
    if not os.path.exists(OUTPUT_FILE):
        return {}
    with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
            if isinstance(data, list):
                return {e["year"]: e for e in data}
            return data
        except (json.JSONDecodeError, TypeError):
            return {}


def extract_text(html: str) -> str:
    """从 gov.cn 页面提取正文。"""
    html = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
    html = re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.DOTALL | re.IGNORECASE)
    # gov.cn 用 article/div 包裹正文
    texts = []
    for tag in ('p', 'span', 'div', 'article', 'section'):
        for m in re.finditer(rf'<{tag}[^>]*>(.*?)</{tag}>', html, re.DOTALL | re.IGNORECASE):
            t = re.sub(r'<[^>]+>', '', m.group(1))
            t = t.strip()
            if t and len(t) > 15:
                texts.append(t)
    seen = set()
    unique = []
    for t in texts:
        key = t[:50]
        if key not in seen:
            seen.add(key)
            unique.append(t)
    full = '\n'.join(unique)
    full = re.sub(r'\s*\n\s*', '\n', full).strip()
    return full


def fetch_report(year: int, url: str) -> str | None:
    if not check_robots(url):
        _log("BLOCKED", f"{year}年: robots.txt 禁止抓取 {url}")
        return None
    try:
        r = requests.get(
            url,
            headers={"User-Agent": USER_AGENT},
            timeout=REQUEST_TIMEOUT,
            allow_redirects=True,
        )
        r.raise_for_status()
        html = r.text
        text = extract_text(html)

        if len(text) < 1000:
            _log("SHORT", f"{year}年: 仅 {len(text)} 字符，可能提取失败")
            return None

        _log("OK", f"{year}年: {len(text)} 字符")
        return text
    except requests.exceptions.RequestException as e:
        _log("FAIL", f"{year}年: {e}")
        return None


def main(force: bool = False, dry_run: bool = False):
    title = "国务院政府工作报告爬虫"
    print(f"{'='*55}")
    print(title)
    print(f"{'='*55}")
    if dry_run:
        print("模式: dry-run")
    elif force:
        print("模式: 强制重抓")
    else:
        print("模式: 增量")

    existing = load_existing()
    fetched = 0
    skipped = 0
    failed = 0

    for year in sorted(NATIONAL_REPORT_URLS.keys()):
        url = NATIONAL_REPORT_URLS[year]

        if not force and year in existing and existing[year].get("full_text"):
            print(f"  {year}年: 已有全文，跳过")
            skipped += 1
            continue

        if dry_run:
            allowed = check_robots(url)
            flag = "✓" if allowed else "✗"
            print(f"  {flag} {year}年: {url}")
            continue

        print(f"\n  {year}年 → {url}")
        time.sleep(random.uniform(*REQUEST_DELAY))
        text = fetch_report(year, url)
        if text:
            entry = existing.get(year, {})
            entry.update({
                "title": f"{year}年国务院政府工作报告",
                "year": year,
                "source": "国务院/全国两会",
                "full_text": text,
                "text_length": len(text),
                "url": url,
                "crawled_at": datetime.now().isoformat(),
            })
            existing[year] = entry
            fetched += 1
        else:
            failed += 1

    if not dry_run and (fetched > 0 or force):
        sorted_entries = sorted(
            existing.values(),
            key=lambda x: -(x.get("year", 0))
        )
        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(sorted_entries, f, ensure_ascii=False, indent=2)
        print(f"\n{'='*55}")
        print(f"完成！新增 {fetched}, 跳过 {skipped}, 失败 {failed}")
        print(f"总计: {len(sorted_entries)} 条 → {OUTPUT_FILE}")
    elif dry_run:
        print(f"\ndry-run: {len(NATIONAL_REPORT_URLS)} 条 URL")
        print("移除 --dry-run 后执行实际抓取")


def show_log(lines=15):
    path = os.path.join(LOG_DIR, "national_gov_crawl.jsonl")
    if not os.path.exists(path):
        print("暂无日志")
        return
    with open(path, "r", encoding="utf-8") as f:
        logs = [json.loads(l) for l in f if l.strip()]
    print(f"\n最近 {min(lines, len(logs))} 条:")
    for e in logs[-lines:]:
        t = e["time"][:19]
        s = e["status"].ljust(8)
        print(f"  {t} [{s}] {e['detail'][:70]}")


if __name__ == "__main__":
    if "--log" in sys.argv:
        show_log()
    elif "--dry-run" in sys.argv:
        main(dry_run=True)
    elif "--force" in sys.argv:
        main(force=True)
    else:
        main()
