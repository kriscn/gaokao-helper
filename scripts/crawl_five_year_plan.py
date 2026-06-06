"""十五五规划纲要爬虫 — 采集2026-2030年国民经济和社会发展规划纲要。

十五五规划于2026年3月全国人大审议通过，是未来5年最高层级的产业/政策指南。
对高考志愿填报有直接参考价值（产业方向→人才需求→专业选择）。

用法:
  .venv/Scripts/python scripts/crawl_five_year_plan.py              # 下载
  .venv/Scripts/python scripts/crawl_five_year_plan.py --force      # 强制重下
  .venv/Scripts/python scripts/crawl_five_year_plan.py --log        # 查看日志

输出: data/national_five_year_plan.json
"""
import sys, os, json, random, time, re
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

OUTPUT_FILE = os.path.join(DATA_DIR, "national_five_year_plan.json")

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
REQUEST_TIMEOUT = 30

# 十五五规划纲要全文 — 新华社授权各省政府网站转载
PLAN_URL = "https://www.mpgroup.cn/article_7791.html"


def _log(status: str, detail: str = ""):
    path = os.path.join(LOG_DIR, "five_year_plan_crawl.jsonl")
    entry = {"time": datetime.now().isoformat(), "crawler": "十五五规划", "status": status, "detail": detail[:200]}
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


def extract_text(html: str) -> str:
    html = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
    html = re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.DOTALL | re.IGNORECASE)
    texts = []
    for tag in ('p', 'div', 'article', 'section', 'span'):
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


def main(force: bool = False):
    print(f"{'='*55}")
    print("十五五规划纲要爬虫 (2026-2030)")
    print(f"{'='*55}")

    existing = {}
    if os.path.exists(OUTPUT_FILE):
        with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
            try:
                existing = json.load(f)
                if not force and existing.get("full_text"):
                    print(f"已有全文 ({existing.get('text_length',0)} 字符)，跳过")
                    return
            except (json.JSONDecodeError, TypeError):
                existing = {}

    if not check_robots(PLAN_URL):
        _log("BLOCKED", f"robots.txt 禁止抓取 {PLAN_URL}")
        return

    print(f"\n  下载 → {PLAN_URL}")
    try:
        r = requests.get(PLAN_URL, headers={"User-Agent": USER_AGENT}, timeout=REQUEST_TIMEOUT, allow_redirects=True)
        r.raise_for_status()
        text = extract_text(r.text)

        if len(text) < 5000:
            _log("SHORT", f"仅 {len(text)} 字符，可能提取失败")
            return

        _log("OK", f"{len(text)} 字符")
        entry = {
            "title": "中华人民共和国国民经济和社会发展第十五个五年规划纲要",
            "plan": "十五五",
            "period": "2026-2030",
            "approved": "2026年3月12日十四届全国人大四次会议通过",
            "full_text": text,
            "text_length": len(text),
            "url": PLAN_URL,
            "crawled_at": datetime.now().isoformat(),
        }
        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(entry, f, ensure_ascii=False, indent=2)
        print(f"\n完成！→ {OUTPUT_FILE}")
        print(f"总计: {len(text)} 字符")

    except requests.exceptions.RequestException as e:
        _log("FAIL", str(e))


def show_log(lines=10):
    path = os.path.join(LOG_DIR, "five_year_plan_crawl.jsonl")
    if not os.path.exists(path):
        print("暂无日志")
        return
    with open(path, "r", encoding="utf-8") as f:
        logs = [json.loads(l) for l in f if l.strip()]
    print(f"\n最近 {min(lines, len(logs))} 条:")
    for e in logs[-lines:]:
        print(f"  {e['time'][:19]} [{e['status']}] {e['detail'][:70]}")


if __name__ == "__main__":
    if "--log" in sys.argv:
        show_log()
    else:
        main(force="--force" in sys.argv)
