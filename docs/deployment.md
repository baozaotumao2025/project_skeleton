# 部署指南

本文说明如何部署已经通过第七步验证的 Docker 镜像。构建镜像时不提供秘密；生产环境在启动后端容器时注入运行时配置。

## 准备镜像

使用已经验证并推送到镜像仓库的不可变版本，例如：

```text
registry.example.com/todo-backend:1.0.0
registry.example.com/todo-frontend:1.0.0
```

前端镜像由 Vite production build 和 Nginx 组成。当前同源设计保持 `VITE_API_BASE_URL` 为空，浏览器通过 `/api/` 访问后端。任何 `VITE_*` 值都是公开信息。

## 准备后端运行时文件

真实文件必须位于代码仓库之外。服务器上执行：

```bash
sudo install -d -m 700 /etc/todo-demo
sudo install -m 600 deploy/backend.env.example /etc/todo-demo/backend.env
sudo editor /etc/todo-demo/backend.env
```

只填写环境契约和后端 Settings 已声明的变量。真实 API Key、数据库凭据或签名密钥不得写入仓库、Dockerfile、Compose 文件、前端变量或镜像构建参数。

## 校验部署配置

先用安全示例验证 Compose 结构：

```bash
BACKEND_ENV_FILE="$(pwd)/deploy/backend.env.example" \
BACKEND_IMAGE=todo-backend:validated \
FRONTEND_IMAGE=todo-frontend:validated \
docker compose -f deploy/compose.production.yaml config --quiet
```

该命令只检查结构；真实部署不要输出完整环境或把 `docker inspect` 结果复制到日志和聊天中。

## 启动

```bash
export BACKEND_ENV_FILE=/etc/todo-demo/backend.env
export BACKEND_IMAGE=registry.example.com/todo-backend:1.0.0
export FRONTEND_IMAGE=registry.example.com/todo-frontend:1.0.0

docker compose -f deploy/compose.production.yaml run --rm backend \
  uv run --no-sync alembic upgrade head
docker compose -f deploy/compose.production.yaml up --detach
```

默认通过 `http://<server>:8080` 访问 Nginx。生产公网入口还应由部署环境提供 TLS、防火墙、访问控制、备份和可观测性；这些基础设施不由当前本地 Compose 示例自动创建。

## 验证和停止

```bash
curl --fail http://localhost:8080/api/v1/health
docker compose -f deploy/compose.production.yaml ps
```

停止但保留数据卷：

```bash
docker compose -f deploy/compose.production.yaml down
```

不要使用 `down --volumes`，除非已经确认持久化数据可以删除。

秘密的创建、轮换和泄漏处置见 [秘密管理](secret-management.md)。
