# 开发指南

本文说明如何在本地安装依赖、启动前后端、执行数据库迁移和运行分层检查。生产交付仍以 Docker Compose 和项目验证脚本为准。

## 前置工具

- Python 3.12
- `uv`
- Node.js 24 或更高版本
- `pnpm`
- OpenSpec CLI
- Docker 与 Docker Compose
- Google Chrome：仅 Playwright 端到端测试需要

在项目根目录确认版本：

```bash
python3 --version
uv --version
node --version
pnpm --version
openspec --version
docker compose version
```

## 首次安装

安装后端依赖：

```bash
cd backend
uv sync --locked
test -f .env || cp .env.example .env
uv run alembic upgrade head
cd ..
```

安装前端依赖：

```bash
cd frontend
corepack enable
pnpm install --frozen-lockfile
test -f .env || cp .env.example .env
cd ..
```

`.env` 只用于本机，不提交到版本库。示例配置中，前端通过 `http://localhost:8000` 访问本地后端，后端允许来自 `http://localhost:5173` 的浏览器请求。

## 启动本地开发环境

第一个终端启动后端：

```bash
cd backend
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

第二个终端启动前端开发服务器：

```bash
cd frontend
pnpm dev --host 0.0.0.0 --port 5173
```

访问地址：

- 前端页面：`http://localhost:5173`
- 后端健康检查：`http://localhost:8000/api/v1/health`
- Todo 列表 API：`http://localhost:8000/api/v1/todos`

修改 `frontend/.env` 后需要重启 Vite。`VITE_API_BASE_URL` 会暴露在浏览器构建产物中，不能存放秘密。

## 数据库迁移

后端默认使用 `backend/data/app.db`。同步已有迁移：

```bash
cd backend
uv run alembic upgrade head
```

修改持久化模型并且已由 OpenSpec change 批准时，生成并检查迁移：

```bash
cd backend
uv run alembic revision --autogenerate -m "describe-change"
uv run alembic upgrade head
```

提交迁移前必须人工检查生成的升级和降级内容，并运行迁移测试。

## 分层检查

后端：

```bash
cd backend
uv run pytest
uv run ruff check .
uv run mypy src
```

前端：

```bash
cd frontend
pnpm test
pnpm lint
pnpm typecheck
pnpm build
```

开发单个行为时先运行对应的聚焦测试；完成任务后再运行相关目录的完整测试。Playwright 测试依赖已经启动并准备好数据的生产入口，不应直接替代交付验证脚本运行。

## 项目统一验证

代码、迁移和契约完成后，在项目根目录执行：

```bash
./scripts/verify-secrets.sh
./scripts/verify.sh
```

`verify-secrets.sh` 独立检查待提交/已跟踪文件、环境示例、Dockerfile 和已有前端产物。`verify.sh` 统一执行 OpenSpec 严格校验、后端测试与静态检查、前端测试与静态检查、生产构建、秘密检查及活动 change 的契约检查。

验证某个已批准 change 的真实交付边界：

```bash
./scripts/verify-delivery.sh <change-name>
```

该脚本构建隔离的 Docker Compose 栈，通过 Nginx 生产入口检查健康、迁移、API、持久化和适用的 Chrome 端到端场景，结束时清理本次验证创建的容器、网络和数据卷。

真实生产秘密不用于本地检查。敏感配置 change 使用唯一的临时假值验证运行时注入，并确认假值未进入浏览器产物、镜像、日志或报告。

这两个脚本是完成检查入口，不替代前面的安装、启动、迁移和日常聚焦测试。

## 使用 Docker Compose 调试

需要在接近交付的容器环境中手工调试时：

```bash
test -f .env || cp .env.example .env &&
docker compose up --build --detach &&
docker compose exec backend uv run --no-sync alembic upgrade head
```

默认访问：

- Nginx 前端：`http://localhost:8080`
- 后端直连：`http://localhost:8000`

查看状态和日志：

```bash
docker compose ps
docker compose logs --follow
```

停止容器但保留 SQLite 数据卷：

```bash
docker compose down
```

`docker compose down --volumes` 会删除本地数据库卷，只能在确认数据可以丢弃时执行。

## 环境配置入口

| 文件 | 用途 |
|---|---|
| `.env.example` | Docker Compose 的宿主机端口和容器运行参数 |
| `backend/.env.example` | 本地 FastAPI、日志、CORS 和 SQLite 配置 |
| `frontend/.env.example` | Vite 构建期公开变量 |

环境变量的正式约束以活动 OpenSpec change 中的环境契约和当前配置代码为准。不要在文档、提交记录或 `VITE_*` 变量中写入秘密。

生产镜像启动和仓库外环境文件注入见 [部署指南](deployment.md)，秘密边界、轮换与泄漏处理见 [秘密管理](secret-management.md)。
