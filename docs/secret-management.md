# 秘密管理

## 边界

生产秘密只允许由后端或基础设施在运行时读取。浏览器、`VITE_*`、Docker build args、Dockerfile、Git、镜像默认环境、日志和验证报告都不是秘密存储位置。

当前项目尚未声明第三方 API Key。以后增加敏感变量时，先通过 OpenSpec change 和 `$spec-to-environment-contract` 声明名称、消费方、运行阶段、外部来源、必需性和失败行为，再使用 `$secret-delivery-safety` 更新示例与门禁。不要提前添加没有消费者的秘密变量。

## 本地开发

开发者从对应 `.env.example` 创建未提交的本地文件，并只使用测试凭据：

```bash
cp backend/.env.example backend/.env
chmod 600 backend/.env
```

秘密扫描不会读取被忽略的真实 `.env`；它检查这些文件是否被错误跟踪，以及名称是否泄漏到前端或构建边界。

## 生产注入

部署人员在仓库外维护 `/etc/todo-demo/backend.env`，权限为 `600`，并通过 `BACKEND_ENV_FILE` 交给生产 Compose。支持秘密管理平台时，优先由平台在容器运行时注入，不把值保存到部署脚本。

必需秘密缺失时，后端应在配置校验阶段停止启动。验证存在性时通过应用启动或不回显值的断言完成，不运行 `env`、不输出文件内容。

## 检查

日常执行：

```bash
./scripts/verify-secrets.sh
./scripts/verify.sh
```

需要证明 Gitleaks 可执行、配置有效并被门禁实际调用时：

```bash
gitleaks version
SECRET_SCAN_REQUIRE_GITLEAKS=1 ./scripts/verify-secrets.sh
```

只有输出 `Gitleaks: enabled` 才证明外部扫描器完成了本次检查。

`verify-secrets.sh` 检查待提交文件、已跟踪文件、环境示例、前端产物和 Dockerfile；交付脚本还把最终镜像传给它检查镜像配置与历史。安装 Gitleaks 后脚本会按 `.gitleaks.toml` 继承默认规则并附加执行仓库历史扫描；需要强制安装时设置 `SECRET_SCAN_REQUIRE_GITLEAKS=1`。

扫描报告只显示规则和文件位置，不显示匹配值。

## 轮换与泄漏

正常轮换顺序：生成新值、更新外部注入源、重建后端容器、验证服务、吊销旧值。因为秘密不在镜像中，通常不需要重新构建镜像。

怀疑泄漏时立即吊销密钥，检查提供方审计记录，清理 Git 历史、旧镜像和构建缓存，部署新密钥并记录安全事件。只删除当前文件中的值不能消除历史泄漏。
