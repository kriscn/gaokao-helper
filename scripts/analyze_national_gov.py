"""国务院政府工作报告 + 十五五规划 AI 分析 — DeepSeek API。

分析全国两会政府工作报告（2023-2026）中的政策信号、产业方向、
人才需求趋势，以及十五五规划纲要的核心内容。

用法:
  .venv/Scripts/python scripts/analyze_national_gov.py              # 分析全部
  .venv/Scripts/python scripts/analyze_national_gov.py --force      # 强制重跑
  .venv/Scripts/python scripts/analyze_national_gov.py --log        # 查看日志
  .venv/Scripts/python scripts/analyze_national_gov.py --summary    # 概览

输出: data/national_gov_analysis.json
"""
import sys, os, json, time
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
LOG_DIR = os.path.join(DATA_DIR, "crawl_logs")
os.makedirs(LOG_DIR, exist_ok=True)

NATIONAL_FILE = os.path.join(DATA_DIR, "national_gov_reports.json")
PLAN_FILE = os.path.join(DATA_DIR, "national_five_year_plan.json")
ANALYSIS_FILE = os.path.join(DATA_DIR, "national_gov_analysis.json")

MAX_CHARS = 5000


def _log(status, detail=""):
    path = os.path.join(LOG_DIR, "national_gov_analysis.jsonl")
    entry = {"time": datetime.now().isoformat(), "status": status, "detail": detail[:200]}
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print(f"  [{status}] {detail}")


def call_deepseek(text, title, source_type, source_label):
    """调用 DeepSeek API 分析一份报告。"""
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        _log("FAIL", "DEEPSEEK_API_KEY 未设置")
        return None

    from openai import OpenAI
    client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")

    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS] + "……（后略）"

    if source_type == "annual":
        prompt = f"""你是一个高考志愿规划师 + 产业分析师，正在分析{title}。请提取以下信息，返回JSON格式（不要markdown包裹）：

{{
  "title": "{title}",
  "type": "annual",
  "year": {title[:4]},
  "key_targets": ["关键发展目标，如GDP增速、就业目标等"],
  "macro_policy": ["宏观政策方向，如财政/货币政策取向"],
  "key_industries": [
    {{"industry": "重点发展产业", "priority": "优先级（核心/重点/培育）", "keywords": ["关键词"]}}
  ],
  "talent_signals": [
    {{"signal": "人才需求方向", "target_majors": ["对应大学专业"]}}
  ],
  "policy_directions": ["重点政策方向，最多4个"],
  "summary": "该年政府工作报告对高考生的参考价值（40字以内）"
}}

报告全文：
""" + text
    else:
        prompt = f"""你是一个高考志愿规划师 + 产业分析师，正在分析《{title}》。这是覆盖2026-2030年的国家五年规划，对高考专业选择有长期指导意义。请提取以下信息，返回JSON格式（不要markdown包裹）：

{{
  "title": "{title}",
  "type": "five_year_plan",
  "plan_period": "2026-2030",
  "key_targets": ["核心量化目标"],
  "key_industries": [
    {{"industry": "重点发展产业", "priority": "优先级", "keywords": ["关键词"]}}
  ],
  "talent_signals": [
    {{"signal": "人才需求方向", "target_majors": ["对应大学专业"]}}
  ],
  "policy_directions": ["重点政策方向，最多6个"],
  "emerging_sectors": ["未来产业/新兴领域"],
  "summary": "十五五规划对高考志愿填报的核心参考建议（40字以内）"
}}

规划全文：
""" + text

    try:
        resp = client.chat.completions.create(
            model="deepseek-chat",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=1500,
        )
        result_text = resp.choices[0].message.content.strip()
        if result_text.startswith("```"):
            result_text = result_text.split("\n", 1)[-1]
            result_text = result_text.rsplit("\n", 1)[0]
            if result_text.endswith("```"):
                result_text = result_text[:-3]
        return json.loads(result_text)
    except json.JSONDecodeError:
        _log("FAIL", f"{title} API返回非JSON: {result_text[:100]}")
        return None
    except Exception as e:
        _log("FAIL", f"{title} API调用失败: {e}")
        return None


def analyze_all(force=False):
    results = []

    # 加载已有分析结果
    results = []
    if os.path.exists(ANALYSIS_FILE):
        with open(ANALYSIS_FILE, "r", encoding="utf-8") as f:
            if force:
                pass  # --force: 清空重来
            else:
                results = json.load(f)

    existing_keys = {r.get("title", "") for r in results}

    # ── 年度报告 ──
    if os.path.exists(NATIONAL_FILE):
        with open(NATIONAL_FILE, "r", encoding="utf-8") as f:
            reports = json.load(f)

        new_count = 0
        skip_count = 0
        for report in reports:
            title = report.get("title", f"{report.get('year')}年国务院政府工作报告")
            full_text = report.get("full_text", "")

            if not force and title in existing_keys:
                skip_count += 1
                continue

            if not full_text:
                _log("SKIP", f"{title} 无全文")
                skip_count += 1
                continue

            _log("ANALYZE", f"{title} ({len(full_text)}字)")
            result = call_deepseek(full_text, title, "annual", "")
            if result:
                result["analyzed_at"] = datetime.now().isoformat()
                results.append(result)
                new_count += 1
            time.sleep(1.5)

    # ── 十五五规划 ──
    if os.path.exists(PLAN_FILE):
        with open(PLAN_FILE, "r", encoding="utf-8") as f:
            plan = json.load(f)

        title = plan.get("title", "十五五规划纲要")
        full_text = plan.get("full_text", "")

        if (force or title not in existing_keys) and full_text:
            _log("ANALYZE", f"{title} ({len(full_text)}字)")
            result = call_deepseek(full_text, title, "five_year_plan", "")
            if result:
                result["analyzed_at"] = datetime.now().isoformat()
                results.append(result)
        elif title in existing_keys:
            _log("SKIP", f"{title} 已有分析")

    # 保存
    with open(ANALYSIS_FILE, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    _log("DONE", f"共 {len(results)} 条分析结果")
    print(f"\n完成！→ {ANALYSIS_FILE}")


def show_summary():
    if not os.path.exists(ANALYSIS_FILE):
        print("暂无分析结果")
        return
    with open(ANALYSIS_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    print(f"\n国务院报告 AI 分析 ({len(data)} 条)")
    print("=" * 60)
    for d in data:
        title = d.get("title", "?")
        summary = d.get("summary", "")[:50]
        inds = [i.get("industry", "") for i in d.get("key_industries", [])[:3]]
        print(f"  {title}")
        print(f"    概览: {summary}")
        if inds:
            print(f"    重点产业: {'、'.join(inds)}")


def show_log(lines=10):
    path = os.path.join(LOG_DIR, "national_gov_analysis.jsonl")
    if not os.path.exists(path):
        print("暂无日志")
        return
    with open(path, "r", encoding="utf-8") as f:
        logs = [json.loads(l) for l in f if l.strip()]
    print(f"\n最近 {min(lines, len(logs))} 条:")
    for e in logs[-lines:]:
        print(f"  {e['time'][:19]} [{e['status']}] {e['detail'][:60]}")


if __name__ == "__main__":
    if "--log" in sys.argv:
        show_log()
    elif "--summary" in sys.argv:
        show_summary()
    else:
        force = "--force" in sys.argv or "--full" in sys.argv
        analyze_all(force=force)
