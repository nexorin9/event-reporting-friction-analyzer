#!/bin/bash
# 监控告警脚本 - 当摩擦系数异常时发送告警通知

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

# 颜色输出
RED='\033[0;31m'
YELLOW='\033[1;33m'
GREEN='\033[0;32m'
NC='\033[0m' # No Color

# 加载配置
CONFIG_FILE="$SCRIPT_DIR/alert_config.yaml"

# 默认配置值
FRICTION_THRESHOLD=10.0
INTERRUPTION_RATE_THRESHOLD=0.3
NEARMISS_COUNT_THRESHOLD=5
WEBHOOK_URL=""
ENABLED=false

# 解析 YAML 配置（简单解析）
parse_yaml_config() {
    if [ ! -f "$CONFIG_FILE" ]; then
        echo -e "${YELLOW}警告: 配置文件不存在，使用默认配置${NC}"
        return
    fi

    # 提取告警阈值
    FRICTION_THRESHOLD=$(grep "friction_threshold:" "$CONFIG_FILE" | sed 's/.*: *//' | tr -d ' ')
    INTERRUPTION_RATE_THRESHOLD=$(grep "interruption_rate_threshold:" "$CONFIG_FILE" | sed 's/.*: *//' | tr -d ' ')
    NEARMISS_COUNT_THRESHOLD=$(grep "nearmiss_count_threshold:" "$CONFIG_FILE" | sed 's/.*: *//' | tr -d ' ')
    WEBHOOK_URL=$(grep "url:" "$CONFIG_FILE" | head -1 | sed 's/.*: *//' | tr -d ' ')
    ENABLED=$(grep "enabled:" "$CONFIG_FILE" | head -1 | sed 's/.*: *//' | tr -d ' ')
}

# 发送钉钉告警
send_dingtalk_alert() {
    local message="$1"
    if [ -z "$WEBHOOK_URL" ] || [ "$WEBHOOK_URL" == "https://oapi.dingtalk.com/robot/send?access_token=YOUR_TOKEN" ]; then
        echo -e "${YELLOW}警告: Webhook URL 未配置，跳过发送${NC}"
        return
    fi

    local timestamp=$(date +%s000)
    local body=$(cat <<EOF
{
    "msgtype": "text",
    "text": {
        "content": "$message"
    }
}
EOF
)

    curl -s -X POST "$WEBHOOK_URL" \
        -H "Content-Type: application/json" \
        -d "$body" > /dev/null 2>&1 || true

    echo -e "${GREEN}告警已发送${NC}"
}

# 检查摩擦系数阈值
check_friction_threshold() {
    echo -e "${GREEN}=== 检查摩擦系数 ===${NC}"

    local data_file="$PROJECT_DIR/data/simulated_events.csv"
    if [ ! -f "$data_file" ]; then
        echo -e "${YELLOW}数据文件不存在，跳过检查${NC}"
        return
    fi

    # 运行 Python 分析获取结果
    local result=$(cd "$PROJECT_DIR" && python3 -c "
import sys
sys.path.insert(0, 'src')
from data_adapter import EventDataLoader
from friction_engine import FrictionCalculator

loader = EventDataLoader('$data_file')
events = loader.get_events()
calc = FrictionCalculator(events)
by_dept = calc.get_duration_by_department()

for dept in by_dept:
    if dept['avg_duration'] > $FRICTION_THRESHOLD:
        print(f\"HIGH_FRICTION:{dept['department']}:{dept['avg_duration']:.2f}\")
" 2>/dev/null || echo "")

    if [ -n "$result" ]; then
        echo -e "${RED}发现摩擦系数异常:${NC}"
        echo "$result" | while read line; do
            echo "  - $line"
        done
        send_dingtalk_alert "🔥 不良事件上报摩擦系数告警\n\n$result"
    else
        echo -e "${GREEN}摩擦系数检查正常${NC}"
    fi
}

# 检查近 miss 事件数
check_nearmiss_count() {
    echo -e "${GREEN}=== 检查近 miss 事件 ===${NC}"

    local signals_file="$PROJECT_DIR/src/near_miss_signals.csv"
    local data_file="$PROJECT_DIR/data/simulated_events.csv"
    if [ ! -f "$data_file" ] || [ ! -f "$signals_file" ]; then
        echo -e "${YELLOW}数据文件不存在，跳过检查${NC}"
        return
    fi

    # 运行 Python 分析获取结果
    local result=$(cd "$PROJECT_DIR" && python3 -c "
import sys
sys.path.insert(0, 'src')
from data_adapter import EventDataLoader
from near_miss_engine import NearMissDetector

loader = EventDataLoader('$data_file')
events = loader.get_events()
detector = NearMissDetector(events, '$signals_file')
predictions = detector.predict_near_miss()
high_risk = [p for p in predictions if p.get('risk_level') == 'high']
print(f\"NEARMISS_COUNT:{len(high_risk)}\")
" 2>/dev/null || echo "")

    if echo "$result" | grep -q "NEARMISS_COUNT:"; then
        local count=$(echo "$result" | sed 's/.*://')
        if [ "$count" -gt "$NEARMISS_COUNT_THRESHOLD" ]; then
            echo -e "${RED}发现 $count 个高风险近 miss 事件（阈值: $NEARMISS_COUNT_THRESHOLD）${NC}"
            send_dingtalk_alert "⚠️ 近 miss 高风险告警\n\n检测到 $count 个高风险近 miss 事件，请及时关注。"
        else
            echo -e "${GREEN}近 miss 事件数正常: $count${NC}"
        fi
    fi
}

# 主函数
main() {
    echo -e "${GREEN}=== 不良事件上报摩擦系数监控 ===${NC}"
    echo -e "时间: $(date)"
    echo

    parse_yaml_config

    if [ "$ENABLED" != "true" ]; then
        echo -e "${YELLOW}告警功能未启用，跳过监控${NC}"
        exit 0
    fi

    echo -e "阈值配置:"
    echo -e "  摩擦系数阈值: ${FRICTION_THRESHOLD}h"
    echo -e "  中断率阈值: ${INTERRUPTION_RATE_THRESHOLD}"
    echo -e "  近 miss 阈值: ${NEARMISS_COUNT_THRESHOLD}"
    echo

    check_friction_threshold
    echo
    check_nearmiss_count

    echo
    echo -e "${GREEN}=== 监控完成 ===${NC}"
}

main "$@"