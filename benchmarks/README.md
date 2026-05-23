# 性能基准测试

本目录包含项目性能基准测试脚本，用于评估不同数据量下的执行时间和内存占用。

## 脚本说明

### generate_large_dataset.py

生成大规模测试数据，用于基准测试。

```bash
python3 generate_large_dataset.py --count 10000 --output benchmark_events.csv
```

参数：
- `--count, -n`: 生成事件数量（默认 10000）
- `--output, -o`: 输出文件路径（默认 benchmark_events.csv）

### friction_benchmark.py

测试摩擦系数计算引擎的性能。

```bash
python3 friction_benchmark.py --input data/simulated_events.csv --iterations 5
```

参数：
- `--input, -i`: 输入数据文件路径
- `--iterations, -n`: 迭代次数（默认 5）

### nearmiss_benchmark.py

测试近 miss 检测引擎的性能。

```bash
python3 nearmiss_benchmark.py --input data/simulated_events.csv --signals src/near_miss_signals.csv --iterations 5
```

参数：
- `--input, -i`: 输入数据文件路径
- `--signals, -s`: 辅助信号文件路径
- `--iterations, -n`: 迭代次数（默认 5）

### run_benchmarks.sh

批量运行所有基准测试（Linux/macOS）。

```bash
bash run_benchmarks.sh
```

## 数据规模参考

| 规模 | 事件数量 | 用途 |
|------|---------|------|
| 1K | 1,000 | 快速功能验证 |
| 10K | 10,000 | 标准性能测试 |
| 100K | 100,000 | 压力测试 |

## 查看结果

基准测试结果保存在 `benchmark_results/` 目录（自动创建）。

汇总报告：`benchmark_results/summary.md`