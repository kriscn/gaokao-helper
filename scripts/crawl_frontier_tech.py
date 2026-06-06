"""产业前沿动态爬虫 — 聚合采集"新质生产力"与"未来产业"相关新闻/政策。

跟踪维度（对应收集指南）:
  - 前沿科技: AGI、量子科技、6G、太空算力、原子级制造、脑机接口
  - 绿色/新能源: 清洁低碳氢、新型储能、节能环保
  - 高端制造: 人形机器人、集成电路、生物医药、航空航天
  - 交叉新兴: 涉外法治、数字经济、智能经济

用法:
  .venv/Scripts/python scripts/crawl_frontier_tech.py              # 增量采集
  .venv/Scripts/python scripts/crawl_frontier_tech.py --force      # 强制重新采集
  .venv/Scripts/python scripts/crawl_frontier_tech.py --log        # 查看日志
  .venv/Scripts/python scripts/crawl_frontier_tech.py --backfill N  # 回填最近N天

输出: data/frontier_tech.json
"""
import sys, os, json, re, time, random
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import requests
except ImportError:
    print("请先安装 requests: pip install requests")
    sys.exit(1)

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
LOG_DIR = os.path.join(DATA_DIR, "crawl_logs")
os.makedirs(LOG_DIR, exist_ok=True)

OUTPUT_FILE = os.path.join(DATA_DIR, "frontier_tech.json")

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
REQUEST_TIMEOUT = 30
REQUEST_DELAY = (3, 6)

# 产业前沿关注的关键词（与收集指南对齐）
FRONTIER_KEYWORDS = [
    # 前沿科技
    "通用人工智能", "AGI", "量子科技", "量子计算", "6G", "太空算力",
    "原子级制造", "脑机接口", "具身智能", "大模型",
    # 绿色/新能源
    "清洁低碳氢", "氢能", "新型储能", "固态电池", "节能环保",
    "碳达峰", "碳中和", "零碳",
    # 高端制造
    "人形机器人", "集成电路", "芯片制造", "先进制程",
    "生物医药", "创新药", "基因治疗",
    "航空航天", "商业航天", "低空经济", "大飞机",
    # 交叉新兴
    "涉外法治", "数字经济", "智能经济", "数据要素",
    "新质生产力", "新型工业化",
]

# 信息源
SOURCES = [
    {
        "name": "新华社-科技",
        "url": "https://www.xinhuanet.com/tech/",
        "type": "news",
    },
    {
        "name": "科技部",
        "url": "https://www.most.gov.cn/kjbgz/",
        "type": "policy",
    },
    {
        "name": "工信部",
        "url": "https://www.miit.gov.cn/xwdt/gxdt/sjdt/",
        "type": "policy",
    },
]


def _log(status: str, detail: str = ""):
    path = os.path.join(LOG_DIR, "frontier_tech_crawl.jsonl")
    entry = {"time": datetime.now().isoformat(), "crawler": "产业前沿", "status": status, "detail": detail[:200]}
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


def match_frontier_keywords(text: str) -> list:
    found = set()
    for kw in FRONTIER_KEYWORDS:
        if kw in text:
            found.add(kw)
    return sorted(found)


def crawl_sources():
    """采集各信息源页面，提取前沿技术相关内容。"""
    results = []
    for src in SOURCES:
        print(f"  正在采集: {src['name']} ({src['url']})")
        try:
            r = requests.get(src["url"], headers={"User-Agent": USER_AGENT}, timeout=REQUEST_TIMEOUT)
            r.raise_for_status()
            r.encoding = "utf-8"
            text = extract_text(r.text)
            keywords = match_frontier_keywords(text)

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
            print(f"    OK: {len(text)}字, 匹配{len(keywords)}个前沿关键词")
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
        "results": results,
        "summary": {
            "sources": len(results),
            "total_keywords_matched": len(set(k for r in results for k in r["keywords"])),
        },
    })

    if len(existing) > 30:
        existing = existing[-30:]

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(existing, f, ensure_ascii=False, indent=2)

    return existing


def show_log(lines=20):
    path = os.path.join(LOG_DIR, "frontier_tech_crawl.jsonl")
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

    print("=" * 50)
    print("  产业前沿动态爬虫")
    print(f"  时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 50)
    print(f"  信息源: {len(SOURCES)} 个")
    print(f"  跟踪关键词: {len(FRONTIER_KEYWORDS)} 个")
    print()

    results = crawl_sources()
    save_results(results)

    all_kws = set(k for r in results for k in r["keywords"])
    print(f"\n  本次匹配 {len(all_kws)} 个前沿关键词: {sorted(all_kws)}")
    _log("OK", f"{len(results)}个来源, {len(all_kws)}个关键词")

    print(f"\n  输出: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
