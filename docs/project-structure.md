# 项目结构

```text
frontend/        React 应用、测试、生产构建和 Nginx 配置
backend/         FastAPI 应用、分层业务代码、迁移和测试
deploy/          生产 Compose 与不含真实值的运行时配置示例
docs/            架构、开发、部署、产品和工作流文档
scripts/         项目本地审批、质量、秘密、交付和归档门禁
.agents/         可复用工程 Skills
```

后端 API 端点负责 HTTP，services 负责用例，repositories 和 `db/` 负责持久化。项目脚本是安装后的确定性实现，Skills 负责跨项目方法和生成规则。
