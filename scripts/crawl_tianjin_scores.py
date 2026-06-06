#!/usr/bin/env python3
"""天津录取数据爬虫 — 从 gk100.com 抓取各大学在天津的录取位次。"""
import sys, os, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests
from bs4 import BeautifulSoup
from core.models import get_session, University, AdmissionScore


PAGES = [
    (2023, "https://www.gk100.com/read_100556092.htm", 1, {"name": 0, "score": 1, "rank": 2}),
    (2025, "https://www.gk100.com/read_25541609.htm", 0, {"name": 0, "group": 1, "score": 2, "rank": 3}),
]

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

# 建立名称映射表（gk100上的短名 → 数据库全名）
NAME_MAP = {
    "天津大学": "天津大学",
    "南开大学": "南开大学",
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
    "北京科技大学天津学院": "北京科技大学天津学院",
    "天津财经大学珠江学院": "天津财经大学珠江学院",
    "天津外国语大学滨海外事学院": "天津外国语大学滨海外事学院",
    "天津商业大学宝德学院": "天津商业大学宝德学院",
    "天津医科大学临床医学院": "天津医科大学临床医学院",
    "天津理工大学中环信息学院": "天津理工大学中环信息学院",
    "天津仁爱学院": "天津仁爱学院",
    "天津天狮学院": "天津天狮学院",
    "天津传媒学院": "天津传媒学院",
    "北京科技大学天津学院": "北京科技大学天津学院",
}


def parse_table(table, col_map, year):
    rows = table.find_all("tr")
    data = []
    for tr in rows:
        cells = [c.get_text(strip=True) for c in tr.find_all(["td", "th"])]
        if len(cells) < 2:
            continue
        name = cells[col_map.get("name", 0)]
        if "学校" in name or "院校" in name:
            continue
        entry = {"name_orig": name, "year": year}
        if "score" in col_map:
            try: entry["score"] = int(cells[col_map["score"]])
            except: entry["score"] = None
        if "rank" in col_map:
            try: entry["rank"] = int(cells[col_map["rank"]])
            except: entry["rank"] = None
        if "group" in col_map:
            entry["group"] = cells[col_map["group"]]
        data.append(entry)
    return data


def match_university(raw_name, uni_list):
    """模糊匹配大学名称。"""
    raw = raw_name.replace(" ", "").replace("​", "").strip()
    # 直接查映射表
    if raw in NAME_MAP:
        db_name = NAME_MAP[raw]
        for u in uni_list:
            if u.name == db_name:
                return u
    # 包含匹配
    for u in uni_list:
        if raw[:4] in u.name or u.name[:4] in raw:
            return u
    # 逐个字符匹配（处理编码问题）
    for u in uni_list:
        if len(raw) >= 4 and raw[2:6] in u.name:
            return u
    return None


def main():
    session = get_session()
    uni_list = session.query(University).all()
    total = 0

    for year, url, table_idx, col_map in PAGES:
        print(f"\n=== {year}年 ===")
        try:
            r = requests.get(url, timeout=15, headers=HEADERS)
            r.encoding = "utf-8"
            s = BeautifulSoup(r.text, "lxml")
            tables = s.find_all("table")
            if len(tables) <= table_idx:
                print("  [跳过]")
                continue
            entries = parse_table(tables[table_idx], col_map, year)
            count = 0
            for e in entries:
                uni = match_university(e["name_orig"], uni_list)
                if not uni:
                    continue
                as_obj = AdmissionScore(
                    university_id=uni.id, province="天津市",
                    year=year, category="综合", batch="本科批",
                    major_name=e.get("group", ""),
                    min_score=e.get("score"),
                    min_rank=e.get("rank"),
                )
                session.add(as_obj)
                count += 1
                total += 1
            session.commit()
            print(f"  匹配 {count}/{len(entries)} 条")
            # 打印未匹配的
            for e in entries:
                if not match_university(e["name_orig"], uni_list):
                    print(f"  [未匹配] {e['name_orig']}")
        except Exception as ex:
            print(f"  [错误] {ex}")

    print(f"\n总计入库 {total} 条")
    session.close()


if __name__ == "__main__":
    main()
