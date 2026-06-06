"""新闻联播爬虫 — 每日文字稿采集，含回填逻辑。

自动检查最近 7 天数据，缺失则回填。
数据来源: akshare.news_cctv() (央视网公开接口，覆盖 2016 年至今)

用法:
  .venv/Scripts/python scripts/crawl_news.py              # 正常增量：检查最近7天，补缺失
  .venv/Scripts/python scripts/crawl_news.py --force      # 强制重新抓取最近7天
  .venv/Scripts/python scripts/crawl_news.py --backfill 30  # 回填最近30天
  .venv/Scripts/python scripts/crawl_news.py --date 20260501  # 抓取指定日期
  .venv/Scripts/python scripts/crawl_news.py --log        # 查看最近日志
"""
import sys, os, json, random, time
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
LOG_DIR = os.path.join(DATA_DIR, "crawl_logs")
os.makedirs(LOG_DIR, exist_ok=True)

NEWS_FILE = os.path.join(DATA_DIR, "news_transcripts.json")
REQUEST_DELAY = (1, 3)  # akshare 本地处理，延迟小


def _log(status, detail=""):
    path = os.path.join(LOG_DIR, "news_crawl.jsonl")
    entry = {
        "time": datetime.now().isoformat(),
        "crawler": "新闻联播",
        "status": status,
        "detail": detail[:200],
    }
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print(f"  [{status}] {detail}")


def load_existing():
    """读取已有数据，返回 {date: entry} 字典。"""
    if not os.path.exists(NEWS_FILE):
        return {}
    with open(NEWS_FILE, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
            if isinstance(data, list):
                return {e["date"]: e for e in data if "date" in e}
            return data
        except (json.JSONDecodeError, TypeError):
            return {}


def save_entries(entries):
    """增量保存：追加新条目，按日期排序去重。"""
    existing = load_existing()
    for e in entries:
        existing[e["date"]] = e
    sorted_dates = sorted(existing.keys(), reverse=True)
    result = [existing[d] for d in sorted_dates]
    with open(NEWS_FILE, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    return len(result)


def fetch_date(date_str):
    """抓取指定日期的新闻联播文字稿。返回 dict 或 None。"""
    import akshare as ak
    try:
        df = ak.news_cctv(date=date_str)
        if df is None or df.empty:
            return None
        # AkShare 返回格式: columns = ['title', 'content']
        headlines = []
        contents = []
        details = []
        for _, row in df.iterrows():
            t = row.get("title", "").strip()
            c = row.get("content", "").strip()
            if t:
                headlines.append(t)
            if c:
                contents.append(c)
            details.append({"title": t, "content": c[:8000] if c else ""})

        if not headlines:
            return None

        summary = " | ".join(headlines[:5])
        key_points = _extract_key_points(" ".join(contents[:3])) if contents else []

        return {
            "date": date_str,
            "headlines": headlines,
            "details": details,
            "summary": summary,
            "key_points": key_points,
            "crawled_at": datetime.now().isoformat(),
        }
    except Exception as e:
        _log("FAIL", f"{date_str}: {e}")
        return None


def _extract_key_points(text):
    """简单提取关键信息（前120字摘要）。"""
    if not text:
        return []
    # 按句号分割取前3句
    parts = [s.strip() for s in text.replace("。", "。\n").split("\n") if s.strip()]
    return [p[:80] for p in parts[:5]]


def crawl_dates(date_list, force=False):
    """批量抓取日期列表。"""
    results = []
    existing = load_existing()

    for d in date_list:
        if not force and d in existing:
            _log("SKIP", f"{d} 已有数据")
            continue

        time.sleep(random.uniform(*REQUEST_DELAY))
        entry = fetch_date(d)
        if entry:
            results.append(entry)
            _log("OK", f"{d}: {len(entry['headlines'])} 条新闻")
        else:
            _log("FAIL", f"{d}: 无数据")

        # 每抓5条存一次，防丢
        if len(results) >= 5:
            save_entries(results)
            results = []

    if results:
        total = save_entries(results)
        _log("INFO", f"本批入库 {len(results)} 条，累计 {total} 天数据")


def main(days_back=7, force=False):
    """主入口：检查最近 N 天，回填缺失。"""
    print(f"{'='*50}")
    print(f"新闻联播爬虫 — {'强制重抓' if force else '增量回填'} 最近 {days_back} 天")
    print(f"{'='*50}")

    date_list = []
    for i in range(days_back):
        d = (datetime.now() - timedelta(days=i)).strftime("%Y%m%d")
        date_list.append(d)

    crawl_dates(date_list, force=force)

    # 统计
    existing = load_existing()
    covered = sum(1 for d in date_list if d in existing)
    print(f"\n最近 {days_back} 天: 已覆盖 {covered}/{days_back}")
    print(f"累计数据: {len(existing)} 天")
    _log("DONE", f"最近{days_back}天覆盖{covered}/{days_back}, 累计{len(existing)}天")


def show_log():
    """显示最近日志。"""
    path = os.path.join(LOG_DIR, "news_crawl.jsonl")
    if not os.path.exists(path):
        print("暂无日志")
        return
    with open(path, "r", encoding="utf-8") as f:
        logs = [json.loads(l) for l in f if l.strip()]
    print(f"\n最近 {len(logs)} 条记录:")
    for e in logs[-20:]:
        t = e["time"][:19]
        s = e["status"].ljust(6)
        d = e["detail"][:60]
        print(f"  {t}  [{s}] {d}")


if __name__ == "__main__":
    if "--log" in sys.argv:
        show_log()
    elif "--force" in sys.argv:
        main(days_back=7, force=True)
    elif "--backfill" in sys.argv:
        idx = sys.argv.index("--backfill")
        days = int(sys.argv[idx + 1]) if idx + 1 < len(sys.argv) else 30
        main(days_back=days, force=True)
    elif "--date" in sys.argv:
        idx = sys.argv.index("--date")
        d = sys.argv[idx + 1] if idx + 1 < len(sys.argv) else datetime.now().strftime("%Y%m%d")
        crawl_dates([d], force=True)
    else:
        main(days_back=7)
