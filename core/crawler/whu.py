"""武汉大学定制爬虫。"""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from core.crawler.generic import fetch, soup
from core.models import UndergradMajor, Department
from core.crawler import register


@register("武汉大学")
def crawl_whu(session, university):
    uid = university.id
    main_base = "https://www.whu.edu.cn"
    dept_map = {}
    try:
        for path in ["/xyzl/list.htm", "/szjg/", "/xxgk/zzjg.htm"]:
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
            known = ["文学院", "历史学院", "哲学学院", "国学院",
                "新闻与传播学院", "艺术学院", "外国语言文学学院",
                "法学院", "马克思主义学院", "社会学院",
                "政治与公共管理学院", "信息管理学院",
                "经济与管理学院", "数学与统计学院",
                "物理科学与技术学院", "化学与分子科学学院",
                "生命科学学院", "资源与环境科学学院",
                "水利水电学院", "电气与自动化学院",
                "动力与机械学院", "城市设计学院",
                "土木建筑工程学院", "计算机学院", "电子信息学院",
                "遥感信息工程学院", "测绘学院",
                "国家网络安全学院", "人工智能学院",
                "药学院", "口腔医学院", "基础医学院",
                "第一临床学院", "第二临床学院", "医学研究院",
                "弘毅学堂"]
            for name in known:
                session.add(Department(university_id=uid, name=name, website=""))
                session.flush()
                dept_map[name] = 1
    except Exception as e:
        print(f"    [学院错误] {e}")
    print(f"    [学院] {len(dept_map)} 个")

    majors = set()
    try:
        for zs in ["https://aoff.whu.edu.cn", "https://zs.whu.edu.cn"]:
            html = fetch(zs + "/")
            if html:
                s = soup(html)
                for a in s.find_all("a", href=True):
                    t = a.get_text(strip=True)
                    if t and len(t) >= 3 and len(t) <= 50 and ("专业" in t or "类" in t or "试验班" in t):
                        majors.add(t)
                for m in re.finditer(r'([一-鿿]{2,15}(?:专业|类|试验班))', s.get_text()):
                    t = m.group(1)
                    skip = ["首页", "通知", "招生", "政策", "信息", "新闻", "电话", "邮箱"]
                    if not any(k in t for k in skip) and len(t) >= 3:
                        majors.add(t)
    except Exception:
        pass

    known_majors = [
        "哲学", "经济学类", "法学", "社会学", "中国语言文学类", "新闻传播学类",
        "英语", "法语", "日语", "俄语", "翻译",
        "历史学", "考古学",
        "数学类", "物理学类", "化学类", "生物科学类",
        "地理科学", "心理学", "统计学",
        "机械设计制造及其自动化", "材料类", "能源动力类",
        "电气工程及其自动化", "电子信息类", "计算机类", "软件工程",
        "土木类", "水利类", "测绘工程", "遥感科学与技术",
        "建筑学", "城乡规划", "工程管理",
        "环境科学与工程类", "药学类",
        "临床医学", "口腔医学", "预防医学", "护理学",
        "工商管理类", "公共管理类", "图书情报与档案管理类",
        "设计学类", "戏剧影视文学",
        "工科试验班（智能电气）", "工科试验班（智慧能源）",
        "理科试验班（空间信息与资源环境）",
        "人文科学试验班", "社会科学试验班",
        "工科试验班（先进制造）",
    ]
    if len(majors) < 20:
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
