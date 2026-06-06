#!/usr/bin/env python3
"""导入购买的天津录取数据xlsx → SQLite（星型模型）。

- universities_purchased: 大学维度（1036所）
- majors_purchased: 专业维度（每大学×每招生专业）
- admission_data_purchased: 录取事实（12,100行）
"""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import openpyxl
from sqlalchemy import text as _sql
from core.models import (
    UniversityPurchased, MajorPurchased, AdmissionDataPurchased,
    init_db, get_session, engine,
)

XLSX_PATH = "5-天津2026.xlsx"


# ─── xlsx列索引 → 字段名 ─────────────────────────────────
UNIVERSITY_COLS = [
    (6,  "university_code"),     # 院校代码
    (7,  "university_name"),     # 院校名称
    (45, "uni_province"),        # 所在省
    (46, "uni_city"),            # 城市
    (47, "city_level"),          # 城市水平标签
    (48, "uni_tags"),            # 院校标签
    (49, "uni_level"),           # 院校水平
    (50, "history_renamed"),     # 更名合并转设
    (51, "affiliation"),         # 隶属单位
    (52, "uni_type"),            # 类型
    (53, "ownership"),           # 公私性质
    (54, "edu_level"),           # 本科/专科
    (55, "baoyan_rate"),         # 保研率
    (56, "uni_rank"),            # 院校排名
    (57, "transfer_policy"),     # 转专业情况
    (58, "master_count"),        # 全校硕士专业数
    (59, "master_majors"),       # 全校硕士专业
    (60, "doctor_count"),        # 全校博士专业数
    (61, "doctor_majors"),       # 全校博士专业
    (62, "enrollment_plan_url"), # 招生章程
    (63, "ruanke_grade"),        # 软科评级
    (64, "ruanke_rank"),         # 软科排名
]

MAJOR_COLS = [
    (11, "major_code"),          # 专业代码
    (12, "major_full_name"),     # 专业全称
    (13, "major_name"),          # 专业名称
    (14, "major_notes"),         # 专业备注
    (15, "subject_requirement"), # 选科要求
    (16, "major_level"),         # 专业层次
    (22, "discipline"),          # 门类
    (23, "major_category"),      # 专业类
    (24, "is_new"),              # 新增
    (66, "major_level_tag"),     # 专业水平
    (67, "major_master"),        # 本专业硕士点
    (68, "major_doctor"),        # 本专业博士点
]

ADMISSION_COLS = [
    (0,  "student_type"),
    (1,  "year"),
    (2,  "province"),
    (3,  "subject_category"),
    (4,  "batch"),
    (5,  "plan_category"),
    (17, "planned_count"),
    (18, "years"),
    (19, "tuition"),
    (20, "group_majors"),
    (21, "group_planned_count"),
    (25, "g2025_admit_count"),
    (26, "g2025_min_score"),
    (27, "g2025_min_rank"),
    (28, "y2025_admit_count"),
    (29, "y2025_min_score"),
    (30, "y2025_min_rank"),
    (31, "y2025_avg_score"),
    (32, "y2025_avg_rank"),
    (33, "y2025_max_score"),
    (34, "y2025_max_rank"),
    (35, "y2024_admit_count"),
    (36, "y2024_min_score"),
    (37, "y2024_min_rank"),
    (38, "y2024_old_batch"),
    (39, "y2024_plan_result"),
    (40, "y2023_admit_count"),
    (41, "y2023_min_score"),
    (42, "y2023_min_rank"),
    (43, "y2023_old_batch"),
    (44, "y2023_plan_result"),
]


def safe_int(v):
    if v is None: return None
    try: return int(v)
    except: return None


def safe_float(v):
    if v is None: return None
    try: return float(v)
    except: return None


def safe_str(v):
    if v is None: return None
    s = str(v).strip()
    return s if s else None


def build_row_dict(row, col_map):
    d = {}
    for idx, field in col_map:
        raw = row[idx]
        # 整数列
        if field in ("year", "planned_count", "years", "tuition",
                     "group_planned_count", "uni_rank",
                     "master_count", "doctor_count", "ruanke_rank",
                     "g2025_admit_count", "g2025_min_score", "g2025_min_rank",
                     "y2025_admit_count", "y2025_min_score", "y2025_min_rank",
                     "y2025_max_score", "y2025_max_rank",
                     "y2024_admit_count", "y2024_min_score", "y2024_min_rank",
                     "y2024_plan_result",
                     "y2023_admit_count", "y2023_min_score", "y2023_min_rank",
                     "y2023_plan_result"):
            d[field] = safe_int(raw)
        elif field in ("baoyan_rate", "y2025_avg_score", "y2025_avg_rank"):
            d[field] = safe_float(raw)
        else:
            d[field] = safe_str(raw)
    return d


def main():
    t0 = time.time()
    init_db()

    wb = openpyxl.load_workbook(XLSX_PATH, data_only=True)
    ws = wb[wb.sheetnames[0]]
    total_rows = ws.max_row - 2

    # ── 第1步：提取大学维度 ─────────────────────────────────
    print("第1步：提取大学维度...")
    univ_map = {}  # university_code → dict
    for row in ws.iter_rows(min_row=3, values_only=True):
        code = safe_str(row[6])
        if not code:
            continue
        if code not in univ_map:
            univ_map[code] = build_row_dict(row, UNIVERSITY_COLS)

    # 批量插入大学
    univ_code_to_id = {}
    session = get_session()
    for code, d in univ_map.items():
        u = UniversityPurchased(**d)
        session.add(u)
        session.flush()  # 获取id
        univ_code_to_id[code] = u.id
    session.commit()
    print(f"  大学: {len(univ_map)} 所")
    session.close()

    # ── 第2步：提取专业维度 ─────────────────────────────────
    print("第2步：提取专业维度...")
    major_keys = set()  # (university_code, major_code)
    major_rows = []     # (university_code, major_dict)
    for row in ws.iter_rows(min_row=3, values_only=True):
        uc = safe_str(row[6])
        mc = safe_str(row[11])
        if not uc or not mc:
            continue
        key = (uc, mc)
        if key not in major_keys:
            major_keys.add(key)
            d = build_row_dict(row, MAJOR_COLS)
            major_rows.append((uc, d))

    major_id_map = {}  # (university_code, major_code) → major.id
    session = get_session()
    for uc, d in major_rows:
        uid = univ_code_to_id.get(uc)
        if not uid:
            continue
        m = MajorPurchased(university_id=uid, **d)
        session.add(m)
        session.flush()
        major_id_map[(uc, d["major_code"])] = m.id
    session.commit()
    print(f"  专业: {len(major_rows)} 个")
    session.close()

    # ── 第3步：导入录取事实表 ──────────────────────────────
    print("第3步：导入录取事实表...")
    session = get_session()
    BATCH = 500
    count = 0
    batch = []

    for row in ws.iter_rows(min_row=3, values_only=True):
        uc = safe_str(row[6])
        mc = safe_str(row[11])
        uid = univ_code_to_id.get(uc)
        if not uid:
            continue
        mid = major_id_map.get((uc, mc))
        if not mid:
            continue

        d = build_row_dict(row, ADMISSION_COLS)
        d["university_id"] = uid
        d["major_id"] = mid

        batch.append(AdmissionDataPurchased(**d))
        count += 1

        if len(batch) >= BATCH:
            session.add_all(batch)
            session.commit()
            print(f"  已导入 {count}/{total_rows}", end="\r")
            batch = []

    if batch:
        session.add_all(batch)
        session.commit()

    session.close()
    elapsed = time.time() - t0
    print(f"\n完成! 大学={len(univ_map)} 专业={len(major_rows)} 录取={count}条, 耗时{elapsed:.1f}秒")


if __name__ == "__main__":
    main()
