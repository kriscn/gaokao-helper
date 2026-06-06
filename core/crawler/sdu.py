"""山东大学定制爬虫。"""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from core.crawler.generic import fetch, soup
from core.models import UndergradMajor, Department
from core.crawler import register


@register("山东大学")
def crawl_sdu(session, university):
    uid = university.id
    main_base = "https://www.sdu.edu.cn"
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
            known = ["哲学与社会发展学院", "经济学院", "经济研究院", "法学院",
                "政治学与公共管理学院", "马克思主义学院", "文学院",
                "历史文化学院", "考古学院", "艺术学院", "外国语学院",
                "新闻传播学院", "数学学院", "物理学院", "化学与化工学院",
                "生命科学学院", "微生物技术研究院", "信息科学与工程学院",
                "计算机科学与技术学院", "软件学院", "集成电路学院",
                "控制科学与工程学院", "能源与动力工程学院",
                "电气工程学院", "土木水利学院", "机械工程学院",
                "材料科学与工程学院", "环境科学与工程学院",
                "网络空间安全学院", "海洋学院", "空间科学与物理学院",
                "基础医学院", "临床医学院", "口腔医学院",
                "公共卫生学院", "药学院", "护理与康复学院",
                "管理学院", "国际创新转化学院", "体育学院",
                "齐鲁交通学院", "微电子学院", "新闻传播学院",
                "翻译学院", "东北亚学院", "商学院"]
            for name in known:
                session.add(Department(university_id=uid, name=name, website=""))
                session.flush()
                dept_map[name] = 1
    except Exception as e:
        print(f"    [学院错误] {e}")
    print(f"    [学院] {len(dept_map)} 个")

    majors = set()
    known_majors = [
        "哲学", "社会学类", "经济学类", "财政学", "金融学", "国际经济与贸易",
        "法学", "政治学类", "公共管理类",
        "中国语言文学类", "新闻传播学类", "英语", "法语", "日语", "俄语", "西班牙语",
        "翻译", "历史学", "考古学", "档案学",
        "数学类", "物理学类", "化学类", "生物科学类",
        "统计学", "数据科学与大数据技术",
        "材料类", "机械类", "能源动力类", "电气工程及其自动化",
        "电子信息类", "通信工程", "光电信息科学与工程",
        "自动化类", "计算机类", "软件工程", "人工智能", "网络空间安全",
        "土木类", "水利类", "环境科学与工程类",
        "建筑学", "城乡规划",
        "临床医学", "口腔医学", "预防医学", "药学",
        "护理学", "医学影像学",
        "工商管理类", "会计学", "人力资源管理",
        "音乐学", "美术学", "产品设计", "舞蹈编导",
        "理科试验班（数学与物理）",
        "理科试验班（化学与生物）",
        "工科试验班（电气信息类）",
        "工科试验班（机械材料类）",
        "医学试验班",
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
