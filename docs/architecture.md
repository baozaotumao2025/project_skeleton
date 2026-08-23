# 架构

本项目由 React 前端、Nginx、FastAPI 后端和 SQLite 持久化组成。生产浏览器只访问 Nginx；Nginx 提供静态文件，并把 `/api/*` 转发到 Compose 网络中的 `backend:8000`。

## 边界

- `frontend/`：浏览器 UI、HTTP 客户端、生产构建和 Nginx 配置；
- `backend/`：API、服务、仓储、配置、SQLite 和 Alembic 迁移；
- `compose.yaml`：本地开发调试和隔离交付验证；
- `deploy/compose.production.yaml`：引用已验证镜像和仓库外后端环境文件，不参与镜像构建。

## 秘密边界

镜像构建不接收秘密。浏览器和所有 `VITE_*` 配置均视为公开；第三方凭据等敏感值只能由后端或基础设施在容器运行时从仓库外文件或秘密管理平台读取。

`scripts/verify-secrets.sh` 检查源文件、环境示例、前端产物、Dockerfile 和交付镜像。实际注入、轮换和泄漏处置见 [秘密管理](secret-management.md)。
