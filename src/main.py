"""不良事件上报摩擦系数分析器 - Python 核心引擎 CLI 入口"""
import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from data_adapter import EventDataLoader
from friction_engine import FrictionCalculator, FrictionTrendAnalyzer, get_friction_summary
from near_miss_engine import NearMissDetector
from recommendation_engine import RecommendationEngine, generate_recommendations


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description="不良事件上报摩擦系数分析器",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--input",
        type=str,
        default=None,
        help="CSV 数据文件路径（默认为 data/simulated_events.csv）",
    )
    parser.add_argument(
        "--department",
        type=str,
        default=None,
        help="按科室过滤（可选）",
    )
    parser.add_argument(
        "--shift",
        type=str,
        default=None,
        help="按班次过滤（可选）",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="输出文件路径（可选，默认输出到控制台）",
    )
    parser.add_argument(
        "--format",
        type=str,
        choices=["json", "console"],
        default="console",
        help="输出格式（默认 console）",
    )
    parser.add_argument(
        "--report-type",
        type=str,
        choices=["all", "duration", "interruption", "nearmiss"],
        default="all",
        help="报告类型（默认 all）",
    )
    parser.add_argument(
        "--trend",
        type=int,
        default=None,
        help="显示历史趋势（天数，如 7 或 30）",
    )
    parser.add_argument(
        "--trend-dept",
        type=str,
        default=None,
        help="趋势分析科室（可选）",
    )
    parser.add_argument(
        "--recommendations",
        action="store_true",
        help="生成改进建议",
    )
    return parser.parse_args()


def filter_dataframe(df, department: Optional[str], shift: Optional[str]):
    """根据条件过滤 DataFrame"""
    if department is not None:
        df = df[df["department"] == department]
    if shift is not None:
        df = df[df["shift"] == shift]
    return df


def run_friction_analysis(loader: EventDataLoader, args) -> dict:
    """运行摩擦系数分析"""
    df = loader.get_events()
    df = filter_dataframe(df, args.department, args.shift)

    calculator = FrictionCalculator(df)
    calculator.set_dataframe(df)

    result = {
        "report_type": "friction",
        "filters": {
            "department": args.department,
            "shift": args.shift,
        },
        "data_summary": loader.get_summary_stats(),
        "friction_analysis": get_friction_summary(calculator),
        "duration_boxplot": {},
        "interruption_stats": {},
        "modification_heatmap": {},
    }

    # 按 department 生成箱线图数据
    if args.report_type in ["all", "duration"]:
        boxplot = calculator.get_duration_boxplot_data(group_by="department")
        result["duration_boxplot"] = {
            k: {
                "min": v.min_val,
                "q1": v.q1,
                "median": v.median,
                "q3": v.q3,
                "max": v.max_val,
                "outliers": v.outliers,
                "whisker_low": v.whisker_low,
                "whisker_high": v.whisker_high,
            }
            for k, v in boxplot.items()
        }

    # 中断率统计
    if args.report_type in ["all", "interruption"]:
        result["interruption_stats"] = {
            "by_department": calculator.get_interruption_rate_by_department(),
            "by_shift": calculator.get_interruption_rate_by_shift(),
        }

    # 修改次数热力图
    if args.report_type in ["all", "interruption"]:
        result["modification_heatmap"] = calculator.get_modification_heatmap_data()

    # 趋势分析
    if args.trend:
        try:
            trend_analyzer = FrictionTrendAnalyzer()
            trend_data = trend_analyzer.calculate_trend(
                department=args.trend_dept,
                days=args.trend
            )
            result["trend_analysis"] = trend_data
            result["trend_ascii_chart"] = trend_analyzer.get_trend_ascii_chart(
                department=args.trend_dept,
                days=args.trend
            )
        except FileNotFoundError:
            result["trend_analysis"] = {"error": "历史数据文件不存在"}
            result["trend_ascii_chart"] = "无历史数据"

    return result


def run_nearmiss_detection(loader: EventDataLoader, args) -> dict:
    """运行近 miss 检测"""
    df = loader.get_events()
    df = filter_dataframe(df, args.department, args.shift)

    detector = NearMissDetector(df)
    try:
        detector.load_auxiliary_signals()
    except FileNotFoundError:
        pass  # 使用默认信号强度

    detector.train_isolation_forest()
    near_miss_df = detector.predict_near_miss()

    result = {
        "report_type": "nearmiss",
        "filters": {
            "department": args.department,
            "shift": args.shift,
        },
        "near_miss_events": near_miss_df.to_dict(orient="records"),
        "near_miss_by_department": detector.get_near_miss_by_department(near_miss_df),
        "model_stats": detector.get_summary_stats(),
    }

    return result


def run_recommendations(loader: EventDataLoader, args) -> dict:
    """运行改进建议生成"""
    df = loader.get_events()
    df = filter_dataframe(df, args.department, args.shift)

    calculator = FrictionCalculator(df)
    detector = NearMissDetector(df)
    try:
        detector.load_auxiliary_signals()
    except FileNotFoundError:
        pass

    detector.train_isolation_forest()

    # 生成建议
    rec_engine = RecommendationEngine(calculator, detector, df)
    rec_engine.generate_all_recommendations()
    recommendations = rec_engine.export_to_dict()
    summary = rec_engine.get_summary()

    result = {
        "report_type": "recommendations",
        "filters": {
            "department": args.department,
            "shift": args.shift,
        },
        "recommendations": recommendations,
        "summary": summary,
    }

    return result


def output_result(result: dict, args):
    """输出结果"""
    if args.format == "json":
        output_str = json.dumps(result, ensure_ascii=False, indent=2, default=str)
        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(output_str)
        else:
            print(output_str)
    else:
        # Console 格式输出
        lines = []
        lines.append("=" * 60)
        lines.append("不良事件上报摩擦系数分析报告")
        lines.append("=" * 60)

        if result["report_type"] == "friction":
            lines.append(f"\n筛选条件: 科室={result['filters']['department'] or '全部'}, 班次={result['filters']['shift'] or '全部'}")

            if "data_summary" in result:
                summary = result["data_summary"]
                lines.append(f"\n数据概览: 共 {summary.get('total_events', 0)} 条记录, {summary.get('department_count', 0)} 个科室")

            if "friction_analysis" in result:
                fa = result["friction_analysis"]
                if "global" in fa:
                    global_stats = fa["global"]
                    lines.append(f"\n全局上报耗时统计:")
                    lines.append(f"  平均耗时: {global_stats.get('mean_duration', 0):.2f} 小时")
                    lines.append(f"  中位耗时: {global_stats.get('median_duration', 0):.2f} 小时")
                    lines.append(f"  标准差: {global_stats.get('std_duration', 0):.2f} 小时")

                if "by_department" in fa:
                    lines.append(f"\n按科室统计:")
                    for dept, stats in fa["by_department"].items():
                        intr_rate = result.get("interruption_stats", {}).get("by_department", {}).get(dept, {}).get("interruption_rate", 0)
                        lines.append(f"  {dept}: 平均 {stats['mean']:.2f}h, 中位 {stats['median']:.2f}h, 中断率 {intr_rate*100:.1f}%")

        elif result["report_type"] == "nearmiss":
            lines.append(f"\n筛选条件: 科室={result['filters']['department'] or '全部'}, 班次={result['filters']['shift'] or '全部'}")
            lines.append(f"\n近 miss 检测结果: 共 {len(result.get('near_miss_events', []))} 个异常事件")

            if result.get("near_miss_by_department"):
                lines.append(f"\n按科室分布:")
                for dept, stats in result["near_miss_by_department"].items():
                    lines.append(f"  {dept}: 高风险 {stats['高风险']}, 中风险 {stats['中风险']}, 低风险 {stats['低风险']}")

        elif result["report_type"] == "recommendations":
            lines.append(f"\n筛选条件: 科室={result['filters']['department'] or '全部'}, 班次={result['filters']['shift'] or '全部'}")

            summary = result.get("summary", {})
            lines.append(f"\n改进建议汇总:")
            lines.append(f"  建议总数: {summary.get('total_recommendations', 0)}")
            by_priority = summary.get("by_priority", {})
            lines.append(f"  高优先级: {by_priority.get('高', 0)} 条")
            lines.append(f"  中优先级: {by_priority.get('中', 0)} 条")
            lines.append(f"  低优先级: {by_priority.get('低', 0)} 条")

            recs = result.get("recommendations", [])
            if recs:
                lines.append(f"\n建议详情:")
                for rec in recs[:10]:  # 最多显示 10 条
                    priority_icon = {"高": "🔴", "中": "🟡", "低": "🟢"}.get(rec.get("priority", ""), "⚪")
                    lines.append(f"\n  {priority_icon} [{rec.get('priority', 'N/A')}优先级] {rec.get('category', '')}: {rec.get('target', '')}")
                    lines.append(f"     问题: {rec.get('problem', '')}")
                    lines.append(f"     建议: {rec.get('recommendation', '')}")
                    lines.append(f"     预期改善: {rec.get('expected_improvement', '')}")

        # 趋势分析
        if "trend_analysis" in result and "error" not in result["trend_analysis"]:
            trend = result["trend_analysis"]
            lines.append(f"\n趋势分析 ({trend['days']}天):")
            lines.append(f"  当前平均耗时: {trend['current_avg']:.2f}h")
            lines.append(f"  前段平均耗时: {trend['previous_avg']:.2f}h")
            lines.append(f"  变化率: {trend['change_rate']:+.1%}")
            lines.append(f"  趋势: {trend['trend']}")

        if "trend_ascii_chart" in result and result.get("trend_ascii_chart"):
            lines.append(f"\n趋势图:\n{result['trend_ascii_chart']}")

        lines.append("\n" + "=" * 60)

        output_str = "\n".join(lines)
        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(output_str)
        else:
            print(output_str)


def main():
    """主入口"""
    args = parse_args()

    try:
        # 加载数据
        loader = EventDataLoader(args.input)

        # 根据报告类型执行分析
        if args.report_type == "nearmiss":
            result = run_nearmiss_detection(loader, args)
        elif args.recommendations:
            result = run_recommendations(loader, args)
        else:
            result = run_friction_analysis(loader, args)

        # 输出结果
        output_result(result, args)

    except FileNotFoundError as e:
        print(f"错误: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()