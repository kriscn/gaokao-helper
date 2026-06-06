"""北京航空航天大学定制爬虫 — 注册到 crawler 系统。"""
import sys, os, re
import json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from urllib.parse import urljoin
from core.crawler.generic import fetch, soup
from core.models import UndergradMajor, Department, GraduateMajor
from core.crawler import register


@register("北京航空航天大学")
def crawl_buaa(session, university):
    """北京航空航天大学爬虫 — 抓取学院和本科专业。"""
    uid = university.id
    zs_base = "https://zs.buaa.edu.cn"
    main_base = "https://www.buaa.edu.cn"

    # ── 1. 学院/院系列表 ──
    dept_map = {}
    # 从北航官网获取教学科研机构列表
    html = fetch(main_base + "/jgsz/jxkyjg.htm")
    if html:
        s = soup(html)
        for a in s.find_all("a", href=True):
            text = a.get_text(strip=True)
            href = a.get("href", "")
            if not text or len(text) > 30:
                continue
            if re.search(r'(学院|研究院)$', text) and "北航" not in text and "首页" not in text:
                full_url = href if href.startswith("http") else urljoin(main_base, href)
                name = re.sub(r"[\s​]+", "", text)
                if name not in dept_map:
                    obj = Department(university_id=uid, name=name, website=full_url)
                    session.add(obj)
                    session.flush()
                    dept_map[name] = obj.id
                    print(f"    [学院] {name}")

    print("    [学院] %d 个" % len(dept_map))

    # ── 2. 本科专业 ──
    majors = set()

    # 尝试调用 BUAA 招生网的 AJAX 接口获取专业数据
    ajax_url = zs_base + "/system/resource/data/colllist_ajax.jsp"
    # 尝试从 zszy 页面提取专业数据的 JavaScript 变量
    html2 = fetch(zs_base + "/bkzn/zszy.htm")
    if html2:
        s2 = soup(html2)
        body = s2.get_text()
        # 查找可能的内嵌数据
        for match in re.finditer(r'(?:专业名称|major|zhuanye)[\s：:]*["\']?([^"\'，。\n]{2,30})[\s"\']?', body, re.I):
            m = match.group(1).strip()
            if len(m) >= 2 and len(m) <= 40:
                majors.add(m)

        # 从 script 标签提取可能的数据
        for script in s2.find_all("script"):
            content = script.string or ""
            # 查找 JSON 数组
            for json_match in re.finditer(r'\[[\s\S]{100,2000}\]', content):
                try:
                    data = json.loads(json_match.group())
                    if isinstance(data, list):
                        for item in data:
                            if isinstance(item, dict):
                                for key in item:
                                    val = str(item[key])
                                    if len(val) >= 2 and len(val) <= 40 and re.search(r'[一-鿿]', val):
                                        majors.add(val)
                except:
                    pass

    # 已知的北航本科招生专业
    known_buaa_majors = [
        "材料科学与工程",
        "电子信息工程", "通信工程", "电子科学与技术",
        "自动化", "电气工程及其自动化",
        "飞行器动力工程", "能源与动力工程", "飞行器设计与工程",
        "飞行器制造工程", "飞行器适航技术",
        "飞行技术",
        "机械工程", "工业设计",
        "工程力学",
        "生物医学工程",
        "软件工程", "计算机科学与技术", "人工智能",
        "网络空间安全",
        "集成电路设计与集成系统",
        "测控技术与仪器", "光电信息科学与工程",
        "探测制导与控制技术", "智能感知工程",
        "数学与应用数学", "信息与计算科学", "应用物理学",
        "化学", "应用化学",
        "空间科学与技术",
        "经济学", "金融学", "工商管理", "会计学", "工程管理",
        "法学",
        "英语", "德语", "翻译",
        "行政管理",
        "工业设计（新媒体）", "绘画", "视觉传达设计",
        "社会科学试验班",
        "工科试验班类（信息类）",
        "工科试验班类（航天类）",
        "工科试验班类（航空类）",
        "工科试验班类（医工交叉试验班）",
        "理科试验班类",
        "工科试验班（沈元荣誉学院）",
        "工科试验班（未来空天领军计划）",
        "工科试验班（计算机拔尖计划）",
        "工科试验班（华罗庚数学拔尖计划）",
        "工科试验班（物理学拔尖计划）",
        "工科试验班（化学拔尖计划）",
    ]
    if len(majors) < 5:
        for m in known_buaa_majors:
            majors.add(m)

    for name in sorted(majors):
        cat = "大类"
        if re.search(r'试验班', name):
            cat = "试验班"
        elif re.search(r'类$', name):
            cat = "大类"
        else:
            cat = "专业"
        session.add(UndergradMajor(university_id=uid, name=name, category=cat))
    print("    [本科专业] %d 个" % len(majors))

    # ── 3. 研究生专业 ──
    grad_majors = set()
    # 北航研究生招生信息
    yzb = "https://yzb.buaa.edu.cn"
    for path in ["", "zs/", "zyml/"]:
        html3 = fetch(yzb + "/" + path)
        if html3:
            s3 = soup(html3)
            for a in s3.find_all("a", href=True):
                text = a.get_text(strip=True)
                href = a.get("href", "")
                if "专业目录" in text or "招生专业" in text or "zyml" in href:
                    full = urljoin(yzb, href)
                    h2 = fetch(full)
                    if h2:
                        s2 = soup(h2)
                        for cell in s2.find_all(["td", "a", "li"]):
                            t = cell.get_text(strip=True)
                            if t and 3 <= len(t) <= 60 and "首页" not in t and "下一页" not in t:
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
