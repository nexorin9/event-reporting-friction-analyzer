#!/usr/bin/env python3
"""
演示数据生成器
根据用户输入的参数生成逼真的模拟不良事件数据
"""

import csv
import random
import argparse
import os
from datetime import datetime, timedelta
from typing import List, Dict


# 科室列表
DEPARTMENTS = [
    "急诊科", "内科", "外科", "儿科", "妇产科",
    "骨科", "神经科", "心内科", "呼吸科", "消化科",
    "肿瘤科", "眼科", "耳鼻喉科", "皮肤科", "泌尿科"
]

# 班次
SHIFTS = ["白班", "夜班", "中班"]

# 事件类型
EVENT_TYPES = [
    "用药错误", "医嘱问题", "设备故障", "患者跌倒", "院内感染", "其他"
]

# 事件类别
CATEGORIES = [
    "药品不良事件", "器械不良事件", "跌倒事件", "压疮事件", "导管事件", "其他"
]

# 科室权重（某些科室事件更多）
DEPARTMENT_WEIGHTS = [3, 5, 5, 3, 4, 3, 2, 4, 5, 4, 2, 1, 1, 2, 3]


def generate_event_id(index: int) -> str:
    """生成事件ID"""
    return f"EVT{index:06d}"


def generate_patient_id(index: int) -> str:
    """生成患者ID"""
    return f"P{index:06d}"


def generate_timestamp(base_date: datetime, days_offset: int, shift: str) -> str:
    """生成时间戳"""
    if shift == "白班":
        hour = random.randint(8, 17)
    elif shift == "中班":
        hour = random.randint(16, 22)
    else:  # 夜班
        hour = random.randint(22, 23)
        if random.random() < 0.3:
            days_offset += 1

    minute = random.randint(0, 59)
    second = random.randint(0, 59)

    event_time = base_date + timedelta(days=days_offset, hours=hour, minutes=minute, seconds=second)
    return event_time.strftime("%Y-%m-%d %H:%M:%S")


def generate_reporting_delay(shift: str, event_type: str, high_friction: bool = False) -> int:
    """
    生成上报延迟（分钟）

    Args:
        shift: 班次
        event_type: 事件类型
        high_friction: 是否高摩擦模式

    Returns:
        延迟分钟数
    """
    # 基础延迟
    base_delay = random.randint(5, 120)

    # 不同班次的延迟因子
    if shift == "夜班":
        base_delay *= 2.5
    elif shift == "中班":
        base_delay *= 1.5

    # 不同事件类型的延迟因子
    if event_type == "患者跌倒":
        base_delay *= 1.3  # 跌倒事件通常上报更及时
    elif event_type == "用药错误":
        base_delay *= 1.8  # 用药错误可能需要更长时间确认

    # 高摩擦模式
    if high_friction:
        base_delay *= random.uniform(3, 6)

    return int(base_delay)


def generate_data(
    num_events: int,
    num_departments: int = 9,
    output_file: str = "data/simulated_events.csv",
    inject_high_friction: bool = True,
    inject_near_miss: bool = True
) -> Dict[str, int]:
    """
    生成演示数据

    Args:
        num_events: 事件总数
        num_departments: 科室数量（默认9个）
        output_file: 输出文件路径
        inject_high_friction: 是否注入高摩擦事件
        inject_near_miss: 是否注入近 miss 信号

    Returns:
        生成统计信息
    """
    if num_departments > len(DEPARTMENTS):
        num_departments = len(DEPARTMENTS)

    selected_depts = random.sample(DEPARTMENTS, num_departments)

    # 按权重选择科室
    dept_weights = DEPARTMENT_WEIGHTS[:num_departments]
    total_weight = sum(dept_weights)

    events = []
    base_date = datetime(2024, 1, 1)

    high_friction_count = 0
    near_miss_count = 0

    for i in range(num_events):
        event_id = generate_event_id(i + 1)
        patient_id = generate_patient_id(random.randint(1, 10000))

        # 按权重选择科室
        dept_idx = random.choices(range(num_departments), weights=dept_weights, k=1)[0]
        department = selected_depts[dept_idx]

        shift = random.choice(SHIFTS)
        event_type = random.choice(EVENT_TYPES)
        category = random.choice(CATEGORIES)

        # 生成发生时间
        days_offset = random.randint(0, 90)
        occurred_at = generate_timestamp(base_date, days_offset, shift)

        # 确定是否是高摩擦事件
        is_high_friction = inject_high_friction and random.random() < 0.1  # 10% 高摩擦

        # 生成上报时间
        delay = generate_reporting_delay(shift, event_type, is_high_friction)
        occurred_dt = datetime.strptime(occurred_at, "%Y-%m-%d %H:%M:%S")
        reported_dt = occurred_dt + timedelta(minutes=delay)
        reported_at = reported_dt.strftime("%Y-%m-%d %H:%M:%S")

        # 生成修改次数
        if is_high_friction:
            modified_count = random.randint(3, 12)
            high_friction_count += 1
        else:
            modified_count = random.randint(0, 3)

        # 是否重新打开
        reopened_options = ["否", "否", "否", "是"]  # 25% 重新打开率
        reopened = random.choice(reopened_options)

        # 近 miss 信号（高摩擦 + 高修改次数）
        if inject_near_miss and is_high_friction and modified_count > 5:
            near_miss_count += 1

        event = {
            "event_id": event_id,
            "patient_id": patient_id,
            "department": department,
            "shift": shift,
            "event_type": event_type,
            "occurred_at": occurred_at,
            "reported_at": reported_at,
            "category": category,
            "modified_count": modified_count,
            "reopened": reopened,
        }

        events.append(event)

    # 写入文件
    os.makedirs(os.path.dirname(output_file) or ".", exist_ok=True)

    fieldnames = ["event_id", "patient_id", "department", "shift", "event_type",
                  "occurred_at", "reported_at", "category", "modified_count", "reopened"]

    with open(output_file, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(events)

    return {
        "total_events": num_events,
        "departments": num_departments,
        "high_friction_events": high_friction_count,
        "near_miss_events": near_miss_count,
        "output_file": output_file,
    }


def main():
    parser = argparse.ArgumentParser(
        description="不良事件演示数据生成器",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s --events 500 --departments 12
  %(prog)s --events 1000 --output data/custom_events.csv
  %(prog)s --departments 5 --no-high-friction --no-near-miss
        """
    )

    parser.add_argument(
        "--events", "-e",
        type=int,
        default=200,
        help="生成事件数量（默认: 200）"
    )

    parser.add_argument(
        "--departments", "-d",
        type=int,
        default=9,
        help="科室数量（默认: 9）"
    )

    parser.add_argument(
        "--output", "-o",
        default="data/simulated_events.csv",
        help="输出文件路径（默认: data/simulated_events.csv）"
    )

    parser.add_argument(
        "--no-high-friction",
        action="store_true",
        help="不注入高摩擦事件"
    )

    parser.add_argument(
        "--no-near-miss",
        action="store_true",
        help="不注入近 miss 信号"
    )

    parser.add_argument(
        "--seed", "-s",
        type=int,
        default=42,
        help="随机种子（默认: 42）"
    )

    args = parser.parse_args()

    # 设置随机种子
    random.seed(args.seed)

    print(f"生成 {args.events} 条不良事件数据...")
    print(f"科室数量: {args.departments}")
    print(f"输出文件: {args.output}")
    print(f"高摩擦事件: {'是' if not args.no_high_friction else '否'}")
    print(f"近 miss 信号: {'是' if not args.no_near_miss else '否'}")
    print()

    stats = generate_data(
        num_events=args.events,
        num_departments=args.departments,
        output_file=args.output,
        inject_high_friction=not args.no_high_friction,
        inject_near_miss=not args.no_near_miss
    )

    print("✓ 数据生成完成！")
    print(f"  总事件数: {stats['total_events']}")
    print(f"  科室数量: {stats['departments']}")
    print(f"  高摩擦事件: {stats['high_friction_events']}")
    print(f"  近 miss 信号: {stats['near_miss_events']}")
    print(f"  输出文件: {stats['output_file']}")


if __name__ == "__main__":
    main()