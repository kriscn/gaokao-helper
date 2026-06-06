"""上海交通大学定制爬虫 — 注册到 crawler 系统。"""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from urllib.parse import urljoin
from core.crawler.generic import fetch, soup
from core.models import UndergradMajor, Department, GraduateMajor
from core.crawler import register


@register("上海交通大学")
def crawl_sjtu(session, university):
    """上海交通大学爬虫 — 抓取学院和本科专业。"""
    uid = university.id
    main_base = "https://www.sjtu.edu.cn"
    zsb_base = "https://zsb.sjtu.edu.cn"
    adm_base = "https://admissions.sjtu.edu.cn"

    # ── 1. 学院/院系列表 ──
    dept_map = {}
    try:
        html = fetch(main_base + "/yxsz/")
        if html:
            s = soup(html)
            for a in s.find_all("a", href=True):
                text = a.get_text(strip=True)
                href = a.get("href", "")
                if not text:
                    continue
                if re.search(r'(学院|系|研究院|研究所|书院)$', text):
                    full_url = href if href.startswith("http") else urljoin(main_base, href)
                    name = re.sub(r"[\s​]+", "", text)
                    name = re.sub(r'（.*?）', '', name)
                    if name not in dept_map and text not in dept_map:
                        obj = Department(university_id=uid, name=text, website=full_url)
                        session.add(obj)
                        session.flush()
                        dept_map[name] = obj.id
                        dept_map[text] = obj.id
                        print(f"    [学院] {text}")

        # Fallback: try the old-school department listing page
        if not dept_map:
            for path in ["/xyzl/list.htm", "/xyzl.htm", "/szjg/"]:
                html2 = fetch(main_base + path)
                if html2:
                    s2 = soup(html2)
                    for a in s2.find_all("a", href=True):
                        text = a.get_text(strip=True)
                        if text and "学院" in text and len(text) < 30:
                            obj = Department(university_id=uid, name=text, website="")
                            session.add(obj)
                            session.flush()
                            dept_map[text] = obj.id
                            print(f"    [学院-备用] {text}")
                    if dept_map:
                        break
    except Exception as e:
        print(f"    [学院爬取错误] {e}")

    print("    [学院] %d 个" % len({v for k, v in dept_map.items() if not k.startswith('__')}))

    # ── 2. 本科专业 ──
    majors = set()
    try:
        # Try admissions site
        html2 = fetch(adm_base + "/")
        if html2:
            s2 = soup(html2)
            body = s2.get_text()
            for pattern in [
                r'(工科试验班[^，。\n]{0,40})',
                r'(理科试验班[^，。\n]{0,40})',
                r'(医学试验班[^，。\n]{0,40})',
                r'(自然科学试验班[^，。\n]{0,40})',
                r'(人文科学试验班[^，。\n]{0,40})',
                r'(经济管理试验班[^，。\n]{0,10})',
            ]:
                for m in re.finditer(pattern, body):
                    majors.add(m.group(1).strip())

            for a in s2.find_all("a", href=True):
                href = a.get("href", "")
                if "newDetails" in href or "qjjh" in href:
                    full = urljoin(adm_base, href)
                    h3 = fetch(full)
                    if h3:
                        s3 = soup(h3)
                        body3 = s3.get_text()
                        for m in re.finditer(r'(?:专业|方向)[：:]\s*([一-鿿]{2,20}(?:类|班|工程|科学|技术|学|方向))', body3):
                            majors.add(m.group(1))
                        for pattern in [
                            r'(工科试验班[^，。\n]{0,40})',
                            r'(理科试验班[^，。\n]{0,40})',
                        ]:
                            for m in re.finditer(pattern, body3):
                                majors.add(m.group(1).strip())

        # Try zsb site
        html3 = fetch(zsb_base + "/")
        if html3:
            s3 = soup(html3)
            for a in s3.find_all("a", href=True):
                text = a.get_text(strip=True)
                if text and ("专业" in text or "试验班" in text or "类" in text):
                    if 3 <= len(text) <= 50:
                        majors.add(text)

        # Try main site admission pages
        for path in ["/zs/", "/zhaosheng/", "/bkzs/"]:
            h = fetch(main_base + path)
            if h:
                sh = soup(h)
                for m in re.finditer(r'(试验班[^，。\n]{0,30}|[一-鿿]{2,6}(?:专业|类)[^，。\n]{0,10})', sh.get_text()):
                    t = m.group(0).strip()
                    if len(t) >= 3:
                        majors.add(t)
    except Exception as e:
        print(f"    [专业爬取错误] {e}")

    # 已知的上海交通大学本科招生专业
    known_sjtu_majors = [
        "船舶与海洋工程", "土木工程", "工程力学",
        "机械工程", "能源与动力工程", "工业工程",
        "电子信息工程", "电子科学与技术", "通信工程",
        "计算机科学与技术", "软件工程", "人工智能",
        "自动化", "电气工程及其自动化",
        "材料科学与工程",
        "环境科学与工程",
        "生物医学工程",
        "航空航天工程",
        "数学与应用数学", "统计学",
        "物理学", "应用物理学", "天文学",
        "化学", "化学工程与工艺",
        "海洋科学",
        "生物技术", "生物工程",
        "临床医学", "口腔医学", "预防医学", "医学检验技术",
        "药学",
        "经济学", "金融学", "国际经济与贸易",
        "工商管理", "会计学", "人力资源管理",
        "法学",
        "英语", "日语", "德语",
        "汉语言文学",
        "传播学", "广播电视编导",
        "工业设计", "建筑学", "风景园林",
        "行政管理",
        "工科试验班类（信息类）",
        "工科试验班类（机电类）",
        "理科试验班类",
        "经济管理试验班",
        "自然科学试验班",
        "人文科学试验班",
        "医学试验班",
    ]

    if len(majors) < 5:
        for m in known_sjtu_majors:
            majors.add(m)

    for name in sorted(majors):
        cat = "专业"
        if re.search(r'试验班', name):
            cat = "试验班"
        elif re.search(r'类$', name):
            cat = "大类"
        session.add(UndergradMajor(university_id=uid, name=name, category=cat))
    print("    [本科专业] %d 个" % len(majors))

    # ── 3. 研究生专业 ──
    grad_majors = set()
    try:
        yzb = "https://yzb.sjtu.edu.cn"
        for path in ["/", "/zs/", "/zsml/"]:
            html4 = fetch(yzb + path.lstrip("/"))
            if html4:
                s4 = soup(html4)
                for a in s4.find_all("a", href=True):
                    text = a.get_text(strip=True)
                    href = a.get("href", "")
                    if "专业目录" in text or ("招生" in text and "专业" in text):
                        full = urljoin(yzb, href)
                        h2 = fetch(full)
                        if h2:
                            s2 = soup(h2)
                            for cell in s2.find_all(["td", "a", "li"]):
                                t = cell.get_text(strip=True)
                                if t and 3 <= len(t) <= 60:
                                    grad_majors.add(t)

        for name in sorted(grad_majors):
            session.add(GraduateMajor(university_id=uid, name=name, degree_type="硕士/博士"))
    except Exception as e:
        print(f"    [研究生专业爬取错误] {e}")
    print("    [研究生专业] %d 个" % len(grad_majors))

    session.commit()
    return {
        "majors": len(majors),
        "depts": len({v for k, v in dept_map.items() if not k.startswith('__')}),
        "profs": 0,
        "grad": len(grad_majors),
    }
