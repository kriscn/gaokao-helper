"""种子数据 — 大学特色标签（选调生、校招重点校等）。"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.models import init_db, get_session, University, UniversityTag

# ─── 标签数据集 ───────────────────────────────────────────

# 中央选调生资格高校（34所顶尖高校）
XUANDIAOS = [
    "北京大学", "清华大学", "中国人民大学", "北京航空航天大学", "北京理工大学",
    "中国农业大学", "北京师范大学", "南开大学", "天津大学", "大连理工大学",
    "吉林大学", "哈尔滨工业大学", "复旦大学", "同济大学", "上海交通大学",
    "华东师范大学", "南京大学", "东南大学", "浙江大学", "中国科学技术大学",
    "厦门大学", "山东大学", "中国海洋大学", "武汉大学", "华中科技大学",
    "中南大学", "中山大学", "华南理工大学", "四川大学", "重庆大学",
    "电子科技大学", "西安交通大学", "西北工业大学", "兰州大学",
]

# 国家电网校招重点校（25所）
STATE_GRID = [
    "华北电力大学", "东北电力大学", "上海电力大学", "三峡大学",
    "西安交通大学", "天津大学", "华中科技大学", "浙江大学",
    "清华大学", "武汉大学", "山东大学", "湖南大学", "重庆大学",
    "东南大学", "北京交通大学", "哈尔滨工业大学", "中国矿业大学",
    "合肥工业大学", "四川大学", "上海交通大学", "华南理工大学",
    "东北大学", "南京工程学院", "沈阳工程学院", "哈尔滨理工大学",
]

# 华为校招重点校（25所）
HUAWEI = [
    "浙江大学", "华中科技大学", "电子科技大学", "西安电子科技大学",
    "北京大学", "清华大学", "上海交通大学", "北京邮电大学",
    "南京大学", "武汉大学", "中国科学技术大学", "西安交通大学",
    "北京航空航天大学", "哈尔滨工业大学", "东南大学", "南京邮电大学",
    "西北工业大学", "华南理工大学", "中南大学", "大连理工大学",
    "天津大学", "四川大学", "重庆大学", "山东大学", "吉林大学",
]


def seed_tags():
    init_db()
    session = get_session()

    # 清空旧标签
    session.query(UniversityTag).delete()
    session.commit()

    # 获取大学名-ID映射
    name_map = {u.name: u.id for u in session.query(University).all()}

    count = 0
    tag_groups = [
        ("选调生", XUANDIAOS),
        ("国家电网校招", STATE_GRID),
        ("华为校招", HUAWEI),
    ]

    for tag_name, uni_list in tag_groups:
        matched = 0
        for uname in uni_list:
            uid = name_map.get(uname)
            if uid:
                session.add(UniversityTag(university_id=uid, tag=tag_name))
                count += 1
                matched += 1
            else:
                print(f"  [warn] 未找到大学: {uname}")
        print(f"  {tag_name}: {matched}/{len(uni_list)} 所匹配")

    session.commit()
    session.close()

    print(f"\n[OK] 共添加 {count} 条标签")

    # 展示统计
    session = get_session()
    from sqlalchemy import func
    tag_counts = session.query(UniversityTag.tag, func.count(UniversityTag.id)).group_by(UniversityTag.tag).all()
    for tag, cnt in tag_counts:
        print(f"  {tag}: {cnt}所")
    session.close()


if __name__ == "__main__":
    seed_tags()
