"""人才供需爬虫 — 采集行业人才缺口、专业就业率、薪酬趋势数据。

跟踪维度（对应收集指南）:
  - 国家人才供需对接大数据平台信息
  - 人社部/智联/猎聘等行业人才报告
  - 哪些行业人才缺口大，哪些已饱和
  - 高校就业质量报告汇总分析

用法:
  .venv/Scripts/python scripts/crawl_talent_market.py              # 增量采集
  .venv/Scripts/python scripts/crawl_talent_market.py --force      # 强制重新采集
  .venv/Scripts/python scripts/crawl_talent_market.py --log        # 查看日志

输出: data/talent_market.json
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

OUTPUT_FILE = os.path.join(DATA_DIR, "talent_market.json")

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
REQUEST_TIMEOUT = 30
REQUEST_DELAY = (3, 6)

# 人才供需信息源
SOURCES = [
    {
        "name": "人社部-就业",
        "url": "https://www.mohrss.gov.cn/SYrlzyhshbzb/jiuye/",
        "type": "policy",
    },
    {
        "name": "人社部-统计",
        "url": "https://www.mohrss.gov.cn/SYrlzyhshbzb/zwgk/sjrs/",
        "type": "policy",
    },
    {
        "name": "国家统计局-就业",
        "url": "https://www.stats.gov.cn/sj/zxfb/",
        "type": "policy",
    },
]

# 关注维度
WATCH_TOPICS = [
    "人才缺口", "人才供需", "人才需求", "人才饱和",
    "就业率", "就业质量", "毕业生规模",
    "薪酬", "薪资", "平均工资",
    "行业趋势", "用工需求", "岗位需求",
    "人工智能人才", "芯片人才", "新能源人才", "生物医药人才",
    "程序员", "软件工程师", "数据分析",
    "考公", "考编", "事业单位招聘",
    "灵活就业", "新就业形态",
]


def _log(status: str, detail: str = ""):
    path = os.path.join(LOG_DIR, "talent_market_crawl.jsonl")
    entry = {"time": datetime.now().isoformat(), "crawler": "人才供需", "status": status, "detail": detail[:200]}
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


def match_topics(text: str) -> list:
    found = set()
    for topic in WATCH_TOPICS:
        if topic in text:
            found.add(topic)
    return sorted(found)


def crawl_sources():
    results = []
    for src in SOURCES:
        print(f"  正在采集: {src['name']} ({src['url']})")
        try:
            r = requests.get(src["url"], headers={"User-Agent": USER_AGENT}, timeout=REQUEST_TIMEOUT)
            r.raise_for_status()
            r.encoding = "utf-8"
            text = extract_text(r.text)
            topics = match_topics(text)

            results.append({
                "source": src["name"],
                "url": src["url"],
                "type": src["type"],
                "crawled_at": datetime.now().isoformat(),
                "text_length": len(text),
                "topics": topics,
                "topic_count": len(topics),
                "preview": text[:500],
            })
            print(f"    OK: {len(text)}字, 匹配{len(topics)}个关注主题 ({topics})")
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
            "topics_found": len(set(t for r in results for t in r["topics"])),
        },
    })

    if len(existing) > 30:
        existing = existing[-30:]

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(existing, f, ensure_ascii=False, indent=2)

    return existing


def show_log(lines=20):
    path = os.path.join(LOG_DIR, "talent_market_crawl.jsonl")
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
    print("  人才供需爬虫")
    print(f"  时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 50)
    print(f"  信息源: {len(SOURCES)} 个")
    print(f"  关注主题: {len(WATCH_TOPICS)} 个")
    print()

    results = crawl_sources()
    save_results(results)

    all_topics = set(t for r in results for t in r["topics"])
    print(f"\n  本次匹配 {len(all_topics)} 个关注主题: {sorted(all_topics)}")
    _log("OK", f"{len(results)}个来源, {len(all_topics)}个主题")

    print(f"\n  输出: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
