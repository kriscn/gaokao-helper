"""兰州大学定制爬虫。"""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from core.crawler.generic import fetch, soup
from core.models import UndergradMajor, Department
from core.crawler import register


@register("兰州大学")
def crawl_lzu(session, university):
    uid = university.id
    main_base = "https://www.lzu.edu.cn"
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
            html = fetch(main_base + "/")
            if html:
                for m in re.finditer(r'([一-鿿]{2,8}(?:学院|系|研究院))', soup(html).get_text()):
                    t = m.group(1)
                    if "首页" not in t and t not in dept_map:
                        session.add(Department(university_id=uid, name=t, website=""))
                        session.flush()
                        dept_map[t] = 1
    except Exception as e:
        print(f"    [学院错误] {e}")

    if not dept_map:
        known = ["数学与统计学院", "物理科学与技术学院", "化学化工学院",
            "生命科学学院", "大气科学学院", "资源环境学院", "地质科学与矿产资源学院",
            "土木工程与力学学院", "信息科学与工程学院", "材料与能源学院",
            "核科学与技术学院", "生态学院", "基础医学院", "药学院",
            "第一临床医学院", "第二临床医学院", "口腔医学院", "公共卫生学院",
            "护理学院", "文学院", "历史文化学院", "哲学社会学院",
            "经济学院", "管理学院", "法学院", "政治与国际关系学院",
            "马克思主义学院", "外国语学院", "新闻与传播学院", "艺术学院",
            "草地农业科技学院", "萃英学院"]
        for name in known:
            session.add(Department(university_id=uid, name=name, website=""))
            session.flush()
            dept_map[name] = 1
    print(f"    [学院] {len(dept_map)} 个")

    majors = set()
    try:
        for zs in ["https://zsb.lzu.edu.cn", "https://zs.lzu.edu.cn"]:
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
                    if "zhuanye" in a.get("href", "") and t and len(t) >= 3:
                        majors.add(t)
    except Exception:
        pass

    known_majors = [
        "数学类", "物理学类", "化学类", "生物科学类", "大气科学类",
        "地理科学类", "地质学类", "环境科学与工程类",
        "水利工程", "土木工程", "材料类", "电子信息类", "计算机类",
        "核工程类", "草业科学", "动物科学", "动物医学",
        "临床医学", "口腔医学", "预防医学", "药学", "护理学", "医学检验技术",
        "经济学类", "工商管理类", "法学", "社会学", "政治学类",
        "汉语言文学", "新闻传播学类", "英语", "俄语",
        "历史学", "民族学", "哲学",
        "音乐表演", "设计学类",
        "理科试验班（萃英学院）",
    ]
    if len(majors) < 10:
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
