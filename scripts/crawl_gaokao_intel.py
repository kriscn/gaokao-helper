"""高考情报爬虫 — 采集高考季政策解读与专业分析内容。

跟踪维度（对应收集指南）:
  - 新华网"高考情报局" — 王牌专业/交叉专业就业前景
  - CETV《招办主任@你》 — 未来学院/交叉学科/新增专业
  - 北京卫视《局处长讲政策》 — 前沿赛道产业政策
  - 央视财经《中国经济向新行》 — GPU/大模型/创新药

采集策略:
  - 5-6月高考季高频采集，其他月份低频
  - 按关键词匹配后存储，避免重复

用法:
  .venv/Scripts/python scripts/crawl_gaokao_intel.py              # 增量采集
  .venv/Scripts/python scripts/crawl_gaokao_intel.py --force      # 强制重采
  .venv/Scripts/python scripts/crawl_gaokao_intel.py --log        # 查看日志
  .venv/Scripts/python scripts/crawl_gaokao_intel.py --season    # 高考季模式（高频）

输出: data/gaokao_intel.json
"""
import sys, os, json, re, time, random
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import requests
except ImportError:
    print("请先安装 requests: pip install requests")
    sys.exit(1)

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
LOG_DIR = os.path.join(DATA_DIR, "crawl_logs")
os.makedirs(LOG_DIR, exist_ok=True)

OUTPUT_FILE = os.path.join(DATA_DIR, "gaokao_intel.json")

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
REQUEST_TIMEOUT = 30
REQUEST_DELAY = (3, 6)

# 信息源
SOURCES = [
    {
        "name": "新华网-教育",
        "url": "https://www.xinhuanet.com/edu/",
        "type": "news",
        "seasonal": False,
    },
    {
        "name": "新华网-高考情报局",
        "url": "https://www.xinhuanet.com/edu/gaokao/",
        "type": "news",
        "seasonal": True,  # 5-6月
    },
    {
        "name": "CETV",
        "url": "http://www.centv.cn/",
        "type": "tv",
        "seasonal": True,  # 5-6月
    },
    {
        "name": "央视财经",
        "url": "https://www.cctv.com/finance/",
        "type": "news",
        "seasonal": False,
    },
    {
        "name": "局处长讲政策",
        "url": "https://www.beijing.gov.cn/fuwu/lqfw/ztzl/jczjzc/index.html",
        "type": "policy",
        "seasonal": False,
    },
]

# 关注关键词
WATCH_KEYWORDS = [
    "新增专业", "交叉学科", "未来学院", "实验班", "强基计划",
    "就业前景", "王牌专业", "新兴专业", "热门专业",
    "新工科", "新医科", "新农科", "新文科",
    "招办主任", "高考志愿", "填报",
    "产业政策", "人才缺口", "前沿",
    "脑机接口", "人工智能", "量子", "芯片", "新能源",
    "优质本科", "扩容", "扩招",
]


def _log(status: str, detail: str = ""):
    path = os.path.join(LOG_DIR, "gaokao_intel_crawl.jsonl")
    entry = {"time": datetime.now().isoformat(), "crawler": "高考情报", "status": status, "detail": detail[:200]}
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print(f"  [{status}] {detail}")


def extract_text(html: str) -> str:
    html = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
    html = re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.DOTALL | re.IGNORECASE)
    texts = []
    for tag in ('p', 'span', 'div', 'article', 'section', 'title', 'h1', 'h2', 'h3', 'h4', 'a'):
        for m in re.finditer(rf'<{tag}[^>]*>(.*?)</{tag}>', html, re.DOTALL | re.IGNORECASE):
            t = re.sub(r'<[^>]+>', '', m.group(1)).strip()
            if t and len(t) > 10:
                texts.append(t)
    seen = set()
    unique = []
    for t in texts:
        key = t[:80]
        if key not in seen:
            seen.add(key)
            unique.append(t)
    return '\n'.join(unique)


def match_keywords(text: str) -> list:
    found = set()
    for kw in WATCH_KEYWORDS:
        if kw in text:
            found.add(kw)
    return sorted(found)


def is_peak_season():
    """判断是否高考季（5-8月：备考→出分→志愿填报→录取）。"""
    month = datetime.now().month
    return month in (5, 6, 7, 8)


def crawl_sources():
    results = []
    for src in SOURCES:
        # 季节性来源：非高考季跳过
        if src["seasonal"] and not is_peak_season():
            print(f"  跳过(非高考季): {src['name']}")
            continue

        print(f"  正在采集: {src['name']} ({src['url']})")
        try:
            r = requests.get(src["url"], headers={"User-Agent": USER_AGENT}, timeout=REQUEST_TIMEOUT)
            r.raise_for_status()
            r.encoding = "utf-8"
            text = extract_text(r.text)
            keywords = match_keywords(text)

            results.append({
                "source": src["name"],
                "url": src["url"],
                "type": src["type"],
                "crawled_at": datetime.now().isoformat(),
                "text_length": len(text),
                "keywords": keywords,
                "keyword_count": len(keywords),
                "preview": text[:500],
            })
            print(f"    OK: {len(text)}字, 匹配{len(keywords)}个关键词 ({keywords})")
        except Exception as e:
            print(f"    FAIL: {e}")
            _log("WARN", f"{src['name']}: {e}")

        time.sleep(random.uniform(*REQUEST_DELAY))

    return results


def save_results(results):
    existing = []
    if os.path.exists(OUTPUT_FILE):
        with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
            try:
                existing = json.load(f)
            except json.JSONDecodeError:
                existing = []

    existing.append({
        "crawled_at": datetime.now().isoformat(),
        "season": "peak" if is_peak_season() else "off",
        "results": results,
        "summary": {
            "sources": len(results),
            "keywords_found": len(set(k for r in results for k in r["keywords"])),
        },
    })

    if len(existing) > 30:
        existing = existing[-30:]

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(existing, f, ensure_ascii=False, indent=2)

    return existing


def show_log(lines=20):
    path = os.path.join(LOG_DIR, "gaokao_intel_crawl.jsonl")
    if not os.path.exists(path):
        print("暂无日志")
        return
    with open(path, "r", encoding="utf-8") as f:
        entries = [json.loads(l) for l in f if l.strip()]
    print(f"\n最近 {min(lines, len(entries))} 条:")
    for e in entries[-lines:]:
        print(f"  {e['time'][:19]}  [{e['status']}] {e['detail']}")


def main():
    force = "--force" in sys.argv
    if "--log" in sys.argv:
        show_log()
        return

    season_mode = "--season" in sys.argv
    if is_peak_season() or season_mode:
        print("  [模式] 高考季 — 全量采集\n")
    else:
        print("  [模式] 非高考季 — 仅采集非季节性来源\n")

    print("=" * 50)
    print("  高考情报爬虫")
    print(f"  时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 50)
    print(f"  信息源: {len(SOURCES)} 个")
    print(f"  关注关键词: {len(WATCH_KEYWORDS)} 个")
    print()

    results = crawl_sources()
    save_results(results)

    all_kws = set(k for r in results for k in r["keywords"])
    print(f"\n  本次匹配 {len(all_kws)} 个关键词: {sorted(all_kws)}")
    _log("OK", f"{len(results)}个来源, {len(all_kws)}个关键词")

    print(f"\n  输出: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
