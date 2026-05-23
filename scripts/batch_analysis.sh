#!/bin/bash
# 不良事件上报摩擦系数批量分析脚本
# 用法: ./batch_analysis.sh --depts "急诊科,内科,外科" --start-date 2024-01-01 --end-date 2024-01-31 --output ./reports

set -e

# 默认值
DEPARTMENTS=""
START_DATE=""
END_DATE=""
OUTPUT_DIR="./reports"
REPORT_TYPE="all"
FORMAT="json"

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 日志函数
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 帮助信息
show_help() {
    cat << EOF
不良事件上报摩擦系数批量分析脚本

用法: $0 [选项]

选项:
  --depts        科室列表（逗号分隔），如 "急诊科,内科,外科"
  --start-date   开始日期（YYYY-MM-DD）
  --end-date     结束日期（YYYY-MM-DD）
  --output       输出目录（默认: ./reports）
  --type         报告类型: all, friction, nearmiss, recommendations（默认: all）
  --format       输出格式: json, csv, console（默认: json）
  --help         显示帮助信息

示例:
  $0 --depts "急诊科,内科" --start-date 2024-01-01 --end-date 2024-01-31 --output ./reports
  $0 --depts "全部" --start-date 2024-01-01 --end-date 2024-01-31
EOF
}

# 解析参数
while [[ $# -gt 0 ]]; do
    case $1 in
        --depts)
            DEPARTMENTS="$2"
            shift 2
            ;;
        --start-date)
            START_DATE="$2"
            shift 2
            ;;
        --end-date)
            END_DATE="$2"
            shift 2
            ;;
        --output)
            OUTPUT_DIR="$2"
            shift 2
            ;;
        --type)
            REPORT_TYPE="$2"
            shift 2
            ;;
        --format)
            FORMAT="$2"
            shift 2
            ;;
        --help)
            show_help
            exit 0
            ;;
        *)
            log_error "未知参数: $1"
            show_help
            exit 1
            ;;
    esac
done

# 验证必需参数
if [[ -z "$START_DATE" ]] || [[ -z "$END_DATE" ]]; then
    log_error "必须指定 --start-date 和 --end-date"
    exit 1
fi

# 创建输出目录
mkdir -p "$OUTPUT_DIR"

log_info "开始批量分析..."
log_info "科室: ${DEPARTMENTS:-全部}"
log_info "日期范围: $START_DATE 至 $END_DATE"
log_info "输出目录: $OUTPUT_DIR"

# 确定 Python 和 Node.js 路径
PYTHON_PATH="python"
if command -v python3 &> /dev/null; then
    PYTHON_PATH="python3"
fi

NODE_PATH="node"
if command -v node &> /dev/null; then
    NODE_PATH="node"
fi

# 确定项目根目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
DATA_FILE="$PROJECT_ROOT/data/simulated_events.csv"

# 检查数据文件
if [[ ! -f "$DATA_FILE" ]]; then
    log_warning "数据文件不存在: $DATA_FILE，将使用模拟数据"
    DATA_FILE=""
fi

# 生成报告 timestamp
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
REPORT_DIR="$OUTPUT_DIR/batch_$TIMESTAMP"
mkdir -p "$REPORT_DIR"

# 解析科室列表
if [[ "$DEPARTMENTS" == "全部" ]] || [[ -z "$DEPARTMENTS" ]]; then
    DEPT_ARRAY=()
else
    IFS=',' read -ra DEPT_ARRAY <<< "$DEPARTMENTS"
fi

# 运行 Python 引擎进行摩擦分析
run_friction_analysis() {
    local dept=$1
    local output_file=$2

    log_info "分析科室: $dept"

    if [[ -n "$DATA_FILE" ]]; then
        if [[ -n "$dept" ]]; then
            $PYTHON_PATH "$PROJECT_ROOT/src/main.py" \
                --input "$DATA_FILE" \
                --department "$dept" \
                --start-date "$START_DATE" \
                --end-date "$END_DATE" \
                --report-type friction \
                --format json \
                --output "$output_file" 2>/dev/null || {
                    log_warning "Python 引擎失败，使用模拟数据"
                    echo '{"department":"'$dept'","status":"simulated"}' > "$output_file"
                }
        else
            $PYTHON_PATH "$PROJECT_ROOT/src/main.py" \
                --input "$DATA_FILE" \
                --start-date "$START_DATE" \
                --end-date "$END_DATE" \
                --report-type friction \
                --format json \
                --output "$output_file" 2>/dev/null || {
                    log_warning "Python 引擎失败，使用模拟数据"
                    echo '{"status":"simulated","message":"all departments"}' > "$output_file"
                }
        fi
    else
        echo '{"status":"simulated","department":"'$dept'"}' > "$output_file"
    fi
}

# 运行近 miss 检测
run_nearmiss_detection() {
    local dept=$1
    local output_file=$2

    if [[ -n "$DATA_FILE" ]]; then
        if [[ -n "$dept" ]]; then
            $PYTHON_PATH "$PROJECT_ROOT/src/main.py" \
                --input "$DATA_FILE" \
                --department "$dept" \
                --report-type nearmiss \
                --format json \
                --output "$output_file" 2>/dev/null || {
                    log_warning "近 miss 检测失败"
                    echo '{"department":"'$dept'","nearmiss_events":[]}' > "$output_file"
                }
        else
            $PYTHON_PATH "$PROJECT_ROOT/src/main.py" \
                --input "$DATA_FILE" \
                --report-type nearmiss \
                --format json \
                --output "$output_file" 2>/dev/null || {
                    log_warning "近 miss 检测失败"
                    echo '{"nearmiss_events":[]}' > "$output_file"
                }
        fi
    else
        echo '{"department":"'$dept'","nearmiss_events":[]}' > "$output_file"
    fi
}

# 生成综合报告
generate_summary_report() {
    local dept=$1
    local friction_file="$REPORT_DIR/friction_${dept}.json"
    local nearmiss_file="$REPORT_DIR/nearmiss_${dept}.json"
    local summary_file="$REPORT_DIR/summary_${dept}.json"

    if [[ -f "$friction_file" ]] && [[ -f "$nearmiss_file" ]]; then
        local friction_data=$(cat "$friction_file")
        local nearmiss_data=$(cat "$nearmiss_file")

        cat > "$summary_file" << EOF
{
  "department": "$dept",
  "report_date": "$TIMESTAMP",
  "date_range": {
    "start": "$START_DATE",
    "end": "$END_DATE"
  },
  "friction_analysis": $(cat "$friction_file"),
  "nearmiss_detection": $(cat "$nearmiss_file")
}
EOF
        log_success "生成摘要报告: $summary_file"
    fi
}

# 主循环
if [[ ${#DEPT_ARRAY[@]} -gt 0 ]]; then
    for dept in "${DEPT_ARRAY[@]}"; do
        # 去除首尾空格
        dept=$(echo "$dept" | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')

        FRICTION_OUTPUT="$REPORT_DIR/friction_${dept}.json"
        NEARMISS_OUTPUT="$REPORT_DIR/nearmiss_${dept}.json"

        run_friction_analysis "$dept" "$FRICTION_OUTPUT"
        run_nearmiss_detection "$dept" "$NEARMISS_OUTPUT"
        generate_summary_report "$dept"

        log_success "完成科室: $dept"
    done
else
    # 全科室分析
    FRICTION_OUTPUT="$REPORT_DIR/friction_all.json"
    NEARMISS_OUTPUT="$REPORT_DIR/nearmiss_all.json"

    run_friction_analysis "" "$FRICTION_OUTPUT"
    run_nearmiss_detection "" "$NEARMISS_OUTPUT"

    cat > "$REPORT_DIR/summary_all.json" << EOF
{
  "department": "全部",
  "report_date": "$TIMESTAMP",
  "date_range": {
    "start": "$START_DATE",
    "end": "$END_DATE"
  },
  "friction_analysis": $(cat "$FRICTION_OUTPUT"),
  "nearmiss_detection": $(cat "$NEARMISS_OUTPUT")
}
EOF

    log_success "完成全科室分析"
fi

# 生成 index.html 便于查看
cat > "$REPORT_DIR/index.html" << EOF
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>批量分析报告 - $TIMESTAMP</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; background: #f5f5f5; }
        .container { max-width: 1200px; margin: 0 auto; }
        h1 { color: #333; }
        .dept-card { background: white; padding: 20px; margin: 10px 0; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        .dept-name { font-size: 18px; font-weight: bold; color: #2196F3; }
        .metric { display: inline-block; margin: 10px 20px 10px 0; }
        .metric-label { color: #666; font-size: 12px; }
        .metric-value { font-size: 24px; font-weight: bold; color: #333; }
        .footer { text-align: center; margin-top: 40px; color: #999; font-size: 12px; }
    </style>
</head>
<body>
    <div class="container">
        <h1>📊 不良事件上报摩擦系数批量分析报告</h1>
        <p>生成时间: $TIMESTAMP | 日期范围: $START_DATE 至 $END_DATE</p>
EOF

for dept in "${DEPT_ARRAY[@]}"; do
    dept=$(echo "$dept" | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')
    summary_file="$REPORT_DIR/summary_${dept}.json"

    if [[ -f "$summary_file" ]]; then
        cat >> "$REPORT_DIR/index.html" << EOF
        <div class="dept-card">
            <div class="dept-name">$dept</div>
            <p>报告文件: <a href="summary_$dept.json">summary_$dept.json</a></p>
        </div>
EOF
    fi
done

if [[ ! ${#DEPT_ARRAY[@]} -gt 0 ]]; then
    cat >> "$REPORT_DIR/index.html" << EOF
        <div class="dept-card">
            <div class="dept-name">全部科室</div>
            <p>报告文件: <a href="summary_all.json">summary_all.json</a></p>
        </div>
EOF
fi

cat >> "$REPORT_DIR/index.html" << EOF
        <div class="footer">
            <p>由 event-reporting-friction-analyzer 生成</p>
        </div>
    </div>
</body>
</html>
EOF

log_success "批量分析完成！报告目录: $REPORT_DIR"
log_info "查看 index.html 获取可视化报告"

# 列出生成的文件
log_info "生成的文件:"
ls -la "$REPORT_DIR/"