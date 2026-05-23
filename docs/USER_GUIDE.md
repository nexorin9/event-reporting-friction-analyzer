# 用户使用手册

## 产品简介

不良事件上报摩擦系数分析器 用于量化分析医院不良事件上报过程中的摩擦阻力，帮助护理部识别上报障碍并针对性改进。

**核心功能**：
- 分析各科室/班次/事件类型的上报耗时
- 检测中断率和修改次数异常
- 用孤立森林算法识别近 miss 高风险事件
- 自动生成改进建议

---

## 快速开始

### 1. Python CLI

```bash
# 摩擦分析
python src/main.py --input data/simulated_events.csv --report-type friction

# 近 miss 检测
python src/main.py --input data/simulated_events.csv --report-type nearmiss

# 综合报告
python src/main.py --input data/simulated_events.csv --report-type all --output report.json
```

### 2. Node.js CLI

```bash
cd cli
npm install

# 摩擦分析（科室排名）
npx ts-node src/index.ts friction

# 按科室筛选
npx ts-node src/index.ts friction --dept 急诊科 --top 5

# 近 miss 检测
npx ts-node src/index.ts nearmiss --risk-level high

# 综合报告
npx ts-node src/index.ts report --format console

# 导出 PDF
npx ts-node src/index.ts report --pdf ./report.pdf

# 交互式模式
npx ts-node src/index.ts interactive
```

### 3. Web 可视化看板

```bash
npx ts-node src/index.ts serve
```

然后访问 `http://localhost:3000`

---

## 命令详解

### friction（摩擦分析）

```bash
npx ts-node src/index.ts friction [选项]
```

**选项**：
- `--dept <科室名>`：按科室筛选
- `--shift <班次>`：按班次筛选（白班/夜班）
- `--type <事件类型>`：按事件类型筛选
- `--top <数量>`：显示前 N 条
- `--export <文件>`：导出 CSV

**示例**：
```bash
# 显示急诊科摩擦系数
npx ts-node src/index.ts friction --dept 急诊科

# 显示上报耗时最长的 5 个科室
npx ts-node src/index.ts friction --top 5

# 导出 CSV
npx ts-node src/index.ts friction --export friction.csv
```

### nearmiss（近 miss 检测）

```bash
npx ts-node src/index.ts nearmiss [选项]
```

**选项**：
- `--dept <科室名>`：按科室筛选
- `--risk-level <级别>`：按风险等级筛选（high/medium/low）
- `--top <数量>`：显示前 N 条

**示例**：
```bash
# 显示高风险近 miss 事件
npx ts-node src/index.ts nearmiss --risk-level high

# 显示急诊科近 miss
npx ts-node src/index.ts nearmiss --dept 急诊科 --top 10
```

### report（综合报告）

```bash
npx ts-node src/index.ts report [选项]
```

**选项**：
- `--dept <科室名>`：按科室筛选
- `--output <文件>`：输出文件路径
- `--format <格式>`：输出格式（console/json）
- `--pdf <文件>`：导出 PDF

**示例**：
```bash
# 控制台输出
npx ts-node src/index.ts report

# JSON 导出
npx ts-node src/index.ts report --format json --output report.json

# PDF 导出
npx ts-node src/index.ts report --pdf report.pdf
```

### serve（Web 服务）

```bash
npx ts-node src/index.ts serve [选项]
```

**选项**：
- `--port <端口>`：监听端口（默认 3000）
- `--host <地址>`：监听地址（默认 0.0.0.0）

**示例**：
```bash
# 默认端口
npx ts-node src/index.ts serve

# 自定义端口
npx ts-node src/index.ts serve --port 8080
```

---

## Web 看板使用

### 首页（综合看板）

- **KPI 卡片**：总事件数、平均上报耗时、中断率、近 miss 风险事件数
- **快速筛选器**：科室、班次、时间范围
- **导航**：综合报告、摩擦分析、近 miss

### 摩擦分析页

- **箱线图**：各科室上报耗时分布
- **柱状图**：科室中断率排名
- **热力图**：科室 × 事件类型 修改次数
- **趋势图**：近 30 天摩擦系数变化

### 近 miss 页

- **气泡图**：异常评分分布
- **风险地图**：科室 × 信号类型 热力图
- **事件列表**：可排序、可筛选

### API 文档页

- 端点说明
- 请求/响应格式
- cURL 示例

---

## 数据格式

### CSV 输入文件

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| event_id | string | 是 | 事件唯一标识 |
| patient_id | string | 否 | 患者ID（脱敏） |
| department | string | 是 | 科室名称 |
| shift | string | 是 | 班次（白班/夜班） |
| event_type | string | 是 | 事件类型 |
| occurred_at | datetime | 是 | 事件发生时间 |
| reported_at | datetime | 是 | 事件上报时间 |
| category | string | 否 | 事件类别 |
| modified_count | integer | 否 | 修改次数 |
| reopened | boolean | 否 | 是否重新打开 |

---

## 配置

### config.yaml

在 `cli/` 目录创建 `config.yaml`:

```yaml
python:
  path: "python"
  timeout: 30

server:
  host: "0.0.0.0"
  port: 3000

thresholds:
  friction_high: 24
  interruption_high: 0.3
```

---

## 常见问题

### Q: 如何导入真实医院数据？

使用数据导入工具：

```bash
python src/import_tool.py --input your_data.csv --mapping data/column_mapping.yaml
```

### Q: 如何只分析特定科室？

```bash
npx ts-node src/index.ts friction --dept 急诊科
```

### Q: PDF 导出失败怎么办？

确保已安装 puppeteer：

```bash
npm install puppeteer
```

### Q: 如何查看详细日志？

```bash
npx ts-node src/index.ts friction --dept 急诊科 --verbose
```

---

## 术语解释

| 术语 | 说明 |
|------|------|
| 上报耗时 | 事件发生到上报完成的时间差 |
| 中断率 | 中断次数 / 总上报次数 |
| 近 miss | 险些发生但未发生的不良事件 |
| 摩擦系数 | 综合反映上报难度的指标（耗时、中断、修改） |
| 孤立森林 | 一种异常检测算法 |