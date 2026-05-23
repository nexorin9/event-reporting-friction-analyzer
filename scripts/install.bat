@echo off
REM 不良事件上报摩擦系数分析器 - Windows 一键安装脚本
REM 用法: install.bat [--python-env venv] [--node-dir .\cli]

setlocal enabledelayedexpansion

set "PYTHON_ENV=venv"
set "NODE_DIR=.\cli"
set "SKIP_PYTHON=false"
set "SKIP_NODE=false"

set "PROJECT_ROOT=%~dp0.."

echo ==========================================
echo   不良事件上报摩擦系数分析器 - 安装程序
echo ==========================================
echo.

:parse_args
if "%~1"=="" goto :validate_args
if /i "%~1"=="--python-env" (
    set "PYTHON_ENV=%~2"
    shift
    shift
    goto :parse_args
)
if /i "%~1"=="--node-dir" (
    set "NODE_DIR=%~2"
    shift
    shift
    goto :parse_args
)
if /i "%~1"=="--skip-python" (
    set "SKIP_PYTHON=true"
    shift
    goto :parse_args
)
if /i "%~1"=="--skip-node" (
    set "SKIP_NODE=true"
    shift
    goto :parse_args
)
if /i "%~1"=="--help" goto :show_help
shift
goto :parse_args

:show_help
echo 不良事件上报摩擦系数分析器 - 一键安装脚本
echo.
echo 用法: %0 [选项]
echo.
echo 选项:
echo   --python-env    Python 虚拟环境目录^(默认: venv^)
echo   --node-dir      Node.js 项目目录^(默认: .\\cli^)
echo   --skip-python   跳过 Python 环境安装
echo   --skip-node     跳过 Node.js 环境安装
echo   --help          显示帮助信息
echo.
echo 示例:
echo   %0                          # 默认安装
echo   %0 --python-env .venv       # 自定义 Python 虚拟环境
echo   %0 --skip-node              # 仅安装 Python
exit /b 0

:validate_args
if "%SKIP_PYTHON%"=="true" (
    echo [WARNING] 跳过 Python 环境安装
    goto :node_install
)

REM ============ Python 环境安装 ============
echo [INFO] 开始安装 Python 环境...

REM 检查 Python
where python >nul 2>&1
if errorlevel 1 (
    where python3 >nul 2>&1
    if errorlevel 1 (
        echo [ERROR] 未找到 Python，请先安装 Python 3.8+
        exit /b 1
    ) else (
        set "PYTHON_CMD=python3"
    )
) else (
    set "PYTHON_CMD=python"
)

echo [INFO] 使用 Python: %PYTHON_CMD%

REM 检查 pip
%PYTHON_CMD% -m pip --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] pip 不可用，请升级 Python
    exit /b 1
)

REM 创建虚拟环境
echo [INFO] 创建 Python 虚拟环境: %PYTHON_ENV%
if exist "%PYTHON_ENV%" (
    echo [INFO] 虚拟环境已存在，跳过创建
) else (
    %PYTHON_CMD% -m venv "%PYTHON_ENV%"
)

REM 激活虚拟环境并安装依赖
echo [INFO] 激活虚拟环境并安装依赖...
call "%PYTHON_ENV%\Scripts\activate.bat"

REM 升级 pip
echo [INFO] 升级 pip...
python -m pip install --upgrade pip

REM 安装依赖
echo [INFO] 安装 Python 依赖...
pip install -r "%PROJECT_ROOT%\requirements.txt"

if errorlevel 1 (
    echo [WARNING] 部分依赖安装失败，但继续安装
)

echo [SUCCESS] Python 环境安装完成！

:node_install
if "%SKIP_NODE%"=="true" (
    echo [WARNING] 跳过 Node.js 环境安装
    goto :verify_installation
)

REM ============ Node.js 环境安装 ============
echo [INFO] 开始安装 Node.js 环境...

where node >nul 2>&1
if errorlevel 1 (
    echo [ERROR] 未找到 Node.js，请先安装 Node.js 16+
    exit /b 1
)

echo [INFO] Node.js 版本:
node --version
echo [INFO] npm 版本:
npm --version

REM 进入 CLI 目录
cd /d "%PROJECT_ROOT%\%NODE_DIR%"

echo [INFO] 安装 Node.js 依赖...
call npm install

if errorlevel 1 (
    echo [ERROR] npm install 失败
    exit /b 1
)

echo [INFO] 编译 TypeScript...
call npm run build

if errorlevel 1 (
    echo [WARNING] TypeScript 编译失败，但继续安装
)

echo [SUCCESS] Node.js 环境安装完成！

:verify_installation
echo.
echo [INFO] 验证安装...
echo.

if "%SKIP_PYTHON%"=="false" (
    call "%PYTHON_ENV%\Scripts\activate.bat"
    python --version
    echo [INFO] Python 环境 OK
)

if "%SKIP_NODE%"=="false" (
    cd /d "%PROJECT_ROOT%\%NODE_DIR%"
    node --version
    echo [INFO] Node.js 环境 OK
)

echo.
echo ==========================================
echo [SUCCESS] 安装完成！
echo ==========================================
echo.
echo 下一步:
echo   1. Python 分析: call "%PYTHON_ENV%\Scripts\activate.bat" ^&^& python src\main.py --help
echo   2. Node.js CLI: cd "%NODE_DIR%" ^&^& npm run build ^&^& node dist\index.js --help
echo   3. 可视化看板: cd "%NODE_DIR%" ^&^& npm run serve
echo.

endlocal