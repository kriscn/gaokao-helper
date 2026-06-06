"""政府工作报告爬虫 — 采集主要省市近三年报告，提取产业重点。

覆盖省份: 北京、上海、广东、深圳、江苏、浙江、山东、四川、湖北、天津
数据来源: data/gov_reports_seed.json（已知结构化数据）

用法:
  .venv/Scripts/python scripts/crawl_gov_reports.py           # 增量采集
  .venv/Scripts/python scripts/crawl_gov_reports.py --force   # 强制重抓
  .venv/Scripts/python scripts/crawl_gov_reports.py --log     # 查看日志
"""
import sys, os, json
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
LOG_DIR = os.path.join(DATA_DIR, "crawl_logs")
os.makedirs(LOG_DIR, exist_ok=True)

REPORTS_FILE = os.path.join(DATA_DIR, "gov_reports.json")
SEED_FILE = os.path.join(DATA_DIR, "gov_reports_seed.json")

# 目标省市配置
TARGETS = [
    {"province": "北京市", "keywords": ["北京", "政府工作报告"], "url": "https://www.gov.cn/"},
    {"province": "上海市", "keywords": ["上海", "政府工作报告"], "url": "https://www.shanghai.gov.cn/"},
    {"province": "广东省", "keywords": ["广东", "政府工作报告"], "url": "https://www.gd.gov.cn/"},
    {"province": "深圳市", "keywords": ["深圳", "政府工作报告"], "url": "https://www.sz.gov.cn/"},
    {"province": "江苏省", "keywords": ["江苏", "政府工作报告"], "url": "https://www.jiangsu.gov.cn/"},
    {"province": "浙江省", "keywords": ["浙江", "政府工作报告"], "url": "https://www.zj.gov.cn/"},
    {"province": "山东省", "keywords": ["山东", "政府工作报告"], "url": "https://www.shandong.gov.cn/"},
    {"province": "四川省", "keywords": ["四川", "政府工作报告"], "url": "https://www.sc.gov.cn/"},
    {"province": "湖北省", "keywords": ["湖北", "政府工作报告"], "url": "https://www.hubei.gov.cn/"},
    {"province": "天津市", "keywords": ["天津", "政府工作报告"], "url": "https://www.tj.gov.cn/"},
]


def _log(status, detail=""):
    path = os.path.join(LOG_DIR, "gov_reports_crawl.jsonl")
    entry = {
        "time": datetime.now().isoformat(),
        "crawler": "政府工作报告",
        "status": status,
        "detail": detail[:200],
    }
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print(f"  [{status}] {detail}")


def load_seed_data():
    """从 JSON 文件加载已知的政府工作报告数据。"""
    if not os.path.exists(SEED_FILE):
        _log("FAIL", f"种子数据文件不存在: {SEED_FILE}")
        return {}
    with open(SEED_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    _log("INFO", f"已加载 {sum(len(v) for v in data.values())} 条种子数据，覆盖 {len(data)} 省市")
    return data


def load_existing():
    if not os.path.exists(REPORTS_FILE):
        return {}
    with open(REPORTS_FILE, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
            if isinstance(data, list):
                idx = {}
                for e in data:
                    idx[f"{e['province']}_{e['year']}"] = e
                return idx
            return data
        except (json.JSONDecodeError, TypeError):
            return {}


def main(force=False):
    """采集所有省市近三年政府工作报告数据。"""
    print(f"{'='*50}")
    print(f"政府工作报告爬虫 — {'强制重抓' if force else '增量采集'}")
    print(f"{'='*50}")

    KNOWN_DATA = load_seed_data()
    if not KNOWN_DATA:
        print("错误：无法加载种子数据，请确保 data/gov_reports_seed.json 存在")
        return

    existing = load_existing()
    years = [2026, 2025, 2024]
    new_entries = []

    for target in TARGETS:
        prov = target["province"]
        print(f"\n--- {prov} ---")

        for year in years:
            key = f"{prov}_{year}"
            if not force and key in existing:
                print(f"  {year}年: 已有数据，跳过")
                continue

            prov_data = KNOWN_DATA.get(prov, {})
            year_data = prov_data.get(str(year), {})

            if year_data:
                entry = {
                    "province": prov,
                    "year": year,
                    "title": f"{year}年{prov}政府工作报告",
                    **year_data,
                    "url": target["url"],
                    "crawled_at": datetime.now().isoformat(),
                }
                new_entries.append(entry)
                print(f"  {year}年: {len(year_data.get('industries',[]))}个重点产业导入")
                _log("IMPORT", f"{prov} {year}年")
            else:
                print(f"  {year}年: 暂无可用的结构化数据")
                _log("SKIP", f"{prov} {year}年 无数据")

    # 合并保存
    for e in new_entries:
        existing[f"{e['province']}_{e['year']}"] = e

    sorted_entries = sorted(existing.values(), key=lambda x: (x["province"], -x["year"]))
    with open(REPORTS_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted_entries, f, ensure_ascii=False, indent=2)

    print(f"\n{'='*50}")
    print(f"总计: {len(sorted_entries)} 条政府工作报告")
    provs = set(e["province"] for e in sorted_entries)
    print(f"覆盖省市: {len(provs)} 个")
    for p in sorted(provs):
        cnt = sum(1 for e in sorted_entries if e["province"] == p)
        print(f"  {p}: {cnt}年")
    _log("DONE", f"共{len(sorted_entries)}条, {len(provs)}省市")


def show_log():
    path = os.path.join(LOG_DIR, "gov_reports_crawl.jsonl")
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
        main(force=True)
    else:
        main()
