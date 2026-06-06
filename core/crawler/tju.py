"""天津大学定制爬虫 — 注册到 crawler 系统。"""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from urllib.parse import urljoin
from core.crawler.generic import fetch, soup
from core.models import UndergradMajor, Department, GraduateMajor
from core.crawler import register


@register("天津大学")
def crawl_tju(session, university):
    """天津大学爬虫。"""
    uid = university.id
    base = "https://zs.tju.edu.cn"

    # ── 1. 学院列表 ──
    html = fetch(base + "/ym21/xyzy1.htm")
    dept_map = {}
    if html:
        s = soup(html)
        for a in s.select("a[href*='xyzy1/']"):
            text = a.get_text(strip=True)
            href = a.get("href", "")
            if text and "学院" in text:
                full = urljoin(base + "/ym21/", href)
                name = re.sub(r"[\s​]+", "", text)
                obj = Department(university_id=uid, name=name, website=full)
                session.add(obj)
                session.flush()
                dept_map[name] = obj.id
    print("    [学院] %d 个" % len(dept_map))

    # ── 2. 本科专业 ──
    html2 = fetch(base + "/ym21/xyzy1/dlzysz.htm")
    majors = set()
    if html2:
        s = soup(html2)
        # 找到正文区域（非导航）
        for tag in s.find_all(["div", "li", "p", "td"]):
            text = tag.get_text(strip=True)
            if not text or len(text) > 100:
                continue
            # 匹配：工科试验班（XXX类）或 大类名称
            if ("试验班" in text or "类（" in text) and "学院" not in text[:3]:
                # 提取大类名称
                m = re.search(r"(工科试验班[^（\(]*[（\(][^）\)]*[）\)])", text)
                if m:
                    majors.add(m.group(1))
                m2 = re.search(r"(理科试验班[^（\(]*[（\(][^）\)]*[）\)])", text)
                if m2:
                    majors.add(m2.group(1))
                m3 = re.search(r"(医学试验班[^（\(]*[（\(][^）\)]*[）\)])", text)
                if m3:
                    majors.add(m3.group(1))

    for name in sorted(majors):
        session.add(UndergradMajor(university_id=uid, name=name, category="大类"))
    print("    [本科专业] %d 个" % len(majors))

    # ── 3. 研究生专业 ──
    yzb = "https://yzb.tju.edu.cn"
    grad_majors = set()

    # 尝试抓硕士招生简章/专业目录
    for path in ["./zsjz/tkss/", "./zsjz/tkbs/", "./zszn/"]:
        html3 = fetch(yzb + path.lstrip("."))
        if not html3:
            continue
        s = soup(html3)
        # 找专业目录页面链接
        for a in s.select("a[href*='zyml'], a[href*='mlxz'], a[href*='zhuanye']"):
            href = a.get("href", "")
            full = urljoin(yzb, href)
            h2 = fetch(full)
            if not h2:
                continue
            s2 = soup(h2)
            for cell in s2.select("td a[href*='major'], td[headers*='name'], li a"):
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
