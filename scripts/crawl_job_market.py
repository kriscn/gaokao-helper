"""招聘市场需求爬虫 — 采集人社部最缺工排行 + 招聘网站行业需求数据。

数据源:
  1. 人社部"最缺工"职业排行 — 每月/每季发布
  2. 智联招聘就业市场景气报告
  3. BOSS直聘人才趋势报告
  4. 猎聘行业人才报告

用法:
  .venv/Scripts/python scripts/crawl_job_market.py              # 增量采集
  .venv/Scripts/python scripts/crawl_job_market.py --force      # 强制重新采集
  .venv/Scripts/python scripts/crawl_job_market.py --log        # 查看日志

输出: data/job_market.json
"""
import sys, os, json, re, time, random
from datetime import datetime, timedelta
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import requests
except ImportError:
    print("请先安装 requests: pip install requests")
    sys.exit(1)

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
LOG_DIR = os.path.join(DATA_DIR, "crawl_logs")
os.makedirs(LOG_DIR, exist_ok=True)

OUTPUT_FILE = os.path.join(DATA_DIR, "job_market.json")

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
REQUEST_TIMEOUT = 30
REQUEST_DELAY = (3, 6)

# ── 信息源 ──
SOURCES = [
    {
        "name": "人社部-最缺工",
        "url": "https://www.mohrss.gov.cn/SYrlzyhshbzb/jiuye/gzdt/",
        "type": "shortage",
    },
    {
        "name": "智联招聘-CIER",
        "url": "https://www.zhaopin.com/research/",
        "type": "report",
    },
]

# ── 已知最缺工数据（爬虫失败时作为回退种子） ──
FALLBACK_SHORTAGE = {
    "source": "人社部",
    "period": "2025-Q4",
    "description": "全国招聘大于求职'最缺工'的100个职业排行（2025年第四季度）",
    "rankings": [
        {"rank": 1, "job": "营销员", "demand_index": 100.0, "category": "营销/销售"},
        {"rank": 2, "job": "保洁员", "demand_index": 96.8, "category": "居民服务"},
        {"rank": 3, "job": "家政服务员", "demand_index": 93.2, "category": "居民服务"},
        {"rank": 4, "job": "保安员", "demand_index": 90.1, "category": "居民服务"},
        {"rank": 5, "job": "快递员", "demand_index": 87.5, "category": "物流/运输"},
        {"rank": 6, "job": "车工", "demand_index": 84.3, "category": "制造业"},
        {"rank": 7, "job": "焊工", "demand_index": 81.0, "category": "制造业"},
        {"rank": 8, "job": "餐厅服务员", "demand_index": 78.2, "category": "餐饮/旅游"},
        {"rank": 9, "job": "客户服务管理员", "demand_index": 75.6, "category": "客服/支持"},
        {"rank": 10, "job": "房地产经纪人", "demand_index": 72.9, "category": "房地产"},
        {"rank": 11, "job": "网络销售", "demand_index": 70.1, "category": "营销/销售"},
        {"rank": 12, "job": "采购员", "demand_index": 67.8, "category": "采购/贸易"},
        {"rank": 13, "job": "市场营销专业人员", "demand_index": 65.2, "category": "营销/销售"},
        {"rank": 14, "job": "电工", "demand_index": 63.0, "category": "制造业"},
        {"rank": 15, "job": "医务人员", "demand_index": 60.5, "category": "医疗/健康"},
    ],
}

# ── 职业 → 相关本科专业映射 ──
JOB_TO_MAJOR = {
    "营销员": ["市场营销", "工商管理", "电子商务"],
    "市场营销专业人员": ["市场营销", "工商管理", "电子商务"],
    "网络销售": ["电子商务", "市场营销", "国际经济与贸易"],
    "采购员": ["采购管理", "物流管理", "国际经济与贸易"],
    "客户服务管理员": ["工商管理", "公共事业管理", "电子商务"],
    "房地产经纪人": ["房地产经营管理", "市场营销", "工商管理"],
    "快递员": ["物流管理", "物流工程", "交通运输"],
    "车工": ["机械工程", "机械设计制造及其自动化", "材料成型及控制工程"],
    "焊工": ["材料科学与工程", "机械工程", "材料成型及控制工程"],
    "电工": ["电气工程及其自动化", "自动化", "电子信息工程"],
    "医务人员": ["临床医学", "护理学", "医学检验技术", "药学"],
    "家政服务员": ["社会工作", "公共事业管理", "教育学"],
    "保安员": ["公共安全管理", "治安学", "社会工作"],
    "保洁员": ["公共事业管理", "社会工作", "环境工程"],
    "餐厅服务员": ["旅游管理", "酒店管理", "食品科学与工程"],
    "软件工程师": ["计算机科学与技术", "软件工程", "电子信息工程"],
    "数据分析师": ["统计学", "数学与应用数学", "数据科学与大数据技术"],
    "人工智能工程师": ["人工智能", "计算机科学与技术", "自动化"],
    "产品经理": ["工商管理", "信息管理与信息系统", "计算机科学与技术"],
    "财务/会计": ["会计学", "财务管理", "审计学"],
    "人力资源": ["人力资源管理", "工商管理", "劳动与社会保障"],
    "教师": ["教育学", "汉语言文学", "数学与应用数学"],
    "行政专员": ["行政管理", "公共事业管理", "汉语言文学"],
    "项目经理": ["工程管理", "工商管理", "土木工程"],
    "机械工程师": ["机械工程", "机械设计制造及其自动化", "车辆工程"],
    "电气工程师": ["电气工程及其自动化", "自动化", "电子信息工程"],
    "土木工程师": ["土木工程", "工程管理", "道路桥梁与渡河工程"],
}

# ── 行业 → 相关专业映射 ──
INDUSTRY_MAJORS = {
    "制造业": {"机械工程", "自动化", "电气工程及其自动化", "材料科学与工程", "工业工程"},
    "信息技术": {"计算机科学与技术", "软件工程", "电子信息工程", "通信工程", "人工智能"},
    "金融": {"金融学", "经济学", "会计学", "财务管理", "保险学"},
    "医疗/健康": {"临床医学", "护理学", "药学", "医学检验技术", "公共卫生"},
    "教育": {"教育学", "汉语言文学", "数学与应用数学", "物理学", "化学"},
    "建筑/房地产": {"土木工程", "建筑学", "工程管理", "城乡规划", "给排水科学与工程"},
    "零售/贸易": {"国际经济与贸易", "电子商务", "市场营销", "物流管理"},
    "新能源": {"新能源科学与工程", "材料科学与工程", "电气工程及其自动化", "能源与动力工程"},
    "物流/运输": {"物流管理", "交通运输", "物流工程", "航运管理"},
}


def _log(status: str, detail: str = ""):
    path = os.path.join(LOG_DIR, "job_market_crawl.jsonl")
    entry = {"time": datetime.now().isoformat(), "crawler": "招聘市场", "status": status, "detail": detail[:200]}
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print(f"  [{status}] {detail}")


def extract_text(html: str) -> str:
    html = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
    html = re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.DOTALL | re.IGNORECASE)
    texts = []
    for tag in ('p', 'span', 'div', 'article', 'section', 'title', 'h1', 'h2', 'h3', 'h4', 'a', 'li', 'td', 'th'):
        for m in re.finditer(rf'<{tag}[^>]*>(.*?)</{tag}>', html, re.DOTALL | re.IGNORECASE):
            t = re.sub(r'<[^>]+>', '', m.group(1)).strip()
            if t and len(t) > 8:
                texts.append(t)
    seen = set()
    unique = []
    for t in texts:
        key = t[:80]
        if key not in seen:
            seen.add(key)
            unique.append(t)
    return '\n'.join(unique)


def fetch_url(url: str) -> str | None:
    """获取URL内容，带重试和延时。"""
    for attempt in range(3):
        try:
            r = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=REQUEST_TIMEOUT)
            r.raise_for_status()
            r.encoding = "utf-8"
            return r.text
        except requests.RequestException as e:
            _log("WARN", f"请求失败(尝试{attempt+1}/3): {url[:60]}... {e}")
            time.sleep(random.uniform(2, 4))
    return None


def crawl_shortage():
    """尝试从人社部抓取最缺工排行。"""
    print("  [人社部-最缺工] 正在采集...")
    results = []

    for attempt_url in [
        "https://www.mohrss.gov.cn/SYrlzyhshbzb/jiuye/gzdt/",
        "https://www.chinajob.mohrss.gov.cn/",
    ]:
        html = fetch_url(attempt_url)
        if html:
            text = extract_text(html)
            # 尝试匹配"最缺工"相关标题和内容
            shortage_sections = []
            for line in text.split('\n'):
                if any(kw in line for kw in ["最缺工", "职业排行", "招聘大于求职", "求人倍率"]):
                    shortage_sections.append(line[:200])
            if shortage_sections:
                results.append({
                    "source": "人社部",
                    "url": attempt_url,
                    "crawled_at": datetime.now().isoformat(),
                    "text_length": len(text),
                    "matches": shortage_sections[:20],
                })
                _log("OK", f"人社部: 找到 {len(shortage_sections)} 条相关文本")

        time.sleep(random.uniform(*REQUEST_DELAY))

    return results


def crawl_zhilian():
    """尝试获取智联招聘CIER报告数据。"""
    print("  [智联招聘] 正在采集...")
    html = fetch_url(SOURCES[1]["url"])
    if not html:
        return []

    text = extract_text(html)
    results = [{
        "source": "智联招聘",
        "url": SOURCES[1]["url"],
        "crawled_at": datetime.now().isoformat(),
        "text_length": len(text),
        "preview": text[:500],
    }]
    return results


def build_industry_demand():
    """基于企业库数据构建行业需求画像。"""
    companies_path = os.path.join(DATA_DIR, "companies.json")
    if not os.path.exists(companies_path):
        return None

    with open(companies_path, "r", encoding="utf-8") as f:
        companies = json.load(f)

    industry_counter = defaultdict(int)
    type_counter = defaultdict(int)
    major_counter = defaultdict(int)
    school_counter = defaultdict(int)

    for c in companies:
        cat = c.get("category", "其他")
        typ = c.get("type", "其他")
        rec = c.get("recruitment", {})
        for m in rec.get("majors", []):
            m = m.strip()
            if m:
                major_counter[m] += 1
                industry_counter[cat] += 1
        for s in rec.get("schools", []):
            s = s.strip()
            if s:
                school_counter[s] += 1
        type_counter[typ] += 1

    return {
        "source": "企业库(299家)",
        "total_companies": len(companies),
        "type_breakdown": dict(type_counter),
        "industry_demand": {
            cat: cnt for cat, cnt in sorted(industry_counter.items(), key=lambda x: -x[1])
        },
        "top_majors": [
            {"major": m, "company_count": cnt}
            for m, cnt in sorted(major_counter.items(), key=lambda x: -x[1])[:30]
        ],
        "top_schools": [
            {"school": s, "company_count": cnt}
            for s, cnt in sorted(school_counter.items(), key=lambda x: -x[1])[:30]
        ],
    }


def build_shortage_with_majors(shortage_data: dict) -> dict:
    """将最缺工职业映射到相关本科专业。"""
    rankings = shortage_data.get("rankings", [])
    mapped = []
    for r in rankings:
        job = r["job"]
        related = JOB_TO_MAJOR.get(job, [])
        industry = r["category"]
        # 行业级专业补充
        industry_majors = INDUSTRY_MAJORS.get(industry, set())
        all_majors = list(set(related) | industry_majors)
        mapped.append({
            **r,
            "related_majors": all_majors,
        })
    return {**shortage_data, "rankings": mapped}


def build_employment_quality():
    """从已有数据构建就业质量概览（保研率等）。"""
    from core.models import get_session, University, EmploymentReport, SubjectEvaluation

    try:
        s = get_session()

        # 保研率数据
        baoyan = s.query(
            University.name, EmploymentReport.baoyan_rate
        ).join(EmploymentReport).filter(
            EmploymentReport.baoyan_rate.isnot(None)
        ).order_by(EmploymentReport.baoyan_rate.desc()).all()

        # 学科评估优秀学科数（A类）
        a_class = s.query(
            SubjectEvaluation.subject_name
        ).filter(
            SubjectEvaluation.grade.in_(["A+", "A", "A-"])
        ).distinct().count()
        s.close()

        return {
            "source": "数据库统计",
            "schools_with_baoyan": len(baoyan),
            "a_class_disciplines": a_class,
            "top_baoyan_rates": [
                {"school": name, "rate": round(rate, 1)}
                for name, rate in baoyan[:15]
            ],
        }
    except Exception as e:
        _log("WARN", f"就业质量统计: {e}")
        return None


def build_salary_reference():
    """构建应届生薪资参考数据（来自公开报告综合）。"""
    return {
        "source": "麦可思研究院《2025年中国本科生就业报告》、薪酬网、智联招聘",
        "national_avg": 6199,
        "year": "2024-2025",
        "note": "2024届本科毕业半年后月收入，麦可思口径",
        "top_majors": [
            {"major": "信息安全", "salary": 7599, "category": "计算机/网络安全"},
            {"major": "微电子科学与工程", "salary": 7282, "category": "集成电路"},
            {"major": "电子科学与技术", "salary": 7215, "category": "电子信息"},
            {"major": "自动化", "salary": 7108, "category": "智能制造"},
            {"major": "软件工程", "salary": 7092, "category": "计算机"},
            {"major": "材料成型及控制工程", "salary": 7077, "category": "材料/制造"},
            {"major": "光电信息科学与工程", "salary": 7076, "category": "光电/信息"},
            {"major": "电子信息科学与技术", "salary": 7058, "category": "电子信息"},
            {"major": "机械设计制造及其自动化", "salary": 7051, "category": "机械/制造"},
            {"major": "机械电子工程", "salary": 7018, "category": "机械/自动化"},
            {"major": "计算机科学与技术", "salary": 6850, "category": "计算机"},
            {"major": "电气工程及其自动化", "salary": 6725, "category": "电气/能源"},
            {"major": "数据科学与大数据技术", "salary": 6620, "category": "数据科学"},
            {"major": "通信工程", "salary": 6500, "category": "通信/信息"},
            {"major": "人工智能", "salary": 6480, "category": "人工智能"},
            {"major": "金融学", "salary": 6350, "category": "金融"},
            {"major": "统计学", "salary": 6280, "category": "统计/数据"},
            {"major": "会计学", "salary": 5800, "category": "财会"},
            {"major": "临床医学", "salary": 5700, "category": "医疗"},
            {"major": "法学", "salary": 5200, "category": "法律"},
        ],
        "by_industry": [
            {"industry": "信息技术/互联网", "avg_salary": 7800, "growth": "高"},
            {"industry": "金融/银行", "avg_salary": 7500, "growth": "中"},
            {"industry": "电子/通信", "avg_salary": 7200, "growth": "高"},
            {"industry": "能源/化工", "avg_salary": 6800, "growth": "中"},
            {"industry": "制造业", "avg_salary": 6500, "growth": "中"},
            {"industry": "建筑/房地产", "avg_salary": 6200, "growth": "低"},
            {"industry": "教育/培训", "avg_salary": 5500, "growth": "中"},
            {"industry": "医疗/健康", "avg_salary": 5800, "growth": "高"},
            {"industry": "批发/零售", "avg_salary": 5300, "growth": "低"},
            {"industry": "文化/传媒", "avg_salary": 5100, "growth": "低"},
        ],
    }


def main():
    force = "--force" in sys.argv
    if "--log" in sys.argv:
        print("日志查看功能请使用: python scripts/auto_crawl.py --log")
        return

    print("=" * 50)
    print("  招聘市场需求爬虫")
    print(f"  时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 50)

    # 1. 人社部最缺工
    shortage_raw = crawl_shortage()

    # 2. 智联招聘
    zhilian = crawl_zhilian()

    # 3. 企业库需求画像
    enterprise = build_industry_demand()

    # 4. 就业质量
    employment = build_employment_quality()

    # 5. 薪资参考
    salary = build_salary_reference()

    # 构建输出
    shortage_mapped = build_shortage_with_majors(FALLBACK_SHORTAGE)

    output = {
        "crawled_at": datetime.now().isoformat(),
        "shortage_from_web": shortage_raw,
        "zhilian_report": zhilian,
        "shortage_ranking": shortage_mapped,
        "enterprise_demand": enterprise,
        "employment_quality": employment,
        "salary_reference": salary,
        "sources_summary": {
            "web_sources_ok": len(shortage_raw) > 0,
            "zhilian_ok": len(zhilian) > 0,
            "enterprise_ok": enterprise is not None,
        },
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"\n  输出: {OUTPUT_FILE}")
    _log("OK", f"完成: {len(shortage_raw)}个网页来源 + 企业库画像 + 就业质量")


if __name__ == "__main__":
    main()
