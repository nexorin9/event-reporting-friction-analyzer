# 持续集成配置

本目录包含 GitHub Actions CI 配置文件。

## 文件说明

- `ci.yml` - 主 CI 配置文件

## CI 流程

每次 push 或 pull request 到 main/develop 分支时，CI 会自动运行：

1. **Python 测试** (`python-tests`)
   - 运行 pytest 测试
   - 运行 black 代码格式化检查
   - 运行 mypy 类型检查

2. **Node.js 测试** (`node-tests`)
   - 安装 npm 依赖
   - 编译 TypeScript
   - 运行 eslint 检查

3. **Docker 构建** (`docker-build`)
   - 构建 Docker 镜像
   - 测试镜像是否可运行

## 手动触发

可以在 GitHub Actions 页面手动触发 workflow 运行。

## 状态徽章

可以在 README.md 中添加以下徽章：

```markdown
[![CI](https://github.com/your-username/event-reporting-friction-analyzer/actions/workflows/ci.yml/badge.svg)](https://github.com/your-username/event-reporting-friction-analyzer/actions/workflows/ci.yml)
```