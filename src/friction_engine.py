"""摩擦系数计算引擎 - 上报耗时分析"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass


@dataclass
class BoxplotData:
    """箱线图数据"""
    min_val: float
    q1: float
    median: float
    q3: float
    max_val: float
    outliers: List[float]
    whisker_low: float
    whisker_high: float


class FrictionCalculator:
    """摩擦系数计算器 - 分析不良事件上报耗时"""

    def __init__(self, events_df: Optional[pd.DataFrame] = None):
        """初始化摩擦系数计算器

        Args:
            events_df: 事件 DataFrame，若为 None 则从 data_adapter 加载
        """
        self._df = events_df
        if events_df is not None:
            self._ensure_duration_column()

    def set_dataframe(self, df: pd.DataFrame) -> None:
        """设置 DataFrame"""
        self._df = df
        self._ensure_duration_column()

    def _ensure_duration_column(self) -> None:
        """确保存在 duration_hours 列"""
        if self._df is not None and "duration_hours" not in self._df.columns:
            self._df = self._df.copy()
            self._df["duration_hours"] = (
                self._df["reported_at"] - self._df["occurred_at"]
            ).dt.total_seconds() / 3600

    def calculate_reporting_duration(self) -> pd.DataFrame:
        """计算每个事件的上报耗时（小时）

        Returns:
            包含 duration_hours 列的 DataFrame
        """
        if self._df is None:
            raise ValueError("DataFrame 未设置，请先调用 set_dataframe()")

        df = self._df.copy()
        df["duration_hours"] = (
            df["reported_at"] - df["occurred_at"]
        ).dt.total_seconds() / 3600
        return df

    def get_duration_by_department(self) -> Dict[str, Dict[str, float]]:
        """按科室统计耗时分布

        Returns:
            Dict[科室, Dict[统计指标, 值]]
            包含: mean, median, std, min, max, count
        """
        if self._df is None:
            raise ValueError("DataFrame 未设置")

        df = self._df.copy()
        self._ensure_duration_column(df)

        stats = {}
        for dept in df["department"].unique():
            dept_data = df[df["department"] == dept]["duration_hours"]
            stats[dept] = {
                "mean": float(dept_data.mean()),
                "median": float(dept_data.median()),
                "std": float(dept_data.std()) if len(dept_data) > 1 else 0.0,
                "min": float(dept_data.min()),
                "max": float(dept_data.max()),
                "count": int(len(dept_data)),
                "q1": float(dept_data.quantile(0.25)),
                "q3": float(dept_data.quantile(0.75)),
            }
        return stats

    def get_duration_by_shift(self) -> Dict[str, Dict[str, float]]:
        """按班次统计耗时分布

        Returns:
            Dict[班次, Dict[统计指标, 值]]
        """
        if self._df is None:
            raise ValueError("DataFrame 未设置")

        df = self._df.copy()
        self._ensure_duration_column(df)

        stats = {}
        for shift in df["shift"].unique():
            shift_data = df[df["shift"] == shift]["duration_hours"]
            stats[shift] = {
                "mean": float(shift_data.mean()),
                "median": float(shift_data.median()),
                "std": float(shift_data.std()) if len(shift_data) > 1 else 0.0,
                "min": float(shift_data.min()),
                "max": float(shift_data.max()),
                "count": int(len(shift_data)),
                "q1": float(shift_data.quantile(0.25)),
                "q3": float(shift_data.quantile(0.75)),
            }
        return stats

    def get_duration_by_event_type(self) -> Dict[str, Dict[str, float]]:
        """按事件类型统计耗时分布

        Returns:
            Dict[事件类型, Dict[统计指标, 值]]
        """
        if self._df is None:
            raise ValueError("DataFrame 未设置")

        df = self._df.copy()
        self._ensure_duration_column(df)

        stats = {}
        for event_type in df["event_type"].unique():
            type_data = df[df["event_type"] == event_type]["duration_hours"]
            stats[event_type] = {
                "mean": float(type_data.mean()),
                "median": float(type_data.median()),
                "std": float(type_data.std()) if len(type_data) > 1 else 0.0,
                "min": float(type_data.min()),
                "max": float(type_data.max()),
                "count": int(len(type_data)),
                "q1": float(type_data.quantile(0.25)),
                "q3": float(type_data.quantile(0.75)),
            }
        return stats

    def get_duration_boxplot_data(self, group_by: str = "department") -> Dict[str, BoxplotData]:
        """生成箱线图数据

        Args:
            group_by: 分组字段（department/shift/event_type）

        Returns:
            Dict[分组名称, BoxplotData]
        """
        if self._df is None:
            raise ValueError("DataFrame 未设置")

        df = self._df.copy()
        self._ensure_duration_column(df)

        boxplot_data = {}
        for group_name in df[group_by].unique():
            group_data = df[df[group_by] == group_name]["duration_hours"].dropna()

            if len(group_data) == 0:
                continue

            q1 = group_data.quantile(0.25)
            q3 = group_data.quantile(0.75)
            iqr = q3 - q1
            whisker_low = q1 - 1.5 * iqr
            whisker_high = q3 + 1.5 * iqr

            outliers = group_data[(group_data < whisker_low) | (group_data > whisker_high)].tolist()

            boxplot_data[group_name] = BoxplotData(
                min_val=float(group_data.min()),
                q1=float(q1),
                median=float(group_data.median()),
                q3=float(q3),
                max_val=float(group_data.max()),
                outliers=[float(o) for o in outliers],
                whisker_low=float(whisker_low),
                whisker_high=float(whisker_high),
            )
        return boxplot_data

    def detect_duration_outliers(self, threshold_multiplier: float = 1.5) -> pd.DataFrame:
        """检测耗时异常事件（IQR 方法）

        Args:
            threshold_multiplier: IQR 倍数（默认 1.5，即 > Q3 + 1.5*IQR 为异常）

        Returns:
            异常事件 DataFrame（包含 event_id, department, duration_hours, 异常原因）
        """
        if self._df is None:
            raise ValueError("DataFrame 未设置")

        df = self._df.copy()
        self._ensure_duration_column(df)

        q1 = df["duration_hours"].quantile(0.25)
        q3 = df["duration_hours"].quantile(0.75)
        iqr = q3 - q1

        upper_threshold = q3 + threshold_multiplier * iqr
        lower_threshold = q1 - threshold_multiplier * iqr

        outliers_mask = (df["duration_hours"] > upper_threshold) | (df["duration_hours"] < lower_threshold)
        outliers_df = df[outliers_mask].copy()

        outliers_df["outlier_reason"] = outliers_df["duration_hours"].apply(
            lambda x: f"耗时过长 (> {upper_threshold:.2f}h)"
            if x > upper_threshold
            else f"耗时过短 (< {lower_threshold:.2f}h)"
        )

        return outliers_df[[
            "event_id", "department", "shift", "event_type",
            "duration_hours", "outlier_reason"
        ]]

    def calculate_interruption_rate(self) -> pd.DataFrame:
        """计算每个事件的中断标志

        Returns:
            包含 is_interrupted 列的 DataFrame
        """
        if self._df is None:
            raise ValueError("DataFrame 未设置")

        df = self._df.copy()
        # 中断：modified_count > 0 表示有过修改/中断
        df["is_interrupted"] = df["modified_count"] > 0
        return df

    def get_interruption_rate_by_department(self) -> Dict[str, Dict[str, float]]:
        """按科室计算中断率

        Returns:
            Dict[科室, Dict[统计指标, 值]]
        """
        if self._df is None:
            raise ValueError("DataFrame 未设置")

        df = self._df.copy()
        if "is_interrupted" not in df.columns:
            df = self.calculate_interruption_rate()

        stats = {}
        for dept in df["department"].unique():
            dept_data = df[df["department"] == dept]
            total = len(dept_data)
            interrupted = dept_data["is_interrupted"].sum()
            stats[dept] = {
                "total": int(total),
                "interrupted": int(interrupted),
                "interruption_rate": float(interrupted / total) if total > 0 else 0.0,
                "mean_modifications": float(dept_data["modified_count"].mean()),
            }
        return stats

    def get_interruption_rate_by_shift(self) -> Dict[str, Dict[str, float]]:
        """按班次计算中断率

        Returns:
            Dict[班次, Dict[统计指标, 值]]
        """
        if self._df is None:
            raise ValueError("DataFrame 未设置")

        df = self._df.copy()
        if "is_interrupted" not in df.columns:
            df = self.calculate_interruption_rate()

        stats = {}
        for shift in df["shift"].unique():
            shift_data = df[df["shift"] == shift]
            total = len(shift_data)
            interrupted = shift_data["is_interrupted"].sum()
            stats[shift] = {
                "total": int(total),
                "interrupted": int(interrupted),
                "interruption_rate": float(interrupted / total) if total > 0 else 0.0,
                "mean_modifications": float(shift_data["modified_count"].mean()),
            }
        return stats

    def calculate_modification_stats(self) -> pd.DataFrame:
        """统计每个事件的修改次数

        Returns:
            包含 modification_stats 列的 DataFrame
        """
        if self._df is None:
            raise ValueError("DataFrame 未设置")

        df = self._df.copy()
        df["modification_stats"] = df["modified_count"]
        return df

    def get_modification_heatmap_data(self) -> Dict[str, Dict[str, float]]:
        """生成科室×事件类型的修改次数热力图矩阵

        Returns:
            Dict[科室, Dict[事件类型, 修改次数]]
        """
        if self._df is None:
            raise ValueError("DataFrame 未设置")

        df = self._df.copy()

        heatmap = {}
        for dept in df["department"].unique():
            dept_data = df[df["department"] == dept]
            heatmap[dept] = {}
            for event_type in dept_data["event_type"].unique():
                event_data = dept_data[dept_data["event_type"] == event_type]
                heatmap[dept][event_type] = float(event_data["modified_count"].sum())

        return heatmap

    def calculate_reopen_rate(self) -> Dict[str, Dict[str, float]]:
        """计算重新打开率

        Returns:
            Dict[科室, Dict[统计指标, 值]]
        """
        if self._df is None:
            raise ValueError("DataFrame 未设置")

        df = self._df.copy()

        stats = {}
        for dept in df["department"].unique():
            dept_data = df[df["department"] == dept]
            total = len(dept_data)
            # reopened 列为 '是'/'否' 字符串，需转换
            reopened = (dept_data["reopened"] == "是").sum() if "reopened" in dept_data.columns else 0
            stats[dept] = {
                "total": int(total),
                "reopened": int(reopened),
                "reopen_rate": float(reopened / total) if total > 0 else 0.0,
            }
        return stats

    def _ensure_duration_column(self, df: pd.DataFrame = None) -> None:
        """确保 DataFrame 包含 duration_hours 列"""
        target_df = df if df is not None else self._df
        if target_df is not None and "duration_hours" not in target_df.columns:
            target_df["duration_hours"] = (
                target_df["reported_at"] - target_df["occurred_at"]
            ).dt.total_seconds() / 3600
        if df is not None:
            self._df = df


def get_friction_summary(calculator: FrictionCalculator) -> Dict:
    """获取摩擦系数汇总报告

    Args:
        calculator: FrictionCalculator 实例

    Returns:
        包含各项摩擦系数的汇总字典
    """
    df = calculator._df
    if df is None:
        return {}

    calculator._ensure_duration_column()

    # 按科室统计
    dept_stats = calculator.get_duration_by_department()

    # 按班次统计
    shift_stats = calculator.get_duration_by_shift()

    # 按事件类型统计
    event_stats = calculator.get_duration_by_event_type()

    # 全局统计
    global_stats = {
        "total_events": len(df),
        "mean_duration": float(df["duration_hours"].mean()),
        "median_duration": float(df["duration_hours"].median()),
        "std_duration": float(df["duration_hours"].std()),
        "min_duration": float(df["duration_hours"].min()),
        "max_duration": float(df["duration_hours"].max()),
        "q1": float(df["duration_hours"].quantile(0.25)),
        "q3": float(df["duration_hours"].quantile(0.75)),
    }

    return {
        "global": global_stats,
        "by_department": dept_stats,
        "by_shift": shift_stats,
        "by_event_type": event_stats,
    }


class FrictionTrendAnalyzer:
    """摩擦系数历史趋势分析器"""

    def __init__(self, history_dir: str = "data/history"):
        """初始化趋势分析器

        Args:
            history_dir: 历史数据目录路径
        """
        self.history_dir = history_dir
        self._history_df: Optional[pd.DataFrame] = None

    def load_history_data(self, filename: str = "friction_history.csv") -> pd.DataFrame:
        """加载历史数据

        Args:
            filename: 历史数据文件名

        Returns:
            历史数据 DataFrame
        """
        import os
        filepath = os.path.join(self.history_dir, filename)
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"历史数据文件不存在: {filepath}")

        df = pd.read_csv(filepath)
        df["date"] = pd.to_datetime(df["date"])
        self._history_df = df
        return df

    def calculate_trend(
        self,
        department: Optional[str] = None,
        days: int = 7
    ) -> Dict[str, float]:
        """计算趋势（与前一天平均值相比的变化）

        Args:
            department: 科室筛选（可选）
            days: 统计天数

        Returns:
            趋势数据字典
        """
        if self._history_df is None:
            self.load_history_data()

        df = self._history_df
        if department:
            df = df[df["department"] == department]

        # 按日期排序
        df = df.sort_values("date")

        # 取最近 days 天的数据
        recent = df.tail(days)
        if len(recent) < 2:
            return {
                "days": days,
                "current_avg": float(recent["avg_duration_hours"].mean()) if len(recent) > 0 else 0.0,
                "previous_avg": 0.0,
                "change_rate": 0.0,
                "trend": "stable"
            }

        # 前半段 vs 后半段
        mid = len(recent) // 2
        first_half = recent.iloc[:mid]
        second_half = recent.iloc[mid:]

        first_avg = float(first_half["avg_duration_hours"].mean())
        second_avg = float(second_half["avg_duration_hours"].mean())

        change_rate = (second_avg - first_avg) / first_avg if first_avg > 0 else 0.0

        # 确定趋势方向
        if change_rate > 0.1:
            trend = "increasing"
        elif change_rate < -0.1:
            trend = "decreasing"
        else:
            trend = "stable"

        return {
            "days": days,
            "current_avg": second_avg,
            "previous_avg": first_avg,
            "change_rate": float(change_rate),
            "trend": trend,
            "event_count": int(recent["event_count"].sum()),
            "avg_interruption_rate": float(recent["interruption_rate"].mean())
        }

    def get_trend_ascii_chart(
        self,
        department: Optional[str] = None,
        days: int = 7,
        width: int = 60
    ) -> str:
        """生成 ASCII 趋势图

        Args:
            department: 科室筛选（可选）
            days: 显示天数
            width: 图表宽度

        Returns:
            ASCII 趋势图字符串
        """
        if self._history_df is None:
            self.load_history_data()

        df = self._history_df.copy()
        if department:
            df = df[df["department"] == department]

        df = df.sort_values("date").tail(days)

        if len(df) == 0:
            return "无数据"

        # 按日期聚合（如果同一天有多个科室数据）
        daily = df.groupby("date")["avg_duration_hours"].mean().reset_index()
        daily = daily.sort_values("date")

        values = daily["avg_duration_hours"].values
        dates = daily["date"].dt.strftime("%m-%d").values

        if len(values) == 0:
            return "无数据"

        min_val = min(values)
        max_val = max(values)
        val_range = max_val - min_val if max_val > min_val else 1

        # 生成图表
        lines = []
        chart_height = 5

        for level in range(chart_height, -1, -1):
            threshold = min_val + (val_range * level / chart_height)
            line = f"{threshold:5.1f}h |"

            for v in values:
                if v >= threshold:
                    line += "█"
                else:
                    line += " "
            lines.append(line)

        # X 轴
        x_axis = " " * 7 + "+" + "-" * len(values) + "→"
        lines.append(x_axis)

        # 日期标签
        date_labels = " " * 7
        step = max(1, len(dates) // min(len(dates), 8))
        for i, d in enumerate(dates):
            if i % step == 0 or i == len(dates) - 1:
                date_labels += d
            else:
                date_labels += " "
        lines.append(date_labels)

        # 添加趋势信息
        trend_data = self.calculate_trend(department, days)
        trend_symbol = {
            "increasing": "↑",
            "decreasing": "↓",
            "stable": "→"
        }.get(trend_data["trend"], "→")

        trend_info = f"\n趋势: {trend_symbol} {trend_data['change_rate']:+.1%} ({trend_data['previous_avg']:.1f}h → {trend_data['current_avg']:.1f}h)"
        lines.append(trend_info)

        return "\n".join(lines)