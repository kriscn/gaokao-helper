"""购买天津数据的分析引擎 — 专业级录取预测 + 冲稳保。

将 PurchasedAdmission 星型模型数据接入 analysis.py 的 AdmissionRecord，
利用 5070 条专业级位次记录（2023-2025 三年）做概率计算。
"""
from collections import defaultdict
from typing import Optional

from core.analysis import (
    AdmissionRecord, PlanItem, VolunteerPlan,
    ProbabilityCalculator, RankTrendAnalyzer, PlanGenerator,
    match_subject_requirement,
)
from core.models import (
    University, UniversityTag, UniversityPurchased,
    MajorPurchased, AdmissionDataPurchased,
    get_session,
)


# ─── 数据加载 ─────────────────────────────────────────────────
def load_admission_records(
    batch: Optional[list[str]] = None,
    subject_req: Optional[list[str]] = None,
    uni_type: Optional[list[str]] = None,
    rank_2025_max: Optional[int] = None,
) -> list[AdmissionRecord]:
    """将购买数据加载为 AdmissionRecord 列表，每条产生多条记录（每有数据的年份一条）。

    Args:
        batch: 批次筛选，如 ["本科批A阶段"]
        subject_req: 选科要求筛选，如 ["物理+化学"]
        uni_type: 院校类型，如 ["理工", "综合"]
        rank_2025_max: 2025最低位次上限
    """
    session = get_session()
    q = session.query(AdmissionDataPurchased).join(
        UniversityPurchased, AdmissionDataPurchased.university_id == UniversityPurchased.id
    ).join(
        MajorPurchased, AdmissionDataPurchased.major_id == MajorPurchased.id
    )

    if batch:
        q = q.filter(AdmissionDataPurchased.batch.in_(batch))
    if subject_req:
        q = q.filter(MajorPurchased.subject_requirement.in_(subject_req))
    if uni_type:
        q = q.filter(UniversityPurchased.uni_type.in_(uni_type))
    if rank_2025_max:
        q = q.filter(AdmissionDataPurchased.y2025_min_rank <= rank_2025_max)

    records = []
    for row in q.yield_per(500):
        uni_name = row.university.university_name if row.university else ""
        major_name = row.major.major_full_name if row.major else ""
        subject_req_str = row.major.subject_requirement if row.major else ""

        # 每年一条记录
        yearly_data = [
            (2025, row.y2025_min_rank, row.y2025_min_score,
             row.y2025_avg_score, row.y2025_avg_rank,
             row.y2025_max_score, row.y2025_max_rank,
             row.y2025_admit_count),
            (2024, row.y2024_min_rank, row.y2024_min_score,
             None, None, None, None,
             row.y2024_admit_count),
            (2023, row.y2023_min_rank, row.y2023_min_score,
             None, None, None, None,
             row.y2023_admit_count),
        ]

        for year, mn_rank, mn_score, avg_s, avg_r, mx_s, mx_r, admit_cnt in yearly_data:
            if mn_rank is None and mn_score is None:
                continue
            records.append(AdmissionRecord(
                university=uni_name,
                university_id=row.university_id or 0,
                major=major_name,
                major_id=row.major_id or 0,
                year=year,
                min_rank=mn_rank,
                min_score=mn_score,
                avg_score=avg_s,
                avg_rank=avg_r,
                max_score=mx_s,
                max_rank=mx_r,
                actual_count=admit_cnt,
                planned_count=row.planned_count,
                subject_requirement=subject_req_str,
                batch=row.batch,
                province="天津",
            ))

    session.close()
    return records


def load_university_info(uni_ids: set[int]) -> dict[int, dict]:
    """批量加载大学信息。"""
    if not uni_ids:
        return {}
    session = get_session()
    unis = session.query(UniversityPurchased).filter(
        UniversityPurchased.id.in_(uni_ids)
    ).all()
    result = {}
    for u in unis:
        result[u.id] = {
            "name": u.university_name,
            "city": u.uni_city,
            "type": u.uni_type,
            "tags": u.uni_tags,
            "baoyan_rate": u.baoyan_rate,
            "ruanke_rank": u.ruanke_rank,
            "ownership": u.ownership,
            "city_level": u.city_level,
        }
    session.close()
    return result


# ─── 天津智能推荐 ────────────────────────────────────────────
def tianjin_plan(
    candidate_rank: int,
    subject_choice: str = "",
    batch: list[str] = None,
    uni_types: list[str] = None,
    reach_n: int = 10,
    match_n: int = 20,
    safety_n: int = 10,
) -> VolunteerPlan:
    """基于购买数据的天津志愿推荐（专业级）。

    Args:
        candidate_rank: 考生位次
        subject_choice: 选科组合，如 "物理+化学+生物"
        batch: 批次筛选，默认本科批A阶段
        uni_types: 院校类型筛选
    """
    if batch is None:
        batch = ["本科批A阶段"]

    all_records = load_admission_records(
        batch=batch,
        uni_type=uni_types,
    )

    # 选科过滤
    if subject_choice:
        subjects_set = set(subject_choice.replace("+", " ").split())
        all_records = [
            r for r in all_records
            if match_subject_requirement(subjects_set, r.subject_requirement)
        ]

    generator = PlanGenerator(candidate_rank=candidate_rank)
    plan = generator.generate(
        all_records,
        reach_count=reach_n,
        match_count=match_n,
        safety_count=safety_n,
    )

    # 附加大学信息
    if plan.items:
        uni_ids = {item.university_id for item in plan.items}
        uni_info = load_university_info(uni_ids)
        for item in plan.items:
            info = uni_info.get(item.university_id, {})
            item.trend_detail += (
                f" | {info.get('city', '')} {info.get('type', '')}"
                f" {'保研' + str(info.get('baoyan_rate', '')) if info.get('baoyan_rate') else ''}"
            )

    return plan


def get_stats() -> dict:
    """返回购买数据的统计概览。"""
    session = get_session()
    stats = {
        "universities": session.query(UniversityPurchased).count(),
        "majors": session.query(MajorPurchased).count(),
        "records": session.query(AdmissionDataPurchased).count(),
        "with_2025": session.query(AdmissionDataPurchased).filter(
            AdmissionDataPurchased.y2025_min_rank.isnot(None)).count(),
        "with_3year": session.query(AdmissionDataPurchased).filter(
            AdmissionDataPurchased.y2025_min_rank.isnot(None),
            AdmissionDataPurchased.y2024_min_rank.isnot(None),
            AdmissionDataPurchased.y2023_min_rank.isnot(None),
        ).count(),
        "batches": [r[0] for r in
                     session.query(AdmissionDataPurchased.batch).distinct().order_by(AdmissionDataPurchased.batch).all()],
    }
    session.close()
    return stats


# ─── 职业发展标签查询 ──────────────────────────────────────────
def load_career_tags(uni_names: set[str]) -> dict[str, dict]:
    """批量加载大学职业发展标签（跨表匹配购买数据 + 自建标签）。

    Args:
        uni_names: 大学名称集合

    Returns:
        {university_name: {
            "tags": ["选调生", "国家电网校招", "华为校招"],
            "baoyan_rate": 0.35,
            "uni_level": "原电力部直属/卓越工程师",
        }}
    """
    if not uni_names:
        return {}
    session = get_session()

    # 1. 从 UniversityPurchased 获取保研率/院校水平
    purchased_rows = session.query(UniversityPurchased).filter(
        UniversityPurchased.university_name.in_(uni_names)
    ).all()
    pu_map = {p.university_name: p for p in purchased_rows}

    # 2. 从 University + UniversityTag 获取就业标签（通过名称匹配）
    tag_rows = session.query(UniversityTag.tag, University.name).join(
        University, UniversityTag.university_id == University.id
    ).filter(
        University.name.in_(uni_names)
    ).all()
    tag_map = defaultdict(list)
    for tag, name in tag_rows:
        tag_map[name].append(tag)

    # 3. 组装结果
    result = {}
    for name in uni_names:
        p = pu_map.get(name)
        entry = {
            "tags": tag_map.get(name, []),
            "baoyan_rate": p.baoyan_rate if p else None,
            "uni_level": p.uni_level or "" if p else "",
        }
        result[name] = entry

    session.close()
    return result


def has_career_tag(name: str, tag: str, career_data: dict) -> bool:
    """检查某大学是否包含指定职业标签。"""
    info = career_data.get(name, {})
    return tag in info.get("tags", [])


def get_career_path_summary(uni_names: set[str],
                            career_data: dict) -> dict[str, list[str]]:
    """按职业路径分组返回大学列表。"""
    paths: dict[str, list[str]] = {
        "选调生": [],
        "国家电网": [],
        "华为": [],
        "高保研率": [],
    }
    for name in sorted(uni_names):
        info = career_data.get(name, {})
        tags = info.get("tags", [])
        if "选调生" in tags:
            paths["选调生"].append(name)
        if "国家电网校招" in tags:
            paths["国家电网"].append(name)
        if "华为校招" in tags:
            paths["华为"].append(name)
        br = info.get("baoyan_rate")
        if br and br >= 0.20:
            paths["高保研率"].append(name)
    return paths
