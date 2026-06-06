"""政策信号 → 学科热度趋势分析。

流程:
  新闻联播AI分析(policy_keywords)
    → policy_discipline_map.json → 学科名
    → 按月份聚合 → 学科热度时间序列
    → 趋势判断(升温/降温/稳定)
"""

import json, os
from collections import Counter, defaultdict

_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


def _load_json(name):
    fp = os.path.join(_DATA_DIR, name)
    if not os.path.exists(fp):
        return None
    with open(fp, "r", encoding="utf-8") as f:
        return json.load(f)


class PolicyTrendAnalyzer:
    """政策信号 → 学科热度趋势分析器。"""

    def __init__(self):
        self._policy_map = _load_json("policy_discipline_map.json") or {}
        self._moe_data = _load_json("moe_policy.json") or []
        self._frontier_data = _load_json("frontier_tech.json") or []
        self._analysis_dir = os.path.join(_DATA_DIR, "news_analysis")
        self._discipline_trends = None
        self._summary = None

    def _load_all_analysis(self):
        """读取全部新闻分析文件，返回 {日期: {keyword: count}}。"""
        if not os.path.exists(self._analysis_dir):
            return {}, {}

        daily = {}
        monthly = defaultdict(Counter)
        for fname in sorted(os.listdir(self._analysis_dir)):
            if not fname.endswith(".json"):
                continue
            date_str = fname.replace(".json", "")
            month_key = date_str[:6]
            fp = os.path.join(self._analysis_dir, fname)
            try:
                with open(fp, "r", encoding="utf-8") as f:
                    data = json.load(f)
            except Exception:
                continue
            keywords = data.get("policy_keywords", [])
            counter = Counter(keywords)
            daily[date_str] = counter
            for kw in keywords:
                monthly[month_key][kw] += 1
        return daily, monthly

    def analyze(self):
        """执行完整分析，返回学科趋势及摘要。"""
        daily, monthly = self._load_all_analysis()
        if not monthly:
            return {"discipline_trends": {}, "policy_keywords": [], "moe_keywords": [], "frontier_keywords": []}

        # 学科级月度聚合: {学科: {月份: 提及次数}}
        disc_monthly = defaultdict(lambda: defaultdict(int))
        for month, kw_counter in sorted(monthly.items()):
            for kw, count in kw_counter.items():
                for disc in self._policy_map.get(kw, []):
                    disc_monthly[disc][month] += count

        # 趋势判断（改进版：宽阈值 + 最低提及量 + 最近3月对比早期）
        trends = {}
        for disc, month_counts in disc_monthly.items():
            months = sorted(month_counts.keys())
            total = sum(month_counts.values())

            # 数据太少不判断
            if total < 5 or len(months) < 2:
                trends[disc] = {"trend": "数据不足", "score": 0, "total_mentions": total}
                continue

            # 最近 N 个月 vs 之前月份（至少各取 2 个月）
            n = min(3, len(months) // 2)
            recent = months[-n:]
            early = months[:-n]
            if not early:
                trends[disc] = {"trend": "稳定", "score": 0, "total_mentions": total}
                continue

            recent_avg = sum(month_counts[m] for m in recent) / len(recent)
            early_avg = sum(month_counts[m] for m in early) / len(early)
            change = recent_avg - early_avg

            # 宽阈值：>1.0 才算升温，<-1.0 才算降温
            if change > 1.0:
                trend = "升温"
            elif change < -1.0:
                trend = "降温"
            else:
                trend = "稳定"

            last = month_counts.get(months[-1], 0)
            prev = month_counts.get(months[-2], 0) if len(months) >= 2 else 0
            last_change = "升温" if last > prev else ("降温" if last < prev else "稳定")

            trends[disc] = {
                "trend": trend,
                "last_month": last_change,
                "score": round(change, 1),
                "total_mentions": total,
                "latest_month": months[-1],
                "monthly_avg": round(recent_avg, 1),
            }

        # 按总提及次数排序
        sorted_trends = dict(sorted(trends.items(), key=lambda x: x[1]["total_mentions"], reverse=True))

        # 聚合全部政策关键词（去重）
        all_kw = set()
        for c in monthly.values():
            all_kw.update(c.keys())

        # moe_policy 关键词
        moe_kw = set()
        for item in self._moe_data:
            if isinstance(item, dict):
                for result in item.get("results", []):
                    for kw in result.get("keywords", []):
                        moe_kw.add(kw)

        # frontier_tech 关键词
        frontier_kw = set()
        for item in self._frontier_data:
            if isinstance(item, dict):
                for result in item.get("results", []):
                    if isinstance(result, dict):
                        for kw in result.get("keywords", []):
                            frontier_kw.add(kw)

        self._discipline_trends = sorted_trends
        self._summary = {
            "discipline_trends": sorted_trends,
            "policy_keywords": sorted(all_kw),
            "moe_keywords": sorted(moe_kw),
            "frontier_keywords": sorted(frontier_kw),
        }
        return self._summary

    def get_rising_disciplines(self, top_n=10):
        """获取热度上升最快的学科。"""
        if not self._discipline_trends:
            self.analyze()
        rising = [(d, v) for d, v in self._discipline_trends.items() if v["trend"] == "升温"]
        rising.sort(key=lambda x: x[1]["score"], reverse=True)
        return rising[:top_n]

    def get_discipline_trend(self, discipline_name):
        """查询单个学科的趋势。"""
        if not self._discipline_trends:
            self.analyze()
        return self._discipline_trends.get(discipline_name, {"trend": "未知", "score": 0, "total_mentions": 0})

    def guess_major_trend(self, major_name):
        """模糊匹配：用本科专业名推测对应的学科趋势。

        策略：精确匹配 → 关键词包含匹配 → 学科包含专业关键词。
        """
        if not self._discipline_trends:
            self.analyze()

        # 1. 精确匹配
        if major_name in self._discipline_trends:
            return self._discipline_trends[major_name]

        # 2. 本科专业名 → 从 policy_discipline_map 反向查找
        #   遍历所有政策→学科映射，看专业名是否出现在某一学科的本科常见名称中
        #   通过学科名关键词匹配：如"计算机科学与技术"包含"计算机"
        for disc, trend in self._discipline_trends.items():
            # 学科关键词是否在专业名中（如"计算机"在"计算机科学与技术"中）
            for kw in self._policy_map:
                for mapped_disc in self._policy_map[kw]:
                    if mapped_disc == disc:
                        if kw in major_name or major_name in kw:
                            return trend

        # 3. 学科名关键词匹配：专业包含学科关键词（如"机械"→"机械工程"）
        for disc, trend in self._discipline_trends.items():
            disc_keywords = disc.replace("科学与技术", "").replace("工程", "").replace("学", "")
            if len(disc_keywords) >= 2 and disc_keywords in major_name:
                return trend
            if len(disc_keywords) >= 2 and major_name[:4] in disc:
                return trend

        return {"trend": "未知", "score": 0, "total_mentions": 0}

    def get_subject_eval_impact(self, eval_grade="A"):
        """返回受政策利好影响的学科评估等级及其趋势。"""
        if not self._discipline_trends:
            self.analyze()
        try:
            from core.models import get_session, SubjectEvaluation
            s = get_session()
            rows = s.query(
                SubjectEvaluation.subject_name,
                SubjectEvaluation.grade,
                SubjectEvaluation.university_id
            ).filter(SubjectEvaluation.grade.in_(["A+", "A", "A-"])).all()
            s.close()

            result = {}
            for name, grade, uid in rows:
                if name not in result:
                    trend = self.get_discipline_trend(name)
                    result[name] = {"trend": trend["trend"], "score": trend["score"], "evaluations": []}
                result[name]["evaluations"].append({"grade": grade, "university_id": uid})
            return result
        except Exception:
            return {}


# ── 单例 ──
_analyzer = None


def get_analyzer():
    global _analyzer
    if _analyzer is None:
        _analyzer = PolicyTrendAnalyzer()
    return _analyzer
