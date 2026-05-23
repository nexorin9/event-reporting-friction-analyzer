# 批量分析脚本

本目录包含用于批量运行不良事件上报摩擦系数分析的脚本。

## 脚本说明

### batch_analysis.sh（Linux/macOS）

bash 脚本，用于在 Linux 和 macOS 上批量运行分析。

### batch_analysis.bat（Windows）

Windows 批处理脚本，用于在 Windows 上批量运行分析。

## 使用方法

### Linux/macOS

```bash
# 给脚本添加执行权限
chmod +x batch_analysis.sh

# 基本用法
./batch_analysis.sh --start-date 2024-01-01 --end-date 2024-01-31

# 指定科室
./batch_analysis.sh --depts "急诊科,内科,外科" --start-date 2024-01-01 --end-date 2024-01-31 --output ./reports

# 指定报告类型
./batch_analysis.sh --depts "急诊科" --start-date 2024-01-01 --end-date 2024-01-31 --type friction --format json
```

### Windows

```bat
REM 基本用法
batch_analysis.bat --start-date 2024-01-01 --end-date 2024-01-31

REM 指定科室
batch_analysis.bat --depts "急诊科,内科,外科" --start-date 2024-01-01 --end-date 2024-01-31 --output .\reports

REM 指定报告类型
batch_analysis.bat --depts "急诊科" --start-date 2024-01-01 --end-date 2024-01-31 --type friction --format json
```

## 参数说明

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--depts` | 科室列表（逗号分隔），设为"全部"分析所有科室 | 全部 |
| `--start-date` | 开始日期（YYYY-MM-DD） | 必需 |
| `--end-date` | 结束日期（YYYY-MM-DD） | 必需 |
| `--output` | 输出目录 | ./reports |
| `--type` | 报告类型：all, friction, nearmiss, recommendations | all |
| `--format` | 输出格式：json, csv, console | json |

## 输出文件

脚本会在输出目录中创建 `batch_<timestamp>` 子目录，包含：

- `friction_<科室>.json` - 摩擦系数分析结果
- `nearmiss_<科室>.json` - 近 miss 检测结果
- `summary_<科室>.json` - 综合报告
- `index.html` - HTML 可视化报告入口

## 定时任务配置

### Linux/macOS (crontab)

```bash
# 每天早上 8 点运行分析
0 8 * * * /path/to/event-reporting-friction-analyzer/scripts/batch_analysis.sh --depts "全部" --start-date $(date -d "yesterday" +%Y-%m-%d) --end-date $(date -d "yesterday" +%Y-%m-%d) --output /path/to/reports

# 每周一早上 8 点运行周报
0 8 * * 1 /path/to/event-reporting-friction-analyzer/scripts/batch_analysis.sh --depts "全部" --start-date $(date -d "last monday" +%Y-%m-%d) --end-date $(date -d "sunday" +%Y-%m-%d) --output /path/to/reports
```

### Windows (Task Scheduler)

1. 打开"任务计划程序"
2. 创建基本任务
3. 设置触发器（如每天 8:00）
4. 操作选择"启动程序"
5. 程序/脚本：`cmd /c batch_analysis.bat`
6. 起始位置：脚本所在目录
7. 添加参数：`--depts "全部" --start-date %date:~0,4%-%date:~5,2%-%date:~8,2% --end-date %date:~0,4%-%date:~5,2%-%date:~8,2% --output .\reports`

## 示例

### 分析特定科室

```bash
./batch_analysis.sh --depts "急诊科,内科" --start-date 2024-01-01 --end-date 2024-01-31
```

### 分析全部科室

```bash
./batch_analysis.sh --depts "全部" --start-date 2024-01-01 --end-date 2024-01-31
```

### 自定义输出目录

```bash
./batch_analysis.sh --depts "急诊科" --start-date 2024-01-01 --end-date 2024-01-31 --output /var/reports
```

## 依赖

- Python 3.8+
- Node.js 16+（用于 CLI）
- Bash 4+（Linux/macOS）

## 注意事项

1. 确保数据文件 `data/simulated_events.csv` 存在，否则脚本会使用模拟数据
2. 确保 Python 和 Node.js 路径正确（脚本会自动检测）
3. 确保输出目录有写权限