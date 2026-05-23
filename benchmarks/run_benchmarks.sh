#!/bin/bash
# 批量运行性能基准测试

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
BENCHMARK_DIR="$SCRIPT_DIR"

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}=== 性能基准测试套件 ===${NC}"
echo

# 创建输出目录
OUTPUT_DIR="$PROJECT_DIR/benchmark_results"
mkdir -p "$OUTPUT_DIR"

# 生成不同规模的测试数据
echo -e "${YELLOW}生成测试数据...${NC}"

python3 "$BENCHMARK_DIR/generate_large_dataset.py" --count 1000 --output "$OUTPUT_DIR/events_1k.csv"
python3 "$BENCHMARK_DIR/generate_large_dataset.py" --count 10000 --output "$OUTPUT_DIR/events_10k.csv"

# 运行摩擦引擎基准测试
echo
echo -e "${YELLOW}运行摩擦引擎基准测试...${NC}"

for size in 1k 10k; do
    echo -e "\n${GREEN}--- 数据规模: $size ---${NC}"
    python3 "$BENCHMARK_DIR/friction_benchmark.py" \
        --input "$OUTPUT_DIR/events_${size}.csv" \
        --iterations 3 \
        2>&1 | tee "$OUTPUT_DIR/friction_${size}.log"
done

# 运行近 miss 检测基准测试
echo
echo -e "${YELLOW}运行近 miss 检测基准测试...${NC}"

for size in 1k 10k; do
    echo -e "\n${GREEN}--- 数据规模: $size ---${NC}"
    python3 "$BENCHMARK_DIR/nearmiss_benchmark.py" \
        --input "$OUTPUT_DIR/events_${size}.csv" \
        --iterations 3 \
        2>&1 | tee "$OUTPUT_DIR/nearmiss_${size}.log"
done

# 生成汇总报告
echo
echo -e "${GREEN}生成汇总报告...${NC}"

cat > "$OUTPUT_DIR/summary.md" << EOF
# 性能基准测试汇总

生成时间: $(date)

## 摩擦引擎性能

| 数据规模 | 平均加载时间 | 平均计算时间 |
|---------|-------------|-------------|
EOF

# 提取摩擦基准测试结果
for size in 1k 10k; do
    if [ -f "$OUTPUT_DIR/friction_${size}.log" ]; then
        load_time=$(grep "平均加载时间" "$OUTPUT_DIR/friction_${size}.log" | awk '{print $3}')
        calc_time=$(grep "平均计算时间" "$OUTPUT_DIR/friction_${size}.log" | awk '{print $3}')
        echo "| $size | ${load_time}s | ${calc_time}s |" >> "$OUTPUT_DIR/summary.md"
    fi
done

cat >> "$OUTPUT_DIR/summary.md" << EOF

## 近 miss 检测性能

| 数据规模 | 平均检测时间 |
|---------|-------------|
EOF

# 提取近 miss 基准测试结果
for size in 1k 10k; do
    if [ -f "$OUTPUT_DIR/nearmiss_${size}.log" ]; then
        detect_time=$(grep "平均检测时间" "$OUTPUT_DIR/nearmiss_${size}.log" | awk '{print $3}')
        echo "| $size | ${detect_time}s |" >> "$OUTPUT_DIR/summary.md"
    fi
done

echo
echo -e "${GREEN}基准测试完成！结果保存在: $OUTPUT_DIR${NC}"
echo "查看汇总: $OUTPUT_DIR/summary.md"