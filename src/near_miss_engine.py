"""近 miss 检测引擎 - 孤立森林异常信号检测"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler


@dataclass
class NearMissEvent:
    """近 miss 事件"""
    event_id: str
    signal_type: str
    anomaly_score: float
    risk_level: str  # 高/中/低
    department: str
    features: Dict[str, float]


class NearMissDetector:
    """近 miss 异常信号检测器 - 使用孤立森林检测近 miss 模式"""

    def __init__(self, events_df: Optional[pd.DataFrame] = None):
        """初始化近 miss 检测器

        Args:
            events_df: 事件 DataFrame
        """
        self._df = events_df
        self._signals_df: Optional[pd.DataFrame] = None
        self._model: Optional[IsolationForest] = None
        self._scaler: Optional[StandardScaler] = None
        self._feature_names: List[str] = []

    def set_dataframe(self, df: pd.DataFrame) -> None:
        """设置事件 DataFrame"""
        self._df = df.copy() if df is not None else None

    def load_auxiliary_signals(self, signals_path: Optional[str] = None) -> pd.DataFrame:
        """加载辅助信号数据（模拟危急值推送记录）

        Args:
            signals_path: 信号数据 CSV 路径，默认使用 near_miss_signals.csv

        Returns:
            信号 DataFrame
        """
        if signals_path is None:
            from pathlib import Path
            base_dir = Path(__file__).parent.parent
            signals_path = base_dir / "src" / "near_miss_signals.csv"

        signals_path = Path(signals_path)
        if not signals_path.exists():
            raise FileNotFoundError(f"信号文件不存在: {signals_path}")

        self._signals_df = pd.read_csv(signals_path)
        return self._signals_df

    def build_features(self, events_df: Optional[pd.DataFrame] = None) -> pd.DataFrame:
        """从事件数据构建特征

        Args:
            events_df: 事件 DataFrame，若为 None 则使用 self._df

        Returns:
            包含特征的 DataFrame
        """
        df = events_df.copy() if events_df is not None else self._df.copy()

        if df is None or df.empty:
            raise ValueError("事件数据为空")

        # 计算上报耗时
        if "occurred_at" in df.columns and "reported_at" in df.columns:
            df["duration_hours"] = (
                pd.to_datetime(df["reported_at"]) - pd.to_datetime(df["occurred_at"])
            ).dt.total_seconds() / 3600

        # 特征列表
        self._feature_names = [
            "duration_hours",
            "modified_count",
            "signal_strength",
        ]

        # 确保 modified_count 存在
        if "modified_count" not in df.columns:
            df["modified_count"] = 0

        # 如果有辅助信号，计算信号强度
        if self._signals_df is not None:
            # 合并信号数据
            df = df.merge(
                self._signals_df[["event_id", "signal_type", "signal_strength"]],
                on="event_id",
                how="left",
            )
            df["signal_strength"] = df["signal_strength"].fillna(0)
        else:
            df["signal_strength"] = df["modified_count"] * 0.5  # 默认信号强度

        # 填充缺失值
        df[self._feature_names] = df[self._feature_names].fillna(0)

        return df

    def train_isolation_forest(
        self,
        events_df: Optional[pd.DataFrame] = None,
        contamination: float = 0.1,
        random_state: int = 42
    ) -> "NearMissDetector":
        """训练 IsolationForest 模型

        Args:
            events_df: 事件 DataFrame
            contamination: 异常比例估计（默认 0.1）
            random_state: 随机种子

        Returns:
            self
        """
        df = self.build_features(events_df)

        # 准备特征矩阵
        X = df[self._feature_names].values

        # 标准化
        self._scaler = StandardScaler()
        X_scaled = self._scaler.fit_transform(X)

        # 训练孤立森林
        self._model = IsolationForest(
            contamination=contamination,
            random_state=random_state,
            n_estimators=100,
            max_samples="auto",
        )
        self._model.fit(X_scaled)

        return self

    def predict_near_miss(
        self,
        events_df: Optional[pd.DataFrame] = None,
        risk_threshold_high: float = -0.5,
        risk_threshold_medium: float = -0.3
    ) -> pd.DataFrame:
        """预测近 miss 事件

        Args:
            events_df: 事件 DataFrame
            risk_threshold_high: 高风险阈值（分数低于此值为高风险）
            risk_threshold_medium: 中风险阈值

        Returns:
            近 miss 事件 DataFrame（event_id、signal_type、anomaly_score、risk_level）
        """
        if self._model is None or self._scaler is None:
            raise ValueError("模型未训练，请先调用 train_isolation_forest()")

        df = self.build_features(events_df)

        # 预测
        X = df[self._feature_names].values
        X_scaled = self._scaler.transform(X)

        # decision_function: 负值表示异常，分数越低越异常
        scores = self._model.decision_function(X_scaled)
        predictions = self._model.predict(X_scaled)  # 1=正常，-1=异常

        # 构建结果
        result = pd.DataFrame({
            "event_id": df["event_id"],
            "department": df["department"],
            "anomaly_score": scores,
            "is_anomaly": predictions == -1,
        })

        # 添加信号类型（如果有辅助信号）
        if self._signals_df is not None:
            result = result.merge(
                self._signals_df[["event_id", "signal_type", "signal_strength"]],
                on="event_id",
                how="left",
            )
        else:
            result["signal_type"] = "unknown"
            result["signal_strength"] = df["modified_count"] * 0.5

        # 填充缺失值
        result["signal_type"] = result["signal_type"].fillna("unknown")
        result["signal_strength"] = result["signal_strength"].fillna(0)

        # 计算风险等级
        def assign_risk(score):
            if score < risk_threshold_high:
                return "高"
            elif score < risk_threshold_medium:
                return "中"
            else:
                return "低"

        result["risk_level"] = result["anomaly_score"].apply(assign_risk)

        # 只返回异常事件（可选）
        near_miss = result[result["is_anomaly"]].copy()
        near_miss = near_miss.sort_values("anomaly_score", ascending=True)

        return near_miss[["event_id", "department", "signal_type", "anomaly_score", "risk_level"]]

    def get_near_miss_by_department(self, near_miss_df: Optional[pd.DataFrame] = None) -> Dict[str, Dict[str, int]]:
        """按科室统计近 miss 分布

        Args:
            near_miss_df: 近 miss 事件 DataFrame（若为 None，则重新预测）

        Returns:
            Dict[科室, Dict[风险等级, 数量]]
        """
        if near_miss_df is None:
            if self._df is not None and self._model is not None:
                near_miss_df = self.predict_near_miss()
            else:
                return {}

        stats = {}
        for dept in near_miss_df["department"].unique():
            dept_data = near_miss_df[near_miss_df["department"] == dept]
            stats[dept] = {
                "total": len(dept_data),
                "高风险": int((dept_data["risk_level"] == "高").sum()),
                "中风险": int((dept_data["risk_level"] == "中").sum()),
                "低风险": int((dept_data["risk_level"] == "低").sum()),
            }
        return stats

    def get_summary_stats(self) -> Dict[str, any]:
        """获取近 miss 检测汇总统计

        Returns:
            包含模型参数和检测结果的字典
        """
        if self._model is None:
            return {"status": "not_trained"}

        return {
            "status": "trained",
            "feature_names": self._feature_names,
            "model_params": {
                "contamination": self._model.contamination,
                "n_estimators": self._model.n_estimators,
            },
        }


def detect_near_miss_events(
    events_df: pd.DataFrame,
    signals_df: Optional[pd.DataFrame] = None,
    contamination: float = 0.1
) -> pd.DataFrame:
    """便捷函数：检测近 miss 事件

    Args:
        events_df: 事件 DataFrame
        signals_df: 辅助信号 DataFrame
        contamination: 异常比例

    Returns:
        近 miss 事件 DataFrame
    """
    detector = NearMissDetector(events_df)
    if signals_df is not None:
        detector._signals_df = signals_df
    detector.train_isolation_forest(contamination=contamination)
    return detector.predict_near_miss()