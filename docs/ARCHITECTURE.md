# 系统架构说明

## 整体架构

event-reporting-friction-analyzer 是一个混合技术栈项目，采用 Python 核心引擎 + TypeScript/Node.js CLI 的双层架构。

```
┌─────────────────────────────────────────────────────────────┐
│                    TypeScript/Node.js CLI                   │
│  ┌─────────┐  ┌──────────┐  ┌───────┐  ┌────────┐          │
│  │ friction│  │ nearmiss │  │ report│  │ serve  │          │
│  └────┬────┘  └────┬─────┘  └───┬───┘  └───┬────┘          │
│       └─────────────┴────────────┴─────────┘                │
│                         │                                   │
│              ┌──────────┴──────────┐                       │
│              │   python_runner.ts   │                       │
│              │  (子进程调用引擎)    │                       │
│              └──────────┬──────────┘                       │
└─────────────────────────┼─────────────────────────────────┘
                          │ child_process
┌─────────────────────────┼─────────────────────────────────┐
│                   Python 核心引擎                          │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐          │
│  │data_adapter│  │friction_   │  │near_miss_  │          │
│  │            │  │engine      │  │engine      │          │
│  └─────┬──────┘  └─────┬──────┘  └─────┬──────┘          │
│        │               │               │                    │
│        └───────────────┼───────────────┘                   │
│                        │                                   │
│              ┌────────┴────────┐                          │
│              │   main.py (CLI)  │                          │
│              └─────────────────┘                          │
└─────────────────────────────────────────────────────────────┘
```

## 模块关系

### 数据流

1. **数据输入**：CSV 文件（`data/simulated_events.csv`）或真实医院数据
2. **数据适配层**（`data_adapter.py`）：读取、缓存、验证
3. **分析引擎**：
   - `friction_engine.py`：计算摩擦系数
   - `near_miss_engine.py`：检测近 miss
   - `recommendation_engine.py`：生成改进建议
4. **输出层**：
   - Python CLI（JSON 输出）
   - Node.js CLI（彩色控制台输出）
   - Web 可视化看板（HTML + Chart.js）

### 核心模块

| 模块 | 路径 | 职责 |
|------|------|------|
| 数据适配层 | `src/data_adapter.py` | CSV 读取、数据缓存、格式验证 |
| 摩擦引擎 | `src/friction_engine.py` | 上报耗时、中断率、修改次数统计 |
| 近 miss 引擎 | `src/near_miss_engine.py` | 孤立森林异常检测 |
| 建议生成器 | `src/recommendation_engine.py` | 基于规则的建议生成 |
| 数据导入 | `src/import_tool.py` | 字段映射、数据脱敏 |
| 数据验证 | `src/validators.py` | 输入数据质量检查 |
| 数据脱敏 | `src/data_anonymizer.py` | 患者ID、科室名称脱敏 |
| 主入口 | `src/main.py` | Python CLI 入口 |

### CLI 模块

| 模块 | 路径 | 职责 |
|------|------|------|
| 主入口 | `cli/src/index.ts` | Commander 命令解析 |
| Python 调用 | `cli/src/python_runner.ts` | 子进程管理 |
| 摩擦命令 | `cli/src/commands/friction.ts` | 摩擦分析命令 |
| 近 miss 命令 | `cli/src/commands/nearmiss.ts` | 近 miss 检测命令 |
| 报告命令 | `cli/src/commands/report.ts` | 综合报告命令 |
| Web 服务 | `cli/src/server.ts` | Express HTTP 服务 |
| 配置管理 | `cli/src/config.ts` | config.yaml 加载 |
| 类型定义 | `cli/src/types/index.ts` | TypeScript 接口 |
| 国际化 | `cli/src/i18n.ts` | 中文提示文本 |
| 日志 | `cli/src/logger.ts` | 日志配置 |

## 数据存储

- **模拟数据**：`data/simulated_events.csv`（210 条记录）
- **辅助信号**：`src/near_miss_signals.csv`（20 条记录）
- **历史数据**：`data/history/friction_history.csv`
- **字段映射**：`data/column_mapping.yaml`
- **脱敏示例**：`data/sample_anonymized.csv`

## 部署模式

1. **本地 Python**：直接运行 `python src/main.py`
2. **Node.js CLI**：通过 `npx ts-node src/index.ts` 调用 Python 引擎
3. **Docker**：混合镜像，包含 Python + Node.js 环境
4. **Web 服务**：`npx ts-node src/index.ts serve`（端口 3000）

## 扩展性

- **新增分析维度**：在 `friction_engine.py` 中添加新方法
- **新命令**：在 `cli/src/commands/` 添加新 .ts 文件
- **新可视化页面**：在 `cli/public/` 添加新 .html
- **多语言**：在 `cli/src/i18n/` 添加新语言文件