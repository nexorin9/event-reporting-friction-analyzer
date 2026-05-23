"""改进建议生成器 - 基于摩擦系数和近 miss 分析结果生成改进建议"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict


@dataclass
class Recommendation:
    """改进建议"""
    priority: str  # 高/中/低
    category: str  # 科室/班次/事件类型
    target: str  # 具体目标（科室名/班次/事件类型）
    problem: str  # 问题描述
    recommendation: str  # 建议措施
    expected_improvement: str  # 预期改善指标
    current_value: float  # 当前指标值
    target_value: float  # 目标值


class RecommendationEngine:
    """改进建议生成器 - 基于摩擦系数和近 miss 分析结果"""

    # 阈值配置
    DURATION_THRESHOLD_HIGH = 24.0  # 上报耗时超过 24 小时为高摩擦
    DURATION_THRESHOLD_MEDIUM = 12.0  # 上报耗时超过 12 小时为中等摩擦
    INTERRUPTION_RATE_THRESHOLD_HIGH = 0.3  # 中断率超过 30% 为高
    NEARMISS_HIGH_RISK_THRESHOLD = 0.1  # 高风险近 miss 占比超过 10% 为严重

    def __init__(
        self,
        friction_calculator=None,
        near_miss_detector=None,
        events_df: Optional[pd.DataFrame] = None
    ):
        """初始化改进建议生成器

        Args:
            friction_calculator: FrictionCalculator 实例
            near_miss_detector: NearMissDetector 实例
            events_df: 事件 DataFrame
        """
        self._friction = friction_calculator
        self._near_miss = near_miss_detector
        self._df = events_df
        self._recommendations: List[Recommendation] = []

    def set_friction_calculator(self, calculator) -> None:
        """设置摩擦系数计算器"""
        self._friction = calculator

    def set_near_miss_detector(self, detector) -> None:
        """设置近 miss 检测器"""
        self._near_miss = detector

    def set_events_df(self, df: pd.DataFrame) -> None:
        """设置事件 DataFrame"""
        self._df = df

    def generate_all_recommendations(self) -> List[Recommendation]:
        """生成所有改进建议

        Returns:
            建议列表
        """
        self._recommendations = []

        # 按科室生成建议
        dept_recs = self.generate_department_recommendations()
        self._recommendations.extend(dept_recs)

        # 按班次生成建议
        shift_recs = self.generate_shift_recommendations()
        self._recommendations.extend(shift_recs)

        # 按事件类型生成建议
        type_recs = self.generate_event_type_recommendations()
        self._recommendations.extend(type_recs)

        # 按优先级排序
        self._recommendations = self.prioritize_recommendations()

        return self._recommendations

    def generate_department_recommendations(self) -> List[Recommendation]:
        """按科室生成改进建议

        Returns:
            科室建议列表
        """
        if self._friction is None or self._df is None:
            return []

        recommendations = []
        df = self._df.copy()

        # 确保有 duration_hours 列
        if "duration_hours" not in df.columns:
            df["duration_hours"] = (
                df["reported_at"] - df["occurred_at"]
            ).dt.total_seconds() / 3600

        # 按科室统计
        dept_stats = self._friction.get_duration_by_department()
        dept_interrupt = self._friction.get_interruption_rate_by_department()

        # 近 miss 按科室统计
        near_miss_by_dept = {}
        if self._near_miss is not None:
            try:
                near_miss_df = self._near_miss.predict_near_miss()
                near_miss_by_dept = self._near_miss.get_near_miss_by_department(near_miss_df)
            except Exception:
                pass

        for dept in df["department"].unique():
            dept_data = df[df["department"] == dept]
            stats = dept_stats.get(dept, {})
            interrupt_stats = dept_interrupt.get(dept, {})

            mean_duration = stats.get("mean", 0)
            interruption_rate = interrupt_stats.get("interruption_rate", 0)
            total_events = stats.get("count", len(dept_data))

            # 近 miss 统计
            nm_stats = near_miss_by_dept.get(dept, {})
            high_risk_ratio = 0.0
            if nm_stats.get("total", 0) > 0:
                high_risk_ratio = nm_stats.get("高风险", 0) / nm_stats["total"]

            # 判断问题类型并生成建议
            problems = []

            # 问题 1: 上报耗时过长
            if mean_duration > self.DURATION_THRESHOLD_HIGH:
                problems.append({
                    "type": "duration",
                    "current": mean_duration,
                    "target": self.DURATION_THRESHOLD_MEDIUM,
                    "problem": f"平均上报耗时 {mean_duration:.1f}h，超过 24 小时高阈值",
                    "recommendation": "建议简化上报流程，提供移动端填报入口，优化审批环节",
                    "priority": "高"
                })
            elif mean_duration > self.DURATION_THRESHOLD_MEDIUM:
                problems.append({
                    "type": "duration",
                    "current": mean_duration,
                    "target": self.DURATION_THRESHOLD_MEDIUM,
                    "problem": f"平均上报耗时 {mean_duration:.1f}h，超过 12 小时中阈值",
                    "recommendation": "建议分析耗时环节，优化表单填写体验",
                    "priority": "中"
                })

            # 问题 2: 中断率高
            if interruption_rate > self.INTERRUPTION_RATE_THRESHOLD_HIGH:
                problems.append({
                    "type": "interruption",
                    "current": interruption_rate,
                    "target": 0.15,
                    "problem": f"中断率 {interruption_rate:.1%}，超过 30% 高阈值",
                    "recommendation": "建议增加自动保存功能，减少因超时导致的数据丢失",
                    "priority": "高" if interruption_rate > 0.5 else "中"
                })

            # 问题 3: 近 miss 高风险占比高
            if high_risk_ratio > self.NEARMISS_HIGH_RISK_THRESHOLD:
                problems.append({
                    "type": "nearmiss",
                    "current": high_risk_ratio,
                    "target": 0.05,
                    "problem": f"高风险近 miss 占比 {high_risk_ratio:.1%}，潜在风险事件较多",
                    "recommendation": "建议对该科室进行专项培训，加强事件早期识别",
                    "priority": "高" if high_risk_ratio > 0.2 else "中"
                })

            # 转换为 Recommendation 对象
            for p in problems:
                recommendations.append(Recommendation(
                    priority=p["priority"],
                    category="科室",
                    target=dept,
                    problem=p["problem"],
                    recommendation=p["recommendation"],
                    expected_improvement=f"预计可将 {p['type']} 指标降低 20-30%",
                    current_value=p["current"],
                    target_value=p["target"]
                ))

        return recommendations

    def generate_shift_recommendations(self) -> List[Recommendation]:
        """按班次生成改进建议

        Returns:
            班次建议列表
        """
        if self._friction is None or self._df is None:
            return []

        recommendations = []
        df = self._df.copy()

        # 确保有 duration_hours 列
        if "duration_hours" not in df.columns:
            df["duration_hours"] = (
                df["reported_at"] - df["occurred_at"]
            ).dt.total_seconds() / 3600

        shift_stats = self._friction.get_duration_by_shift()
        shift_interrupt = self._friction.get_interruption_rate_by_shift()

        for shift in df["shift"].unique():
            shift_data = df[df["shift"] == shift]
            stats = shift_stats.get(shift, {})
            interrupt_stats = shift_interrupt.get(shift, {})

            mean_duration = stats.get("mean", 0)
            interruption_rate = interrupt_stats.get("interruption_rate", 0)

            # 问题判断
            if mean_duration > self.DURATION_THRESHOLD_MEDIUM:
                priority = "高" if mean_duration > self.DURATION_THRESHOLD_HIGH else "中"
                recommendations.append(Recommendation(
                    priority=priority,
                    category="班次",
                    target=shift,
                    problem=f"{shift} 平均上报耗时 {mean_duration:.1f}h，耗时较长",
                    recommendation=f"建议在该班次增加人手或延长填报窗口时间",
                    expected_improvement=f"预计可将平均耗时降低至 12h 以内",
                    current_value=mean_duration,
                    target_value=self.DURATION_THRESHOLD_MEDIUM
                ))

            if interruption_rate > self.INTERRUPTION_RATE_THRESHOLD_HIGH:
                priority = "高" if interruption_rate > 0.5 else "中"
                recommendations.append(Recommendation(
                    priority=priority,
                    category="班次",
                    target=shift,
                    problem=f"{shift} 中断率 {interruption_rate:.1%}，修改频繁",
                    recommendation="建议在该班次提供额外的系统使用支持",
                    expected_improvement=f"预计可将中断率降低至 15% 以内",
                    current_value=interruption_rate,
                    target_value=0.15
                ))

        return recommendations

    def generate_event_type_recommendations(self) -> List[Recommendation]:
        """按事件类型生成改进建议

        Returns:
            事件类型建议列表
        """
        if self._friction is None or self._df is None:
            return []

        recommendations = []
        df = self._df.copy()

        # 确保有 duration_hours 列
        if "duration_hours" not in df.columns:
            df["duration_hours"] = (
                df["reported_at"] - df["occurred_at"]
            ).dt.total_seconds() / 3600

        type_stats = self._friction.get_duration_by_event_type()

        for event_type in df["event_type"].unique():
            type_data = df[df["event_type"] == event_type]
            stats = type_stats.get(event_type, {})

            mean_duration = stats.get("mean", 0)

            if mean_duration > self.DURATION_THRESHOLD_HIGH:
                recommendations.append(Recommendation(
                    priority="高",
                    category="事件类型",
                    target=event_type,
                    problem=f"{event_type} 类型事件平均上报耗时 {mean_duration:.1f}h，流程复杂",
                    recommendation="建议简化该类型事件的填报字段，提供模板和示例",
                    expected_improvement=f"预计可将平均耗时降低 30% 以上",
                    current_value=mean_duration,
                    target_value=self.DURATION_THRESHOLD_MEDIUM
                ))
            elif mean_duration > self.DURATION_THRESHOLD_MEDIUM:
                recommendations.append(Recommendation(
                    priority="中",
                    category="事件类型",
                    target=event_type,
                    problem=f"{event_type} 类型事件平均上报耗时 {mean_duration:.1f}h，有优化空间",
                    recommendation="建议分析该类型事件的特殊填报需求",
                    expected_improvement=f"预计可将平均耗时降低 20% 左右",
                    current_value=mean_duration,
                    target_value=self.DURATION_THRESHOLD_MEDIUM
                ))

        return recommendations

    def prioritize_recommendations(self) -> List[Recommendation]:
        """按优先级排序建议

        排序规则：
        1. 高优先级优先
        2. 同优先级按 current_value - target_value 降序（改善空间大的优先）

        Returns:
            排序后的建议列表
        """
        priority_order = {"高": 0, "中": 1, "低": 2}

        sorted_recs = sorted(
            self._recommendations,
            key=lambda r: (
                priority_order.get(r.priority, 2),
                -(r.current_value - r.target_value)
            )
        )

        return sorted_recs

    def get_recommendations_by_priority(self, priority: str) -> List[Recommendation]:
        """按优先级筛选建议

        Args:
            priority: 优先级（高/中/低）

        Returns:
            该优先级的建议列表
        """
        return [r for r in self._recommendations if r.priority == priority]

    def get_recommendations_by_category(self, category: str) -> List[Recommendation]:
        """按类别筛选建议

        Args:
            category: 类别（科室/班次/事件类型）

        Returns:
            该类别的建议列表
        """
        return [r for r in self._recommendations if r.category == category]

    def export_to_dict(self) -> List[Dict]:
        """导出为字典列表（用于 JSON 序列化）

        Returns:
            字典列表
        """
        return [asdict(r) for r in self._recommendations]

    def get_summary(self) -> Dict:
        """获取建议汇总统计

        Returns:
            汇总统计字典
        """
        total = len(self._recommendations)
        by_priority = {"高": 0, "中": 0, "低": 0}
        by_category = {"科室": 0, "班次": 0, "事件类型": 0}

        for r in self._recommendations:
            by_priority[r.priority] += 1
            by_category[r.category] += 1

        return {
            "total_recommendations": total,
            "by_priority": by_priority,
            "by_category": by_category,
            "high_priority_improvement_sum": sum(
                r.current_value - r.target_value
                for r in self._recommendations
                if r.priority == "高"
            )
        }


def generate_recommendations(
    friction_calculator,
    near_miss_detector,
    events_df: pd.DataFrame
) -> List[Dict]:
    """便捷函数：生成改进建议

    Args:
        friction_calculator: FrictionCalculator 实例
        near_miss_detector: NearMissDetector 实例
        events_df: 事件 DataFrame

    Returns:
        建议字典列表
    """
    engine = RecommendationEngine(friction_calculator, near_miss_detector, events_df)
    engine.generate_all_recommendations()
    return engine.export_to_dict()