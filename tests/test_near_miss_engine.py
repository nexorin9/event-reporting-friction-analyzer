"""近 miss 检测引擎单元测试"""
import pytest
import pandas as pd
from datetime import datetime, timedelta
import numpy as np
from src.near_miss_engine import NearMissDetector, NearMissEvent, detect_near_miss_events


@pytest.fixture
def sample_events_df():
    """创建模拟事件数据"""
    now = datetime.now()
    data = {
        "event_id": ["E001", "E002", "E003", "E004", "E005", "E006", "E007", "E008"],
        "patient_id": ["P001", "P002", "P003", "P004", "P005", "P006", "P007", "P008"],
        "department": ["内科", "外科", "内科", "急诊科", "外科", "内科", "儿科", "急诊科"],
        "shift": ["白班", "夜班", "白班", "夜班", "白班", "夜班", "白班", "夜班"],
        "event_type": ["跌倒", "用药错误", "压疮", "管道滑脱", "手术感染", "给药错误", "跌倒", "患者跌倒"],
        "occurred_at": [
            now - timedelta(hours=10),
            now - timedelta(hours=5),
            now - timedelta(hours=20),
            now - timedelta(hours=3),
            now - timedelta(hours=15),
            now - timedelta(hours=8),
            now - timedelta(hours=12),
            now - timedelta(hours=2),
        ],
        "reported_at": [
            now - timedelta(hours=2),
            now - timedelta(hours=1),
            now - timedelta(hours=4),
            now - timedelta(hours=1),
            now - timedelta(hours=3),
            now - timedelta(hours=2),
            now - timedelta(hours=5),
            now - timedelta(hours=1),
        ],
        "category": ["安全事件", "药品事件", "护理事件", "管路事件", "手术事件", "药物事件", "安全事件", "意外伤害"],
        "modified_count": [0, 2, 5, 0, 3, 1, 2, 0],
        "reopened": ["否", "是", "是", "否", "否", "否", "是", "否"],
    }
    return pd.DataFrame(data)


@pytest.fixture
def sample_signals_df():
    """创建模拟辅助信号数据"""
    return pd.DataFrame({
        "event_id": ["E001", "E002", "E003", "E004", "E005"],
        "signal_type": ["检验危急值", "挂号异常", "药房退药", "生命体征异常", "医嘱更改"],
        "signal_strength": [0.8, 0.6, 0.9, 0.7, 0.8],
        "signal_time": [
            datetime.now() - timedelta(minutes=30),
            datetime.now() - timedelta(minutes=45),
            datetime.now() - timedelta(minutes=20),
            datetime.now() - timedelta(minutes=15),
            datetime.now() - timedelta(minutes=10),
        ],
        "description": [
            "血钾危急值",
            "重复挂号",
            "退药原因：剂量错误",
            "心率持续偏低",
            "医生撤销原医嘱",
        ],
    })


@pytest.fixture
def detector(sample_events_df):
    """创建近 miss 检测器"""
    return NearMissDetector(sample_events_df)


class TestNearMissDetector:
    """近 miss 检测器测试"""

    def test_init(self, sample_events_df):
        """测试初始化"""
        detector = NearMissDetector(sample_events_df)
        assert detector._df is not None
        assert len(detector._df) == 8

    def test_set_dataframe(self, detector):
        """测试设置 DataFrame"""
        assert detector._df is not None
        detector.set_dataframe(detector._df)
        assert detector._df is not None

    def test_build_features(self, detector):
        """测试特征构建"""
        df = detector.build_features()
        assert "duration_hours" in df.columns
        assert "modified_count" in df.columns
        assert "signal_strength" in df.columns
        assert len(df) == 8

    def test_build_features_with_signals(self, detector, sample_signals_df):
        """测试带信号的特征构建"""
        detector._signals_df = sample_signals_df
        df = detector.build_features()
        assert "signal_type" in df.columns
        assert "signal_strength" in df.columns

    def test_train_isolation_forest(self, detector):
        """测试孤立森林训练"""
        detector.train_isolation_forest(contamination=0.1)
        assert detector._model is not None
        assert detector._scaler is not None
        stats = detector.get_summary_stats()
        assert stats["status"] == "trained"
        assert "feature_names" in stats

    def test_predict_near_miss(self, detector):
        """测试近 miss 预测"""
        detector.train_isolation_forest(contamination=0.2)
        near_miss = detector.predict_near_miss()
        assert "event_id" in near_miss.columns
        assert "anomaly_score" in near_miss.columns
        assert "risk_level" in near_miss.columns
        assert len(near_miss) > 0

    def test_predict_near_miss_without_model(self, detector):
        """测试未训练模型时的预测"""
        with pytest.raises(ValueError, match="模型未训练"):
            detector.predict_near_miss()

    def test_get_near_miss_by_department(self, detector):
        """测试按科室统计近 miss"""
        detector.train_isolation_forest(contamination=0.15)
        near_miss = detector.predict_near_miss()
        dept_stats = detector.get_near_miss_by_department(near_miss)
        assert isinstance(dept_stats, dict)
        for dept, stats in dept_stats.items():
            assert "total" in stats
            assert "高风险" in stats
            assert "中风险" in stats
            assert "低风险" in stats

    def test_get_near_miss_by_department_empty(self):
        """测试空数据的按科室统计"""
        detector = NearMissDetector(pd.DataFrame())
        result = detector.get_near_miss_by_department()
        assert result == {}


class TestDetectNearMissEvents:
    """便捷函数测试"""

    def test_detect_near_miss_events(self, sample_events_df, sample_signals_df):
        """测试便捷函数"""
        result = detect_near_miss_events(sample_events_df, sample_signals_df, contamination=0.15)
        assert isinstance(result, pd.DataFrame)
        assert "event_id" in result.columns
        assert "anomaly_score" in result.columns
        assert "risk_level" in result.columns

    def test_detect_near_miss_events_without_signals(self, sample_events_df):
        """测试无信号数据的便捷函数"""
        result = detect_near_miss_events(sample_events_df, contamination=0.2)
        assert isinstance(result, pd.DataFrame)
        assert len(result) > 0


class TestNearMissEventDataclass:
    """近 miss 事件数据类测试"""

    def test_near_miss_event_creation(self):
        """测试 NearMissEvent 实例化"""
        event = NearMissEvent(
            event_id="E001",
            signal_type="检验危急值",
            anomaly_score=-0.5,
            risk_level="高",
            department="内科",
            features={"duration_hours": 8.0, "modified_count": 2},
        )
        assert event.event_id == "E001"
        assert event.signal_type == "检验危急值"
        assert event.anomaly_score == -0.5
        assert event.risk_level == "高"