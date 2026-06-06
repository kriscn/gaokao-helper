"""新闻联播AI分析 — 调用 DeepSeek API 提取政策信号。

用法:
  .venv/Scripts/python scripts/analyze_news.py              # 分析今天最新新闻
  .venv/Scripts/python scripts/analyze_news.py --date 20260501  # 分析指定日期
  .venv/Scripts/python scripts/analyze_news.py --backfill   # 分析所有无分析记录的日期
  .venv/Scripts/python scripts/analyze_news.py --log        # 查看分析日志
"""
import sys, os, json, time
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
LOG_DIR = os.path.join(DATA_DIR, "crawl_logs")
ANALYSIS_DIR = os.path.join(DATA_DIR, "news_analysis")
os.makedirs(ANALYSIS_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)

NEWS_FILE = os.path.join(DATA_DIR, "news_transcripts.json")


def _log(status, detail=""):
    path = os.path.join(LOG_DIR, "news_analysis.jsonl")
    entry = {"time": datetime.now().isoformat(), "status": status, "detail": detail[:200]}
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print(f"  [{status}] {detail}")


def load_news():
    if not os.path.exists(NEWS_FILE):
        return []
    with open(NEWS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def call_deepseek(headlines_text):
    """调用 DeepSeek API 分析新闻联播。"""
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        _log("FAIL", "DEEPSEEK_API_KEY 未设置")
        return None

    from openai import OpenAI
    client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")

    prompt = """你是一个高考志愿规划师，正在分析今天的新闻联播。请提取以下信息，返回JSON格式（不要markdown包裹）：

{
  "policy_keywords": ["政策关键词数组，最多5个"],
  "industry_signals": [{"方向": "产业方向", "提及次数": 数字, "相关新闻": ["标题1", "标题2"]}],
  "hot_areas": ["热点区域/城市，如长三角、京津冀"],
  "key_meetings": ["重要会议/活动"],
  "summary": "一句话总结今日政策信号（20字以内）"
}

新闻联播标题：
""" + headlines_text

    try:
        resp = client.chat.completions.create(
            model="deepseek-chat",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=1000,
        )
        text = resp.choices[0].message.content.strip()
        # 去掉可能的 markdown 包裹
        if text.startswith("```"):
            text = text.split("\n", 1)[-1]
            text = text.rsplit("\n", 1)[0]
            if text.endswith("```"):
                text = text[:-3]
        return json.loads(text)
    except json.JSONDecodeError:
        _log("FAIL", f"API 返回非JSON: {text[:100]}")
        return None
    except Exception as e:
        _log("FAIL", f"API 调用失败: {e}")
        return None


def analyze_date(date_str, force=False):
    """分析指定日期的新闻。"""
    out_path = os.path.join(ANALYSIS_DIR, f"{date_str}.json")
    if not force and os.path.exists(out_path):
        return None  # 已有分析结果

    news = load_news()
    entry = next((d for d in news if d["date"] == date_str), None)
    if not entry:
        _log("SKIP", f"{date_str} 无新闻数据")
        return None

    headlines = entry.get("headlines", [])
    if not headlines:
        return None

    text = "\n".join(f"{i+1}. {h}" for i, h in enumerate(headlines))

    _log("ANALYZE", f"{date_str}: {len(headlines)} 条新闻")
    result = call_deepseek(text)
    if result:
        result["date"] = date_str
        result["analyzed_at"] = datetime.now().isoformat()
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        keywords = ", ".join(result.get("policy_keywords", []))
        _log("OK", f"{date_str}: {keywords}")
        return result
    return None


def show_log(lines=10):
    path = os.path.join(LOG_DIR, "news_analysis.jsonl")
    if not os.path.exists(path):
        print("暂无分析日志")
        return
    with open(path, "r", encoding="utf-8") as f:
        logs = [json.loads(l) for l in f if l.strip()]
    print(f"\n最近 {min(lines, len(logs))} 条:")
    for e in logs[-lines:]:
        t = e["time"][:19]
        s = e["status"].ljust(8)
        print(f"  {t}  [{s}] {e['detail'][:60]}")


if __name__ == "__main__":
    if "--log" in sys.argv:
        show_log()
    elif "--date" in sys.argv:
        idx = sys.argv.index("--date")
        d = sys.argv[idx + 1] if idx + 1 < len(sys.argv) else datetime.now().strftime("%Y%m%d")
        analyze_date(d, force=True)
    elif "--backfill" in sys.argv:
        news = load_news()
        count = 0
        for entry in news:
            d = entry["date"]
            out_path = os.path.join(ANALYSIS_DIR, f"{d}.json")
            if os.path.exists(out_path):
                continue
            result = analyze_date(d)
            if result:
                count += 1
            time.sleep(1)  # 限速
        print(f"\n本次分析 {count} 天")
    else:
        # 分析最新一天
        today = datetime.now().strftime("%Y%m%d")
        analyze_date(today, force=True)
