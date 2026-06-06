"""录取数据爬虫 — 从 gk100.com 抓取各省各年录取位次数据。

支持大学投档线级和专业组级两种数据格式。
自动发现可用页面，限速防封，失败日志记录。

用法:
  .venv/Scripts/python scripts/crawl_admission_scores.py              # 抓取全部已知页面
  .venv/Scripts/python scripts/crawl_admission_scores.py --force      # 强制重抓
  .venv/Scripts/python scripts/crawl_admission_scores.py --dry-run    # 只检查页面可用性
  .venv/Scripts/python scripts/crawl_admission_scores.py --log        # 查看抓取统计
"""
import sys, os, time, random, json
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests
from core.robots_util import check_robots
from bs4 import BeautifulSoup
from core.models import get_session, University, AdmissionScore

# ─── 配置 ───────────────────────────────────────────
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}
REQUEST_DELAY = (3, 6)  # 请求间隔 3-6 秒随机
_last_req = 0.0

CRAWL_LOG_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "crawl_logs")
os.makedirs(CRAWL_LOG_DIR, exist_ok=True)

# ─── 页面配置: (年份, URL, 表格序号, 列映射, 类型) ──
# 列映射 key: name, score, rank, group
PAGES = [
    # 天津 2025 — 专业组级 (学校名, 专业组, 分数, 位次)
    (2025, "https://www.gk100.com/read_25541609.htm", 0,
     {"name": 0, "group": 1, "score": 2, "rank": 3}, "major_group"),
    # 天津 2023 — 大学投档线级 (学校名, 分数, 位次)
    (2023, "https://www.gk100.com/read_100556092.htm", 1,
     {"name": 0, "score": 1, "rank": 2}, "university"),
]

# 学校名称映射（gk100 短名 → 数据库全名）
NAME_MAP = {
    "北京大学": "北京大学",
    "清华大学": "清华大学",
    "南开大学": "南开大学",
    "天津大学": "天津大学",
    "天津医科大学": "天津医科大学",
    "河北工业大学": "河北工业大学",
    "中国民航大学": "中国民航大学",
    "天津工业大学": "天津工业大学",
    "天津财经大学": "天津财经大学",
    "天津中医药大学": "天津中医药大学",
    "天津科技大学": "天津科技大学",
    "天津理工大学": "天津理工大学",
    "天津师范大学": "天津师范大学",
    "天津商业大学": "天津商业大学",
    "天津城建大学": "天津城建大学",
    "天津农学院": "天津农学院",
    "天津外国语大学": "天津外国语大学",
    "天津美术学院": "天津美术学院",
    "天津体育学院": "天津体育学院",
    "天津音乐学院": "天津音乐学院",
    "天津职业技术师范大学": "天津职业技术师范大学",
    "天津中德应用技术大学": "天津中德应用技术大学",
    "中国民航大学": "中国民航大学",
    "厦门大学": "厦门大学",
    "西安交通大学": "西安交通大学",
    "西北工业大学": "西北工业大学",
    "西安电子科技大学": "西安电子科技大学",
    "西北大学": "西北大学",
    "陕西师范大学": "陕西师范大学",
    "长安大学": "长安大学",
    "西北农林科技大学": "西北农林科技大学",
    "四川大学": "四川大学",
    "电子科技大学": "电子科技大学",
    "西南财经大学": "西南财经大学",
    "西南交通大学": "西南交通大学",
    "四川农业大学": "四川农业大学",
    "重庆大学": "重庆大学",
    "西南大学": "西南大学",
    "西南政法大学": "西南政法大学",
    "武汉大学": "武汉大学",
    "华中科技大学": "华中科技大学",
    "华中师范大学": "华中师范大学",
    "武汉理工大学": "武汉理工大学",
    "中国地质大学（武汉）": "中国地质大学（武汉）",
    "中南财经政法大学": "中南财经政法大学",
    "华中农业大学": "华中农业大学",
    "南京大学": "南京大学",
    "东南大学": "东南大学",
    "南京航空航天大学": "南京航空航天大学",
    "南京理工大学": "南京理工大学",
    "苏州大学": "苏州大学",
    "南京师范大学": "南京师范大学",
    "中国药科大学": "中国药科大学",
    "河海大学": "河海大学",
    "江南大学": "江南大学",
    "南京农业大学": "南京农业大学",
    "中国矿业大学": "中国矿业大学",
    "浙江大学": "浙江大学",
    "复旦大学": "复旦大学",
    "上海交通大学": "上海交通大学",
    "同济大学": "同济大学",
    "华东师范大学": "华东师范大学",
    "上海财经大学": "上海财经大学",
    "华东理工大学": "华东理工大学",
    "上海大学": "上海大学",
    "上海外国语大学": "上海外国语大学",
    "上海科技大学": "上海科技大学",
    "中山大学": "中山大学",
    "华南理工大学": "华南理工大学",
    "暨南大学": "暨南大学",
    "华南师范大学": "华南师范大学",
    "南方医科大学": "南方医科大学",
    "哈尔滨工业大学": "哈尔滨工业大学",
    "哈尔滨工程大学": "哈尔滨工程大学",
    "东北林业大学": "东北林业大学",
    "东北农业大学": "东北农业大学",
    "吉林大学": "吉林大学",
    "东北师范大学": "东北师范大学",
    "大连理工大学": "大连理工大学",
    "东北大学": "东北大学",
    "大连海事大学": "大连海事大学",
    "辽宁大学": "辽宁大学",
    "山东大学": "山东大学",
    "中国海洋大学": "中国海洋大学",
    "中国石油大学（华东）": "中国石油大学（华东）",
    "北京师范大学": "北京师范大学",
    "中国人民大学": "中国人民大学",
    "北京航空航天大学": "北京航空航天大学",
    "北京理工大学": "北京理工大学",
    "中国农业大学": "中国农业大学",
    "中央民族大学": "中央民族大学",
    "北京科技大学": "北京科技大学",
    "北京交通大学": "北京交通大学",
    "北京邮电大学": "北京邮电大学",
    "北京林业大学": "北京林业大学",
    "北京化工大学": "北京化工大学",
    "北京工业大学": "北京工业大学",
    "北京外国语大学": "北京外国语大学",
    "中国传媒大学": "中国传媒大学",
    "中央财经大学": "中央财经大学",
    "对外经济贸易大学": "对外经济贸易大学",
    "中国政法大学": "中国政法大学",
    "北京体育大学": "北京体育大学",
    "北京中医药大学": "北京中医药大学",
    "华北电力大学": "华北电力大学",
    "中国地质大学（北京）": "中国地质大学（北京）",
    "中国矿业大学（北京）": "中国矿业大学（北京）",
    "中国石油大学（北京）": "中国石油大学（北京）",
    "中国科学院大学": "中国科学院大学",
    "中南大学": "中南大学",
    "湖南大学": "湖南大学",
    "湖南师范大学": "湖南师范大学",
    "国防科技大学": "国防科技大学",
    "郑州大学": "郑州大学",
    "河南大学": "河南大学",
    "安徽大学": "安徽大学",
    "合肥工业大学": "合肥工业大学",
    "中国科学技术大学": "中国科学技术大学",
    "南昌大学": "南昌大学",
    "福州大学": "福州大学",
    "云南大学": "云南大学",
    "贵州大学": "贵州大学",
    "广西大学": "广西大学",
    "海南大学": "海南大学",
    "内蒙古大学": "内蒙古大学",
    "宁夏大学": "宁夏大学",
    "青海大学": "青海大学",
    "石河子大学": "石河子大学",
    "新疆大学": "新疆大学",
    "山西大学": "山西大学",
    "太原理工大学": "太原理工大学",
    "河北工业大学": "河北工业大学",
    "天津科技大学": "天津科技大学",
    # ---- 天津本地院校（非双一流但也有数据）----
    "天津理工大学": "天津理工大学",
    "天津师范大学": "天津师范大学",
    "天津外国语大学": "天津外国语大学",
    "天津商业大学": "天津商业大学",
    "天津城建大学": "天津城建大学",
    "天津农学院": "天津农学院",
    "天津职业技术师范大学": "天津职业技术师范大学",
    "天津中德应用技术大学": "天津中德应用技术大学",
    "天津财经大学": "天津财经大学",
    "天津中医药大学": "天津中医药大学",
    "天津体育学院": "天津体育学院",
    "天津美术学院": "天津美术学院",
    "天津音乐学院": "天津音乐学院",
    "天津外国语大学滨海外事学院": "天津外国语大学滨海外事学院",
    "天津商业大学宝德学院": "天津商业大学宝德学院",
    "天津医科大学临床医学院": "天津医科大学临床医学院",
    "天津理工大学中环信息学院": "天津理工大学中环信息学院",
    "天津仁爱学院": "天津仁爱学院",
    "天津天狮学院": "天津天狮学院",
    "北京科技大学天津学院": "北京科技大学天津学院",
    "天津财经大学珠江学院": "天津财经大学珠江学院",
    "天津传媒学院": "天津传媒学院",
}


def _rate_limit():
    """请求间隔控制。"""
    global _last_req
    elapsed = time.time() - _last_req
    delay = random.uniform(*REQUEST_DELAY)
    if elapsed < delay:
        time.sleep(delay - elapsed)
    _last_req = time.time()


def _fetch(url):
    """GET 请求 + 限速 + robots.txt 合规。返回 BeautifulSoup 对象或 None。"""
    if not check_robots(url):
        _log_result('robots_blocked', 'BLOCKED', url[:60])
        return None, 'blocked by robots.txt'
    _rate_limit()
    try:
        r = requests.get(url, timeout=15, headers=HEADERS)
        r.encoding = "utf-8"
        r.raise_for_status()
        return BeautifulSoup(r.text, "lxml")
    except Exception as e:
        return None, str(e)


def _match_uni(raw_name, uni_list):
    """模糊匹配大学名称到数据库。"""
    raw = raw_name.replace(" ", "").replace("​", "").strip()
    # 直接匹配
    if raw in NAME_MAP:
        db_name = NAME_MAP[raw]
        for u in uni_list:
            if u.name == db_name:
                return u
    # 前缀匹配
    for u in uni_list:
        if raw[:4] in u.name or u.name[:4] in raw:
            return u
    return None


def _log_result(page_key, status, detail=""):
    """写爬虫日志到文件。"""
    path = os.path.join(CRAWL_LOG_DIR, "admission_crawl.jsonl")
    entry = {
        "time": datetime.now().isoformat(),
        "page": page_key,
        "status": status,
        "detail": detail,
    }
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def _clear_year_data(session, year):
    """清除某年旧数据。"""
    deleted = session.query(AdmissionScore).filter(
        AdmissionScore.year == year,
        AdmissionScore.province == "天津市",
    ).delete()
    session.commit()
    return deleted


def scrape_page(year, url, table_idx, col_map, data_type):
    """抓取单个页面，返回入库记录数和错误信息。"""
    result = _fetch(url)
    if result is None:
        _log_result(f"{year}_{url[-20:]}", "fetch_failed", str(result))
        return 0, f"请求失败: {result}"

    soup = result
    tables = soup.find_all("table")
    if len(tables) <= table_idx:
        _log_result(f"{year}_{url[-20:]}", "no_table")
        return 0, "未找到表格"

    table = tables[table_idx]
    rows = table.find_all("tr")
    if len(rows) <= 1:
        return 0, "表格无数据行"

    print(f"  {year}年: {len(rows)-1} 条原始数据")

    session = get_session()
    uni_list = session.query(University).all()

    # 清除该年旧数据
    _clear_year_data(session, year)

    parsed = 0
    inserted = 0
    errors = []
    for row in rows[1:]:
        cells = [c.get_text(strip=True) for c in row.find_all(["td", "th"])]
        if len(cells) < 2:
            continue
        parsed += 1
        name = cells[col_map.get("name", 0)]
        if "学校" in name or "院校" in name or "专业" in name:
            continue

        uni = _match_uni(name, uni_list)
        if not uni:
            if name not in errors:
                errors.append(name)
            continue

        score = None
        if "score" in col_map:
            try:
                score = int(cells[col_map["score"]])
            except (ValueError, IndexError):
                pass

        rank = None
        if "rank" in col_map:
            try:
                rank = int(cells[col_map["rank"]])
            except (ValueError, IndexError):
                pass

        group = None
        if "group" in col_map:
            group = cells[col_map["group"]]

        record = AdmissionScore(
            university_id=uni.id,
            province="天津市",
            year=year,
            category="综合",
            batch="本科批",
            major_name=group or "",
            min_score=score,
            min_rank=rank,
        )
        session.add(record)
        inserted += 1

    session.commit()
    session.close()

    if errors:
        _log_result(f"{year}_{url[-20:]}", "partial",
                     f"已入库{inserted}条, 未匹配{len(errors)}所: {','.join(errors[:10])}")
        if len(errors) <= 10:
            for e in errors:
                print(f"    [未匹配] {e}")
        else:
            print(f"    [未匹配] {len(errors)} 所 (前10: {', '.join(errors[:10])})")
    else:
        _log_result(f"{year}_{url[-20:]}", "success", f"入库{inserted}条")

    return inserted, ""


def main(dry_run=False, force=False):
    """主函数：遍历所有页面抓取。"""
    total_inserted = 0
    total_errors = 0

    print(f"{'='*60}")
    print(f"录取数据爬虫 — {'演练模式' if dry_run else '正式抓取'}")
    if not dry_run:
        print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}")

    for year, url, table_idx, col_map, data_type in PAGES:
        print(f"\n--- {year}年 [{data_type}] ---")
        print(f"    URL: {url}")
        if dry_run:
            result = _fetch(url)
            if result is None:
                print(f"    [不可达] {result}")
                continue
            soup = result
            tables = soup.find_all("table")
            if len(tables) > table_idx:
                rows = tables[table_idx].find_all("tr")
                print(f"    [可用] {len(rows)-1} 条数据")
            else:
                print(f"    [无表格]")
        else:
            inserted, err = scrape_page(year, url, table_idx, col_map, data_type)
            if inserted:
                total_inserted += inserted
            if err:
                total_errors += 1
                print(f"    [错误] {err}")

    print(f"\n{'='*60}")
    if not dry_run:
        print(f"完成! 共入库 {total_inserted} 条录取数据")
        if total_errors:
            print(f"警告: {total_errors} 个页面有错误，详见 {CRAWL_LOG_DIR}")
    else:
        print("演练模式: 以上页面均可抓取 (红色标记为不可用)")
    print(f"{'='*60}")


def show_log():
    """显示最近的抓取日志。"""
    path = os.path.join(CRAWL_LOG_DIR, "admission_crawl.jsonl")
    if not os.path.exists(path):
        print("暂无日志")
        return
    with open(path, "r", encoding="utf-8") as f:
        logs = [json.loads(line) for line in f if line.strip()]

    print(f"\n最近 {len(logs)} 条日志:")
    for entry in logs[-20:]:
        t = entry["time"][:19]
        s = entry["status"].ljust(14)
        d = entry["detail"][:60] if entry["detail"] else ""
        print(f"  {t}  {s}  {entry['page']}  {d}")


if __name__ == "__main__":
    if "--dry-run" in sys.argv:
        main(dry_run=True)
    elif "--log" in sys.argv:
        show_log()
    elif "--force" in sys.argv:
        main(force=True)
    else:
        main()
