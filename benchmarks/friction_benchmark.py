#!/usr/bin/env python3
"""摩擦引擎性能基准测试"""

import sys
import os
import time
import argparse

# 添加项目根目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.data_adapter import EventDataLoader
from src.friction_engine import FrictionCalculator


def benchmark_friction(data_file: str, iterations: int = 5):
    """测试摩擦系数计算性能"""
    print(f'=== 摩擦引擎性能基准测试 ===')
    print(f'数据文件: {data_file}')
    print(f'迭代次数: {iterations}')
    print()

    # 测试数据加载
    print('--- 数据加载性能 ---')
    load_times = []
    for i in range(iterations):
        loader = EventDataLoader(data_file)
        start = time.time()
        events = loader.get_events()
        elapsed = time.time() - start
        load_times.append(elapsed)
        print(f'  迭代 {i+1}: {elapsed:.4f}s ({len(events)} 条记录)')

    avg_load = sum(load_times) / len(load_times)
    print(f'平均加载时间: {avg_load:.4f}s')
    print()

    # 测试摩擦系数计算
    print('--- 摩擦系数计算性能 ---')
    calc_times = []
    for i in range(iterations):
        loader = EventDataLoader(data_file)
        events = loader.get_events()
        calculator = FrictionCalculator(events)

        start = time.time()
        by_dept = calculator.get_duration_by_department()
        by_shift = calculator.get_duration_by_shift()
        by_type = calculator.get_duration_by_event_type()
        outliers = calculator.detect_duration_outliers()
        elapsed = time.time() - start
        calc_times.append(elapsed)
        print(f'  迭代 {i+1}: {elapsed:.4f}s')

    avg_calc = sum(calc_times) / len(calc_times)
    print(f'平均计算时间: {avg_calc:.4f}s')
    print()

    # 内存使用估算
    import sys
    loader = EventDataLoader(data_file)
    events = loader.get_events()
    memory_mb = sys.getsizeof(events) / (1024 * 1024)
    print(f'数据内存占用估算: ~{memory_mb:.2f} MB')
    print()

    return {
        'avg_load_time': avg_load,
        'avg_calc_time': avg_calc,
        'total_events': len(events)
    }


def main():
    parser = argparse.ArgumentParser(description='摩擦引擎性能基准测试')
    parser.add_argument('--input', '-i', default='data/simulated_events.csv',
                        help='输入数据文件路径')
    parser.add_argument('--iterations', '-n', type=int, default=5,
                        help='迭代次数')

    args = parser.parse_args()

    results = benchmark_friction(args.input, args.iterations)
    print('=== 基准测试完成 ===')


if __name__ == '__main__':
    main()