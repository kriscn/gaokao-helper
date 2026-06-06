"""北京大学定制爬虫 — 注册到 crawler 系统。"""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from urllib.parse import urljoin
from core.crawler.generic import fetch, soup
from core.models import UndergradMajor, Department, GraduateMajor
from core.crawler import register


@register("北京大学")
def crawl_pku(session, university):
    """北京大学爬虫 — 从本科招生网 bkzs.pku.edu.cn 抓取学院和专业。"""
    uid = university.id
    base = "https://bkzs.pku.edu.cn"

    # ── 1. 学院/院系列表 ──
    dept_map = {}
    # 学部与院系页面
    html = fetch(base + "/xkzy/xy/index.htm")
    if html:
        s = soup(html)
        # 院系列表在 div.enroll_major1 或类似结构中
        # 从页面提取学院-专业映射
        current_dept = None
        for tag in s.find_all(["div", "a"]):
            text = tag.get_text(strip=True)
            # 找到学部标题
            if tag.name == "div" and tag.get("class"):
                cls_str = " ".join(tag.get("class", []))
                if any(c in cls_str for c in ["tit", "type", "title", "nav"]):
                    current_dept = text

        # 直接找学院链接
        for a in s.find_all("a", href=True):
            text = a.get_text(strip=True)
            href = a.get("href", "")
            if not text:
                continue
            if re.search(r'(学院|系)$', text) and "首页" not in text and "学部" not in text and "院系" not in text:
                full_url = urljoin("https://bkzs.pku.edu.cn/xkzy/xy/", href)
                name = re.sub(r"[\s​]+", "", text)
                if name not in dept_map and len(name) > 2:
                    obj = Department(university_id=uid, name=name, website=full_url)
                    session.add(obj)
                    session.flush()
                    dept_map[name] = obj.id
                    print(f"    [学院] {name}")

        # 补充：从页面 div 内容中还包含中国语言文学系、历史学系、哲学系（宗教学系）、信息管理系、社会学系、国家发展研究院
        extra_depts = [
            "中国语言文学系", "历史学系", "哲学系（宗教学系）",
            "信息管理系", "社会学系", "国家发展研究院",
        ]
        for ed in extra_depts:
            if ed not in dept_map:
                obj = Department(university_id=uid, name=ed, website=base + "/xkzy/xy/index.htm")
                session.add(obj)
                session.flush()
                dept_map[ed] = obj.id
                print(f"    [学院] {ed}")

    print("    [学院] %d 个" % len(dept_map))

    # ── 2. 本科专业 ──
    majors = set()
    html2 = fetch(base + "/xkzy/zszy/index.htm")
    if html2:
        s2 = soup(html2)
        # 招生专业页面列出了所有本科招生专业
        for a in s2.find_all("a", href=True):
            text = a.get_text(strip=True)
            href = a.get("href", "")
            if not text or len(text) > 40:
                continue
            # 过滤掉导航、页脚链接
            skip_keywords = ["首页", "招生", "通知", "学科", "学部", "院系", "人才",
                           "信息", "章程", "简章", "查询", "公示", "分数",
                           "奖学金", "助学金", "校园", "光影", "体验",
                           "常见问题", "报名", "切换", "友情", "北京",
                           "医学部", "新闻网", "教务", "就业", "校友",
                           "研究生", "地图", "ICP", "网站"]
            if any(k in text for k in skip_keywords):
                continue
            # 真正的专业名称通常在2-20个汉字之间
            if re.match(r'^[一-鿿（）—/\s]{2,30}$', text):
                majors.add(text)

        # 从 div 块中提取专业（fallback）
        for div in s2.find_all("div", class_=lambda c: c and "major" in c.lower()):
            text = div.get_text(strip=True)
            # 用正则提取专业名
            for m in re.finditer(r'[一-鿿]{2,12}(?:类|班|试验班|方向)', text):
                majors.add(m.group())

    # 已知的北大本科招生专业（补充）
    known_pku_majors = [
        "数学类", "物理学类", "天文学", "化学类", "生物科学类",
        "环境科学", "城乡规划", "地质学类", "地球物理学类", "心理学类",
        "电子信息类", "计算机类", "工科试验班类",
        "中国语言文学类", "历史学类", "考古学", "哲学类",
        "人文科学试验班", "国际政治/文科试验班类（国关）",
        "法学/理科试验班类（法学院）",
        "信息管理与信息系统/图书馆学", "社会学类",
        "公共管理类", "马克思主义理论类", "新闻传播学类",
        "经济学类/理科试验班类（经济）",
        "工商管理类/理科试验班类（光华）",
        "理科试验班类（元培）/文科试验班类（元培）",
        "经济学（国家发展方向）",
    ]
    if len(majors) < 5:
        for m in known_pku_majors:
            majors.add(m)

    for name in sorted(majors):
        session.add(UndergradMajor(university_id=uid, name=name, category="大类"))
    print("    [本科专业] %d 个" % len(majors))

    # ── 3. 研究生专业 ──
    grad_majors = set()
    admission_base = "https://admission.pku.edu.cn"
    for path in ["zsxx/sszs/index.htm", "zsxx/bszs/index.htm"]:
        html3 = fetch(admission_base + "/" + path)
        if html3:
            s3 = soup(html3)
            for a in s3.find_all("a", href=True):
                text = a.get_text(strip=True)
                href = a.get("href", "")
                if not text or len(text) > 50:
                    continue
                # 找专业目录链接
                if "专业目录" in text or "zyml" in href:
                    full = urljoin(admission_base, href)
                    h2 = fetch(full)
                    if h2:
                        s2 = soup(h2)
                        for cell in s2.find_all(["td", "a", "li"]):
                            t = cell.get_text(strip=True)
                            if t and 3 <= len(t) <= 60 and not any(k in t for k in ["首页", "上一页", "下一页"]):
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
