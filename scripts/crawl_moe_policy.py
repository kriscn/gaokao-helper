"""教育部政策爬虫 — 采集学科专业调整、急需学科清单、教育改革政策。

跟踪维度:
  - 《急需学科专业清单》发布/更新
  - 高校专业撤销/新增/调整审批
  - 职普融通、优质本科扩容、强基计划等改革动向
  - 年度教育工作会议政策信号

用法:
  .venv/Scripts/python scripts/crawl_moe_policy.py              # 增量采集
  .venv/Scripts/python scripts/crawl_moe_policy.py --force      # 强制重新采集
  .venv/Scripts/python scripts/crawl_moe_policy.py --log        # 查看日志

输出: data/moe_policy.json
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

OUTPUT_FILE = os.path.join(DATA_DIR, "moe_policy.json")

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
REQUEST_TIMEOUT = 30
REQUEST_DELAY = (3, 6)

# 教育部政策监控入口
MOE_URLS = {
    "首页": "http://www.moe.gov.cn",
    "政策文件": "http://www.moe.gov.cn/jyb_xxgk/moe_1777/",
    "高校专业设置": "http://www.moe.gov.cn/s78/A08/",
    "高等教育": "http://www.moe.gov.cn/jyb_xxgk/moe_1777/moe_1779/",
}

# 监控关键词
WATCH_KEYWORDS = [
    "急需学科", "专业调整", "学科专业", "专业设置", "专业撤销",
    "强基计划", "职普融通", "优质本科", "扩容",
    "双一流", "学科评估", "交叉学科", "新增专业",
    "人才培养", "拔尖人才", "基础学科", "应用型",
    "高考改革", "综合评价", "分类考试",
]


def _log(status: str, detail: str = ""):
    path = os.path.join(LOG_DIR, "moe_policy_crawl.jsonl")
    entry = {"time": datetime.now().isoformat(), "crawler": "教育部政策", "status": status, "detail": detail[:200]}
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
            if t and len(t) > 8:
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
    found = []
    for kw in WATCH_KEYWORDS:
        if kw in text:
            found.append(kw)
    return found


def crawl_moe():
    """采集教育部官网相关页面，提取政策信号。"""
    results = []
    for name, url in MOE_URLS.items():
        print(f"  正在采集: {name} ({url})")
        try:
            r = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=REQUEST_TIMEOUT)
            r.raise_for_status()
            r.encoding = "utf-8"
            text = extract_text(r.text)
            keywords = match_keywords(text)

            results.append({
                "source": name,
                "url": url,
                "crawled_at": datetime.now().isoformat(),
                "text_length": len(text),
                "keywords": keywords,
                "preview": text[:500],
            })
            print(f"    OK: {len(text)}字, 匹配{len(keywords)}个关键词 ({keywords})")
        except Exception as e:
            print(f"    FAIL: {e}")
            _log("WARN", f"{name}: {e}")

        time.sleep(random.uniform(*REQUEST_DELAY))

    # 写入结果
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
            "pages": len(results),
            "matched_keywords": len(set(k for r in results for k in r["keywords"])),
        },
    })

    # 只保留最近 30 次
    if len(existing) > 30:
        existing = existing[-30:]

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(existing, f, ensure_ascii=False, indent=2)

    keyword_summary = set(k for r in results for k in r["keywords"])
    print(f"\n  本次匹配到 {len(keyword_summary)} 个监控关键词: {sorted(keyword_summary)}")
    _log("OK", f"{len(results)}页, {len(keyword_summary)}个关键词匹配")

    return results


def show_log(lines=20):
    path = os.path.join(LOG_DIR, "moe_policy_crawl.jsonl")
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
    print("  教育部政策爬虫")
    print(f"  时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 50)

    if force:
        print("  强制模式: 重新采集全部页面")
    print(f"  监控页面: {len(MOE_URLS)} 个")
    print(f"  监控关键词: {len(WATCH_KEYWORDS)} 个")
    print()

    crawl_moe()

    print(f"\n  输出: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
