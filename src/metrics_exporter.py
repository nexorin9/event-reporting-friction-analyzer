#!/usr/bin/env python3
"""Prometheus 指标导出器

将摩擦系数分析结果导出为 Prometheus metrics 格式，支持 /metrics 端点供 Prometheus 抓取。
"""

import sys
import os
from typing import Dict, List, Optional
from datetime import datetime

sys.path.insert(0, os.path.dirname(__file__))

from data_adapter import EventDataLoader
from friction_engine import FrictionCalculator
from near_miss_engine import NearMissDetector


class MetricsExporter:
    """Prometheus 指标导出器"""

    def __init__(self, data_file: str, signals_file: Optional[str] = None):
        self.data_file = data_file
        self.signals_file = signals_file
        self.loader = EventDataLoader(data_file)
        self.events = self.loader.get_events()
        self.calculator = FrictionCalculator(self.events)
        self.detector = NearMissDetector(self.events, signals_file) if signals_file else None

    def export_friction_metrics(self) -> str:
        """导出摩擦系数指标为 Prometheus 格式"""
        lines = []

        # 按科室统计
        by_dept = self.calculator.get_duration_by_department()
        lines.append("# HELP friction_avg_duration_hours Average reporting duration in hours by department")
        lines.append("# TYPE friction_avg_duration_hours gauge")
        for dept in by_dept:
            dept_name = dept['department'].replace('.', '_').replace(' ', '_')
            lines.append(
                f'friction_avg_duration_hours{{department="{dept_name}"}} {dept.get("avg_duration", 0):.4f}'
            )

        # 中断率指标
        lines.append("# HELP friction_interruption_rate Interruption rate by department")
        lines.append("# TYPE friction_interruption_rate gauge")
        for dept in by_dept:
            dept_name = dept['department'].replace('.', '_').replace(' ', '_')
            lines.append(
                f'friction_interruption_rate{{department="{dept_name}"}} {dept.get("interruption_rate", 0):.4f}'
            )

        # 事件总数
        lines.append("# HELP friction_total_events Total number of events")
        lines.append("# TYPE friction_total_events counter")
        lines.append(f"friction_total_events {len(self.events)}")

        # 按班次统计
        by_shift = self.calculator.get_duration_by_shift()
        lines.append("# HELP friction_avg_duration_by_shift Average reporting duration by shift")
        lines.append("# TYPE friction_avg_duration_by_shift gauge")
        for shift_data in by_shift:
            shift_name = shift_data.get('shift', 'unknown').replace('.', '_').replace(' ', '_')
            lines.append(
                f'friction_avg_duration_by_shift{{shift="{shift_name}"}} {shift_data.get("avg_duration", 0):.4f}'
            )

        # 按事件类型统计
        by_type = self.calculator.get_duration_by_event_type()
        lines.append("# HELP friction_avg_duration_by_type Average reporting duration by event type")
        lines.append("# TYPE friction_avg_duration_by_type gauge")
        for type_data in by_type:
            event_type = type_data.get('event_type', 'unknown').replace('.', '_').replace(' ', '_')
            lines.append(
                f'friction_avg_duration_by_type{{event_type="{event_type}"}} {type_data.get("avg_duration", 0):.4f}'
            )

        return '\n'.join(lines)

    def export_nearmiss_metrics(self) -> str:
        """导出近 miss 指标为 Prometheus 格式"""
        if not self.detector:
            return ""

        lines = []
        predictions = self.detector.predict_near_miss()

        # 近 miss 总数
        lines.append("# HELP nearmiss_total Total number of near-miss events detected")
        lines.append("# TYPE nearmiss_total gauge")
        lines.append(f"nearmiss_total {len(predictions)}")

        # 按风险等级分类
        high_risk = [p for p in predictions if p.get('risk_level') == 'high']
        medium_risk = [p for p in predictions if p.get('risk_level') == 'medium']
        low_risk = [p for p in predictions if p.get('risk_level') == 'low']

        lines.append("# HELP nearmiss_by_risk_level Near-miss events count by risk level")
        lines.append("# TYPE nearmiss_by_risk_level gauge")
        lines.append(f"nearmiss_by_risk_level{{risk=\"high\"}} {len(high_risk)}")
        lines.append(f"nearmiss_by_risk_level{{risk=\"medium\"}} {len(medium_risk)}")
        lines.append(f"nearmiss_by_risk_level{{risk=\"low\"}} {len(low_risk)}")

        # 按科室分类
        by_dept = self.detector.get_near_miss_by_department()
        lines.append("# HELP nearmiss_by_department Near-miss events count by department")
        lines.append("# TYPE nearmiss_by_department gauge")
        for dept_data in by_dept:
            dept_name = dept_data.get('department', 'unknown').replace('.', '_').replace(' ', '_')
            lines.append(
                f'nearmiss_by_department{{department="{dept_name}"}} {dept_data.get("count", 0)}'
            )

        # 平均异常评分
        if predictions:
            avg_score = sum(p.get('anomaly_score', 0) for p in predictions) / len(predictions)
            lines.append("# HELP nearmiss_avg_anomaly_score Average anomaly score")
            lines.append("# TYPE nearmiss_avg_anomaly_score gauge")
            lines.append(f"nearmiss_avg_anomaly_score {avg_score:.4f}")

        return '\n'.join(lines)

    def export_all_metrics(self) -> str:
        """导出所有指标"""
        lines = [
            "# HELP friction_exporter_info Exporter info",
            "# TYPE friction_exporter_info gauge",
            f'friction_exporter_info{{version="1.0.0"}} 1',
            f"# HELP friction_exporter_timestamp Exporter last run timestamp",
            "# TYPE friction_exporter_timestamp gauge",
            f"friction_exporter_timestamp {datetime.now().timestamp():.0f}",
            ""
        ]

        friction_metrics = self.export_friction_metrics()
        if friction_metrics:
            lines.append(friction_metrics)
            lines.append("")

        nearmiss_metrics = self.export_nearmiss_metrics()
        if nearmiss_metrics:
            lines.append(nearmiss_metrics)
            lines.append("")

        return '\n'.join(lines)

    def get_metrics(self) -> Dict[str, str]:
        """获取所有指标（字典形式）"""
        return {
            'friction': self.export_friction_metrics(),
            'nearmiss': self.export_nearmiss_metrics(),
            'all': self.export_all_metrics()
        }


def main():
    """CLI 入口"""
    import argparse

    parser = argparse.ArgumentParser(description='Prometheus 指标导出器')
    parser.add_argument('--input', '-i', default='data/simulated_events.csv',
                        help='输入数据文件')
    parser.add_argument('--signals', '-s', default='src/near_miss_signals.csv',
                        help='近 miss 信号文件')
    parser.add_argument('--format', '-f', choices=['all', 'friction', 'nearmiss'],
                        default='all', help='输出格式')
    parser.add_argument('--output', '-o', help='输出文件（可选）')

    args = parser.parse_args()

    exporter = MetricsExporter(args.input, args.signals)
    metrics = exporter.get_metrics()[args.format]

    if args.output:
        with open(args.output, 'w') as f:
            f.write(metrics)
        print(f'指标已导出到 {args.output}')
    else:
        print(metrics)


if __name__ == '__main__':
    main()