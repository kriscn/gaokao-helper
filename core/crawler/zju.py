"""浙江大学定制爬虫 — 注册到 crawler 系统。"""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from urllib.parse import urljoin
from core.crawler.generic import fetch, soup
from core.models import UndergradMajor, Department, GraduateMajor
from core.crawler import register


@register("浙江大学")
def crawl_zju(session, university):
    """浙江大学爬虫 — 从本科招生网 zdzsc.zju.edu.cn 抓取学院和专业。"""
    uid = university.id
    base = "https://zdzsc.zju.edu.cn"

    # ── 1. 学院/院系列表 ──
    dept_map = {}
    html = fetch(base + "/yxsz/list.htm")
    if html:
        s = soup(html)
        # 页面列出了所有学院/系，链接格式: /87354/list.htm, /87355/list.htm 等
        for a in s.find_all("a", href=True):
            text = a.get_text(strip=True)
            href = a.get("href", "")
            if not text:
                continue
            # 匹配学院/系名称
            if re.search(r'(学院|系)$', text) and "首页" not in text and "院系设置" not in text:
                full_url = urljoin(base, href)
                name = re.sub(r"[\s​]+", "", text)
                if name not in dept_map:
                    obj = Department(university_id=uid, name=name, website=full_url)
                    session.add(obj)
                    session.flush()
                    dept_map[name] = obj.id
                    print(f"    [学院] {name}")

        # 补充：浙江大学还有以下特色学院
        special_depts = [
            "竺可桢学院", "ZJU-UOE联合学院", "ZJU-UIUC联合学院",
        ]
        for sd in special_depts:
            if sd not in dept_map:
                for a in s.find_all("a", href=True):
                    text = a.get_text(strip=True)
                    href = a.get("href", "")
                    if text == sd:
                        full_url = urljoin(base, href)
                        obj = Department(university_id=uid, name=sd, website=full_url)
                        session.add(obj)
                        session.flush()
                        dept_map[sd] = obj.id
                        print(f"    [学院] {sd}")
                        break

    print("    [学院] %d 个" % len(dept_map))

    # ── 2. 本科专业 ──
    majors = set()
    # 从院系专业页面提取专业名称
    if html:
        s = soup(html)
        # 专业名称通常以 "XX-YY" 格式列出，如 "06-22 古典文献学"
        for a in s.find_all("a", href=True):
            text = a.get_text(strip=True)
            href = a.get("href", "")
            if not text:
                continue
            # ZJU 专业列表示例: "06-222023古典文献学" -> 提取 "古典文献学"
            m = re.match(r'\d{2}-\d{2}\d{4}(.*)', text)
            if m:
                major_name = m.group(1).strip()
                if major_name and len(major_name) < 50 and len(major_name) > 1:
                    majors.add(major_name)

        # 同时从各学院页面抓取专业
        for a in s.find_all("a", href=True):
            href = a.get("href", "")
            # 学院链接格式: /87354/list.htm
            if re.match(r'/\d+/list\.htm', href) and '/main' not in href:
                dept_url = urljoin(base, href)
                h2 = fetch(dept_url)
                if h2:
                    s2 = soup(h2)
                    for a2 in s2.find_all("a", href=True):
                        text2 = a2.get_text(strip=True)
                        href2 = a2.get("href", "")
                        if not text2:
                            continue
                        # 专业页面链接: /2023/0622/c87354a2775125/page.htm
                        if re.match(r'/\d{4}/\d{4}/c\d+a\d+/page\.htm', href2):
                            # 这里显示的是专业名称
                            m2 = re.match(r'\d{2}-\d{2}(.*)', text2)
                            if m2:
                                major_name = m2.group(1).strip()
                                if major_name and len(major_name) < 50:
                                    majors.add(major_name)

    # 已知的浙大本科招生专业（补充）
    known_zju_majors = [
        "古典文献学", "汉语言文学", "历史学", "哲学", "英语", "翻译",
        "新闻学", "广播电视学", "广告学", "美术学", "艺术与科技",
        "经济学", "金融学", "财政学", "国际经济与贸易",
        "法学", "教育学", "公共事业管理", "体育教育",
        "信息管理与信息系统", "工商管理", "会计学", "农林经济管理",
        "行政管理", "劳动与社会保障", "土地资源管理",
        "数学与应用数学", "信息与计算科学", "统计学",
        "物理学", "化学", "应用化学",
        "地理信息科学", "大气科学", "地质学",
        "心理学", "生物科学", "生物技术", "生态学",
        "机械工程", "机械设计制造及其自动化", "工业工程",
        "材料科学与工程",
        "能源与环境系统工程", "新能源科学与工程",
        "电气工程及其自动化", "自动化",
        "土木工程", "水利水电工程", "建筑学", "城乡规划",
        "化学工程与工艺", "生物工程", "制药工程",
        "海洋工程与技术", "海洋科学",
        "航空航天工程", "工程力学",
        "高分子材料与工程",
        "光电信息科学与工程",
        "信息工程", "电子科学与技术",
        "自动化（控制）", "机器人工程",
        "计算机科学与技术", "软件工程", "人工智能", "信息安全",
        "生物医学工程", "测控技术与仪器",
        "环境工程", "环境科学",
        "农业工程", "食品科学与工程",
        "农学", "园艺", "植物保护", "茶学",
        "动物科学", "动物医学",
        "临床医学", "口腔医学", "预防医学", "药学",
    ]
    if len(majors) < 10:
        for m in known_zju_majors:
            majors.add(m)

    for name in sorted(majors):
        # 判断类别
        cat = "大类"
        if re.search(r'试验班|班$', name):
            cat = "试验班"
        elif re.search(r'类$', name):
            cat = "大类"
        else:
            cat = "专业"
        session.add(UndergradMajor(university_id=uid, name=name, category=cat))
    print("    [本科专业] %d 个" % len(majors))

    # ── 3. 研究生专业 ──
    grad_majors = set()
    yzb = "https://yzb.zju.edu.cn"
    for path in ["./", "./zs/", "./zsml/"]:
        html3 = fetch(yzb + path.lstrip("."))
        if html3:
            s3 = soup(html3)
            for a in s3.find_all("a", href=True):
                text = a.get_text(strip=True)
                href = a.get("href", "")
                if "专业目录" in text or "专业" in text and "招生" in text:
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
    print("    [研究生专业] %d 个" % len(grad_majors))

    session.commit()
    return {
        "majors": len(majors),
        "depts": len(dept_map),
        "profs": 0,
        "grad": len(grad_majors),
    }
