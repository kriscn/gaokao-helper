"""政府工作报告全文爬虫 — 采集主要省市近三年全文，合规抓取。

流程:
  1. robots.txt 检查 (urllib.robotparser)
  2. 随机延迟 3-8 秒
  3. 下载 HTML/PDF → 提取全文
  4. 合并到 data/gov_reports.json

用法:
  .venv/Scripts/python scripts/crawl_gov_reports_fulltext.py              # 增量
  .venv/Scripts/python scripts/crawl_gov_reports_fulltext.py --force      # 强制重抓
  .venv/Scripts/python scripts/crawl_gov_reports_fulltext.py --log        # 查看日志
  .venv/Scripts/python scripts/crawl_gov_reports_fulltext.py --dry-run    # 只检查不抓
"""
import sys
import os
import json
import random
import time
import re
import hashlib
from datetime import datetime
from urllib.robotparser import RobotFileParser
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import requests
except ImportError:
    print("请先安装 requests: pip install requests")
    sys.exit(1)

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
LOG_DIR = os.path.join(DATA_DIR, "crawl_logs")
os.makedirs(LOG_DIR, exist_ok=True)

REPORTS_FILE = os.path.join(DATA_DIR, "gov_reports.json")

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
REQUEST_TIMEOUT = 30
REQUEST_DELAY = (4, 9)  # 随机延迟秒数

# ─── 全量 URL 映射 ──────────────────────────────────────────────
# 每省市每年一条 URL（来自搜索结果验证），可增量追加
REPORT_URLS: dict[str, dict[int, str]] = {
    "北京市": {
        2024: "https://invest.beijing.gov.cn/zwgk/ywsd/202401/t20240129_3547678.html",
        2025: "https://wb.beijing.gov.cn/home/gjjwzx/xxzl/202502/t20250211_4008010.html",
        2026: "https://www.beijing.gov.cn/zhengce/zhengcefagui/202602/t20260228_4545451.html",
    },
    "天津市": {
        2024: "http://news.enorth.com.cn/system/2024/01/29/055169474.shtml",
        2025: "https://www.tj.gov.cn/zwgk/zfgzbg/202501/t20250120_6838884.html",
        2026: "https://www.tj.gov.cn/sy/tjxw/202602/t20260203_7237921.html",
    },
    "上海市": {
        2024: "http://sh.people.com.cn/n2/2024/0130/c409996-40732132.html",
        2025: "https://www.shanghai.gov.cn/nw12336/20250120/2695cf0504374312b7869955d0f0f817.html",
        2026: "https://www.shanghai.gov.cn/nw12336/20260225/ced6147d03154dd586aaec06a9319987.html",
    },
    "广东省": {
        2024: "https://service.dva.gd.gov.cn/gdylw/zyss/202403/95c4620c403a4b83a62e5e32e7e41e25.shtml",
        2025: "http://www.gd.gov.cn/xxts/content/post_4656824.html",
        2026: "http://www.gd.gov.cn/gkmlpt/content/4/4851/mpost_4851130.html",
    },
    "深圳市": {
    },
    "江苏省": {
        2024: "https://www.xhby.net/content/s65b78858e4b076efe7888f66.html",
        2025: "https://www.jiangsu.gov.cn/art/2025/2/26/art_64797_11500332.html",
        2026: "http://www.js.gov.cn/art/2026/4/1/art_64797_11752468.html",
    },
    "浙江省": {
        2024: "http://zj.people.com.cn/n2/2024/0129/c186327-40731056.html",
        2025: "https://www.zj.gov.cn/art/2025/1/21/art_1229019379_5447301.html",
        2026: "https://www.zj.gov.cn/col/col1229019379/art/2026/art_dc38ffc48b3f449a8fefaa1a2349c9b8.html",
    },
    "山东省": {
        2024: "http://xfj.shandong.gov.cn/articles/ch00005/202401/bf395a85-a8f6-41a5-8444-7f028b679798.shtml",
        2025: "http://www.shandong.gov.cn/art/2025/3/20/art_100619_46001.html",
        2026: "http://wap.sdein.gov.cn/hbyw/202602/t20260201_4924924.html",
    },
    "四川省": {
    },
    "湖北省": {
        2024: "http://hb.people.com.cn/n2/2024/0208/c192237-40743222.html",
        2025: "https://hubei.gov.cn/zwgk/hbyw/hbywqb/202501/t20250124_5517992.shtml",
        2026: "http://www.hubei.gov.cn/zwgk/hbyw/hbywqb/202602/t20260205_5870432.shtml",
    },
}


# ─── robots.txt 合规（使用共享模块）────────────────────────


def _log(status: str, detail: str = ""):
    path = os.path.join(LOG_DIR, "gov_reports_crawl.jsonl")
    entry = {
        "time": datetime.now().isoformat(),
        "crawler": "政府工作报告全文",
        "status": status,
        "detail": detail[:200],
    }
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print(f"  [{status}] {detail}")


def load_existing() -> dict[str, dict]:
    """读取现有数据，返回 {province_year: entry}。"""
    if not os.path.exists(REPORTS_FILE):
        return {}
    with open(REPORTS_FILE, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
            if isinstance(data, list):
                return {f"{e['province']}_{e['year']}": e for e in data}
            return data
        except (json.JSONDecodeError, TypeError):
            return {}


def extract_text_from_html(html: str) -> str:
    """从 HTML 中提取正文文本。"""
    # 去 script / style
    html = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
    html = re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.DOTALL | re.IGNORECASE)
    # 提取 <p>、<span>、<div> 中的文本
    texts = []
    for tag in ('p', 'span', 'div', 'article', 'section'):
        for m in re.finditer(rf'<{tag}[^>]*>(.*?)</{tag}>', html, re.DOTALL | re.IGNORECASE):
            t = re.sub(r'<[^>]+>', '', m.group(1))
            t = t.strip()
            if t and len(t) > 10:  # 短片段跳过
                texts.append(t)
    # 去重（gov 网站常有重复内容）
    seen = set()
    unique = []
    for t in texts:
        key = t[:50]
        if key not in seen:
            seen.add(key)
            unique.append(t)
    full = '\n'.join(unique)
    full = re.sub(r'\s*\n\s*', '\n', full).strip()
    return full


def fetch_full_text(url: str, province: str, year: int) -> str | None:
    """下载并提取全文。返回文本或 None。"""
    # robots.txt 检查
    if not check_robots(url):
        _log("BLOCKED", f"{province} {year}年: robots.txt 禁止抓取 {url}")
        return None

    try:
        r = requests.get(
            url,
            headers={"User-Agent": USER_AGENT},
            timeout=REQUEST_TIMEOUT,
            allow_redirects=True,
        )
        r.raise_for_status()
        content_type = r.headers.get("Content-Type", "")
        # PDF 处理
        if "pdf" in content_type.lower() or url.lower().endswith(".pdf"):
            _log("SKIP", f"{province} {year}年: PDF 暂不支持提取")
            return None

        html = r.text
        text = extract_text_from_html(html)

        if len(text) < 500:
            _log("SHORT", f"{province} {year}年: 提取文本仅 {len(text)} 字符，可能失败")
            return None

        _log("OK", f"{province} {year}年: {len(text)} 字符")
        return text

    except requests.exceptions.RequestException as e:
        _log("FAIL", f"{province} {year}年: {e}")
        return None


def main(force: bool = False, dry_run: bool = False):
    """主入口。"""
    print(f"{'='*55}")
    print(f"政府工作报告全文爬虫")
    if dry_run:
        print("模式: 仅检查 (dry-run)")
    elif force:
        print("模式: 强制重抓")
    else:
        print("模式: 增量 (已有全文的跳过)")
    print(f"{'='*55}")

    existing = load_existing()
    total_urls = sum(len(years) for years in REPORT_URLS.values())
    fetched = 0
    skipped = 0
    failed = 0

    for province in sorted(REPORT_URLS):
        years = REPORT_URLS[province]
        for year in sorted(years.keys()):
            url = years[year]
            key = f"{province}_{year}"

            # 检查是否已有全文
            existing_entry = existing.get(key)
            if not force and existing_entry and existing_entry.get("full_text"):
                print(f"  {province} {year}年: 已有全文，跳过")
                skipped += 1
                continue

            if dry_run:
                allowed = check_robots(url)
                flag = "✓" if allowed else "✗"
                print(f"  {flag} {province} {year}年: {url[:90]}")
                continue

            print(f"\n  {province} {year}年 → {url}")
            time.sleep(random.uniform(*REQUEST_DELAY))

            text = fetch_full_text(url, province, year)
            if text:
                # 更新现有条目或新建
                entry = existing_entry or {}
                entry.update({
                    "province": province,
                    "year": year,
                    "full_text": text,
                    "text_length": len(text),
                    "url": url,
                    "crawled_at": datetime.now().isoformat(),
                })
                existing[key] = entry
                fetched += 1
            else:
                failed += 1

    # 保存
    if not dry_run and (fetched > 0 or force):
        sorted_entries = sorted(
            existing.values(),
            key=lambda x: (x.get("province", ""), -(x.get("year", 0)))
        )
        with open(REPORTS_FILE, "w", encoding="utf-8") as f:
            json.dump(sorted_entries, f, ensure_ascii=False, indent=2)
        print(f"\n{'='*55}")
        print(f"已完成: 新增/更新 {fetched}, 跳过 {skipped}, 失败 {failed}")
        print(f"总计: {len(sorted_entries)} 条")
    elif dry_run:
        provs = len(REPORT_URLS)
        print(f"\ndry-run: {provs} 省市, {total_urls} 条 URL")
        print("移除 --dry-run 后执行实际抓取")


def show_log(days: int = 30):
    path = os.path.join(LOG_DIR, "gov_reports_crawl.jsonl")
    if not os.path.exists(path):
        print("暂无日志")
        return
    with open(path, "r", encoding="utf-8") as f:
        logs = [json.loads(l) for l in f if l.strip()]
    recent = [e for e in logs if (datetime.now() - datetime.fromisoformat(e["time"])).days < days]
    print(f"\n最近 {len(recent)} 条记录:")
    for e in recent[-30:]:
        t = e["time"][:19]
        s = e["status"].ljust(8)
        d = e["detail"][:70]
        print(f"  {t} [{s}] {d}")


if __name__ == "__main__":
    if "--log" in sys.argv:
        show_log()
    elif "--dry-run" in sys.argv:
        main(dry_run=True)
    elif "--force" in sys.argv:
        main(force=True)
    else:
        main()
