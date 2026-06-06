"""专业就业风险指标 — 企业需求 / 考公友好 / 深造压力。"""

import json, os
from collections import Counter

_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


def _load_json(name):
    fp = os.path.join(_DATA_DIR, name)
    if not os.path.exists(fp):
        return None
    with open(fp, "r", encoding="utf-8") as f:
        return json.load(f)


# ── 企业需求度 ────────────────────────────────
def load_enterprise_demand():
    """读取企业库，返回 {专业关键词: 招聘该专业的公司数}。"""
    companies = _load_json("companies.json")
    if not companies:
        return {}, set()

    counter = Counter()
    all_majors = set()
    for c in companies:
        majors = c.get("recruitment", {}) if isinstance(c.get("recruitment"), dict) else {}
        for m in majors.get("majors", []):
            m = m.strip()
            if m:
                counter[m] += 1
                all_majors.add(m)
    return counter, all_majors


# ── 考公友好度 ────────────────────────────────
def load_civil_service_scores():
    """读取考公目录，返回 {专业名: {"posts": 岗位数, "pct": 占比}}。"""
    data = _load_json("civil_service_majors.json")
    if not data or "top_majors" not in data:
        return {}, 0
    scores = {}
    for item in data["top_majors"]:
        scores[item["name"]] = {"posts": item["posts"], "pct": item["pct"]}
    return scores, data.get("total_posts_2025", 0)


# ── 深造压力 ──────────────────────────────────
def _load_baoyan_data():
    """从数据库加载保研率（各校平均值按学科领域归类）。"""
    try:
        from core.models import get_session, EmploymentReport, University
        s = get_session()
        rows = s.query(
            University.name,
            University.level_985,
            University.level_211,
            EmploymentReport.baoyan_rate
        ).join(EmploymentReport, University.id == EmploymentReport.university_id).all()
        s.close()

        # 按院校层次聚合
        rates_985, rates_211, rates_other = [], [], []
        for name, is985, is211, rate in rows:
            if rate:
                if is985: rates_985.append(rate)
                elif is211: rates_211.append(rate)
                else: rates_other.append(rate)

        def avg(lst):
            return round(sum(lst) / len(lst), 1) if lst else 0

        return {
            "985": {"avg": avg(rates_985), "count": len(rates_985)},
            "211": {"avg": avg(rates_211), "count": len(rates_211)},
            "other": {"avg": avg(rates_other), "count": len(rates_other)},
            "all": {"avg": avg(rates_985 + rates_211 + rates_other), "count": len(rows)},
        }
    except Exception:
        return {"985": {"avg": 0, "count": 0}, "211": {"avg": 0, "count": 0}, "other": {"avg": 0, "count": 0}, "all": {"avg": 0, "count": 0}}


# ── 学科评估 → 深造推荐度 ─────────────────────
def _load_subject_eval_scores():
    """加载学科评估数据，返回 {学科名: {"A+": n, "A": n, "A-": n}}。"""
    try:
        from core.models import get_session, SubjectEvaluation
        s = get_session()
        rows = s.query(
            SubjectEvaluation.subject_name,
            SubjectEvaluation.grade
        ).filter(
            SubjectEvaluation.grade.in_(["A+", "A", "A-", "B+", "B", "B-"])
        ).all()
        s.close()

        result = {}
        for name, grade in rows:
            if name not in result:
                result[name] = {"A+": 0, "A": 0, "A-": 0, "total": 0}
            if grade in result[name]:
                result[name][grade] += 1
                result[name]["total"] += 1
        return result
    except Exception:
        return {}


# ── 对外接口 ────────────────────────────────────

class CareerIndicators:
    """专业就业风险指标。"""

    def __init__(self):
        self._ent_demand, self._ent_majors = load_enterprise_demand()
        self._civ_scores, self._civ_total = load_civil_service_scores()
        self._baoyan = _load_baoyan_data()
        self._eval_data = _load_subject_eval_scores()

    def enterprise_score(self, major_name):
        """企业需求度：招聘该专业的公司数量（0~N）。"""
        if not major_name:
            return 0
        # 精确匹配
        if major_name in self._ent_demand:
            return self._ent_demand[major_name]
        # 关键词匹配：如"计算机科学与技术"中有"计算机"
        for kw, cnt in self._ent_demand.items():
            if kw in major_name or major_name in kw:
                return cnt
        return 0

    def civil_service_score(self, major_name):
        """考公友好度：该专业可报考岗位数。"""
        if not major_name:
            return 0
        # 精确匹配
        if major_name in self._civ_scores:
            return self._civ_scores[major_name]["posts"]
        # 部分匹配
        for key, val in self._civ_scores.items():
            if key in major_name or major_name in key:
                return val["posts"]
        return 0

    def graduate_pressure(self, major_name, baoyan_rate=None):
        """深造压力评分 (0~100)，越高表示越需要深造。"""
        # 基于学科评估判断：如果该学科名校硕博占比高 => 深造压力大
        # 规则：该学科评估A级院校越多，说明该领域学术竞争激烈，深造压力越大
        eval_info = self._eval_data.get(major_name, {})
        if eval_info:
            a_count = eval_info.get("A+", 0) + eval_info.get("A", 0) + eval_info.get("A-", 0)
            total = eval_info.get("total", 1) or 1
            ratio = a_count / total
            # 高A级比重的学科需要深造
            base = min(ratio * 100, 80)
        else:
            base = 50  # 中等默认

        # 保研率修正：保研率高意味着深造路径更成熟
        avg_baoyan = self._baoyan.get("all", {}).get("avg", 0)
        if baoyan_rate and avg_baoyan > 0:
            if baoyan_rate > avg_baoyan * 1.5:
                base -= 15  # 保研容易 => 压力减轻
            elif baoyan_rate < avg_baoyan * 0.5:
                base += 15  # 保研困难 => 压力增大

        return max(0, min(100, round(base)))

    def all_indicators(self, major_name, baoyan_rate=None):
        """返回三项指标。"""
        ent = self.enterprise_score(major_name)
        civ = self.civil_service_score(major_name)
        grad = self.graduate_pressure(major_name, baoyan_rate)

        # 综合评级
        risk_level = "unknown"
        score = 0
        if ent > 10:
            score += 1
        if civ > 5000:
            score += 1
        if grad < 40:
            score += 1

        if score >= 2:
            risk_level = "low"       # 低风险
        elif score >= 1:
            risk_level = "medium"    # 中等
        else:
            risk_level = "high"      # 高风险 — 需要留意

        return {
            "enterprise_demand": ent,
            "civil_service_posts": civ,
            "grad_pressure": grad,
            "risk_level": risk_level,
        }


# ── 数据时效 ──────────────────────────────────
import time


def get_data_freshness():
    """返回各数据源的更新时间戳（文件mtime）。"""
    paths = {
        "企业需求": "companies.json",
        "考公目录": "civil_service_majors.json",
    }
    result = {}
    for label, fname in paths.items():
        fp = os.path.join(_DATA_DIR, fname)
        if os.path.exists(fp):
            mtime = os.path.getmtime(fp)
            days_old = (time.time() - mtime) / 86400
            result[label] = {
                "path": fp,
                "mtime": mtime,
                "days_old": round(days_old, 1),
                "date": time.strftime("%Y-%m-%d", time.localtime(mtime)),
            }
        else:
            result[label] = {"days_old": -1, "date": "未收录"}
    # 保研率数据在 DB 里，检测 seed 时间
    db_path = os.path.join(_DATA_DIR, "gaokao.db")
    if os.path.exists(db_path):
        mtime = os.path.getmtime(db_path)
        days_old = (time.time() - mtime) / 86400
        result["保研率"] = {"days_old": round(days_old, 1), "date": time.strftime("%Y-%m-%d", time.localtime(mtime))}
    # 政策热度：检查最新 news_analysis 文件
    ndir = os.path.join(_DATA_DIR, "news_analysis")
    if os.path.exists(ndir):
        files = sorted(os.listdir(ndir))
        if files:
            result["政策热度"] = {"days_old": 0, "date": files[-1].replace(".json", "")}
    return result


# ── 单例 ──────────────────────────────────────
_indicators = None


def get_indicators():
    global _indicators
    if _indicators is None:
        _indicators = CareerIndicators()
    return _indicators
