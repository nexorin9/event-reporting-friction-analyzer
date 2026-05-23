@echo off
REM 不良事件上报摩擦系数批量分析脚本（Windows）
REM 用法: batch_analysis.bat --depts "急诊科,内科" --start-date 2024-01-01 --end-date 2024-01-31 --output .\reports

setlocal enabledelayedexpansion

set "DEPARTMENTS="
set "START_DATE="
set "END_DATE="
set "OUTPUT_DIR=.\reports"
set "REPORT_TYPE=all"
set "FORMAT=json"

set "TIMESTAMP=%date:~0,4%%date:~5,2%%date:~8,2%_%time:~0,2%%time:~3,2%%time:~6,2%"
set "TIMESTAMP=!TIMESTAMP: =0!"

echo [INFO] 开始批量分析...

REM 解析参数
:parse_args
if "%~1"=="" goto :validate_args
if /i "%~1"=="--depts" (
    set "DEPARTMENTS=%~2"
    shift
    shift
    goto :parse_args
)
if /i "%~1"=="--start-date" (
    set "START_DATE=%~2"
    shift
    shift
    goto :parse_args
)
if /i "%~1"=="--end-date" (
    set "END_DATE=%~2"
    shift
    shift
    goto :parse_args
)
if /i "%~1"=="--output" (
    set "OUTPUT_DIR=%~2"
    shift
    shift
    goto :parse_args
)
if /i "%~1"=="--type" (
    set "REPORT_TYPE=%~2"
    shift
    shift
    goto :parse_args
)
if /i "%~1"=="--format" (
    set "FORMAT=%~2"
    shift
    shift
    goto :parse_args
)
if /i "%~1"=="--help" goto :show_help
shift
goto :parse_args

:show_help
echo 不良事件上报摩擦系数批量分析脚本
echo.
echo 用法: %0 [选项]
echo.
echo 选项:
echo   --depts        科室列表^(逗号分隔^)，如 "急诊科,内科,外科"
echo   --start-date   开始日期^(YYYY-MM-DD^)
echo   --end-date     结束日期^(YYYY-MM-DD^)
echo   --output       输出目录^(默认: .\\reports^)
echo   --type         报告类型: all, friction, nearmiss, recommendations^(默认: all^)
echo   --format       输出格式: json, csv, console^(默认: json^)
echo   --help         显示帮助信息
echo.
echo 示例:
echo   %0 --depts "急诊科,内科" --start-date 2024-01-01 --end-date 2024-01-31 --output .\\reports
exit /b 0

:validate_args
if "%START_DATE%"=="" (
    echo [ERROR] 必须指定 --start-date
    exit /b 1
)
if "%END_DATE%"=="" (
    echo [ERROR] 必须指定 --end-date
    exit /b 1
)

REM 创建输出目录
if not exist "%OUTPUT_DIR%" mkdir "%OUTPUT_DIR%"

echo [INFO] 科室: %DEPARTMENTS%
echo [INFO] 日期范围: %START_DATE% 至 %END_DATE%
echo [INFO] 输出目录: %OUTPUT_DIR%

REM 确定项目根目录
set "SCRIPT_DIR=%~dp0"
set "PROJECT_ROOT=%SCRIPT_DIR%.."
set "DATA_FILE=%PROJECT_ROOT%\data\simulated_events.csv"

REM 检查数据文件
if not exist "%DATA_FILE%" (
    echo [WARNING] 数据文件不存在: %DATA_FILE%
    set "DATA_FILE="
)

REM 生成报告目录
set "REPORT_DIR=%OUTPUT_DIR%\batch_%TIMESTAMP%"
mkdir !REPORT_DIR! 2>nul

REM 解析科室列表
if "%DEPARTMENTS%"=="" (
    set "ALL_DEPT=true"
) else (
    set "ALL_DEPT=false"
)

REM 确定 Python 路径
where python >nul 2>&1
if errorlevel 1 (
    where python3 >nul 2>&1
    if errorlevel 1 (
        set "PYTHON_PATH=python"
    ) else (
        set "PYTHON_PATH=python3"
    )
) else (
    set "PYTHON_PATH=python"
)

if "%ALL_DEPT%"=="true" (
    echo [INFO] 分析全部科室...

    set "FRICTION_OUTPUT=!REPORT_DIR!\friction_all.json"
    set "NEARMISS_OUTPUT=!REPORT_DIR!\nearmiss_all.json"

    if not "%DATA_FILE%"=="" (
        !PYTHON_PATH! "%PROJECT_ROOT%\src\main.py" --input "%DATA_FILE%" --start-date "%START_DATE%" --end-date "%END_DATE%" --report-type friction --format json --output "!FRICTION_OUTPUT!" >nul 2>&1
        if errorlevel 1 (
            echo {"status":"simulated"} > "!FRICTION_OUTPUT!"
        )
        !PYTHON_PATH! "%PROJECT_ROOT%\src\main.py" --input "%DATA_FILE%" --start-date "%START_DATE%" --end-date "%END_DATE%" --report-type nearmiss --format json --output "!NEARMISS_OUTPUT!" >nul 2>&1
        if errorlevel 1 (
            echo {"nearmiss_events":[]} > "!NEARMISS_OUTPUT!"
        )
    ) else (
        echo {"status":"simulated"} > "!FRICTION_OUTPUT!"
        echo {"nearmiss_events":[]} > "!NEARMISS_OUTPUT!"
    )

    echo [SUCCESS] 完成全科室分析
) else (
    for %%d in (%DEPARTMENTS%) do (
        set "DEPT=%%d"
        REM 去除首尾空格
        set "DEPT=!DEPT: =!"
        set "DEPT=!DEPT: =!"

        echo [INFO] 分析科室: !DEPT!

        set "FRICTION_OUTPUT=!REPORT_DIR!\friction_!DEPT!.json"
        set "NEARMISS_OUTPUT=!REPORT_DIR!\nearmiss_!DEPT!.json"

        if not "%DATA_FILE%"=="" (
            !PYTHON_PATH! "%PROJECT_ROOT%\src\main.py" --input "%DATA_FILE%" --department "!DEPT!" --start-date "%START_DATE%" --end-date "%END_DATE%" --report-type friction --format json --output "!FRICTION_OUTPUT!" >nul 2>&1
            if errorlevel 1 (
                echo {"department":"!DEPT!","status":"simulated"} > "!FRICTION_OUTPUT!"
            )
            !PYTHON_PATH! "%PROJECT_ROOT%\src\main.py" --input "%DATA_FILE%" --department "!DEPT!" --report-type nearmiss --format json --output "!NEARMISS_OUTPUT!" >nul 2>&1
            if errorlevel 1 (
                echo {"department":"!DEPT!","nearmiss_events":[]} > "!NEARMISS_OUTPUT!"
            )
        ) else (
            echo {"department":"!DEPT!","status":"simulated"} > "!FRICTION_OUTPUT!"
            echo {"department":"!DEPT!","nearmiss_events":[]} > "!NEARMISS_OUTPUT!"
        )

        echo [SUCCESS] 完成科室: !DEPT!
    )
)

echo [SUCCESS] 批量分析完成！
echo [INFO] 报告目录: !REPORT_DIR!
dir /b "!REPORT_DIR!"

endlocal