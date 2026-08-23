# Bootstrap Project 中文使用说明

`bootstrap-project` 用于在第一个业务功能开发前，根据 `project.config.toml` 创建、初始化和验证完整的前后端项目骨架。

它按以下顺序工作：

```text
校验项目配置
→ 创建目录和带用途说明的占位文件
→ 生成前后端正式工程内容
→ 安装依赖并执行迁移
→ 执行 lint、类型检查和测试
→ 验证 Docker Compose
→ 输出最终就绪结论
```

所有命令都应在项目根目录执行：

```bash
cd /Users/cherubines/Downloads/test_demo1/project_skeleton
```

## 让 Codex 使用

项目级 Skill 可通过 `$bootstrap-project` 调用。首次检查时可以告诉 Codex：

```text
请使用项目级 $bootstrap-project Skill。

先读取 .agents/skills/bootstrap-project/SKILL.md，依次执行 doctor、配置校验、
bootstrap --check 和 bootstrap --dry-run。只报告检查结果和执行计划，不要 apply。
```

审核预览结果后，再明确授权：

```text
确认按照 dry-run 的计划初始化项目。
请使用 $bootstrap-project 执行 bootstrap --apply --force，
完成后报告最终验证结果。
```

`--apply --force` 会写入工程文件、安装依赖并可能执行数据库迁移，必须先审核 `--dry-run`。

## 首次初始化

### 1. 配置项目

打开交互式配置界面：

```bash
python .agents/skills/bootstrap-project/scripts/configure_project.py
```

这里可以配置前端语言、包管理器、Node/Python 版本、API 前缀、持久化方式、迁移工具、质量门禁和容器支持。结果保存在根目录的 `project.config.toml`。

只查看默认配置，不写文件：

```bash
python .agents/skills/bootstrap-project/scripts/configure_project.py --dry-run
```

### 2. 检查本机工具

```bash
python .agents/skills/bootstrap-project/scripts/doctor.py
```

它检查当前配置所需的 Python、uv、Node、前端包管理器和 Docker 等工具。

### 3. 校验项目配置

```bash
python .agents/skills/bootstrap-project/scripts/validate_config.py \
  project.config.toml
```

配置校验失败时应先修正，不要继续初始化。

### 4. 检查当前状态

```bash
python .agents/skills/bootstrap-project/scripts/bootstrap.py \
  --check \
  --config project.config.toml
```

`--check` 是默认的只读模式。尚未初始化时出现目录或文件缺失是正常现象；已经初始化的项目应当通过完整检查。

### 5. 预览初始化计划

```bash
python .agents/skills/bootstrap-project/scripts/bootstrap.py \
  --dry-run \
  --config project.config.toml
```

重点审核以下输出：

```text
WOULD-MKDIR
WOULD-WRITE-PLACEHOLDER
WOULD-WRITE
WOULD-RUN
```

`--dry-run` 不创建目录、不修改文件，也不安装依赖。

### 6. 正式初始化

确认预览结果后执行：

```bash
python .agents/skills/bootstrap-project/scripts/bootstrap.py \
  --apply \
  --force \
  --config project.config.toml
```

完整流程包括：

1. 创建配置要求的全部目录。
2. 创建缺失的、带用途注释的占位文件。
3. 将占位文件替换为前后端、环境、持久化、健康检查和容器正式内容。
4. 同步前后端依赖并执行配置的迁移。
5. 执行 lint、类型检查和测试。
6. 验证 Docker Compose。
7. 运行最终就绪检查并生成 `.bootstrap/bootstrap-report.json`。

成功标志是：

```text
READY_FOR_FIRST_FEATURE=true
```

## 只创建目录和占位文件

如果暂时只想查看或创建第一阶段的物理骨架，可以单独运行结构脚本。

预览：

```bash
python .agents/skills/bootstrap-project/scripts/init_structure.py \
  --dry-run \
  --config project.config.toml
```

创建：

```bash
python .agents/skills/bootstrap-project/scripts/init_structure.py \
  --apply \
  --config project.config.toml
```

这个阶段只会：

- 创建缺失目录；
- 创建缺失的生成器目标文件；
- 为每个占位文件写入用途说明；
- 保持 JSON 等严格格式语法合法；
- 保留全部已有文件。

它不会安装依赖，也不会生成真实 `.env`、锁文件、缓存、日志、运行数据或构建产物。

占位文件包含统一标记：

```text
bootstrap-project:placeholder
```

普通注释不属于可自动覆盖的占位文件。

## 后续验证

初始化后手动修改过工程文件，可以独立执行最终验证：

```bash
python .agents/skills/bootstrap-project/scripts/verify.py \
  --config project.config.toml
```

日常最常用的只读命令是：

```bash
python .agents/skills/bootstrap-project/scripts/bootstrap.py --check
```

只有首次创建骨架或明确重新初始化时，才使用 `--apply --force`。

## 安全边界

- 先执行 `--check` 和 `--dry-run`，再决定是否 `--apply --force`。
- 结构阶段永远不修改已有文件。
- 内容生成器只自动替换带明确占位标记的文件。
- `--force` 可能覆盖非占位文件，必须先审核差异并明确授权。
- 不生成或提交真实秘密、真实 `.env`、依赖目录、缓存、日志和运行数据。
- 不手工编辑 `uv.lock`；由 uv 生成和维护。
- 任一阶段失败都会停止，不能把后续阶段报告为成功。
