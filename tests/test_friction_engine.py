"""摩擦系数引擎单元测试"""
import pytest
import pandas as pd
from datetime import datetime, timedelta
from src.friction_engine import FrictionCalculator, BoxplotData


@pytest.fixture
def sample_events_df():
    """创建模拟事件数据"""
    now = datetime.now()
    data = {
        "event_id": ["E001", "E002", "E003", "E004", "E005"],
        "patient_id": ["P001", "P002", "P003", "P004", "P005"],
        "department": ["内科", "外科", "内科", "急诊科", "外科"],
        "shift": ["白班", "夜班", "白班", "夜班", "白班"],
        "event_type": ["跌倒", "用药错误", "跌倒", "管道滑脱", "压疮"],
        "occurred_at": [
            now - timedelta(hours=10),
            now - timedelta(hours=5),
            now - timedelta(hours=20),
            now - timedelta(hours=3),
            now - timedelta(hours=8),
        ],
        "reported_at": [
            now - timedelta(hours=2),
            now - timedelta(hours=1),
            now - timedelta(hours=4),
            now - timedelta(hours=1),
            now - timedelta(hours=2),
        ],
        "category": ["安全事件", "药品事件", "安全事件", "管路事件", "皮肤事件"],
        "modified_count": [0, 2, 1, 0, 3],
        "reopened": ["否", "是", "否", "否", "是"],
    }
    return pd.DataFrame(data)


@pytest.fixture
def calculator(sample_events_df):
    """创建摩擦系数计算器"""
    return FrictionCalculator(sample_events_df)


class TestFrictionCalculator:
    """摩擦系数计算器测试"""

    def test_calculate_reporting_duration(self, calculator):
        """测试上报耗时计算"""
        df = calculator.calculate_reporting_duration()
        assert "duration_hours" in df.columns
        assert len(df) == 5
        # E001: 10-2=8h, E002: 5-1=4h, etc.
        durations = df["duration_hours"].tolist()
        assert all(d >= 0 for d in durations)

    def test_get_duration_by_department(self, calculator):
        """测试按科室统计耗时"""
        stats = calculator.get_duration_by_department()
        assert "内科" in stats
        assert "外科" in stats
        assert "急诊科" in stats
        assert "mean" in stats["内科"]
        assert "median" in stats["内科"]
        assert "count" in stats["内科"]

    def test_get_duration_by_shift(self, calculator):
        """测试按班次统计耗时"""
        stats = calculator.get_duration_by_shift()
        assert "白班" in stats
        assert "夜班" in stats
        assert "mean" in stats["白班"]
        assert "count" in stats["白班"]

    def test_get_duration_by_event_type(self, calculator):
        """测试按事件类型统计耗时"""
        stats = calculator.get_duration_by_event_type()
        assert "跌倒" in stats
        assert "用药错误" in stats
        assert "mean" in stats["跌倒"]

    def test_get_duration_boxplot_data(self, calculator):
        """测试箱线图数据生成"""
        boxplot_data = calculator.get_duration_boxplot_data("department")
        assert "内科" in boxplot_data
        box = boxplot_data["内科"]
        assert isinstance(box, BoxplotData)
        assert box.min_val <= box.q1 <= box.median <= box.q3 <= box.max_val

    def test_detect_duration_outliers(self, calculator):
        """测试耗时异常检测"""
        outliers = calculator.detect_duration_outliers()
        assert "event_id" in outliers.columns
        assert "outlier_reason" in outliers.columns

    def test_calculate_interruption_rate(self, calculator):
        """测试中断率计算"""
        df = calculator.calculate_interruption_rate()
        assert "is_interrupted" in df.columns
        assert df["is_interrupted"].dtype == bool

    def test_get_interruption_rate_by_department(self, calculator):
        """测试按科室计算中断率"""
        calc = calculator
        calc.calculate_interruption_rate()
        stats = calc.get_interruption_rate_by_department()
        assert "内科" in stats
        assert "interruption_rate" in stats["内科"]
        assert "total" in stats["内科"]
        assert "interrupted" in stats["内科"]

    def test_get_interruption_rate_by_shift(self, calculator):
        """测试按班次计算中断率"""
        calc = calculator
        calc.calculate_interruption_rate()
        stats = calc.get_interruption_rate_by_shift()
        assert "白班" in stats
        assert "interruption_rate" in stats["白班"]

    def test_calculate_modification_stats(self, calculator):
        """测试修改次数统计"""
        df = calculator.calculate_modification_stats()
        assert "modification_stats" in df.columns

    def test_get_modification_heatmap_data(self, calculator):
        """测试修改次数热力图数据"""
        heatmap = calculator.get_modification_heatmap_data()
        assert "内科" in heatmap
        assert "跌倒" in heatmap["内科"]

    def test_calculate_reopen_rate(self, calculator):
        """测试重新打开率计算"""
        stats = calculator.calculate_reopen_rate()
        assert "内科" in stats
        assert "reopen_rate" in stats["内科"]
        assert "total" in stats["内科"]
        assert "reopened" in stats["内科"]


class TestBoxplotData:
    """箱线图数据类测试"""

    def test_boxplot_data_creation(self):
        """测试箱线图数据类实例化"""
        box = BoxplotData(
            min_val=1.0,
            q1=2.0,
            median=3.0,
            q3=4.0,
            max_val=5.0,
            outliers=[6.0, 7.0],
            whisker_low=0.5,
            whisker_high=5.5,
        )
        assert box.min_val == 1.0
        assert box.median == 3.0
        assert len(box.outliers) == 2