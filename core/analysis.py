"""高考志愿分析引擎 — 位次分析 / 录取概率 / 冲稳保生成 / 风险评估。

基于考生位次和专业历史数据，提供量化决策支持。
"""
import math
import statistics
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Optional


# ─── 数据类 ─────────────────────────────────────────────────
@dataclass
class AdmissionRecord:
    """单个专业/专业组在某省某年的录取记录。"""
    university: str
    university_id: int
    major: str
    major_id: int
    year: int
    min_rank: Optional[int]
    min_score: Optional[int]
    avg_score: Optional[float]
    avg_rank: Optional[float]
    max_score: Optional[int]
    max_rank: Optional[int]
    planned_count: Optional[int] = None    # 计划招生
    actual_count: Optional[int] = None      # 实际录取
    subject_requirement: str = ""           # 选科要求
    batch: str = ""                         # 批次
    category: str = ""                      # 物理类/历史类
    province: str = ""


@dataclass
class UniversityInfo:
    name: str
    id: int
    level_985: bool = False
    level_211: bool = False
    level_dual: bool = False
    province: str = ""
    city: str = ""


# ─── 位次趋势分析 ──────────────────────────────────────────
class RankTrendAnalyzer:
    """分析专业历年位次变化趋势，判断热度升降。"""

    @staticmethod
    def analyze(records: list[AdmissionRecord]) -> dict:
        """输入某专业多年记录，返回趋势分析结果。"""
        sorted_r = sorted(records, key=lambda r: r.year, reverse=True)
        ranks = [(r.year, r.min_rank) for r in sorted_r if r.min_rank]
        if len(ranks) < 2:
            return {"trend": "unknown", "volatility": 0, "detail": "数据不足（需至少2年）"}

        # 位次波动：位次上升 = 变容易（数字变大），下降 = 变热门（数字变小）
        changes = []
        for i in range(len(ranks) - 1):
            diff = ranks[i + 1][1] - ranks[i][1]  # 前年 - 去年
            changes.append(diff)

        avg_change = sum(changes) / len(changes)
        std_dev = statistics.stdev(changes) if len(changes) > 1 else 0
        volatility_pct = std_dev / (abs(statistics.mean([r[1] for r in ranks])) or 1) * 100

        # 趋势判定
        if avg_change > 0.05 * ranks[0][1]:
            trend = "cooling"      # 变冷（位次下降，更容易考）
        elif avg_change < -0.05 * ranks[0][1]:
            trend = "heating"      # 变热（位次上升，更难考）
        else:
            trend = "stable"       # 稳定

        return {
            "trend": trend,
            "avg_change": round(avg_change),
            "volatility": round(volatility_pct, 1),
            "years_analyzed": len(ranks),
            "ranks": [{"year": y, "rank": r} for y, r in ranks],
            "detail": (
                f"{'🔥 热门上升' if trend == 'heating' else '❄️ 热度下降' if trend == 'cooling' else '✅ 相对稳定'} "
                f"(年均波动{avg_change:+.0f}位, 波动率{volatility_pct:.1f}%)"
            ),
        }


# ─── 录取概率计算 ──────────────────────────────────────────
class ProbabilityCalculator:
    """基于位次的正态分布概率模型。"""

    @staticmethod
    def calculate(candidate_rank: int, records: list[AdmissionRecord]) -> dict:
        """计算考生在给定位次下被该专业录取的概率。

        算法：用近N年最低位次拟合正态分布，计算考生位次在分布中的百分位。
        """
        ranks = [r.min_rank for r in records if r.min_rank and r.min_rank > 0]
        if len(ranks) < 2:
            # 只有1年数据，用简单比较
            if len(ranks) == 1:
                r = ranks[0]
                if candidate_rank <= r:
                    prob = min(95, (1 - (candidate_rank / r) * 0.3) * 100)
                else:
                    prob = max(5, (1 - (candidate_rank - r) / r) * 100)
                return _prob_result(candidate_rank, prob, ranks, "简单比较法")
            return _prob_result(candidate_rank, 50, [], "无数据")

        # 用近3年数据（或全部）拟合正态分布
        recent = sorted(ranks, reverse=True)[:3]
        mu = statistics.mean(recent)     # 平均位次
        sigma = statistics.stdev(recent) if len(recent) > 1 else mu * 0.1

        if sigma == 0:
            sigma = mu * 0.1

        # 考生位次在分布中的z-score（越低越好）
        z = (candidate_rank - mu) / sigma

        # 用正态分布CDF计算概率
        # P(录取) = P(最低位次 >= 考生位次) = 1 - CDF(考生位次)
        # 即：考生位次越低（数字越小），录取概率越高
        prob = (1 - _norm_cdf(z)) * 100

        # 分类
        if prob >= 90:
            level = "保底"
        elif prob >= 60:
            level = "稳妥"
        else:
            level = "冲刺"

        return {
            "probability": round(prob, 1),
            "level": level,
            "z_score": round(z, 2),
            "mu": round(mu),
            "sigma": round(sigma),
            "years_used": len(recent),
            "detail": (
                f"{level} (概率{prob:.1f}%, z={z:.2f}, "
                f"近{len(recent)}年均位次{mu:.0f}±{sigma:.0f})"
            ),
        }


def _norm_cdf(x):
    """标准正态分布CDF的近似计算（Abramowitz and Stegun公式）。"""
    if x < -6:
        return 0.0
    if x > 6:
        return 1.0
    if x < 0:
        return 1 - _norm_cdf(-x)
    k = 1 / (1 + 0.2316419 * x)
    poly = k * (0.319381530 + k * (-0.356563782 + k * (1.781477937 + k * (-1.821255978 + 1.330274429 * k))))
    result = 1 - 0.3989422804 * math.exp(-x * x / 2) * poly
    return max(0.0, min(1.0, result))


def _prob_result(rank, prob, ranks, method):
    if prob >= 90:
        level = "保底"
    elif prob >= 60:
        level = "稳妥"
    else:
        level = "冲刺"
    mu = statistics.mean(ranks) if ranks else 0
    sigma = statistics.stdev(ranks) if len(ranks) > 1 else mu * 0.1
    return {
        "probability": round(prob, 1),
        "level": level,
        "z_score": round((rank - mu) / sigma, 2) if sigma else 0,
        "mu": round(mu),
        "sigma": round(sigma),
        "years_used": len(ranks),
        "detail": f"{level} (概率{prob:.1f}%, 方法={method})",
    }


# ─── 冲稳保方案生成 ──────────────────────────────────────
@dataclass
class PlanItem:
    """志愿方案中的一项。"""
    university: str
    university_id: int
    major: str
    major_id: int
    probability: float
    level: str  # 冲刺/稳妥/保底
    trend: str  # heating/stable/cooling
    rank_2025: Optional[int] = None
    score_2025: Optional[int] = None
    subject_req: str = ""
    prob_detail: str = ""
    trend_detail: str = ""


@dataclass
class VolunteerPlan:
    """完整的志愿方案。"""
    items: list[PlanItem] = field(default_factory=list)
    candidate_rank: int = 0
    risk_level: str = "normal"
    warnings: list[str] = field(default_factory=list)

    @property
    def reach_count(self):
        return sum(1 for i in self.items if i.level == "冲刺")

    @property
    def match_count(self):
        return sum(1 for i in self.items if i.level == "稳妥")

    @property
    def safety_count(self):
        return sum(1 for i in self.items if i.level == "保底")


class PlanGenerator:
    """根据考生位次和选科，生成冲稳保志愿方案。"""

    def __init__(self, candidate_rank: int, subject_choice: str = ""):
        self.candidate_rank = candidate_rank
        self.subject_choice = subject_choice

    def generate(self, all_records: list[AdmissionRecord],
                 reach_count: int = 10, match_count: int = 20, safety_count: int = 10) -> VolunteerPlan:
        """从所有记录中，生成冲稳保方案。"""
        calc = ProbabilityCalculator()
        analyzer = RankTrendAnalyzer()

        # 按(大学, 专业)分组，使概率计算使用多年数据
        from collections import defaultdict
        grouped = defaultdict(list)
        for rec in all_records:
            key = (rec.university, rec.major)
            grouped[key].append(rec)

        items = []
        for (uni, major), recs in grouped.items():
            prob = calc.calculate(self.candidate_rank, recs)
            trend_data = analyzer.analyze(recs)
            latest = max(recs, key=lambda r: r.year)

            items.append(PlanItem(
                university=uni,
                university_id=latest.university_id,
                major=major,
                major_id=latest.major_id,
                probability=prob["probability"],
                level=prob["level"],
                trend=trend_data["trend"],
                rank_2025=latest.min_rank,
                score_2025=latest.min_score,
                subject_req=latest.subject_requirement,
                prob_detail=prob.get("detail", ""),
                trend_detail=trend_data.get("detail", ""),
            ))

        # 按概率排序
        reach = sorted([i for i in items if i.level == "冲刺"], key=lambda x: x.probability, reverse=True)
        match = sorted([i for i in items if i.level == "稳妥"], key=lambda x: x.probability, reverse=True)
        safety = sorted([i for i in items if i.level == "保底"], key=lambda x: x.probability, reverse=True)

        selected = reach[:reach_count] + match[:match_count] + safety[:safety_count]

        plan = VolunteerPlan(items=selected, candidate_rank=self.candidate_rank)

        # 风险评估
        if plan.safety_count < 5:
            plan.warnings.append("保底志愿不足5个，存在滑档风险！建议增加保底志愿。")
        if plan.reach_count > 20:
            plan.warnings.append("冲刺志愿过多（>20个），建议控制在10-15个以内。")
        if plan.reach_count == 0:
            plan.warnings.append("没有冲刺志愿，方案过于保守，可能浪费分数。")

        total = len(selected)
        if total < 10:
            plan.warnings.append("可选志愿总数不足10个，建议放宽筛选条件。")

        # 整体风险等级
        if plan.safety_count >= 10 and plan.reach_count >= 5:
            plan.risk_level = "low"
        elif plan.safety_count >= 5:
            plan.risk_level = "normal"
        else:
            plan.risk_level = "high"

        return plan


# ─── 选科匹配 ─────────────────────────────────────────────
def match_subject_requirement(candidate_subjects: set[str], requirement: str) -> bool:
    """判断考生选科组合是否满足专业选科要求。

    规则：
    - "不限" → 任何组合均可
    - "物理+化学" → 必须同时有物理和化学
    - "物理" → 必须有物理
    - "物理/化学"（或关系）→ 有物理或化学之一
    - "历史" → 必须有历史
    """
    if not requirement or requirement in ("不限", "无", ""):
        return True

    # 处理 "物理+化学" (and关系)
    if "+" in requirement or "和" in requirement:
        parts = requirement.replace("和", "+").split("+")
        return all(p.strip() in candidate_subjects for p in parts if p.strip())

    # 处理 "物理/化学" (or关系)
    if "/" in requirement or "或" in requirement:
        parts = requirement.replace("或", "/").split("/")
        return any(p.strip() in candidate_subjects for p in parts if p.strip())

    # 单一要求
    return requirement in candidate_subjects


# ─── 等效分换算 ──────────────────────────────────────────
class ScoreConverter:
    """利用一分一段表，将不同年份分数换算为等效分。"""

    def __init__(self, rank_score_map: dict[int, dict[int, int]]):
        """
        参数:
            rank_score_map: {年份: {位次: 分数}}
            例如 {2025: {100: 680, 200: 670, ...}, 2024: {...}}
        """
        self.rank_score_map = rank_score_map

    def rank_to_score(self, rank: int, year: int) -> Optional[int]:
        """将位次换算为某年的等效分数。"""
        data = self.rank_score_map.get(year, {})
        if not data:
            return None
        # 找最接近的位次
        sorted_ranks = sorted(data.keys())
        closest = min(sorted_ranks, key=lambda r: abs(r - rank))
        return data.get(closest)

    def score_to_rank(self, score: int, year: int) -> Optional[int]:
        """将分数换算为某年的位次。"""
        data = self.rank_score_map.get(year, {})
        if not data:
            return None
        # 找该分数对应的位次（或略高的）
        for rank, s in sorted(data.items()):
            if s <= score:
                return rank
        return None
