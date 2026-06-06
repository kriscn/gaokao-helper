#!/usr/bin/env python3
"""种子数据 — 填充重点大学初始数据，方便体验。"""
import sys
import os

import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.models import init_db, get_session, University, SubjectEvaluation, EmploymentReport, Department
from core.models import UndergradMajor, GraduateMajor, Professor, CrawlConfig, CrawlLog

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

# 加载所有985大学基本信息
with open(os.path.join(DATA_DIR, "universities_985.json"), "r", encoding="utf-8") as f:
    UNIVERSITIES_985 = json.load(f)

# 加载所有211大学基本信息（不含已经在985里的）
with open(os.path.join(DATA_DIR, "universities_211.json"), "r", encoding="utf-8") as f:
    UNIVERSITIES_211 = json.load(f)

# 加载双非双一流（非985非211但进了双一流的）
with open(os.path.join(DATA_DIR, "universities_shuangfei_shuangyiliu.json"), "r", encoding="utf-8") as f:
    UNIVERSITIES_SHUANGFEI = json.load(f)

# 覆盖/补充详细信息的大学（intro、招生网站等）
UNIVERSITIES_DETAIL = [
    {
        "name": "天津大学",
        "alias": "天大",
        "level_985": 1, "level_211": 1, "level_dual": 1, "is_dual_first_class": 1,
        "province": "天津市", "city": "天津市",
        "website": "www.tju.edu.cn",
        "enrollment_website": "zs.tju.edu.cn",
        "graduate_website": "yzb.tju.edu.cn",
        "established_year": 1895,
        "intro": "中国第一所现代大学，教育部直属全国重点大学，国家双一流A类建设高校。工科实力雄厚，化工连续五轮学科评估全国第一。",
    },
    {
        "name": "清华大学",
        "alias": "清华",
        "level_985": 1, "level_211": 1, "level_dual": 1, "is_dual_first_class": 1,
        "province": "北京市", "city": "北京市",
        "website": "www.tsinghua.edu.cn",
        "enrollment_website": "join-tsinghua.edu.cn",
        "graduate_website": "yz.tsinghua.edu.cn",
        "established_year": 1911,
        "intro": "中国最顶尖的高等学府之一，被誉为红色工程师的摇篮。工科、计算机、经管等领域全国领先。",
    },
    {
        "name": "上海交通大学",
        "alias": "上交",
        "level_985": 1, "level_211": 1, "level_dual": 1, "is_dual_first_class": 1,
        "province": "上海市", "city": "上海市",
        "website": "www.sjtu.edu.cn",
        "enrollment_website": "admissions.sjtu.edu.cn",
        "graduate_website": "yzb.sjtu.edu.cn",
        "established_year": 1896,
        "intro": "教育部直属、中央直管副部级建制的全国重点大学。船舶、机械、计算机、医学等学科实力突出。",
    },
    {
        "name": "浙江大学",
        "alias": "浙大",
        "level_985": 1, "level_211": 1, "level_dual": 1, "is_dual_first_class": 1,
        "province": "浙江省", "city": "杭州市",
        "website": "www.zju.edu.cn",
        "enrollment_website": "zdzsc.zju.edu.cn",
        "graduate_website": "yjsy.zju.edu.cn",
        "established_year": 1897,
        "intro": "教育部直属的综合性全国重点大学，学科覆盖面广，被誉为东方剑桥。计算机、控制、光学、农学等学科全国领先。",
    },
    {
        "name": "哈尔滨工业大学",
        "alias": "哈工大",
        "level_985": 1, "level_211": 1, "level_dual": 1, "is_dual_first_class": 1,
        "province": "黑龙江省", "city": "哈尔滨市",
        "website": "www.hit.edu.cn",
        "enrollment_website": "zsb.hit.edu.cn",
        "graduate_website": "yzb.hit.edu.cn",
        "established_year": 1920,
        "intro": "工业和信息化部直属重点大学，被誉为工程师的摇篮。航天、机器人、焊接等学科全国顶尖。",
    },
    {
        "name": "北京航空航天大学",
        "alias": "北航",
        "level_985": 1, "level_211": 1, "level_dual": 1, "is_dual_first_class": 1,
        "province": "北京市", "city": "北京市",
        "website": "www.buaa.edu.cn",
        "enrollment_website": "zs.buaa.edu.cn",
        "graduate_website": "yzb.buaa.edu.cn",
        "established_year": 1952,
        "intro": "工业和信息化部直属重点大学，航空航天、计算机、仪器科学等学科全国领先。",
    },
    {
        "name": "华中科技大学",
        "alias": "华科",
        "level_985": 1, "level_211": 1, "level_dual": 1, "is_dual_first_class": 1,
        "province": "湖北省", "city": "武汉市",
        "website": "www.hust.edu.cn",
        "enrollment_website": "zsb.hust.edu.cn",
        "graduate_website": "gszs.hust.edu.cn",
        "established_year": 1952,
        "intro": "教育部直属重点综合性大学，机械、光电、计算机、医学等学科实力突出，被誉为新中国高等教育发展的缩影。",
    },
    {
        "name": "西安交通大学",
        "alias": "西交",
        "level_985": 1, "level_211": 1, "level_dual": 1, "is_dual_first_class": 1,
        "province": "陕西省", "city": "西安市",
        "website": "www.xjtu.edu.cn",
        "enrollment_website": "zs.xjtu.edu.cn",
        "graduate_website": "yz.xjtu.edu.cn",
        "established_year": 1896,
        "intro": "教育部直属重点大学，C9联盟成员。电气、能动、机械、管理工程等学科全国领先。",
    },
    {
        "name": "电子科技大学",
        "alias": "成电",
        "level_985": 1, "level_211": 1, "level_dual": 1, "is_dual_first_class": 1,
        "province": "四川省", "city": "成都市",
        "website": "www.uestc.edu.cn",
        "enrollment_website": "zs.uestc.edu.cn",
        "graduate_website": "yz.uestc.edu.cn",
        "established_year": 1956,
        "intro": "教育部直属重点大学，国家双一流A类建设高校。电子科学与技术、信息与通信工程为A+学科。",
    },
]

# 合并基础数据+详细数据（详细数据覆盖基础数据）
def _merge_universities():
    basic = {}
    # 985 优先（数据更完整）
    for u in UNIVERSITIES_985:
        basic[u["name"]] = u
    # 211 补充（只加入不在985中的）
    for u in UNIVERSITIES_211:
        if u["name"] not in basic:
            basic[u["name"]] = u
    # 双非双一流补充（只加入不在985和211中的）
    for u in UNIVERSITIES_SHUANGFEI:
        if u["name"] not in basic:
            basic[u["name"]] = u
    # 详细条目覆盖
    for d in UNIVERSITIES_DETAIL:
        basic[d["name"]] = d
    return list(basic.values())


SUBJECT_EVALS = [
    ("天津大学", "化学工程与技术", 5, "A+"),
    ("天津大学", "管理科学与工程", 5, "A+"),
    ("天津大学", "仪器科学与技术", 5, "A+"),
    ("天津大学", "光学工程", 5, "A"),
    ("天津大学", "机械工程", 5, "A"),
    ("天津大学", "动力工程及工程热物理", 5, "A"),
    ("天津大学", "水利工程", 5, "A"),
    ("天津大学", "土木工程", 5, "A"),
    ("天津大学", "建筑学", 5, "A"),
    ("天津大学", "城乡规划学", 5, "A"),
    ("天津大学", "计算机科学与技术", 5, "A-"),
    ("天津大学", "软件工程", 5, "A-"),
    ("天津大学", "电气工程", 5, "A-"),
    ("天津大学", "电子科学与技术", 5, "A-"),
    ("天津大学", "材料科学与工程", 5, "A-"),
    ("天津大学", "船舶与海洋工程", 5, "A-"),
    ("天津大学", "环境科学与工程", 5, "A-"),
    ("天津大学", "生物医学工程", 5, "A-"),
    ("天津大学", "风景园林学", 5, "A-"),
    ("清华大学", "计算机科学与技术", 5, "A+"),
    ("清华大学", "电子科学与技术", 5, "A+"),
    ("清华大学", "机械工程", 5, "A+"),
    ("清华大学", "电气工程", 5, "A+"),
    ("清华大学", "建筑学", 5, "A+"),
    ("清华大学", "核科学与技术", 5, "A+"),
    ("清华大学", "控制科学与工程", 5, "A+"),
    ("清华大学", "软件工程", 5, "A+"),
    ("清华大学", "工商管理", 5, "A+"),
    ("清华大学", "材料科学与工程", 5, "A+"),
    ("清华大学", "化学工程与技术", 5, "A+"),
    ("清华大学", "环境科学与工程", 5, "A+"),
    ("清华大学", "土木工程", 5, "A+"),
    ("清华大学", "数学", 5, "A+"),
    ("清华大学", "物理学", 5, "A+"),
    ("上海交通大学", "船舶与海洋工程", 5, "A+"),
    ("上海交通大学", "机械工程", 5, "A+"),
    ("上海交通大学", "计算机科学与技术", 5, "A+"),
    ("上海交通大学", "材料科学与工程", 5, "A"),
    ("上海交通大学", "电子科学与技术", 5, "A"),
    ("上海交通大学", "软件工程", 5, "A-"),
    ("浙江大学", "计算机科学与技术", 5, "A+"),
    ("浙江大学", "软件工程", 5, "A+"),
    ("浙江大学", "控制科学与工程", 5, "A+"),
    ("浙江大学", "光学工程", 5, "A+"),
    ("浙江大学", "机械工程", 5, "A+"),
    ("浙江大学", "电气工程", 5, "A"),
    ("浙江大学", "材料科学与工程", 5, "A"),
    ("浙江大学", "电子科学与技术", 5, "A-"),
    ("哈尔滨工业大学", "机械工程", 5, "A+"),
    ("哈尔滨工业大学", "控制科学与工程", 5, "A+"),
    ("哈尔滨工业大学", "计算机科学与技术", 5, "A"),
    ("哈尔滨工业大学", "软件工程", 5, "A"),
    ("哈尔滨工业大学", "土木工程", 5, "A"),
    ("哈尔滨工业大学", "电气工程", 5, "A-"),
    ("哈尔滨工业大学", "电子科学与技术", 5, "A-"),
    ("北京航空航天大学", "计算机科学与技术", 5, "A+"),
    ("北京航空航天大学", "仪器科学与技术", 5, "A+"),
    ("北京航空航天大学", "控制科学与工程", 5, "A+"),
    ("北京航空航天大学", "机械工程", 5, "A"),
    ("北京航空航天大学", "电子科学与技术", 5, "A"),
    ("北京航空航天大学", "软件工程", 5, "A+"),
    ("华中科技大学", "机械工程", 5, "A+"),
    ("华中科技大学", "光学工程", 5, "A+"),
    ("华中科技大学", "计算机科学与技术", 5, "A"),
    ("华中科技大学", "电气工程", 5, "A"),
    ("华中科技大学", "电子科学与技术", 5, "A"),
    ("华中科技大学", "软件工程", 5, "A-"),
    ("西安交通大学", "电气工程", 5, "A+"),
    ("西安交通大学", "机械工程", 5, "A+"),
    ("西安交通大学", "动力工程及工程热物理", 5, "A+"),
    ("西安交通大学", "计算机科学与技术", 5, "A"),
    ("西安交通大学", "电子科学与技术", 5, "A-"),
    ("西安交通大学", "材料科学与工程", 5, "A-"),
    ("电子科技大学", "电子科学与技术", 5, "A+"),
    ("电子科技大学", "信息与通信工程", 5, "A+"),
    ("电子科技大学", "计算机科学与技术", 5, "A"),
    ("电子科技大学", "光学工程", 5, "A-"),
    ("电子科技大学", "软件工程", 5, "B+"),
]


DEPARTMENTS = {
    "天津大学": [
        {"name": "智能与计算学部",
         "website": "cic.tju.edu.cn",
         "intro": "涵盖计算机科学、人工智能、软件工程、网络空间安全等方向。拔尖班保研率90%。"},
        {"name": "电气自动化与信息工程学院",
         "website": "seea.tju.edu.cn",
         "intro": "电气工程、自动化、通信等。卓越班保研率80%，每年200+人进国家电网。"},
        {"name": "精仪与光电子工程学院",
         "website": "jyxy.tju.edu.cn",
         "intro": "仪器科学与技术A+，光学工程A。参与嫦娥、空间站等国家重大项目。"},
        {"name": "化工学院",
         "website": "chemeng.tju.edu.cn",
         "intro": "化学工程与技术A+（全国第一）。拥有国家重点实验室，与中石化、万华化学深度合作。"},
        {"name": "微电子学院",
         "website": "sme.tju.edu.cn",
         "intro": "微电子、集成电路。与中芯国际、华为海思联合培养，参与14nm芯片攻关。"},
        {"name": "建筑学院",
         "website": "arch.tju.edu.cn",
         "intro": "建筑老八校之一。建筑学、城乡规划学均为A类，本硕博贯通。"},
        {"name": "材料科学与工程学院",
         "website": "mse.tju.edu.cn",
         "intro": "材料科学与工程A-。新能源材料、超导材料前沿方向，SCI产出率全校第一。"},
    ],
    "清华大学": [
        {"name": "计算机科学与技术系", "website": "www.cs.tsinghua.edu.cn", "intro": ""},
        {"name": "电子工程系", "website": "www.ee.tsinghua.edu.cn", "intro": ""},
        {"name": "机械工程系", "website": "www.me.tsinghua.edu.cn", "intro": ""},
    ],
}


EMPLOYMENT = [
    {
        "university": "天津大学", "year": 2024,
        "total_undergrad": 4526, "employment_rate": 89.48,
        "domestic_graduate_rate": 55.21, "overseas_rate": 7.42,
        "baoyan_rate": 33.9, "baoyan_count": 1592,
        "top_employers": [
            {"name": "国家电网", "count": 211},
            {"name": "华为", "count": 202},
            {"name": "中国建筑", "count": 148},
            {"name": "中国电科", "count": 132},
            {"name": "中兴通讯", "count": 60},
        ]
    },
    {
        "university": "天津大学", "year": 2025,
        "total_undergrad": None, "employment_rate": None,
        "domestic_graduate_rate": None, "overseas_rate": None,
        "baoyan_rate": 32.63, "baoyan_count": 1545,
        "top_employers": None,
    },
]


def seed():
    init_db()
    session = get_session()

    for table in [Professor, GraduateMajor, UndergradMajor, EmploymentReport,
                  SubjectEvaluation, Department, University,
                  CrawlConfig, CrawlLog]:
        session.query(table).delete()
    session.commit()

    universities = _merge_universities()
    name_map = {}
    for u in universities:
        obj = University(**{k: v for k, v in u.items() if k != "departments"})
        session.add(obj)
        session.flush()
        name_map[u["name"]] = obj.id

    for uname, subject, rnd, grade in SUBJECT_EVALS:
        uid = name_map.get(uname)
        if uid:
            session.add(SubjectEvaluation(
                university_id=uid, subject_name=subject,
                round_number=rnd, grade=grade, year=2022 if rnd == 5 else 2017
            ))

    # 加载第四轮学科评估数据（补充更多学校）
    eval4_path = os.path.join(DATA_DIR, "subject_evaluations_4th.json")
    if os.path.exists(eval4_path):
        with open(eval4_path, "r", encoding="utf-8") as f:
            eval4_data = json.load(f)
        added = 0
        for row in eval4_data:
            uname, subject, grade, rnd = row[0], row[1], row[2], row[3]
            uid = name_map.get(uname)
            if uid:
                # 不覆盖已有的评估数据（已有的优先级高）
                exists = session.query(SubjectEvaluation).filter_by(
                    university_id=uid, subject_name=subject, round_number=rnd).first()
                if not exists:
                    session.add(SubjectEvaluation(
                        university_id=uid, subject_name=subject,
                        round_number=rnd, grade=grade, year=2017
                    ))
                    added += 1
        print("    [第四轮学科评估] 新增 %d 条" % added)

    dept_map = {}
    for uname, depts in DEPARTMENTS.items():
        uid = name_map.get(uname)
        if not uid:
            continue
        for d in depts:
            obj = Department(university_id=uid, **d)
            session.add(obj)
            session.flush()
            dept_map["%s_%s" % (uname, d["name"])] = obj.id

    for e in EMPLOYMENT:
        uid = name_map.get(e["university"])
        if uid:
            session.add(EmploymentReport(
                university_id=uid,
                year=e["year"],
                total_undergrad=e["total_undergrad"],
                employment_rate=e["employment_rate"],
                domestic_graduate_rate=e["domestic_graduate_rate"],
                overseas_rate=e["overseas_rate"],
                baoyan_rate=e["baoyan_rate"],
                baoyan_count=e["baoyan_count"],
                top_employers=e.get("top_employers"),
            ))

    session.commit()
    print("[OK] 已导入 %d 所大学, %d 条学科评估, %d 个学院, %d 条就业数据" % (
        len(universities), len(SUBJECT_EVALS),
        sum(len(v) for v in DEPARTMENTS.values()), len(EMPLOYMENT)))


if __name__ == "__main__":
    seed()
