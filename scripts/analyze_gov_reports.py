"""政府工作报告 AI 分析 — 调用 DeepSeek API 提取产业/政策/人才信号。

用法:
  .venv/Scripts/python scripts/analyze_gov_reports.py              # 分析全部
  .venv/Scripts/python scripts/analyze_gov_reports.py --force      # 强制重跑
  .venv/Scripts/python scripts/analyze_gov_reports.py --full       # 分析全部（含已存在）
  .venv/Scripts/python scripts/analyze_gov_reports.py --log        # 查看日志

输出: data/gov_analysis.json（每份报告的 AI 分析结果）
"""
import sys, os, json, time
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
LOG_DIR = os.path.join(DATA_DIR, "crawl_logs")
os.makedirs(LOG_DIR, exist_ok=True)

GOV_FILE = os.path.join(DATA_DIR, "gov_reports.json")
ANALYSIS_FILE = os.path.join(DATA_DIR, "gov_analysis.json")

# 最大字符数（DeepSeek 上下文限制）
MAX_CHARS = 4000


def _log(status, detail=""):
    path = os.path.join(LOG_DIR, "gov_analysis.jsonl")
    entry = {"time": datetime.now().isoformat(), "status": status, "detail": detail[:200]}
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print(f"  [{status}] {detail}")


def call_deepseek(report_text, province, year):
    """调用 DeepSeek API 分析一份政府工作报告。"""
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        _log("FAIL", "DEEPSEEK_API_KEY 未设置")
        return None

    from openai import OpenAI
    client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")

    # 截断过长文本
    if len(report_text) > MAX_CHARS:
        report_text = report_text[:MAX_CHARS] + "……（后略）"

    prompt = f"""你是一个高考志愿规划师 + 产业分析师，正在分析{province}{year}年政府工作报告。请提取以下信息，返回JSON格式（不要markdown包裹）：

{{
  "province": "{province}",
  "year": {year},
  "key_industries": [
    {{"industry": "重点发展产业名称", "priority": "优先级（核心/重点/培育）", "keywords": ["相关关键词"]}}
  ],
  "talent_signals": [
    {{"signal": "人才需求方向", "target_majors": ["对应大学专业"]}}
  ],
  "policy_directions": ["重点政策方向，最多4个"],
  "regional_advantages": ["区域特色优势产业"],
  "key_targets": ["关键发展目标，如GDP增速等"],
  "summary": "一句话总结该省产业政策方向和对高考生的参考价值（30字以内）"
}}

政府工作报告全文：
""" + report_text

    try:
        resp = client.chat.completions.create(
            model="deepseek-chat",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=1500,
        )
        text = resp.choices[0].message.content.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[-1]
            text = text.rsplit("\n", 1)[0]
            if text.endswith("```"):
                text = text[:-3]
        return json.loads(text)
    except json.JSONDecodeError:
        _log("FAIL", f"{province}{year} API返回非JSON: {text[:100]}")
        return None
    except Exception as e:
        _log("FAIL", f"{province}{year} API调用失败: {e}")
        return None


def analyze_all(force=False):
    """分析所有政府工作报告。"""
    if not os.path.exists(GOV_FILE):
        _log("FAIL", "gov_reports.json 不存在")
        return

    with open(GOV_FILE, "r", encoding="utf-8") as f:
        reports = json.load(f)

    # 读取已有分析结果
    existing = {}
    if os.path.exists(ANALYSIS_FILE):
        with open(ANALYSIS_FILE, "r", encoding="utf-8") as f:
            if not force:
                for item in json.load(f):
                    key = f"{item.get('province')}_{item.get('year')}"
                    existing[key] = item

    results = list(existing.values())
    new_count = 0
    skip_count = 0

    for report in reports:
        prov = report.get("province", "未知")
        year = report.get("year", "未知")
        key = f"{prov}_{year}"
        full_text = report.get("full_text", "")

        if not full_text:
            _log("SKIP", f"{prov}{year} 无全文")
            skip_count += 1
            continue

        if not force and key in existing:
            skip_count += 1
            continue

        _log("ANALYZE", f"{prov}{year} ({len(full_text)}字)")
        result = call_deepseek(full_text, prov, year)
        if result:
            result["analyzed_at"] = datetime.now().isoformat()
            results.append(result)
            new_count += 1
        time.sleep(1.5)  # API 限速

    # 写回
    with open(ANALYSIS_FILE, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    _log("DONE", f"总计 {len(reports)} 篇, 新增分析 {new_count}, 跳过 {skip_count}")
    print(f"\n完成！分析结果: {ANALYSIS_FILE}")


def show_summary():
    """显示分析结果摘要。"""
    if not os.path.exists(ANALYSIS_FILE):
        print("暂无分析结果")
        return
    with open(ANALYSIS_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    print(f"\n政府工作报告 AI 分析 ({len(data)} 篇)")
    print("=" * 60)
    for d in data:
        prov = d.get("province", "?")
        year = d.get("year", "?")
        summary = d.get("summary", "")[:50]
        inds = [i.get("industry", "") for i in d.get("key_industries", [])[:3]]
        ind_str = "、".join(inds)
        print(f"  {prov}{year}: {summary}")
        if ind_str:
            print(f"    重点产业: {ind_str}")


def show_log(lines=10):
    path = os.path.join(LOG_DIR, "gov_analysis.jsonl")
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
    elif "--summary" in sys.argv:
        show_summary()
    else:
        force = "--force" in sys.argv or "--full" in sys.argv
        analyze_all(force=force)
