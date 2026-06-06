#!/usr/bin/env python3
"""迁移购买数据集 → 主表（星型模型 → 合并模式）。

将 UniversityPurchased / MajorPurchased / AdmissionDataPurchased
的数据合并到 University / AdmissionScore 主表中。

用法:
  .venv/Scripts/python scripts/migrate_purchased.py [--dry-run]
"""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text as _sql, inspect
from core.models import (
    University, AdmissionScore,
    UniversityPurchased, MajorPurchased, AdmissionDataPurchased,
    get_session, engine, Base
)

DRY_RUN = "--dry-run" in sys.argv


def log(msg):
    print(f"  {'[DRY-RUN]' if DRY_RUN else '[MIGRATE]'} {msg}")


def run_sql(sql, force=False):
    if DRY_RUN and not force:
        log(f"SQL: {sql}")
        return
    with engine.connect() as conn:
        conn.execute(_sql(sql))
        conn.commit()


def column_exists(table, col):
    """检查表中是否已有某列。"""
    insp = inspect(engine)
    cols = [c["name"] for c in insp.get_columns(table)]
    return col in cols


# ─── 要新增的 University 列 ───────────────────────────────
UNIV_NEW_COLS = [
    ("university_code", "VARCHAR(20)"),
    ("baoyan_rate", "FLOAT"),
    ("ruanke_grade", "VARCHAR(10)"),
    ("ruanke_rank", "INTEGER"),
    ("city_level", "VARCHAR(30)"),
    ("affiliation", "VARCHAR(50)"),
    ("uni_type", "VARCHAR(20)"),
    ("ownership", "VARCHAR(10)"),
    ("edu_level", "VARCHAR(10)"),
    ("transfer_policy", "TEXT"),
    ("master_count", "INTEGER"),
    ("master_majors", "TEXT"),
    ("doctor_count", "INTEGER"),
    ("doctor_majors", "TEXT"),
    ("enrollment_plan_url", "VARCHAR(500)"),
    ("history_renamed", "VARCHAR(100)"),
    ("uni_rank", "INTEGER"),
]

ADMISSION_NEW_COLS = [
    ("group_min_score", "INTEGER"),
    ("group_min_rank", "INTEGER"),
    ("source", "VARCHAR(20)"),
]


def add_missing_columns():
    """为已有表添加缺失的列（总是执行，不依赖DRY_RUN）。"""
    print("\n第0步：补充缺失列...")

    for col, dtype in UNIV_NEW_COLS:
        if not column_exists("universities", col):
            run_sql(f'ALTER TABLE universities ADD COLUMN {col} {dtype}', force=True)
            log(f"universities 添加列: {col}")

    for col, dtype in ADMISSION_NEW_COLS:
        if not column_exists("admission_scores", col):
            run_sql(f'ALTER TABLE admission_scores ADD COLUMN {col} {dtype}', force=True)
            log(f"admission_scores 添加列: {col}")


def normalize_name(name):
    """标准化大学名称用于匹配。"""
    if not name:
        return ""
    n = name.strip()
    # 统一括号
    n = n.replace("（", "(").replace("）", ")")
    n = n.replace("（", "(").replace("）", ")")
    # 去掉'市'字后缀
    for city in ["北京市", "天津市", "上海市", "重庆市"]:
        if n.startswith(city) and len(n) > len(city):
            n = n[len(city):]
            break
    return n


def migrate_universities():
    """将 UniversityPurchased → University 合并。"""
    print("\n第1步：合并大学数据...")
    s = get_session()

    # 构建购买数据字典 {normalized_name: UniversityPurchased}
    purchased = {}
    for u in s.query(UniversityPurchased).all():
        key = normalize_name(u.university_name)
        purchased[key] = u

    # 遍历原始大学，补充字段
    matched = 0
    unmatched_orig = []
    for u in s.query(University).all():
        key = normalize_name(u.name)
        pu = purchased.get(key)
        if pu is None:
            unmatched_orig.append(u.name)
            continue

        u.university_code = pu.university_code
        u.baoyan_rate = pu.baoyan_rate
        u.ruanke_grade = pu.ruanke_grade
        u.ruanke_rank = pu.ruanke_rank
        u.city_level = pu.city_level
        u.affiliation = pu.affiliation
        u.uni_type = pu.uni_type
        u.ownership = pu.ownership
        u.edu_level = pu.edu_level
        u.transfer_policy = pu.transfer_policy
        u.master_count = pu.master_count
        u.master_majors = pu.master_majors
        u.doctor_count = pu.doctor_count
        u.doctor_majors = pu.doctor_majors
        u.enrollment_plan_url = pu.enrollment_plan_url
        u.history_renamed = pu.history_renamed
        u.uni_rank = pu.uni_rank
        matched += 1

    if unmatched_orig:
        log(f"未匹配的原始大学({len(unmatched_orig)}所): {unmatched_orig}")

    if not DRY_RUN:
        s.commit()

    log(f"已匹配并更新: {matched} 所")

    # ── 补充购买数据中有但原始表中没有的大学 ──
    orig_norm = set(normalize_name(u.name) for u in s.query(University).all())
    new_count = 0
    for key, pu in purchased.items():
        if key in orig_norm:
            continue
        if key == "":
            continue
        u = University(
            name=pu.university_name,
            university_code=pu.university_code,
            province=pu.uni_province,
            city=pu.uni_city,
            city_level=pu.city_level,
            baoyan_rate=pu.baoyan_rate,
            ruanke_grade=pu.ruanke_grade,
            ruanke_rank=pu.ruanke_rank,
            affiliation=pu.affiliation,
            uni_type=pu.uni_type,
            ownership=pu.ownership,
            edu_level=pu.edu_level,
            transfer_policy=pu.transfer_policy,
            master_count=pu.master_count,
            master_majors=pu.master_majors,
            doctor_count=pu.doctor_count,
            doctor_majors=pu.doctor_majors,
            enrollment_plan_url=pu.enrollment_plan_url,
            history_renamed=pu.history_renamed,
            uni_rank=pu.uni_rank,
        )
        # 从标签判断985/211/双一流
        if pu.uni_tags:
            u.level_985 = 1 if "985" in pu.uni_tags else 0
            u.level_211 = 1 if "211" in pu.uni_tags else 0
            u.level_dual = 1 if "双一流" in pu.uni_tags else 0
        s.add(u)
        new_count += 1

    if not DRY_RUN:
        s.commit()

    log(f"新增大学: {new_count} 所（来自购买数据）")
    s.close()

    return matched, new_count


def build_uni_id_map():
    """构建 purchased.university_code → university.id 的映射。

    同时返回 purchased_id → university.id 的辅助映射。
    """
    s = get_session()
    code_map = {}
    id_map = {}
    for u in s.query(University).filter(University.university_code != None).all():
        code_map[u.university_code] = u.id
    # 构建 purchased PK → university.id 映射
    for pu in s.query(UniversityPurchased).all():
        uid = code_map.get(pu.university_code)
        if uid is not None:
            id_map[pu.id] = uid
    s.close()
    return id_map


def migrate_admission_data():
    """将 AdmissionDataPurchased → AdmissionScore 迁移。

    购买数据中每行包含3年数据(2023/2024/2025)，拆成3行存入 AdmissionScore。
    """
    print("\n第2步：迁移录取数据...")

    purchased_id_to_uid = build_uni_id_map()
    s = get_session()
    total = s.query(AdmissionDataPurchased).count()
    log(f"购买录取数据总量: {total} 条")

    # 检查已导入的条数（粗略去重检查）
    existing_count = s.query(AdmissionScore).filter(
        AdmissionScore.source == "purchased"
    ).count()
    if existing_count > 0:
        log(f"已导入 {existing_count} 条（source='purchased'），跳过重复导入")
        s.close()
        return 0

    BATCH = 500
    count = 0
    batch = []

    for ad in s.query(AdmissionDataPurchased).yield_per(BATCH):
        uid = purchased_id_to_uid.get(ad.university_id)
        if uid is None:
            continue

        major_name = ad.major.major_name if ad.major else None

        # 2025年数据
        if ad.y2025_min_score is not None or ad.y2025_min_rank is not None:
            batch.append(AdmissionScore(
                university_id=uid, province="天津", year=2025,
                category=ad.subject_category, batch=ad.batch,
                major_name=major_name, major_group=None,
                subject_requirement=ad.major.subject_requirement if ad.major else None,
                planned_count=ad.planned_count,
                min_score=ad.y2025_min_score, min_rank=ad.y2025_min_rank,
                avg_score=ad.y2025_avg_score, avg_rank=ad.y2025_avg_rank,
                max_score=ad.y2025_max_score, max_rank=ad.y2025_max_rank,
                group_min_score=ad.g2025_min_score,
                group_min_rank=ad.g2025_min_rank,
                notes=ad.major.major_notes if ad.major else None,
                source="purchased",
            ))

        # 2024年数据
        if ad.y2024_min_score is not None or ad.y2024_min_rank is not None:
            batch.append(AdmissionScore(
                university_id=uid, province="天津", year=2024,
                category=ad.subject_category, batch=ad.batch or ad.y2024_old_batch,
                major_name=major_name, major_group=None,
                subject_requirement=ad.major.subject_requirement if ad.major else None,
                planned_count=ad.y2024_plan_result,
                min_score=ad.y2024_min_score, min_rank=ad.y2024_min_rank,
                group_min_score=ad.g2025_min_score,
                group_min_rank=ad.g2025_min_rank,
                notes=ad.major.major_notes if ad.major else None,
                source="purchased",
            ))

        # 2023年数据
        if ad.y2023_min_score is not None or ad.y2023_min_rank is not None:
            batch.append(AdmissionScore(
                university_id=uid, province="天津", year=2023,
                category=ad.subject_category, batch=ad.batch or ad.y2023_old_batch,
                major_name=major_name, major_group=None,
                subject_requirement=ad.major.subject_requirement if ad.major else None,
                planned_count=ad.y2023_plan_result,
                min_score=ad.y2023_min_score, min_rank=ad.y2023_min_rank,
                group_min_score=ad.g2025_min_score,
                group_min_rank=ad.g2025_min_rank,
                notes=ad.major.major_notes if ad.major else None,
                source="purchased",
            ))

        count += 1

        if len(batch) >= BATCH:
            if not DRY_RUN:
                s.add_all(batch)
                s.commit()
            log(f"  已迁移 {count}/{total}")
            batch = []

    if batch:
        if not DRY_RUN:
            s.add_all(batch)
            s.commit()
        log(f"  已迁移 {count}/{total}")

    s.close()
    log(f"总计导入录取记录: {count * 3} 条 (3年拆分)")
    return count


def main():
    t0 = time.time()

    # 先确保新列存在
    add_missing_columns()

    # 迁移大学
    matched, new_unis = migrate_universities()

    # 迁移录取数据
    adm_count = migrate_admission_data()

    # 总结
    s = get_session()
    total_unis = s.query(University).count()
    total_scores = s.query(AdmissionScore).count()
    purchased_scores = s.query(AdmissionScore).filter(
        AdmissionScore.source == "purchased"
    ).count()
    s.close()

    elapsed = time.time() - t0
    action = "试运行" if DRY_RUN else "完成"
    print(f"\n{'='*50}")
    print(f"{action}！耗时 {elapsed:.1f}秒")
    print(f"  大学总数: {total_unis} (匹配更新{matched}, 新增{new_unis})")
    print(f"  录取记录总数: {total_scores} (购买数据来源: {purchased_scores})")
    print(f"{'='*50}")


if __name__ == "__main__":
    main()
