"""专业前景预测引擎 — 综合多源数据对未来7-10年专业前景进行量化评估。

不是"算命"，而是基于当前政策信号、企业需求、行业趋势的加权综合判断。
用户时间线: 2029高考 → 2033本科毕业 → 2036研究生/就业
数据来源: 企业校招 / 新闻联播AI分析 / 行业趋势 / 考公目录 / 保研率 / 学科评估
"""
import json, os, time, re
from collections import Counter, defaultdict

_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


def _load_json(name):
    fp = os.path.join(_DATA_DIR, name)
    if not os.path.exists(fp):
        return None
    with open(fp, "r", encoding="utf-8") as f:
        return json.load(f)


# ─── 权重配置 ───────────────────────────────────
WEIGHTS = {
    "企业需求": 0.25,
    "政策热度": 0.25,
    "行业增长": 0.20,
    "考公友好": 0.10,
    "深造压力": 0.08,
    "AI替代风险": 0.07,
    "薪资潜力": 0.05,
}

# ─── 三场景权重 ─────────────────────────────────
WEIGHT_COLORS = {
    "企业需求": "#2e7d32",
    "政策热度": "#1565c0",
    "行业增长": "#e65100",
    "考公友好": "#6a1b9a",
    "深造压力": "#00838f",
    "AI替代风险": "#c62828",
    "薪资潜力": "#f9a825",
}

SCENARIOS = {
    "今年上": {
        "id": "now",
        "desc": "2026年入学，预计2030-2033年就业",
        "badge": "🎯 当年",
        "weights": {
            "企业需求": 0.25,
            "政策热度": 0.18,
            "行业增长": 0.22,
            "考公友好": 0.08,
            "深造压力": 0.06,
            "AI替代风险": 0.16,
            "薪资潜力": 0.05,
        },
        "note": "AI替代风险权重提高至16%：未来3-5年是AI对就业冲击最明显的窗口期，重点看哪些专业扛得住。"
    },
    "3年后上(2029)": {
        "id": "future",
        "desc": "2029年入学，预计2033-2036年就业 ← 推荐",
        "badge": "📌 你的孩子",
        "weights": {
            "企业需求": 0.25,
            "政策热度": 0.25,
            "行业增长": 0.20,
            "考公友好": 0.10,
            "深造压力": 0.08,
            "AI替代风险": 0.07,
            "薪资潜力": 0.05,
        },
        "note": "默认配置：政策热度和企业需求并重，覆盖7-10年的中等长度预测窗口。"
    },
    "考研上": {
        "id": "grad",
        "desc": "2026年入学+读研，预计2033-2036年就业",
        "badge": "🎓 考研",
        "weights": {
            "企业需求": 0.20,
            "政策热度": 0.20,
            "行业增长": 0.18,
            "考公友好": 0.12,
            "深造压力": 0.18,
            "AI替代风险": 0.05,
            "薪资潜力": 0.07,
        },
        "note": "深造压力权重提高至18%：读研是核心路径，关注哪些专业读研后回报最高；AI替代风险权重降至5%——研究生学历对AI有一定护城河。"
    },
}

_DEFAULT_SCENARIO = "3年后上(2029)"


# ─── 各因子评分器 ────────────────────────────────

class EnterpriseDemandScorer:
    """企业校招需求评分。"""
    def __init__(self):
        companies = _load_json("companies.json") or []
        self.counter = Counter()
        for c in companies:
            rec = c.get("recruitment", {})
            if isinstance(rec, dict):
                for m in rec.get("majors", []):
                    self.counter[m.strip()] += 1

    def score(self, major_name, major_category=None, scenario=None):
        raw = 0
        if major_name in self.counter:
            raw = self.counter[major_name]
        else:
            # 关键词匹配（含两字前缀）
            for kw, cnt in self.counter.items():
                if kw in major_name or major_name in kw:
                    raw = max(raw, cnt)
                elif len(kw) >= 2 and len(major_name) >= 2 and kw[:2] == major_name[:2]:
                    raw = max(raw, cnt)
        # 归一化
        if scenario == "考研上":
            # 当前企业需求预测性降低（3+年后就业），打8折
            if raw == 0: s = 0
            elif raw <= 3: s = 20
            elif raw <= 10: s = 45
            elif raw <= 20: s = 65
            else: s = 85
        else:
            if raw == 0: s = 0
            elif raw <= 3: s = 30
            elif raw <= 10: s = 60
            elif raw <= 20: s = 80
            else: s = 100
        return s, raw


class PolicyHeatScorer:
    """政策热度评分 — 基于新闻联播AI分析和政策-学科映射。"""
    def __init__(self):
        # 加载 policy_discipline_map → {学科: [政策关键词]}
        self.discipline_policy = defaultdict(list)  # {学科名: [政策词]}
        pdm = _load_json("policy_discipline_map.json") or {}
        for kw, disciplines in pdm.items():
            for d in disciplines:
                self.discipline_policy[d].append(kw)

        # 统计近90天新闻分析中的政策词频
        self.policy_word_counts = Counter()
        ndir = os.path.join(_DATA_DIR, "news_analysis")
        if os.path.isdir(ndir):
            files = sorted(os.listdir(ndir))[-90:]  # 近90天
            for fname in files:
                fpath = os.path.join(ndir, fname)
                try:
                    with open(fpath, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    results = data.get("results", []) if isinstance(data, dict) else (data if isinstance(data, list) else [])
                    for r in results:
                        if isinstance(r, dict):
                            for kw in r.get("keywords", []):
                                self.policy_word_counts[kw.strip()] += 1
                except: pass

    def score(self, major_name, major_category=None):
        """根据专业关联的政策关键词热度评分。"""
        # 找出该专业关联的政策关键词
        related_kws = set()
        for dis, kws in self.discipline_policy.items():
            # 精确/包含匹配
            if dis in major_name or major_name in dis:
                related_kws.update(kws)
            # 两字前缀匹配（如"生物技术"↔"生物学"都含"生物"）
            elif len(dis) >= 2 and len(major_name) >= 2 and dis[:2] == major_name[:2]:
                related_kws.update(kws)

        # 也检查 major_category
        if major_category:
            for dis, kws in self.discipline_policy.items():
                if dis in major_category or major_category in dis:
                    related_kws.update(kws)
                elif len(dis) >= 2 and len(major_category) >= 2 and dis[:2] == major_category[:2]:
                    related_kws.update(kws)

        if not related_kws:
            return 20, {}  # 低分，无政策关联

        # 统计总提及次数
        total_mentions = sum(self.policy_word_counts.get(kw, 0) for kw in related_kws)

        # 归一化
        if total_mentions == 0: s = 30
        elif total_mentions < 10: s = 40
        elif total_mentions < 30: s = 60
        elif total_mentions < 80: s = 80
        else: s = 100

        return s, {"keywords": list(related_kws)[:8], "mentions": total_mentions}


class IndustryGrowthScorer:
    """行业增长趋势评分。"""
    def __init__(self):
        self.industry_data = _load_json("industry_trends.json") or {}
        # 前沿技术关键词
        self.frontier_kws = set()
        ft = _load_json("frontier_tech.json")
        if ft:
            for item in ft[-1].get("results", []) if isinstance(ft, list) else ft.get("results", []):
                self.frontier_kws.update(item.get("keywords", []))

    def score(self, major_name, major_category=None, scenario=None):
        raw = 0
        trend_dir = "stable"
        for trend_type, industries in self.industry_data.items():
            if scenario == "今年上" and trend_type != "上升期":
                continue  # 今年上场景：只算上升期行业，平稳/调整期不算加分
            weight = {"上升期": 100, "平稳期": 60, "调整期": 20}.get(trend_type, 50)
            for ind_name, ind_info in industries.items():
                majors_list = ind_info.get("对应专业", []) or ind_info.get("对应对专业", [])
                for m in majors_list:
                    if m == major_name or (len(m) >= 2 and len(major_name) >= 2 and m[:2] == major_name[:2]):
                        raw = max(raw, weight)
                        if trend_type == "上升期": trend_dir = "up"
                        elif trend_type == "调整期": trend_dir = "down"
                        break
        if raw == 0:
            raw = 40 if scenario == "今年上" else 50
        return raw, {"trend": trend_dir}


class CivilServiceScorer:
    """考公友好度评分。"""
    def __init__(self):
        data = _load_json("civil_service_majors.json") or {}
        self.scores = {}
        if "top_majors" in data:
            for item in data["top_majors"]:
                self.scores[item["name"]] = item["posts"]

    def score(self, major_name, major_category=None):
        raw = 0
        for name, posts in self.scores.items():
            if name in major_name or major_name in name:
                raw = max(raw, posts)
        # 归一化
        if raw == 0: s = 10
        elif raw < 1000: s = 30
        elif raw < 5000: s = 60
        elif raw < 10000: s = 80
        else: s = 100
        return s, raw


class GraduatePressureScorer:
    """深造压力评分——压力越低对直接就业越有利。"""
    def __init__(self):
        self.need_phd_majors = {
            "临床医学", "基础医学", "生物医学", "药学", "物理学", "化学",
            "生物学", "数学", "哲学", "历史学", "考古学", "社会学",
            "生物技术", "生物科学", "生物工程",
        }
        self.need_masters = {
            "法学", "金融学", "经济学", "心理学", "材料科学与工程",
            "环境工程", "机械工程", "电气工程", "控制科学与工程",
        }

    def score(self, major_name, major_category=None, scenario=None):
        if scenario == "考研上":
            # 反转为"深造回报"——越需要读研的在这里分越高
            for m in self.need_phd_majors:
                if m in major_name or major_name in m:
                    return 85, "深造回报极高：必须读到博士，本硕博连读是最优路径"
            for m in self.need_masters:
                if m in major_name or major_name in m:
                    return 70, "深造回报高：硕士是主流，读研后薪资有明显提升"
            return 40, "深造回报一般：本科即可较好就业，读研边际回报有限"
        # 默认/今年上：压力越低越好
        for m in self.need_phd_majors:
            if m in major_name or major_name in m:
                return 20, "需读到博士才有较好出路"
        for m in self.need_masters:
            if m in major_name or major_name in m:
                return 50, "硕士是主流，本科也能就业"
        return 80, "本科即可较好就业"


class AIRiskScorer:
    """AI替代风险评分——分越高越安全。"""
    def __init__(self):
        self.low_risk = {
            "临床医学", "口腔医学", "护理学", "法学", "公安", "侦查",
            "土木工程", "建筑学", "机械", "电气工程", "自动化",
            "生物技术", "生物工程", "生物科学", "药学", "化学",
        }
        self.high_risk = {
            "翻译", "会计学", "财务管理", "新闻", "传播", "设计",
            "语言文学", "英语", "日语", "秘书", "行政管理",
        }

    def score(self, major_name, major_category=None, scenario=None):
        if scenario == "今年上":
            # 更激进：只有实操型专业算安全，文科/金融类判高风险
            _safe = {"临床医学", "口腔医学", "护理学", "电气工程", "机械", "公安", "侦查"}
            for m in _safe:
                if m in major_name or major_name in m:
                    return 85, "AI替代风险低：需要人类判断/实操/情感交互"
            _danger = {"翻译", "会计学", "财务管理", "审计", "新闻", "传播", "广告",
                       "语言文学", "英语", "日语", "秘书", "行政管理", "客服",
                       "平面设计", "视觉传达", "法学", "金融", "保险", "工商管理"}
            for m in _danger:
                if m in major_name or major_name in m:
                    return 15, "AI替代风险极高：大量任务可被LLM自动化，短期冲击明显"
            return 40, "中等偏高风险：AI正在快速渗透该领域"
        elif scenario == "考研上":
            # 更乐观：研究生学历提供AI护城河
            for m in self.low_risk:
                if m in major_name or major_name in m:
                    return 90, "AI替代风险极低：研究生学历+专业壁垒双重保护"
            for m in self.high_risk:
                if m in major_name or major_name in m:
                    return 35, "中等风险：研究生学历可降低AI替代风险"
            return 65, "中等偏低风险：读研后AI替代风险降低"
        # 默认 / 3年后上
        for m in self.low_risk:
            if m in major_name or major_name in m:
                return 85, "AI替代风险低：需要人类判断/实操/情感交互"
        for m in self.high_risk:
            if m in major_name or major_name in m:
                return 25, "AI替代风险高：大量任务可被LLM自动化"
        return 55, "中等风险：AI会成为工具，需学会使用AI"


class SalaryScorer:
    """薪资潜力评分。"""
    def __init__(self):
        # 从 hot_jobs.json 提取高薪职业关联的专业
        self.high_salary_majors = Counter()
        jobs = _load_json("hot_jobs.json") or []
        for j in jobs:
            salary_str = j.get("salary", "")
            for m in j.get("related_majors", []):
                self.high_salary_majors[m.strip()] += 1

    def score(self, major_name, major_category=None):
        count = 0
        for m in self.high_salary_majors:
            if m in major_name or major_name in m:
                count += self.high_salary_majors[m]
        if count >= 5: s, d = 100, "多个高薪热门职业方向"
        elif count >= 3: s, d = 80, "部分高薪职业方向"
        elif count >= 1: s, d = 55, "少量高薪岗位"
        else: s, d = 30, "薪资水平一般"
        return s, d


# ─── 主引擎 ─────────────────────────────────────

class FutureOutlook:
    """专业前景预测主引擎。"""

    def __init__(self):
        self._ent = EnterpriseDemandScorer()
        self._pol = PolicyHeatScorer()
        self._ind = IndustryGrowthScorer()
        self._civ = CivilServiceScorer()
        self._grad = GraduatePressureScorer()
        self._ai = AIRiskScorer()
        self._sal = SalaryScorer()

    def compute(self, major_name, major_category=None, scenario=None):
        """计算一个专业的综合前景指数。"""
        w = SCENARIOS[scenario]["weights"] if scenario in SCENARIOS else WEIGHTS
        factors = {}

        es, er = self._ent.score(major_name, major_category, scenario=scenario)
        factors["企业需求"] = {"score": es, "raw": er, "weight": w["企业需求"]}

        ps, pd_ = self._pol.score(major_name, major_category)
        factors["政策热度"] = {"score": ps, "raw": pd_, "weight": w["政策热度"]}

        ind_s, ind_d = self._ind.score(major_name, major_category, scenario=scenario)
        factors["行业增长"] = {"score": ind_s, "raw": ind_d, "weight": w["行业增长"]}

        cs, cr = self._civ.score(major_name, major_category)
        factors["考公友好"] = {"score": cs, "raw": cr, "weight": w["考公友好"]}

        gs, gd = self._grad.score(major_name, major_category, scenario=scenario)
        factors["深造压力"] = {"score": gs, "raw": gd, "weight": w["深造压力"]}

        ais, aid = self._ai.score(major_name, major_category, scenario=scenario)
        factors["AI替代风险"] = {"score": ais, "raw": aid, "weight": w["AI替代风险"]}

        ss, sd = self._sal.score(major_name, major_category)
        factors["薪资潜力"] = {"score": ss, "raw": sd, "weight": w["薪资潜力"]}

        # 加权总分
        total = sum(f["score"] * f["weight"] for f in factors.values())
        overall = round(total, 1)

        # 等级
        if overall >= 75:
            level = "优秀"
            color = "#2e7d32"
        elif overall >= 60:
            level = "良好"
            color = "#1565c0"
        elif overall >= 45:
            level = "中等"
            color = "#e65100"
        else:
            level = "需谨慎"
            color = "#c62828"

        # 趋势判断
        up_signals = sum(1 for f in factors.values() if isinstance(f["raw"], dict) and f["raw"].get("trend") == "up")
        down_signals = sum(1 for f in factors.values() if isinstance(f["raw"], dict) and f["raw"].get("trend") == "down")
        if up_signals > down_signals:
            trend = "up"
        elif down_signals > up_signals:
            trend = "down"
        else:
            trend = "stable"

        return {
            "major": major_name,
            "overall": overall,
            "level": level,
            "color": color,
            "trend": trend,
            "factors": factors,
        }

    def compute_all(self, major_names, scenario=None):
        """批量计算多个专业的前景指数。"""
        results = []
        for m in major_names:
            try:
                r = self.compute(m, scenario=scenario)
                results.append(r)
            except Exception:
                pass
        return sorted(results, key=lambda x: -x["overall"])


# ─── 单例 ─────────────────────────────────────
_outlook = None

def get_outlook():
    global _outlook
    if _outlook is None:
        _outlook = FutureOutlook()
    return _outlook

def refresh_outlook():
    """清除缓存，下次调用 get_outlook() 重新加载所有数据。"""
    global _outlook
    _outlook = None
