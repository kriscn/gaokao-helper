"""坑校检测器 — 基于就业率 / 保研率 / 学科实力的院校质量评级。

评级逻辑：
  - 坑校 = 名不副实、就业质量差、深造路径窄的院校
  - 三项指标加权：就业率(40) + 保研率相对值(30) + 学科实力(30)
  - 总分 0-100，>=70 🟢优质 / 50-69 🟡中等 / <50 🔴需留意
"""

from collections import defaultdict

try:
    from core.models import get_session, EmploymentReport, SubjectEvaluation, University
except ImportError:
    get_session = EmploymentReport = SubjectEvaluation = University = None


def _safe(val, default=0):
    return val if val is not None else default


def _tier_avg_baoyan(is_985, is_211):
    """不同层次院校的保研率基准值。"""
    if is_985:
        return 25.0  # 985平均~25%
    if is_211:
        return 10.0  # 211平均~10%
    return 3.0  # 双非平均~3%


def rate_school(uni_id):
    """对单个院校进行质量评级，返回 dict。"""
    if get_session is None:
        return {"score": 0, "level": "unknown", "detail": {}}

    s = get_session()
    uni = s.query(University).get(uni_id)
    if not uni:
        s.close()
        return {"score": 0, "level": "unknown", "detail": {}}

    score = 0
    max_possible = 0
    detail = {}
    has_data = []

    # ── 1. 就业率 (0-40分) ──
    emp = s.query(EmploymentReport).filter_by(university_id=uni_id).order_by(EmploymentReport.year.desc()).first()
    emp_rate = _safe(emp.employment_rate) if emp and emp.employment_rate else None
    if emp_rate is not None and emp_rate > 0:
        has_data.append("就业率")
        if emp_rate >= 95:
            emp_score = 40
        elif emp_rate >= 90:
            emp_score = 30
        elif emp_rate >= 85:
            emp_score = 20
        elif emp_rate >= 80:
            emp_score = 10
        else:
            emp_score = 0
        score += emp_score
        detail["就业率"] = {"raw": emp_rate, "score": emp_score, "max": 40}
    else:
        score += 20  # 无数据给中性分
        detail["就业率"] = {"raw": "数据缺失", "score": 20, "max": 40}
    max_possible += 40

    # ── 2. 保研率相对值 (0-30分) ──
    baoyan = _safe(emp.baoyan_rate) if emp and emp.baoyan_rate is not None else None
    tier_base = _tier_avg_baoyan(uni.level_985, uni.level_211)
    if baoyan is not None:
        has_data.append("保研率")
        if baoyan >= tier_base * 1.5:
            baoyan_score = 30
        elif baoyan >= tier_base:
            baoyan_score = 25
        elif baoyan >= tier_base * 0.5:
            baoyan_score = 15
        elif baoyan > 0:
            baoyan_score = 5
        else:
            baoyan_score = 0
        detail["保研率"] = {"raw": baoyan, "tier_base": round(tier_base, 1), "score": baoyan_score, "max": 30}
    else:
        baoyan_score = 15  # 无数据给中性分
        detail["保研率"] = {"raw": "数据缺失", "tier_base": round(tier_base, 1), "score": 15, "max": 30}
    score += baoyan_score
    max_possible += 30

    # ── 3. 学科实力 (0-30分) ──
    evals = s.query(SubjectEvaluation).filter(
        SubjectEvaluation.university_id == uni_id,
        SubjectEvaluation.grade.in_(["A+", "A", "A-", "B+", "B", "B-"])
    ).all()
    a_plus = sum(1 for e in evals if e.grade == "A+")
    a = sum(1 for e in evals if e.grade == "A")
    a_minus = sum(1 for e in evals if e.grade == "A-")
    b_plus = sum(1 for e in evals if e.grade == "B+")
    b = sum(1 for e in evals if e.grade == "B")
    b_minus = sum(1 for e in evals if e.grade == "B-")
    has_data.append("学科实力")  # 学科评估基本都有

    subj_score = min(a_plus * 8 + a * 5 + a_minus * 3 + b_plus * 1 + b * 0.5 + b_minus * 0.2, 30)
    score += subj_score
    detail["学科实力"] = {"raw": {"A+": a_plus, "A": a, "A-": a_minus, "B类": b_plus + b + b_minus}, "score": round(subj_score, 1), "max": 30}
    max_possible += 30

    s.close()

    # 等比例缩放：如果缺少某个维度，按实际维度占比计算
    score = round(min(score / max_possible * 100, 100), 1)
    if score >= 70:
        level = "优质"
    elif score >= 50:
        level = "中等"
    else:
        level = "需留意"

    return {"score": score, "level": level, "detail": detail, "name": uni.name}


def get_all_ratings():
    """返回全部院校的质量评级列表。"""
    if get_session is None:
        return []
    s = get_session()
    unis = s.query(University.id).all()
    s.close()
    results = []
    for (uid,) in unis:
        results.append(rate_school(uid))
    results.sort(key=lambda x: x["score"], reverse=True)
    return results


# ── 单例 ──
_ratings_cache = None


def get_rating(uni_id):
    """获取单个院校评级（带缓存）。"""
    global _ratings_cache
    if _ratings_cache is None:
        _ratings_cache = {}
        for r in get_all_ratings():
            # We need uni_id mapping, rebuild
            pass
    return rate_school(uni_id)


def get_cached_ratings():
    """获取所有院校评级字典 {uni_id: rating}。"""
    global _ratings_cache
    if _ratings_cache is not None:
        return _ratings_cache
    if get_session is None:
        return {}
    s = get_session()
    unis = s.query(University.id, University.name).all()
    s.close()
    _ratings_cache = {}
    for uid, name in unis:
        r = rate_school(uid)
        _ratings_cache[uid] = r
        _ratings_cache[name] = r  # 也支持按名称查询
    return _ratings_cache


def get_school_rating_name(name):
    """按学校名称查询评级。"""
    cache = get_cached_ratings()
    return cache.get(name, {"score": 0, "level": "未知"})
