"""综合就业前景指数 — 企业需求 + 政策热度 + 考公友好度 三重信号融合。"""

import json, os
from collections import Counter

_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


def _load_json(name):
    fp = os.path.join(_DATA_DIR, name)
    if not os.path.exists(fp):
        return None
    with open(fp, "r", encoding="utf-8") as f:
        return json.load(f)


class OutlookIndex:
    """综合前景指数计算器。

    三个信号源归一化到 0-100 分，按权重融合：
      - 企业需求（权重 50%）：299 家企业校招专业需求量
      - 政策趋势（权重 30%）：新闻联播学科热度趋势
      - 考公友好度（权重 20%）：可报考岗位数
    """

    def __init__(self):
        self._companies = _load_json("companies.json") or []
        self._civ_data = _load_json("civil_service_majors.json") or {}
        self._policy_trends = None
        self._enterprise_scores = {}
        self._civil_scores = {}
        self._combined = None

    def _calc_enterprise_scores(self):
        """企业需求分 0-100：统计各专业被多少家企业需求。"""
        counter = Counter()
        for c in self._companies:
            rec = c.get("recruitment", {}) if isinstance(c.get("recruitment"), dict) else {}
            for m in rec.get("majors", []):
                m = m.strip()
                if m:
                    counter[m] += 1

        if not counter:
            return {}

        max_val = max(counter.values())
        scores = {}
        for major, cnt in counter.items():
            scores[major] = round(cnt / max_val * 100, 1)
        return scores

    def _calc_civil_scores(self):
        """考公友好分 0-100：按可报岗位数归一化。"""
        top = self._civ_data.get("top_majors", [])
        if not top:
            return {}
        max_posts = max(item["posts"] for item in top)
        scores = {}
        for item in top:
            scores[item["name"]] = round(item["posts"] / max_posts * 100, 1)
        return scores

    def _load_policy_trends(self):
        """从政策分析器加载学科趋势分。"""
        try:
            from core.policy_trends import get_analyzer
            pa = get_analyzer()
            result = pa.analyze()
            trends = result.get("discipline_trends", {})
            if not trends:
                return {}
            max_score = max(abs(v["score"]) for v in trends.values()) or 1
            scores = {}
            for disc, v in trends.items():
                # 将 [-max_score, +max_score] 映射到 [0, 100]
                raw = v["score"]
                if raw >= 0:
                    norm = raw / max_score * 100
                else:
                    norm = 0  # 降温学科得分为 0
                scores[disc] = round(norm, 1)
            return scores
        except Exception:
            return {}

    def _fuzzy_major_match(self, major_name, score_dict):
        """模糊匹配专业名到得分字典。"""
        # 精确匹配
        if major_name in score_dict:
            return score_dict[major_name]
        # 关键词匹配
        for key, val in score_dict.items():
            if key in major_name or major_name in key:
                return val
        return None

    def compute(self):
        """执行融合计算，返回 {专业名: {各项分数}} 的排序列表。"""
        self._enterprise_scores = self._calc_enterprise_scores()
        self._civil_scores = self._calc_civil_scores()
        policy_scores = self._load_policy_trends()

        # 收集所有出现在任一数据源中的专业
        all_majors = set()
        all_majors.update(self._enterprise_scores.keys())
        all_majors.update(self._civil_scores.keys())
        # 从企业需求数据反向推测可能匹配政策的专业名
        for major in self._enterprise_scores:
            if not self._fuzzy_major_match(major, policy_scores):
                pass  # 不强制要求政策数据

        results = []
        for major in sorted(all_majors):
            ent = self._enterprise_scores.get(major, 0)
            civ = self._civil_scores.get(major, 0)
            pol = self._fuzzy_major_match(major, policy_scores) or 0

            # 融合：企业50% + 政策30% + 考公20%
            combined = ent * 0.50 + pol * 0.30 + civ * 0.20

            # 信号说明
            signals = []
            if ent >= 50:
                signals.append("🏭高需求")
            elif ent >= 20:
                signals.append("🏭有需求")
            if pol >= 50:
                signals.append("📈政策利好")
            if civ >= 50:
                signals.append("🏛考公友好")

            results.append({
                "专业": major,
                "综合前景": round(combined, 1),
                "企业需求": ent,
                "政策热度": pol,
                "考公友好": civ,
                "信号": " · ".join(signals) if signals else "",
            })

        results.sort(key=lambda x: x["综合前景"], reverse=True)
        self._combined = results
        return results

    def get_enterprise_demand_top(self, top_n=20):
        """返回企业需求前 N 的专业。"""
        if not self._enterprise_scores:
            self.compute()
        sorted_ent = sorted(self._enterprise_scores.items(), key=lambda x: -x[1])
        return sorted_ent[:top_n]


# ── 单例 ──
_index = None


def get_index():
    global _index
    if _index is None:
        _index = OutlookIndex()
    return _index
