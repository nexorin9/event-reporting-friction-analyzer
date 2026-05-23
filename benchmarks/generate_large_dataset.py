#!/usr/bin/env python3
"""生成大规模测试数据集"""

import argparse
import csv
import random
from datetime import datetime, timedelta

DEPARTMENTS = ['急诊科', '内科', '外科', '儿科', '妇产科', 'ICU', '手术室', '门诊', '检验科']
SHIFTS = ['白班', '夜班']
EVENT_TYPES = ['跌倒', '压疮', '管道滑脱', '给药错误', '仪器故障', '院内感染', '液体外渗', '身份识别错误']
CATEGORIES = ['护理', '医疗', '设备', '药品', '其他']


def generate_events(count: int, output_file: str):
    """生成指定数量的模拟事件数据"""
    events = []
    base_time = datetime.now() - timedelta(days=30)

    for i in range(count):
        event_id = f'E{str(i+1).zfill(8)}'
        patient_id = f'P{str(random.randint(1, 9999)).zfill(6)}'
        department = random.choice(DEPARTMENTS)
        shift = random.choice(SHIFTS)
        event_type = random.choice(EVENT_TYPES)
        category = random.choice(CATEGORIES)

        # 事件发生时间
        occurred_at = base_time + timedelta(
            hours=random.randint(0, 720),
            minutes=random.randint(0, 59)
        )

        # 上报时间（事件发生后的随机延迟，模拟摩擦）
        reporting_delay_hours = random.uniform(0.5, 48.0)
        reported_at = occurred_at + timedelta(hours=reporting_delay_hours)

        # 修改次数（某些事件有编辑）
        modified_count = 0 if random.random() > 0.3 else random.randint(1, 5)

        # 重新打开（某些事件被重新打开）
        reopened = '是' if random.random() > 0.9 else '否'

        events.append({
            'event_id': event_id,
            'patient_id': patient_id,
            'department': department,
            'shift': shift,
            'event_type': event_type,
            'category': category,
            'occurred_at': occurred_at.strftime('%Y-%m-%d %H:%M:%S'),
            'reported_at': reported_at.strftime('%Y-%m-%d %H:%M:%S'),
            'modified_count': modified_count,
            'reopened': reopened
        })

    # 写入 CSV
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=[
            'event_id', 'patient_id', 'department', 'shift', 'event_type',
            'category', 'occurred_at', 'reported_at', 'modified_count', 'reopened'
        ])
        writer.writeheader()
        writer.writerows(events)

    print(f'Generated {count} events to {output_file}')


def main():
    parser = argparse.ArgumentParser(description='生成大规模测试数据')
    parser.add_argument('--count', '-n', type=int, default=10000,
                        help='生成事件数量 (default: 10000)')
    parser.add_argument('--output', '-o', default='benchmark_events.csv',
                        help='输出文件路径')

    args = parser.parse_args()
    generate_events(args.count, args.output)


if __name__ == '__main__':
    main()