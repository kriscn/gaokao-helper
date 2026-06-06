"""自动爬虫调度器 — 插件式架构，爬虫注册即可用。

用法:
  .venv/Scripts/python scripts/auto_crawl.py                  # 每日运行（daily 类爬虫）
  .venv/Scripts/python scripts/auto_crawl.py --full           # 全量运行（daily + weekly）
  .venv/Scripts/python scripts/auto_crawl.py --list           # 列出所有注册的爬虫
  .venv/Scripts/python scripts/auto_crawl.py --log            # 查看运行日志
  .venv/Scripts/python scripts/auto_crawl.py --setup-task     # 生成定时任务安装脚本

设计原则：
  - 爬虫像插件一样注册在 CRAWLER_REGISTRY 中
  - 每条记录声明：脚本名、调度模式、描述、默认参数
  - 新增爬虫只需加一行注册，不动调度逻辑
  - 调度器只管"哪些该跑"→"按顺序跑"→"记日志"
"""
import sys, os, json, time, subprocess
from datetime import datetime

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_DIR = os.path.join(PROJECT_ROOT, "data", "crawl_logs")
os.makedirs(LOG_DIR, exist_ok=True)

PYTHON = os.path.join(PROJECT_ROOT, ".venv", "Scripts", "python.exe")
SCRIPTS_DIR = os.path.join(PROJECT_ROOT, "scripts")

# ═══════════════════════════════════════════════════════════════
# 爬虫注册表 —— 新增爬虫只需在这里加一行
# schedule: daily=每日跑, weekly=每周/--full时跑, on_demand=仅手动
# ═══════════════════════════════════════════════════════════════
CRAWLER_REGISTRY = [
    {
        "name": "新闻联播",
        "script": "crawl_news.py",
        "schedule": "daily",
        "desc": "采集央视网新闻联播文字稿（增量）",
        "default_args": [],
    },
    {
        "name": "新闻AI分析",
        "script": "analyze_news.py",
        "schedule": "daily",
        "desc": "DeepSeek API 提取政策信号",
        "default_args": ["--backfill"],
    },
    {
        "name": "录取数据",
        "script": "crawl_admission_scores.py",
        "schedule": "daily",
        "desc": "从gk100.com抓取天津录取位次",
        "default_args": [],
    },
    {
        "name": "政府工作报告(摘要)",
        "script": "crawl_gov_reports.py",
        "schedule": "on_demand",
        "desc": "各省市政府工作报告摘要采集（已淘汰，保留兼容）",
        "default_args": [],
    },
    {
        "name": "政府工作报告全文",
        "script": "crawl_gov_reports_fulltext.py",
        "schedule": "on_demand",
        "desc": "各省市政府工作报告全文爬虫（年度更新，每年3月）",
        "default_args": [],
    },
    {
        "name": "政府报告AI分析",
        "script": "analyze_gov_reports.py",
        "schedule": "on_demand",
        "desc": "DeepSeek API 提取产业方向与人才需求信号",
        "default_args": [],
    },
    {
        "name": "国务院报告",
        "script": "crawl_national_gov_report.py",
        "schedule": "on_demand",
        "desc": "国务院政府工作报告全文（年度更新，每年3月两会）",
        "default_args": [],
    },
    {
        "name": "十五五规划",
        "script": "crawl_five_year_plan.py",
        "schedule": "on_demand",
        "desc": "十五五规划纲要（2026-2030，每年两会后更新）",
        "default_args": [],
    },
    {
        "name": "国务院AI分析",
        "script": "analyze_national_gov.py",
        "schedule": "on_demand",
        "desc": "DeepSeek API 分析国务院报告+十五五规划",
        "default_args": [],
    },
    {
        "name": "大学数据",
        "script": "crawl.py",
        "schedule": "weekly",
        "desc": "144所双一流大学专业/学院/教师数据",
        "default_args": ["--batch", "20"],
    },
    # ── 政策与产业资讯爬虫（2026-05 新增） ─────────
    {
        "name": "教育部政策",
        "script": "crawl_moe_policy.py",
        "schedule": "weekly",
        "desc": "学科专业调整/急需学科清单/教育改革政策",
        "default_args": [],
    },
    {
        "name": "产业前沿",
        "script": "crawl_frontier_tech.py",
        "schedule": "weekly",
        "desc": "AGI/量子/6G/人形机器人等新质生产力动态",
        "default_args": [],
    },
    {
        "name": "人才供需",
        "script": "crawl_talent_market.py",
        "schedule": "weekly",
        "desc": "行业人才缺口/就业率/薪酬趋势数据",
        "default_args": [],
    },
    {
        "name": "高考情报",
        "script": "crawl_gaokao_intel.py",
        "schedule": "weekly",
        "desc": "新华网/CETV/央视财经高考季政策解读",
        "default_args": [],
    },
    {
        "name": "教师数据",
        "script": "crawl_professors.py",
        "schedule": "weekly",
        "desc": "144所双一流高校师资队伍信息+招聘信息",
        "default_args": [],
    },
    {
        "name": "招聘市场",
        "script": "crawl_job_market.py",
        "schedule": "weekly",
        "desc": "人社部最缺工排行+企业需求画像+行业需求数据",
        "default_args": [],
    },
    {
        "name": "就业报告下载",
        "script": "crawl_employment_reports.py",
        "schedule": "on_demand",
        "desc": "下载144所高校就业质量报告PDF（手动触发，量大）",
        "default_args": [],
    },
]


def log_event(crawler, status, detail=""):
    """写运行日志（同时写 summary.jsonl）。"""
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = {
        "time": datetime.now().isoformat(),
        "crawler": crawler,
        "status": status,
        "detail": detail[:200],
    }
    # auto_crawl 详细日志
    log_path = os.path.join(LOG_DIR, "auto_crawl.log")
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(f"[{ts}] [{crawler}] [{status}] {detail}\n")
    # 汇总日志（前端读取）
    summary_path = os.path.join(LOG_DIR, "summary.jsonl")
    with open(summary_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print(f"  [{status}] {crawler}: {detail}")


def run_script(entry, extra_args=None):
    """运行单个爬虫脚本。"""
    script = os.path.join(SCRIPTS_DIR, entry["script"])
    if not os.path.exists(script):
        log_event(entry["name"], "SKIP", f"脚本不存在: {script}")
        return None

    cmd = [PYTHON, script] + entry.get("default_args", [])
    if extra_args:
        cmd.extend(extra_args)

    print(f"\n{'='*50}")
    print(f"  [{entry['name']}] {' '.join(entry.get('default_args', []))}")
    print(f"  {' '.join(cmd)}")
    print(f"{'='*50}")

    try:
        result = subprocess.run(
            cmd, cwd=PROJECT_ROOT,
            capture_output=True, text=True, timeout=600,
        )
        for line in result.stdout.splitlines():
            print(f"  {line}")
        if result.stderr:
            for line in result.stderr.splitlines()[:10]:
                print(f"  [ERR] {line}")

        if result.returncode == 0:
            log_event(entry["name"], "OK", "完成")
            return True
        else:
            log_event(entry["name"], "FAIL", f"退出码 {result.returncode}")
            return False
    except subprocess.TimeoutExpired:
        log_event(entry["name"], "TIMEOUT", "超过10分钟")
        return False
    except Exception as e:
        log_event(entry["name"], "ERROR", str(e))
        return False


def show_registry():
    """列出所有注册的爬虫。"""
    print(f"\n爬虫注册表 ({len(CRAWLER_REGISTRY)} 个)")
    print(f"{'名称':<12} {'调度':<8} {'脚本':<28} {'说明'}")
    print("-" * 80)
    for c in CRAWLER_REGISTRY:
        sched = {"daily": "每日", "weekly": "每周", "on_demand": "手动"}.get(c["schedule"], c["schedule"])
        print(f"{c['name']:<12} {sched:<8} {c['script']:<28} {c['desc']}")
    print()


def show_log(lines=30):
    """显示最近运行日志。"""
    path = os.path.join(LOG_DIR, "summary.jsonl")
    if not os.path.exists(path):
        print("暂无运行日志")
        return
    with open(path, "r", encoding="utf-8") as f:
        entries = [json.loads(line) for line in f if line.strip()]

    print(f"\n最近 {min(lines, len(entries))} 条:")
    print(f"{'时间':<20} {'爬虫':<20} {'状态':<8} {'详情'}")
    print("-" * 70)
    for entry in entries[-lines:]:
        t = entry["time"][:19]
        c = entry["crawler"][:18]
        s = entry["status"][:7]
        d = entry.get("detail", "")[:40]
        print(f"{t}  {c:<20} {s:<8} {d}")

    ok = sum(1 for e in entries if e["status"] == "OK")
    fail = sum(1 for e in entries if e["status"] in ("FAIL", "TIMEOUT", "ERROR"))
    print(f"\n总计 {len(entries)} 次, 成功 {ok}, 失败 {fail}")


def setup_task():
    """生成 Windows 定时任务 VBS 安装脚本（每日 + 每周）。"""
    script_path = os.path.abspath(__file__)
    tasks = [
        {
            "name": "GaokaoHelperDaily",
            "desc": "高考选校助手每日爬虫",
            "args": "",
            "trigger_desc": "每天 20:30",
            "trigger_type": 2,  # DAILY
            "start": f"{datetime.now().strftime('%Y-%m-%d')}T20:30:00",
        },
        {
            "name": "GaokaoHelperWeekly",
            "desc": "高考选校助手每周全量爬虫",
            "args": "--full",
            "trigger_desc": "每周日 2:00",
            "trigger_type": 7,  # WEEKLY
            "start": f"{datetime.now().strftime('%Y-%m-%d')}T02:00:00",
            "days_of_week": 64,  # Sunday
        },
    ]

    vbs_lines = [
        "' 高考选校助手 — 定时任务安装脚本",
        "' 由 auto_crawl.py --setup-task 自动生成",
        f"' 注册爬虫: {len(CRAWLER_REGISTRY)} 个",
        f"\n".join(f"'   [{c['schedule']}] {c['name']}" for c in CRAWLER_REGISTRY),
        "",
        'Set S = CreateObject("Schedule.Service")',
        "S.Connect",
    ]

    for t in tasks:
        tn = t["name"]
        vbs_lines += [
            f"Dim T_{tn}, C_{tn}, R_{tn}",
            f"Set T_{tn} = S.NewTask(0)",
            f'T_{tn}.RegistrationInfo.Description = "{t["desc"]}"',
            f"Set C_{tn} = T_{tn}.Settings",
            f"C_{tn}.Enabled = True",
            f"C_{tn}.StartWhenAvailable = True",
            f"C_{tn}.Hidden = False",
            f"C_{tn}.RunOnlyIfNetworkAvailable = True",
            f'C_{tn}.ExecutionTimeLimit = "PT2H"',
            "",
            f"Set R_{tn} = T_{tn}.Triggers",
            f"Dim W_{tn}",
            f"Set W_{tn} = R_{tn}.Create({t['trigger_type']})",
            f'W_{tn}.StartBoundary = "{t["start"]}"',
        ]
        if t.get("days_of_week"):
            vbs_lines.append(f"W_{tn}.DaysOfWeek = {t['days_of_week']}")
        vbs_lines += [
            f"W_{tn}.Enabled = True",
            "",
            f"Dim A_{tn}, X_{tn}",
            f"Set A_{tn} = T_{tn}.Actions",
            f"Set X_{tn} = A_{tn}.Create(0)",
            f'X_{tn}.Path = "{PYTHON}"',
            f'X_{tn}.Arguments = \'"{script_path}" {t["args"]}\'',
            "",
            f'Call S.RootFolder.RegisterTaskDefinition("{tn}", T_{tn}, 6, , , 3)',
            f'WScript.Echo "OK: {tn} {t["trigger_desc"]}"',
        ]

    vbs_path = os.path.join(PROJECT_ROOT, "scripts", "install_tasks.vbs")
    with open(vbs_path, "w", encoding="utf-8") as f:
        f.write("\n".join(vbs_lines))

    log_event("setup", "INFO", f"VBS: {vbs_path}")
    print(f"\n定时任务安装脚本: {vbs_path}")
    print("请以管理员身份运行:")
    print(f"  wscript {vbs_path}")
    print(f"\n将创建 {len(tasks)} 个任务:")
    for t in tasks:
        print(f"  {t['name']}: {t['desc']} ({t['trigger_desc']})")
    print(f"\n注册爬虫 {len(CRAWLER_REGISTRY)} 个:")
    for c in CRAWLER_REGISTRY:
        sched = {"daily": "每日", "weekly": "每周", "on_demand": "手动"}.get(c["schedule"], c["schedule"])
        print(f"  [{sched}] {c['name']} — {c['desc']}")


def main():
    print(f"{'='*60}")
    print(f"  高考选校助手 — 自动爬虫调度")
    print(f"  时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}")

    args = sys.argv[1:]
    full = "--full" in args
    force = "--force" in args

    # 确定本次要跑的爬虫
    if full:
        # 全量：daily + weekly
        selected = [c for c in CRAWLER_REGISTRY if c["schedule"] in ("daily", "weekly")]
        mode = "全量"
    else:
        # 每日：仅 daily
        selected = [c for c in CRAWLER_REGISTRY if c["schedule"] == "daily"]
        mode = "每日"

    if not selected:
        log_event("调度器", "WARN", "没有匹配的爬虫")
        return

    print(f"\n调度模式: {mode}")
    print(f"本次运行: {', '.join(c['name'] for c in selected)}")
    print()

    extra = ["--force"] if force else []
    total = len(selected)
    ok = 0
    fail = 0

    for i, entry in enumerate(selected, 1):
        print(f"\n>>> [{i}/{total}] {entry['name']} <<<")
        result = run_script(entry, extra)
        if result is None:
            continue
        elif result:
            ok += 1
        else:
            fail += 1
        time.sleep(1)  # 间隔，防过载

    print(f"\n{'='*60}")
    print(f"  完成: {total} 个爬虫, 成功 {ok}, 失败 {fail}")
    print(f"  日志: {LOG_DIR}")
    print(f"{'='*60}")
    log_event("调度器", "DONE", f"{ok}/{total} 成功")


if __name__ == "__main__":
    if "--list" in sys.argv:
        show_registry()
    elif "--log" in sys.argv:
        show_log()
    elif "--setup-task" in sys.argv:
        setup_task()
    else:
        main()
