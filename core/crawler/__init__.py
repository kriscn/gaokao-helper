"""爬虫调度器 — 按 CrawlConfig 选择爬虫，记录 CrawlLog。"""
import sys
import os
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from core.models import (
    get_session, University,
    UndergradMajor, GraduateMajor, Department, Professor,
    CrawlConfig, CrawlLog,
)


# ─── 爬虫注册表 ───────────────────────────────────────────
# 在这个字典里注册学校定制爬虫，key=学校名称，value=函数
CUSTOM_CRAWLERS = {}


def register(name):
    """装饰器：注册学校定制爬虫。"""
    def wrapper(fn):
        CUSTOM_CRAWLERS[name] = fn
        return fn
    return wrapper


def get_crawler_name(university_name):
    """查询学校用什么爬虫（数据库 CrawlConfig 优先，否则查注册表）。"""
    if university_name in CUSTOM_CRAWLERS:
        return "custom"
    return "generic"


def get_crawler_fn(university_name):
    """返回爬虫函数。"""
    return CUSTOM_CRAWLERS.get(university_name)


# ─── 核心爬取函数 ─────────────────────────────────────────
def crawl_university(university, force=False):
    """对一所大学运行爬虫，结果存入数据库并写 CrawlLog。

    参数:
        university: University ORM 对象
        force: 如果为 True，即使有最近的成功日志也重新抓取

    返回:
        dict: {majors, depts, profs, grad} 各字段数量
    """
    session = get_session()

    # 查日志：如果1个月内成功抓过且非 force，跳过
    if not force:
        recent = (
            session.query(CrawlLog)
            .filter_by(university_id=university.id, status="success")
            .order_by(CrawlLog.started_at.desc())
            .first()
        )
        if recent and recent.started_at:
            days_since = (datetime.now() - recent.started_at).days
            if days_since < 30:
                print("  [skip] 30天内已抓取")
                session.close()
                return None

    crawler_name = get_crawler_name(university.name)
    log = CrawlLog(
        university_id=university.id,
        crawler_name=crawler_name,
        started_at=datetime.now(),
        status="running",
    )
    session.add(log)
    session.commit()
    log_id = log.id

    try:
        # 清理该大学的旧数据
        uid = university.id
        dept_ids = [d.id for d in session.query(Department.id).filter_by(university_id=uid).all()]
        if dept_ids:
            session.query(Professor).filter(Professor.department_id.in_(dept_ids)).delete()
        session.query(UndergradMajor).filter_by(university_id=uid).delete()
        session.query(GraduateMajor).filter_by(university_id=uid).delete()
        session.query(Department).filter_by(university_id=uid).delete()
        session.commit()

        fn = get_crawler_fn(university.name)
        if fn:
            result = fn(session, university)
        else:
            result = _crawl_generic(session, university)

        # 更新日志
        l = session.query(CrawlLog).get(log_id)
        l.status = "success"
        l.finished_at = datetime.now()
        l.majors_count = result.get("majors", 0)
        l.depts_count = result.get("depts", 0)
        l.profs_count = result.get("profs", 0)
        l.grad_count = result.get("grad", 0)
        session.commit()

        print("  [OK] %d专业 %d学院 %d教师 %d研究生专业" % (
            result["majors"], result["depts"], result["profs"], result["grad"]))
        session.close()
        return result

    except Exception as e:
        l = session.query(CrawlLog).get(log_id)
        l.status = "failed"
        l.finished_at = datetime.now()
        l.error_message = str(e)
        session.commit()
        session.close()
        print("  [ERROR] %s" % e)
        return None


def _crawl_generic(session, university):
    """通用爬虫逻辑：先用智能爬虫，无结果再尝试旧方案。"""
    from core.crawler.generic import smart_crawl, crawl_departments, crawl_undergrad_majors, crawl_professors, crawl_graduate_majors

    uid = university.id
    domain = university.website
    domain_clean = domain.replace("www.", "")
    admission_candidates = []
    for proto in ["https://", "http://"]:
        for prefix in ["zs.", "zsb.", "bkzs.", "admission.", "join-", "zhaosheng.", ""]:
            admission_candidates.append(proto + prefix + domain_clean)
            if prefix == "join-":
                admission_candidates.append(proto + prefix + domain)  # join-www.xxx.edu.cn
            elif prefix == "":
                admission_candidates.append(proto + "www." + domain_clean)  # www version

    majors = []
    depts = []
    found_source = None
    for adm_url in admission_candidates:
        result = smart_crawl(adm_url, max_pages=12)
        if result["depts"] or result["majors"]:
            depts = result["depts"]
            majors = result["majors"]
            found_source = adm_url
            print("    [智能爬虫] %s: %d学院 %d专业" % (adm_url, len(depts), len(majors)))
            break

    # 如果所有招生URL都失败，直接尝试主站
    if not depts and not majors:
        for main_url in ["https://" + domain, "https://www." + domain_clean]:
            result = smart_crawl(main_url, max_pages=12)
            if result["depts"] or result["majors"]:
                depts = result["depts"]
                majors = result["majors"]
                found_source = main_url
                print("    [智能爬虫-主站] %s: %d学院 %d专业" % (main_url, len(depts), len(majors)))
                break

    # 如果 smart_crawl 无结果，尝试专用函数
    if not depts:
        print("    [专用爬虫-学院] 尝试抓取学院列表...")
        dept_list = crawl_departments(domain)
        depts = [d["name"] for d in dept_list]
        if depts:
            print("    [专用爬虫-学院] %d个学院" % len(depts))

    if not majors:
        print("    [专用爬虫-专业] 尝试抓取专业列表...")
        majors = crawl_undergrad_majors(domain)
        if majors:
            print("    [专用爬虫-专业] %d个专业" % len(majors))

    # 保存学院（智能爬虫的结果，若无则空列表）
    dept_map = {}
    for d_name in depts[:40]:
        obj = Department(university_id=uid, name=d_name, website="")
        session.add(obj)
        session.flush()
        dept_map[d_name] = obj.id

    # 保存专业
    for m_name in majors[:60]:
        session.add(UndergradMajor(university_id=uid, name=m_name, category="专业"))

    # 导师（跳过，学院URL未知时不好抓）
    total_profs = 0

    # 研究生专业（跳过）
    grad_majors = []

    session.commit()
    return {
        "majors": len(majors),
        "depts": len(depts),
        "profs": total_profs,
        "grad": len(grad_majors),
    }


# ─── 批量抓取 ─────────────────────────────────────────────
def crawl_all(limit=None, force=False):
    """遍历所有大学依次抓取。"""
    session = get_session()
    unis = session.query(University).order_by(University.level_985.desc(), University.name).all()
    if limit:
        unis = unis[:limit]
    session.close()

    results = []
    for i, u in enumerate(unis):
        if not u.website:
            continue
        print("\n[%d/%d] === %s (%s) ===" % (i + 1, len(unis), u.name, u.website))
        r = crawl_university(u, force=force)
        if r:
            results.append({"name": u.name, **r})

    print("\n=== 完成 ===")
    for r in results:
        print("  %s: %d专业 %d学院 %d教师" % (r["name"], r["majors"], r["depts"], r["profs"]))
    return results


# ─── 查看日志 ─────────────────────────────────────────────
def show_logs(days=7):
    """显示最近 N 天的抓取日志。"""
    from datetime import timedelta
    session = get_session()
    since = datetime.now() - timedelta(days=days)
    logs = (
        session.query(CrawlLog, University.name)
        .join(University, CrawlLog.university_id == University.id)
        .filter(CrawlLog.started_at >= since)
        .order_by(CrawlLog.started_at.desc())
        .all()
    )
    print("\n=== 近%d天抓取日志 ===" % days)
    for log, uname in logs:
        duration = ""
        if log.started_at and log.finished_at:
            secs = (log.finished_at - log.started_at).total_seconds()
            duration = " %.0fs" % secs
        print("  %s  %s  [%s]  %s  majors=%d depts=%d profs=%d%s" % (
            log.started_at.strftime("%m-%d %H:%M"),
            uname,
            log.status.ljust(7),
            log.crawler_name.ljust(10),
            log.majors_count or 0,
            log.depts_count or 0,
            log.profs_count or 0,
            duration,
        ))
    session.close()


if __name__ == "__main__":
    import sys as _sys
    if "--log" in _sys.argv:
        show_logs()
    elif "--all" in _sys.argv:
        crawl_all(force="--force" in _sys.argv)
    else:
        limit = None
        for a in _sys.argv[1:]:
            if a.isdigit():
                limit = int(a)
                break
        crawl_all(limit=limit, force="--force" in _sys.argv)

# 在底部导入定制爬虫，触发 @register 装饰器（避免循环引用）
from core.crawler import tju  # noqa: E402,F401
from core.crawler import tsinghua  # noqa: E402,F401
from core.crawler import pku  # noqa: E402,F401
from core.crawler import zju  # noqa: E402,F401
from core.crawler import sjtu  # noqa: E402,F401
from core.crawler import buaa  # noqa: E402,F401
from core.crawler import nju  # noqa: E402,F401
from core.crawler import scu  # noqa: E402,F401
from core.crawler import whu  # noqa: E402,F401
from core.crawler import lzu  # noqa: E402,F401
from core.crawler import tongji  # noqa: E402,F401
from core.crawler import sdu  # noqa: E402,F401
from core.crawler import bupt  # noqa: E402,F401
from core.crawler import cupl  # noqa: E402,F401
from core.crawler import fallback  # noqa: E402,F401
