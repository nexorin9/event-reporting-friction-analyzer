# 版本更新记录

## v1.0.0 (2026-05-23)

### 新增功能

- **核心分析引擎**
  - 数据适配层（CSV 读取、缓存）
  - 摩擦系数计算（上报耗时、中断率、修改次数）
  - 近 miss 检测（IsolationForest 孤立森林）
  - 改进建议生成器

- **CLI 工具**
  - Python CLI（`src/main.py`）
  - TypeScript/Node.js CLI（friction、nearmiss、report、serve 命令）
  - 交互式模式（inquirer）
  - PDF 导出功能（puppeteer）

- **可视化**
  - 综合看板（index.html）
  - 摩擦分析专题页（friction.html）
  - 近 miss 专题页（nearmiss.html）
  - API 文档页（api.html）
  - 响应式布局 + 暗黑模式

- **数据工具**
  - 数据导入工具（字段映射）
  - 数据脱敏工具
  - 数据验证器
  - 历史趋势分析

- **部署支持**
  - Dockerfile（多阶段构建）
  - docker-compose.yml
  - 安装脚本（install.sh/install.bat）
  - 批量分析脚本
  - 监控告警脚本

- **质量保障**
  - Python 单元测试（pytest）
  - GitHub Actions CI
  - 性能基准测试

### 技术栈

- Python 3.8+（pandas、numpy、scikit-learn）
- TypeScript/Node.js 18+
- Chart.js（可视化）
- Express（Web 服务）
- Puppeteer（PDF 导出）

---

## v0.9.0 (开发中)

### 计划功能

- [ ] 多语言支持（中/英文切换）
- [ ] 监控告警脚本
- [ ] Prometheus 指标导出
- [ ] 性能优化（大数据处理）
- [ ] WebSocket 实时推送

---

## 更新说明

### 如何升级

```bash
# 拉取最新代码
git pull

# 更新 Python 依赖
pip install -r requirements.txt

# 更新 Node.js 依赖
cd cli && npm install
```

### 版本号规则

- **主版本号**：不兼容的 API 变更
- **次版本号**：向后兼容的功能新增
- **修订版本号**：向后兼容的问题修复