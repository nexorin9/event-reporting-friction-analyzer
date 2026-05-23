# 部署指南

## 环境要求

- **Python**: 3.8+
- **Node.js**: 18+ (CLI 和 Web 服务)
- **内存**: 最少 4GB（处理大数据时）
- **磁盘**: 最少 500MB

## 部署方式

### 方式一：本地部署

#### 1. Python 环境

```bash
# 创建虚拟环境
python -m venv .venv

# 激活虚拟环境
# Linux/macOS:
source .venv/bin/activate
# Windows:
.venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt
```

#### 2. Node.js CLI

```bash
cd cli
npm install
```

#### 3. 运行

```bash
# Python CLI
python src/main.py --input data/simulated_events.csv --report-type friction

# Node.js CLI
npx ts-node src/index.ts friction --dept 急诊科

# 启动 Web 可视化看板
npx ts-node src/index.ts serve
```

---

### 方式二：Docker 部署

#### 1. 构建镜像

```bash
docker build -t friction-analyzer .
```

#### 2. 运行容器

```bash
# 交互式运行
docker run -it friction-analyzer bash

# 运行分析
docker run -v $(pwd)/data:/data friction-analyzer friction --input /data/simulated_events.csv
```

#### 3. docker-compose

```bash
docker-compose up -d
```

访问 `http://localhost:3000` 查看可视化看板。

---

### 方式三：批量部署脚本

#### Linux/macOS

```bash
chmod +x scripts/install.sh
./scripts/install.sh
```

#### Windows

```cmd
scripts\install.bat
```

---

## 配置

### config.yaml

在 `cli/` 目录创建 `config.yaml`:

```yaml
python:
  path: "python"  # Python 可执行文件路径
  timeout: 30      # 超时时间（秒）

server:
  host: "0.0.0.0"
  port: 3000

thresholds:
  friction_high: 24      # 高摩擦耗时阈值（小时）
  interruption_high: 0.3  # 高中断率阈值

departments:
  - 急诊科
  - 内科
  - 外科
  - 妇产科
  - 儿科

shifts:
  - 白班
  - 夜班
```

---

## 定时任务

### crontab (Linux/macOS)

```bash
# 每天早上 8 点运行分析
0 8 * * * cd /path/to/event-reporting-friction-analyzer && python src/main.py --input data/simulated_events.csv --output reports/$(date +\%Y\%m\%d).json

# 每周一生成报告
0 9 * * 1 npx ts-node cli/src/index.ts report --format json --output reports/weekly.json
```

### Windows Task Scheduler

```cmd
# 创建每日任务
schtasks /create /tn "FrictionAnalyzer Daily" /tr "python src\main.py --input data\simulated_events.csv" /sc daily /st 08:00

# 创建每周任务
schtasks /create /tn "FrictionAnalyzer Weekly" /tr "npx ts-node cli\src\index.ts report --format json" /sc weekly /d MON /st 09:00
```

---

## 监控告警

### 监控脚本

```bash
chmod +x scripts/monitor.sh
./scripts/monitor.sh
```

### 配置告警阈值

编辑 `scripts/alert_config.yaml`:

```yaml
thresholds:
  friction_duration: 24    # 上报耗时超过 24 小时告警
  interruption_rate: 0.3  # 中断率超过 30% 告警

webhook:
  url: "https://your-webhook.com/alert"  # 钉钉/飞书 Webhook
  method: "POST"
```

---

## 性能优化

### 大数据处理

- 启用缓存：`python src/main.py --input large.csv --cache`
- 使用缓存加载：`python src/main.py --load-cached`

### 并行处理

使用批量脚本并行处理多个科室：

```bash
./scripts/batch_analysis.sh --departments "急诊科,内科,外科" --output reports/
```

---

## 故障排查

### Python 引擎无法启动

```bash
# 检查 Python 环境
python --version

# 检查依赖
pip list | grep pandas
```

### Node.js 调用 Python 失败

```bash
# 检查 Python 路径
npx ts-node -e "console.log(require('./src/python_runner').get_python_path())"

# 使用手动路径
PYTHON_PATH=/usr/bin/python npx ts-node src/index.ts friction
```

### Web 服务无法访问

```bash
# 检查端口占用
lsof -i :3000

# 使用备用端口
npx ts-node src/index.ts serve --port 8080
```

---

## 目录权限

```bash
# 确保日志目录可写
mkdir -p logs
chmod 755 logs

# 确保数据目录可读
chmod 755 data
```