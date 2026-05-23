#!/bin/bash
# 不良事件上报摩擦系数分析器 - 一键安装脚本
# 用法: ./install.sh [--python-env venv] [--node-dir ./cli]

set -e

# 默认值
PYTHON_ENV="${PYTHON_ENV:-venv}"
NODE_DIR="${NODE_DIR:-./cli}"
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log_info() { echo -e "${BLUE}[INFO]${NC} $1"; }
log_success() { echo -e "${GREEN}[SUCCESS]${NC} $1"; }
log_warning() { echo -e "${YELLOW}[WARNING]${NC} $1"; }
log_error() { echo -e "${RED}[ERROR]${NC} $1"; }

show_help() {
    cat << EOF
不良事件上报摩擦系数分析器 - 一键安装脚本

用法: $0 [选项]

选项:
  --python-env    Python 虚拟环境目录（默认: venv）
  --node-dir      Node.js 项目目录（默认: ./cli）
  --skip-python   跳过 Python 环境安装
  --skip-node     跳过 Node.js 环境安装
  --help          显示帮助信息

示例:
  $0                          # 默认安装
  $0 --python-env .venv       # 自定义 Python 虚拟环境
  $0 --skip-node              # 仅安装 Python
EOF
}

# 解析参数
SKIP_PYTHON=false
SKIP_NODE=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --python-env)
            PYTHON_ENV="$2"
            shift 2
            ;;
        --node-dir)
            NODE_DIR="$2"
            shift 2
            ;;
        --skip-python)
            SKIP_PYTHON=true
            shift
            ;;
        --skip-node)
            SKIP_NODE=true
            shift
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

echo "=========================================="
echo "  不良事件上报摩擦系数分析器 - 安装程序"
echo "=========================================="
echo ""

# ============ Python 环境安装 ============
if [[ "$SKIP_PYTHON" != "true" ]]; then
    log_info "开始安装 Python 环境..."

    # 检查 Python
    PYTHON_CMD=""
    if command -v python3 &> /dev/null; then
        PYTHON_CMD="python3"
    elif command -v python &> /dev/null; then
        PYTHON_CMD="python"
    else
        log_error "未找到 Python，请先安装 Python 3.8+"
        exit 1
    fi

    log_info "使用 Python: $PYTHON_CMD"

    # 创建虚拟环境
    log_info "创建 Python 虚拟环境: $PYTHON_ENV"
    $PYTHON_CMD -m venv "$PYTHON_ENV"

    # 激活虚拟环境
    source "$PYTHON_ENV/bin/activate"

    # 升级 pip
    log_info "升级 pip..."
    pip install --upgrade pip

    # 安装依赖
    log_info "安装 Python 依赖..."
    pip install -r "$PROJECT_ROOT/requirements.txt"

    log_success "Python 环境安装完成！"
else
    log_warning "跳过 Python 环境安装"
fi

# ============ Node.js 环境安装 ============
if [[ "$SKIP_NODE" != "true" ]]; then
    log_info "开始安装 Node.js 环境..."

    # 检查 Node.js
    if ! command -v node &> /dev/null; then
        log_error "未找到 Node.js，请先安装 Node.js 16+"
        exit 1
    fi

    log_info "Node.js 版本: $(node --version)"
    log_info "npm 版本: $(npm --version)"

    # 检查 npm 版本
    NPM_VERSION=$(npm --version)
    if [[ $(echo "$NPM_VERSION" | cut -d. -f1) -lt 7 ]]; then
        log_warning "建议使用 npm 7+ 以获得更好的体验"
    fi

    # 进入 CLI 目录
    cd "$PROJECT_ROOT/$NODE_DIR"

    log_info "安装 Node.js 依赖..."
    npm install

    # 编译 TypeScript
    log_info "编译 TypeScript..."
    npm run build

    log_success "Node.js 环境安装完成！"
else
    log_warning "跳过 Node.js 环境安装"
fi

# ============ 别名配置 ============
log_info "配置 CLI 别名..."

# 检测 shell 配置文件
SHELL_RC="$HOME/.bashrc"
if [[ "$OSTYPE" == "darwin"* ]]; then
    SHELL_RC="$HOME/.bash_profile"
fi

# 添加别名
ALIAS_LINE="# friction-analyzer CLI alias
alias friction-analyzer='cd $PROJECT_ROOT/cli && node dist/index.js'"

if [[ -f "$SHELL_RC" ]]; then
    if ! grep -q "friction-analyzer" "$SHELL_RC" 2>/dev/null; then
        echo "" >> "$SHELL_RC"
        echo "$ALIAS_LINE" >> "$SHELL_RC"
        log_success "已添加别名到 $SHELL_RC"
        log_info "请运行 'source $SHELL_RC' 或重新登录终端以启用别名"
    else
        log_info "别名已存在，跳过"
    fi
else
    log_warning "未找到 shell 配置文件，跳过别名配置"
fi

# ============ 验证安装 ============
echo ""
log_info "验证安装..."

if [[ "$SKIP_PYTHON" != "true" ]]; then
    source "$PYTHON_ENV/bin/activate"
    python --version
    python -c "import pandas, numpy, sklearn; print('Python 依赖 OK')" 2>/dev/null || log_warning "Python 依赖验证失败"
fi

if [[ "$SKIP_NODE" != "true" ]]; then
    cd "$PROJECT_ROOT/$NODE_DIR"
    node --version
    npm --version
fi

echo ""
echo "=========================================="
log_success "安装完成！"
echo "=========================================="
echo ""
echo "下一步:"
echo "  1. Python 分析: source $PYTHON_ENV/bin/activate && python src/main.py --help"
echo "  2. Node.js CLI: cd $NODE_DIR && npm run build && node dist/index.js --help"
echo "  3. 可视化看板: cd $NODE_DIR && npm run serve"
echo ""
echo "快捷命令（需 source ~/.bashrc 或重新登录）:"
echo "  friction-analyzer friction --help"
echo ""