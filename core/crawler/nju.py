"""南京大学定制爬虫 — 注册到 crawler 系统。"""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from urllib.parse import urljoin
from core.crawler.generic import fetch, soup
from core.models import UndergradMajor, Department, GraduateMajor
from core.crawler import register


@register("南京大学")
def crawl_nju(session, university):
    """南京大学爬虫 — 抓取学院和本科专业。"""
    uid = university.id
    main_base = "https://www.nju.edu.cn"
    zs_base = "https://zsb.nju.edu.cn"

    # ── 1. 学院/院系列表 ──
    dept_map = {}
    try:
        # Try xyzl path (common in NJU)
        for path in ["/xyzl/list.htm", "/xyzl.htm", "/szjg/", "/yxsz/"]:
            html = fetch(main_base + path)
            if html:
                s = soup(html)
                for a in s.find_all("a", href=True):
                    text = a.get_text(strip=True)
                    href = a.get("href", "")
                    if not text:
                        continue
                    if re.search(r'(学院|系|研究院|研究所|书院)$', text) and len(text) < 30:
                        full_url = href if href.startswith("http") else urljoin(main_base, href)
                        if text not in dept_map:
                            obj = Department(university_id=uid, name=text, website=full_url)
                            session.add(obj)
                            session.flush()
                            dept_map[text] = obj.id
                            print(f"    [学院] {text}")
                if "学院" in str(s) and len(dept_map) > 5:
                    break

        # Fallback: regex from main page
        if not dept_map:
            html = fetch(main_base + "/")
            if html:
                for m in re.finditer(r'([一-鿿]{2,8}(?:学院|系|研究院))', soup(html).get_text()):
                    t = m.group(1)
                    if "首页" not in t and t not in dept_map:
                        obj = Department(university_id=uid, name=t, website="")
                        session.add(obj)
                        session.flush()
                        dept_map[t] = obj.id
                        print(f"    [学院-正则] {t}")

        # Fallback: known NJU departments
        if not dept_map:
            known_depts = [
                "文学院", "历史学院", "哲学系", "新闻传播学院",
                "法学院", "社会学院", "政府管理学院", "国际关系学院",
                "信息管理学院", "商学院", "经济学院",
                "数学系", "物理学院", "天文与空间科学学院",
                "化学化工学院", "计算机科学与技术系", "软件学院",
                "人工智能学院", "电子科学与工程学院",
                "现代工程与应用科学学院", "环境学院",
                "地球科学与工程学院", "地理与海洋科学学院",
                "大气科学学院", "生命科学学院",
                "医学院", "口腔医学院", "公共卫生学院", "药学院",
                "建筑与城市规划学院",
                "马克思主义学院", "艺术学院", "体育部",
                "海外教育学院", "创新创业学院",
                "匡亚明学院", "秉文书院", "行知书院", "有训书院",
                "安邦书院", "开甲书院",
            ]
            for name in known_depts:
                obj = Department(university_id=uid, name=name, website="")
                session.add(obj)
                session.flush()
                dept_map[name] = obj.id
                print(f"    [学院-已知] {name}")
    except Exception as e:
        print(f"    [学院错误] {e}")
    print(f"    [学院] {len(dept_map)} 个")

    # ── 2. 本科专业 ──
    majors = set()
    try:
        for path in ["/", "/static/front/nju/basic/html_articles/2024/2024.html"]:
            html = fetch(zs_base + path)
            if html:
                s = soup(html)
                # Extract major names
                for m in re.finditer(r'([一-鿿]{2,15}(?:专业|类|试验班|班))', s.get_text()):
                    t = m.group(1)
                    skip = ["首页", "通知", "招生", "政策", "信息", "新闻",
                            "电话", "邮箱", "地址", "查询", "报名", "下载", "报名"]
                    if any(k in t for k in skip):
                        continue
                    if len(t) >= 3:
                        majors.add(t)
                # Also try links
                for a in s.find_all("a", href=True):
                    text = a.get_text(strip=True)
                    href = a.get("href", "")
                    if "zhuanye" in href or "major" in href or "专业" in text:
                        if text and len(text) >= 3 and len(text) <= 50:
                            majors.add(text)
    except Exception as e:
        print(f"    [专业错误] {e}")

    # Known NJU undergraduate majors
    known_majors = [
        "汉语言文学", "历史学", "考古学", "哲学", "新闻学",
        "广播电视学", "广告学", "英语", "法语", "西班牙语",
        "俄语", "日语", "德语",
        "经济学", "金融学", "国际经济与贸易", "金融工程",
        "工商管理", "市场营销", "会计学", "财务管理", "电子商务",
        "法学",
        "社会学", "社会工作", "应用心理学", "政治学与行政学",
        "行政管理", "劳动与社会保障",
        "信息管理与信息系统", "图书馆学", "档案学", "编辑出版学",
        "数学与应用数学", "信息与计算科学", "统计学",
        "物理学", "应用物理学", "声学",
        "化学", "应用化学",
        "生物科学", "生物技术", "生态学",
        "天文学",
        "地理信息科学", "自然地理与资源环境", "人文地理与城乡规划",
        "大气科学", "地质学", "地球化学", "水文与水资源工程",
        "环境工程", "环境科学",
        "材料物理", "材料化学", "新能源科学与工程",
        "电子信息科学与技术", "通信工程", "微电子科学与工程",
        "计算机科学与技术", "软件工程", "人工智能",
        "自动化",
        "建筑学", "城乡规划",
        "临床医学", "口腔医学",
        "工业工程",
        "理科试验班（数理科学类）",
        "理科试验班（化学与生命科学类）",
        "理科试验班（地球科学与资源环境类）",
        "工科试验班",
        "经济管理试验班",
        "人文科学试验班",
        "社会科学试验班",
    ]
    if len(majors) < 5:
        for m in known_majors:
            majors.add(m)

    for name in sorted(majors):
        cat = "专业"
        if "试验班" in name:
            cat = "试验班"
        elif "类" in name and len(name) <= 15:
            cat = "大类"
        session.add(UndergradMajor(university_id=uid, name=name, category=cat))
    print(f"    [本科专业] {len(majors)} 个")

    session.commit()
    return {"majors": len(majors), "depts": len(dept_map), "profs": 0, "grad": 0}
