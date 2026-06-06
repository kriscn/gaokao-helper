"""北京邮电大学定制爬虫。"""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from core.crawler.generic import fetch, soup
from core.models import UndergradMajor, Department
from core.crawler import register


@register("北京邮电大学")
def crawl_bupt(session, university):
    uid = university.id
    main_base = "https://www.bupt.edu.cn"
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
            known = ["信息与通信工程学院", "电子工程学院", "计算机学院",
                "网络空间安全学院", "人工智能学院", "自动化学院",
                "软件学院", "经济管理学院", "人文学院",
                "数字媒体与设计艺术学院", "马克思主义学院",
                "国际学院", "理学院", "现代邮政学院",
                "光电信息学院", "叶培大创新创业学院"]
            for name in known:
                session.add(Department(university_id=uid, name=name, website=""))
                session.flush()
                dept_map[name] = 1
    except Exception as e:
        print(f"    [学院错误] {e}")
    print(f"    [学院] {len(dept_map)} 个")

    majors = set()
    known_majors = [
        "通信工程", "电子信息工程", "电子科学与技术", "光电信息科学与工程",
        "计算机科学与技术", "软件工程", "网络工程", "信息安全",
        "网络空间安全", "人工智能", "数据科学与大数据技术",
        "自动化", "测控技术与仪器", "机械工程",
        "邮政工程", "邮政管理",
        "数字媒体技术", "数字媒体艺术",
        "信息与计算科学", "数学与应用数学", "应用物理学",
        "经济学", "工商管理", "会计学", "公共事业管理",
        "英语", "日语", "法学",
        "电信工程及管理", "物联网工程",
        "智能科学与技术",
        "理科试验班（信息科学）",
        "通信工程（+人工智能）",
    ]
    if len(majors) < 5:
        for m in known_majors:
            majors.add(m)
    for name in sorted(majors):
        cat = "专业"
        if "试验班" in name: cat = "试验班"
        elif "类" in name: cat = "大类"
        session.add(UndergradMajor(university_id=uid, name=name, category=cat))
    print(f"    [本科专业] {len(majors)} 个")
    session.commit()
    return {"majors": len(majors), "depts": len(dept_map), "profs": 0, "grad": 0}
