#!/usr/bin/env python3
"""抓取脚本 — 分批 + 限速 + 断点续爬。

用法：
  .venv/Scripts/python scripts/crawl.py                          # 抓全部（跳过30天内已抓的）
  .venv/Scripts/python scripts/crawl.py --batch 5                # 抓一批5所，停
  .venv/Scripts/python scripts/crawl.py --name 天津大学          # 抓指定学校
  .venv/Scripts/python scripts/crawl.py --name 天津大学 --force  # 强制重抓
  .venv/Scripts/python scripts/crawl.py --force                  # 强制重抓全部
  .venv/Scripts/python scripts/crawl.py --log                    # 查看最近抓取日志
  .venv/Scripts/python scripts/crawl.py --resume                 # 继续上次未完成的批次
"""
import sys
import os
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.models import get_session, University
from core.crawler import crawl_university, crawl_all, show_logs

CRAWL_PROGRESS_FILE = os.path.join(os.path.dirname(__file__), "..", "data", "crawl_progress.json")


def _save_progress(done_list):
    """记录已完成/已跳过的学校，用于断点续爬。"""
    with open(CRAWL_PROGRESS_FILE, "w", encoding="utf-8") as f:
        json.dump(done_list, f, ensure_ascii=False, indent=2)
    print("[进度] 已保存 %d 所学校进度" % len(done_list))


def _load_progress():
    """读取历史进度。"""
    if os.path.exists(CRAWL_PROGRESS_FILE):
        with open(CRAWL_PROGRESS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def crawl_batch(batch_size=5, force=False):
    """只抓一批 N 所学校，完成后保存进度。"""
    done = _load_progress()
    done_names = set(d["name"] for d in done)

    session = get_session()
    unis = session.query(University).order_by(University.level_985.desc(), University.name).all()
    session.close()

    # 跳过已爬的
    pending = [u for u in unis if u.name not in done_names and u.website]
    target = pending[:batch_size]

    if not target:
        print("没有待抓取的学校。用 --force 可重抓。")
        return

    print("\n=== 本轮计划抓取 %d 所 ===" % len(target))
    for u in target:
        print("  %s (%s)" % (u.name, u.website))

    results = []
    for i, u in enumerate(target):
        print("\n[%d/%d] === %s ===" % (i + 1, len(target), u.name))
        r = crawl_university(u, force=force)
        results.append({
            "name": u.name,
            "status": "done" if r else "skipped",
            "majors": r.get("majors", 0) if r else 0,
            "depts": r.get("depts", 0) if r else 0,
        })
        _save_progress(results)

    print("\n=== 批次完成 ===")
    for r in results:
        print("  %s: %s (专业%d 学院%d)" % (r["name"], r["status"], r["majors"], r["depts"]))
    print("\n剩余 %d 所未抓" % (len(pending) - len(target)))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", type=int, default=None, help="每批抓N所")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--name", type=str, default=None)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--log", action="store_true")
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--resume", action="store_true", help="继续上次未完成的批次")
    args = parser.parse_args()

    if args.log:
        show_logs(days=args.days)
    elif args.name:
        session = get_session()
        u = session.query(University).filter_by(name=args.name).first()
        session.close()
        if u:
            print("=== 抓取 %s ===" % u.name)
            r = crawl_university(u, force=args.force)
            if r:
                print("完成: %d专业 %d学院 %d教师 %d研究生专业" % (
                    r["majors"], r["depts"], r["profs"], r["grad"]))
            else:
                print("跳过（30天内已抓取或无数据）")
        else:
            print("未找到: %s" % args.name)
    elif args.batch:
        crawl_batch(batch_size=args.batch, force=args.force)
    elif args.resume:
        crawl_batch(batch_size=999, force=args.force)
    else:
        crawl_all(limit=args.limit, force=args.force)
