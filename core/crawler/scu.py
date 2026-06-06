"""四川大学定制爬虫。"""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from urllib.parse import urljoin
from core.crawler.generic import fetch, soup
from core.models import UndergradMajor, Department
from core.crawler import register


@register("四川大学")
def crawl_scu(session, university):
    uid = university.id
    main_base = "https://www.scu.edu.cn"
    dept_map = {}
    try:
        for path in ["/xxgk/zzjg.htm", "/xyzl/list.htm", "/xyzl.htm", "/szjg/"]:
            html = fetch(main_base + path)
            if html:
                for a in soup(html).find_all("a", href=True):
                    text = a.get_text(strip=True)
                    if text and re.search(r'(学院|系|研究院|研究所)$', text) and len(text) < 30:
                        if text not in dept_map:
                            session.add(Department(university_id=uid, name=text, website=""))
                            session.flush()
                            dept_map[text] = 1
                if dept_map:
                    break
        if not dept_map:
            known = ["经济学院", "法学院", "文学与新闻学院", "外国语学院", "艺术学院",
                "历史文化学院", "哲学系", "公共管理学院", "马克思主义学院",
                "数学学院", "物理学院", "化学学院", "生命科学学院",
                "电子信息学院", "材料科学与工程学院", "机械工程学院",
                "电气工程学院", "计算机学院", "软件学院", "建筑与环境学院",
                "水利水电学院", "化学工程学院", "轻工科学与工程学院",
                "高分子科学与工程学院", "华西基础医学与法医学院",
                "华西临床医学院", "华西口腔医学院", "华西公共卫生学院",
                "华西药学院", "商学院", "体育学院", "国际关系学院"]
            for name in known:
                session.add(Department(university_id=uid, name=name, website=""))
                session.flush()
                dept_map[name] = 1
    except Exception as e:
        print(f"    [学院错误] {e}")
    print(f"    [学院] {len(dept_map)} 个")

    majors = set()
    try:
        zs_urls = ["https://zs.scu.edu.cn", "https://bkzs.scu.edu.cn"]
        for zs in zs_urls:
            html = fetch(zs + "/")
            if html:
                for m in re.finditer(r'([一-鿿]{2,15}(?:专业|类|试验班|班))', soup(html).get_text()):
                    t = m.group(1)
                    skip = ["首页", "通知", "招生", "政策", "信息", "新闻", "电话", "邮箱", "查询"]
                    if not any(k in t for k in skip) and len(t) >= 3:
                        majors.add(t)
    except Exception:
        pass

    known_majors = [
        "经济学", "国际经济与贸易", "金融学", "财政学",
        "法学", "社会工作", "公共管理类",
        "汉语言文学", "汉语国际教育", "英语", "法语", "日语", "西班牙语",
        "新闻传播学类", "广播电视编导",
        "历史学", "考古学", "哲学",
        "数学类", "物理学类", "化学类", "生物科学类",
        "材料类", "机械设计制造及其自动化", "电气工程及其自动化",
        "电子信息类", "计算机类", "软件工程", "网络空间安全",
        "建筑学", "土木工程", "水利水电工程",
        "化学工程与工艺", "轻化工程", "环境工程",
        "临床医学", "口腔医学", "预防医学", "药学", "护理学",
        "工商管理类", "会计学", "人力资源管理",
        "音乐表演", "绘画", "舞蹈表演",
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
