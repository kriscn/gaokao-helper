"""同济大学定制爬虫。"""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from core.crawler.generic import fetch, soup
from core.models import UndergradMajor, Department
from core.crawler import register


@register("同济大学")
def crawl_tongji(session, university):
    uid = university.id
    main_base = "https://www.tongji.edu.cn"
    dept_map = {}
    try:
        for path in ["/xyzl/list.htm", "/szjg/", "/xxgk/zzjg.htm", "/xyzl.htm"]:
            html = fetch(main_base + path)
            if html:
                for a in soup(html).find_all("a", href=True):
                    text = a.get_text(strip=True)
                    if text and re.search(r'(学院|系|研究院)$', text) and len(text) < 30:
                        if text not in dept_map:
                            session.add(Department(university_id=uid, name=text, website=""))
                            session.flush()
                            dept_map[text] = 1
                if dept_map:
                    break
        if not dept_map:
            known = ["建筑与城市规划学院", "土木工程学院", "机械与能源工程学院",
                "经济与管理学院", "环境科学与工程学院", "材料科学与工程学院",
                "电子与信息工程学院", "交通运输工程学院", "汽车学院",
                "软件学院", "外国语学院", "人文学院", "法学院",
                "政治与国际关系学院", "马克思主义学院", "设计创意学院",
                "艺术与传媒学院", "体育教学部", "数学科学学院",
                "物理科学与工程学院", "化学科学与工程学院", "海洋与地球科学学院",
                "航空航天与力学学院", "医学院", "口腔医学院", "生命科学与技术学院",
                "医学院", "铁道与城市轨道交通研究院", "国际文化交流学院",
                "上海国际设计创新学院", "国际足球学院", "创新创业学院",
                "新生院", "国豪书院"]
            for name in known:
                session.add(Department(university_id=uid, name=name, website=""))
                session.flush()
                dept_map[name] = 1
    except Exception as e:
        print(f"    [学院错误] {e}")
    print(f"    [学院] {len(dept_map)} 个")

    majors = set()
    try:
        for zs in ["https://bkzs.tongji.edu.cn", "https://zs.tongji.edu.cn"]:
            html = fetch(zs + "/")
            if html:
                s = soup(html)
                for m in re.finditer(r'([一-鿿]{2,15}(?:专业|类|试验班))', s.get_text()):
                    t = m.group(1)
                    skip = ["首页", "通知", "招生", "政策", "信息", "新闻", "电话", "邮箱", "查询"]
                    if not any(k in t for k in skip) and len(t) >= 3:
                        majors.add(t)
                for a in s.find_all("a", href=True):
                    t = a.get_text(strip=True)
                    if ("专业" in t or "类" in t or "试验班" in t) and len(t) >= 3:
                        majors.add(t)
    except Exception:
        pass

    known_majors = [
        "建筑学", "历史建筑保护工程", "城乡规划", "风景园林",
        "土木工程", "智能建造", "环境工程", "给排水科学与工程",
        "机械设计制造及其自动化", "工业工程", "能源与动力工程",
        "车辆工程", "汽车服务工程",
        "计算机科学与技术", "软件工程", "信息安全", "数据科学与大数据技术",
        "人工智能", "自动化", "通信工程", "电子信息工程", "微电子科学与工程",
        "电气工程及其自动化",
        "数学与应用数学", "物理学", "应用物理学",
        "化学", "应用化学",
        "生物技术", "生物信息学",
        "地球物理学", "海洋科学", "地质学",
        "材料科学与工程", "新能源材料与器件",
        "测绘工程", "交通工程", "交通运输", "轨道交通信号与控制",
        "工程力学", "飞行器制造工程",
        "临床医学", "口腔医学", "护理学",
        "经济学", "金融学", "国际经济与贸易",
        "工商管理", "会计学", "市场营销", "物流管理",
        "工程管理", "信息管理与信息系统",
        "法学", "政治学与行政学",
        "社会学", "哲学",
        "汉语言文学", "英语", "德语", "日语",
        "新闻传播学类", "广播电视编导",
        "设计学类", "动画", "音乐表演",
        "工科试验班（建筑规划景观与设计类）",
        "工科试验班（土木与环境类）",
        "工科试验班（智能交通与车辆类）",
        "工科试验班（智能化制造与先进材料类）",
        "工科试验班（信息类）",
        "理科试验班",
        "医学试验班",
        "经济管理试验班",
    ]
    if len(majors) < 10:
        for m in known_majors:
            majors.add(m)
    for name in sorted(majors):
        cat = "专业"
        if "试验班" in name: cat = "试验班"
        elif "类" in name and "（" not in name: cat = "大类"
        session.add(UndergradMajor(university_id=uid, name=name, category=cat))
    print(f"    [本科专业] {len(majors)} 个")
    session.commit()
    return {"majors": len(majors), "depts": len(dept_map), "profs": 0, "grad": 0}
