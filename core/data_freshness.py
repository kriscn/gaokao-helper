"""数据时效检测 — 爬虫输出文件的时效性检查。"""

import json, os, time

_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

# 爬虫→输出文件映射 + 过期阈值(天)
CRAWLER_OUTPUTS = {
    "新闻联播": {"files": ["news_transcripts.json"], "max_age_days": 2, "schedule": "daily"},
    "新闻AI分析": {"dir": "news_analysis", "max_age_days": 2, "schedule": "daily"},
    "录取数据": {"db_table": "admission_scores", "max_age_days": 2, "schedule": "daily"},
    "大学数据": {"files": [], "max_age_days": 10, "schedule": "weekly"},
    "教育部政策": {"files": ["moe_policy.json"], "max_age_days": 10, "schedule": "weekly"},
    "产业前沿": {"files": ["frontier_tech.json"], "max_age_days": 10, "schedule": "weekly"},
    "人才供需": {"files": ["talent_market.json"], "max_age_days": 10, "schedule": "weekly"},
    "高考情报": {"files": ["gaokao_intel.json"], "max_age_days": 10, "schedule": "weekly"},
    "政府工作报告全文": {"files": ["gov_reports.json"], "max_age_days": 60, "schedule": "on_demand"},
    "政府报告AI分析": {"files": [], "max_age_days": 60, "schedule": "on_demand"},
    "国务院报告": {"files": [], "max_age_days": 60, "schedule": "on_demand"},
    "十五五规划": {"files": [], "max_age_days": 60, "schedule": "on_demand"},
    "国务院AI分析": {"files": [], "max_age_days": 60, "schedule": "on_demand"},
    "教师数据": {"db_table": "professors", "max_age_days": 30, "schedule": "weekly"}
}


def check_file_age(filepath):
    """检查单个文件时效，返回 (age_days, is_stale)。"""
    fp = os.path.join(_DATA_DIR, filepath)
    if not os.path.exists(fp):
        return None, True  # 文件不存在 → 过期
    mtime = os.path.getmtime(fp)
    age_days = (time.time() - mtime) / 86400
    return round(age_days, 1), False


def check_dir_age(dirpath):
    """检查目录中最新的文件时效。"""
    dp = os.path.join(_DATA_DIR, dirpath)
    if not os.path.exists(dp):
        return None, True
    files = sorted(os.listdir(dp))
    if not files:
        return None, True
    latest = os.path.join(dp, files[-1])
    mtime = os.path.getmtime(latest)
    age_days = (time.time() - mtime) / 86400
    return round(age_days, 1), False


def check_crawler_freshness(crawler_name):
    """检查单个爬虫的数据时效。"""
    info = CRAWLER_OUTPUTS.get(crawler_name, {})
    if not info:
        return {"age": -1, "stale": False, "reason": "未知爬虫"}

    max_age = info["max_age_days"]
    ages = []

    # 检查文件
    for f in info.get("files", []):
        age, missing = check_file_age(f)
        if missing:
            return {"age": -1, "stale": True, "reason": f"缺少文件 {f}"}
        ages.append(age)

    # 检查目录
    if "dir" in info:
        age, missing = check_dir_age(info["dir"])
        if missing:
            return {"age": -1, "stale": True, "reason": f"缺少目录 {info['dir']}"}
        ages.append(age)

    # DB 表：检查 crawl_logs
    if "db_table" in info:
        try:
            from core.models import get_session, CrawlLog
            s = get_session()
            latest = s.query(CrawlLog).filter(
                CrawlLog.crawler_name == crawler_name,
                CrawlLog.status == "success"
            ).order_by(CrawlLog.finished_at.desc()).first()
            s.close()
            if latest:
                age = (time.time() - latest.finished_at.timestamp()) / 86400
                ages.append(round(age, 1))
            else:
                return {"age": -1, "stale": True, "reason": "无运行记录"}
        except Exception:
            pass

    if not ages:
        return {"age": -1, "stale": True, "reason": "无数据文件"}

    max_age_found = max(ages)
    is_stale = max_age_found > max_age
    reason = f"{max_age_found:.0f}天前更新" if not is_stale else f"{max_age_found:.0f}天未更新(阈值{max_age}天)"
    return {"age": max_age_found, "stale": is_stale, "reason": reason, "max_age": max_age}


def get_all_freshness():
    """返回所有爬虫的时效状态。"""
    results = {}
    for cname in CRAWLER_OUTPUTS:
        results[cname] = check_crawler_freshness(cname)
    return results


def get_stale_crawlers():
    """返回已过期的爬虫列表。"""
    return [(name, info) for name, info in get_all_freshness().items() if info["stale"]]


def get_freshness_summary():
    """返回一句话摘要（用于首页横幅）。"""
    stale = get_stale_crawlers()
    if not stale:
        return "ok", "所有数据均在有效期内"
    parts = []
    for name, info in stale:
        age = info.get("age", -1)
        if age > 0:
            parts.append(f"{name}({age:.0f}天)")
        else:
            parts.append(f"{name}(无数据)")
    return "stale", f"⚠️ {len(stale)}项数据需要更新: " + "、".join(parts)
