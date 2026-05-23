#!/usr/bin/env python3
"""近 miss 检测性能基准测试"""

import sys
import os
import time
import argparse

# 添加项目根目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.data_adapter import EventDataLoader
from src.near_miss_engine import NearMissDetector


def benchmark_nearmiss(data_file: str, signals_file: str, iterations: int = 5):
    """测试近 miss 检测性能"""
    print(f'=== 近 miss 检测性能基准测试 ===')
    print(f'数据文件: {data_file}')
    print(f'信号文件: {signals_file}')
    print(f'迭代次数: {iterations}')
    print()

    # 测试近 miss 检测
    print('--- 近 miss 检测性能 ---')
    detect_times = []
    for i in range(iterations):
        loader = EventDataLoader(data_file)
        events = loader.get_events()
        detector = NearMissDetector(events, signals_file)

        start = time.time()
        features = detector.build_features()
        detector.train_isolation_forest()
        predictions = detector.predict_near_miss()
        elapsed = time.time() - start
        detect_times.append(elapsed)
        print(f'  迭代 {i+1}: {elapsed:.4f}s ({len(predictions)} 个近 miss 事件)')

    avg_detect = sum(detect_times) / len(detect_times)
    print(f'平均检测时间: {avg_detect:.4f}s')
    print()

    # 按数据量报告性能
    loader = EventDataLoader(data_file)
    events = loader.get_events()
    print(f'总事件数: {len(events)}')
    print(f'特征维度: {len(features[0]) if features else 0}')
    print()

    return {
        'avg_detect_time': avg_detect,
        'total_events': len(events)
    }


def main():
    parser = argparse.ArgumentParser(description='近 miss 检测性能基准测试')
    parser.add_argument('--input', '-i', default='data/simulated_events.csv',
                        help='输入数据文件路径')
    parser.add_argument('--signals', '-s', default='src/near_miss_signals.csv',
                        help='辅助信号文件路径')
    parser.add_argument('--iterations', '-n', type=int, default=5,
                        help='迭代次数')

    args = parser.parse_args()

    results = benchmark_nearmiss(args.input, args.signals, args.iterations)
    print('=== 基准测试完成 ===')


if __name__ == '__main__':
    main()