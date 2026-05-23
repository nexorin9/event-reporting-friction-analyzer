# 不良事件上报摩擦系数分析器

## 项目概述

量化各科室/班次/事件类型的上报摩擦系数（上报耗时、中断率、修改次数），并用孤立森林检测近 miss 异常信号，帮助护理部找到真实障碍并针对性改进，把上报率从定性讨论变为定量指标。

## 核心模块

- **数据适配层**：CSV 数据读取，支持真实医院数据导入
- **摩擦系数计算引擎**：上报耗时、中断率、修改次数统计分析
- **近 miss 检测引擎**：基于 IsolationForest 的异常信号检测
- **CLI 彩色报告**：TypeScript/Node.js CLI，chalk 彩色输出
- **HTML 可视化看板**：Chart.js 交互式图表

## 技术栈

- **Python**：核心引擎（pandas、numpy、scikit-learn）
- **TypeScript/Node.js**：CLI + Web 可视化

## 目录结构

```
event-reporting-friction-analyzer/
├── cli/                    # TypeScript/Node.js CLI
│   ├── src/
│   │   ├── commands/      # CLI 命令（friction、nearmiss、report）
│   │   ├── types/         # TypeScript 类型定义
│   │   └── server.ts      # 本地 Web 服务
│   └── public/            # 静态资源（HTML 可视化）
├── src/                   # Python 核心引擎
│   ├── data_adapter.py   # 数据适配层
│   ├── friction_engine.py # 摩擦系数计算
│   ├── near_miss_engine.py # 近 miss 检测
│   └── main.py           # CLI 入口
├── data/                  # 数据目录
├── tests/                 # Python 单元测试
└── docs/                  # 项目文档

```

## 快速开始

### Python 环境

```bash
# 安装依赖
pip install -r requirements.txt

# 运行摩擦分析
python src/main.py --input data/simulated_events.csv --report-type friction

# 运行近 miss 检测
python src/main.py --input data/simulated_events.csv --report-type nearmiss
```

### Node.js CLI

```bash
cd cli
npm install

# 摩擦分析
npx ts-node src/index.ts friction --dept 急诊科

# 近 miss 检测
npx ts-node src/index.ts nearmiss --risk-level high

# 综合报告
npx ts-node src/index.ts report --format console

# 启动可视化看板
npx ts-node src/index.ts serve
```

### Docker

```bash
docker build -t friction-analyzer .
docker run friction-analyzer friction --input /data/simulated_events.csv
```

## 功能说明

### 摩擦系数分析

- **上报耗时**：事件发生到上报完成的时间差，按科室/班次/事件类型分层统计
- **中断率**：中断次数/总上报次数
- **修改次数**：分类修改次数分布热力图
- **箱线图**：各维度耗时分布可视化

### 近 miss 检测

- 使用 IsolationForest 从辅助信号（挂号记录、检验危急值、药房退药）中检测近 miss 模式
- 输出事件ID、信号类型、异常评分、风险等级

### 可视化看板

- KPI 卡片：总事件数、平均上报耗时、中断率、近 miss 风险事件数
- 摩擦系数专题页：箱线图、热力图、科室排名
- 近 miss 专题页：散点图、风险地图、事件列表

## 数据格式

### simulated_events.csv

| 字段 | 说明 |
|------|------|
| event_id | 事件ID |
| patient_id | 患者ID（脱敏） |
| department | 科室 |
| shift | 班次（白班/夜班） |
| event_type | 事件类型 |
| occurred_at | 发生时间 |
| reported_at | 上报时间 |
| category | 事件类别 |
| modified_count | 修改次数 |
| reopened | 是否重新打开 |

## 改进建议

基于摩擦系数和近 miss 分析结果，自动生成科室优先级排序和改进措施建议。

### PDF 报告导出

使用 `--pdf` 选项可将综合报告导出为 PDF 文件：

```bash
# 导出 PDF 报告
npx ts-node src/index.ts report --pdf ./report.pdf

# 指定科室并导出 PDF
npx ts-node src/index.ts report --dept 急诊科 --pdf ./急诊科报告.pdf

# 同时指定输出格式和 PDF
npx ts-node src/index.ts report --format console --pdf ./综合报告.pdf
```

PDF 报告包含：执行摘要、摩擦系数分析、近 miss 分析、改进建议等完整内容。

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |