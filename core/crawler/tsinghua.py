"""清华大学定制爬虫 — 注册到 crawler 系统。"""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from urllib.parse import urljoin
from core.crawler.generic import fetch, soup
from core.models import UndergradMajor, Department, GraduateMajor
from core.crawler import register


@register("清华大学")
def crawl_tsinghua(session, university):
    """清华大学爬虫 — 从本科招生网 join-tsinghua.edu.cn 抓取学院和专业。"""
    uid = university.id
    base = "https://join-tsinghua.edu.cn"

    # ── 1. 学院/院系列表 ──
    # 从 "招生专业类" 页面获取学院列表（包含书院）
    html = fetch(base + "/gnxs/zszyl.htm")
    dept_map = {}
    if html:
        s = soup(html)
        # 页面里列出了建筑学院、机械工程学院、信息科学技术学院、书院等
        for a in s.find_all("a", href=True):
            text = a.get_text(strip=True)
            href = a.get("href", "")
            # 匹配学院（包含"学院"、"书院"、"系"等）
            if not text:
                continue
            if re.search(r'(学院|书院|系)$', text) and "查看详细" not in text and "首页" not in text:
                # 有些链接是外部 URL，有些是内部
                if href.startswith("http"):
                    full_url = href
                else:
                    full_url = urljoin(base + "/gnxs/", href)
                name = re.sub(r"[\s​]+", "", text)
                obj = Department(university_id=uid, name=name, website=full_url)
                session.add(obj)
                session.flush()
                dept_map[name] = obj.id
                print(f"    [学院] {name}")

    # 如果上面没抓到，尝试 xkdl 页面（内容相同）
    if len(dept_map) < 10:
        html2 = fetch(base + "/xkdl/zszyl.htm")
        if html2:
            s2 = soup(html2)
            for a in s2.find_all("a", href=True):
                text = a.get_text(strip=True)
                href = a.get("href", "")
                if not text:
                    continue
                if re.search(r'(学院|书院|系)$', text) and "查看详细" not in text and "首页" not in text:
                    if text not in dept_map:
                        if href.startswith("http"):
                            full_url = href
                        else:
                            full_url = urljoin(base + "/xkdl/", href)
                        name = re.sub(r"[\s​]+", "", text)
                        obj = Department(university_id=uid, name=name, website=full_url)
                        session.add(obj)
                        session.flush()
                        dept_map[name] = obj.id
                        print(f"    [学院] {name}")

    print("    [学院] %d 个" % len(dept_map))

    # ── 2. 本科专业 ──
    # 清华的专业大类在 "学科大类" 页面，同时也列出招生专业类
    majors = set()
    for page_url in [base + "/gnxs/zszyl.htm", base + "/xkdl/zszyl.htm"]:
        h = fetch(page_url)
        if h:
            s = soup(h)
            # 从页面文本中提取专业大类名称
            # 清华的招生专业包括: 建筑类、土木类、电子信息类、计算机类、自动化类等
            body = s.get_text()
            # 常见的本科招生专业类关键词
            # 专业类名称通常以"类"结尾，且包含常见专业领域
            for match in re.finditer(r'((?:工科|理科|文科)?试验班[^\s<，。,]{0,30}(?:类|班))', body):
                m = match.group(1).strip()
                if len(m) > 3 and len(m) < 50:
                    majors.add(m)
            # 从 td/div 内容中查找专业类
            for tag in s.find_all(["td", "div", "li", "p", "span"]):
                text = tag.get_text(strip=True)
                if not text or len(text) > 60:
                    continue
                # 匹配: XXX类 / XXX试验班
                m = re.match(r'^([一-鿿]{2,12}(?:类|试验班|班))$', text)
                if m:
                    majors.add(m.group(1))

    # 清华通过高考招生的专业大类
    # 如果上面没抓到，fallback 到已知列表
    known_tsinghua_majors = [
        "建筑类", "土木类", "水利类", "环境与化工类", "机械工程",
        "工科试验班（机械航空与动力类）", "工科试验班（能源与电气类）",
        "电子信息类", "计算机类", "自动化类",
        "工科试验班（智能制造与装备类）",
        "理科试验班（数理类）", "理科试验班（化生类）",
        "临床医学类", "社会科学试验班", "法学", "经济与金融", "工商管理",
        "工科试验班（为先书院）", "工科试验班（秀钟书院）",
        "工科试验班（笃实书院）", "工科试验班（至善书院）",
    ]
    if len(majors) < 5:
        for m in known_tsinghua_majors:
            majors.add(m)

    for name in sorted(majors):
        session.add(UndergradMajor(university_id=uid, name=name, category="大类"))
    print("    [本科专业] %d 个" % len(majors))

    # ── 3. 研究生专业 ──
    # 清华大学研究生招生网
    grad_majors = set()
    yzb_urls = [
        "https://yz.tsinghua.edu.cn/",
        "https://yz.tsinghua.edu.cn/zsml/",
    ]
    for yz_url in yzb_urls:
        html3 = fetch(yz_url)
        if html3:
            s3 = soup(html3)
            for a in s3.find_all("a", href=True):
                text = a.get_text(strip=True)
                href = a.get("href", "")
                if text and any(k in text for k in ["硕士", "博士", "招生", "专业"]):
                    full = urljoin(yz_url, href)
                    h2 = fetch(full)
                    if h2:
                        s2 = soup(h2)
                        for cell in s2.find_all(["td", "a", "li"]):
                            t = cell.get_text(strip=True)
                            if t and 3 <= len(t) <= 60 and not any(k in t for k in ["首页", "上一页", "下一页", "联系"]):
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
