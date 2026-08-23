# Spec 驱动开发实操手册

本手册用于从 PRD 开始，完成一次 OpenSpec change 的规划、契约、TDD 实现、本地 Docker 验证和归档。按顺序执行；任何门禁失败都先修复，不跳步。

# 开始前

在项目根目录执行后续命令。先确认基础工具：

```bash
openspec --version
uv --version
node --version
pnpm --version
docker compose version
gitleaks version
```

项目骨架不存在时，先使用：

```text
$bootstrap-project
```

已有项目不要重复初始化骨架。

# 在其他项目复用

当前调试版本的 Skills 保存在本项目 `.agents/skills/`。在另一个项目使用前，只安装需要的 Skill，不复制本项目已经生成的 `scripts/`：

```text
bootstrap-project
spec-workflow-setup
spec-to-api-contract
spec-to-environment-contract
secret-delivery-safety
tdd-engineering-workflow
project-documentation
delivery-verification
```

新项目需要创建骨架时先调用 `$bootstrap-project`；已有项目直接调用 `$spec-workflow-setup`。后者会根据新项目自己的 `spec-workflow.config.toml` 生成本地脚本。

当前项目验证稳定后，可以把这些 Skills 安装到用户级 Skill 目录。项目脚本和项目配置始终留在各自仓库，不随全局 Skill 一起复制。

# 第零步：初始化工作流

`bootstrap-project` 和 `spec-workflow-setup` 分开执行。前者创建骨架，后者安装 Spec 工作流；已有项目只执行后者。

## 0.1 创建或确认项目骨架

新项目先执行：

```text
$bootstrap-project 请初始化当前项目。先创建并审核 project.config.toml，再依次执行 doctor、配置校验、check 和 dry-run；向我报告计划并停止，不要直接 apply。
```

本地调试 Skill 时，先执行到 dry-run：

```bash
python3 .agents/skills/bootstrap-project/scripts/configure_project.py
python3 .agents/skills/bootstrap-project/scripts/doctor.py
python3 .agents/skills/bootstrap-project/scripts/validate_config.py project.config.toml
python3 .agents/skills/bootstrap-project/scripts/bootstrap.py --check
python3 .agents/skills/bootstrap-project/scripts/bootstrap.py --dry-run
```

到这里必须停止。已有项目跳过骨架生成，只检查现有结构满足项目需要，然后继续 0.3。

`bootstrap.py --check` 对比的是“第一个业务功能开发前”的精确骨架基线。项目进入第一轮 Apply 后，`package.json`、应用代码、迁移和 Dockerfile 都归项目所有，正常演进会使该命令报告 stale；此时不要用 `--force` 回写骨架，也不要把它作为项目健康门禁。开发后的检查入口是：

```bash
python3 .agents/skills/spec-workflow-setup/scripts/install.py --project-root . --check
./scripts/verify.sh
./scripts/verify-delivery.sh
```

## 0.2 人工批准并创建骨架

本步骤只能由人执行。AI 不得运行批准脚本，也不得创建或修改 `.bootstrap/approvals/`。

用户检查 dry-run 后，在自己的交互式终端执行：

```bash
python3 .agents/skills/bootstrap-project/scripts/approve_config.py
```

需要编辑时，先确认 `$EDITOR` 的首个命令在当前终端可用；不可用时用一次性覆盖重试，不修改全局配置：

```bash
editor_command="${EDITOR:-vi}"
command -v "${editor_command%% *}"
EDITOR=vi python3 .agents/skills/bootstrap-project/scripts/approve_config.py
```

文件内容通过 `$PAGER` 分页显示，默认使用 `less -R`：方向键或 Page Up/Page Down 翻页，按 `q` 返回审批提示。选择 `e` 会用 `$EDITOR` 打开当前文件；例如使用 VS Code 时先执行 `export EDITOR="code --wait"`。未设置时使用 `vi`。

脚本会打印完整的 `project.config.toml`。逐项阅读后再回答 `Approve this configuration? [y/N]`：确认正确时输入 `y` 或 `yes`；直接回车或其他输入都会拒绝。批准记录绑定当前配置的 SHA-256；修改配置后必须重新批准。用户明确报告已批准后，AI 才能执行：

```bash
python3 .agents/skills/bootstrap-project/scripts/bootstrap.py --apply --force
```

`--force` 只确认执行已审核计划，不授权覆盖普通文件。缺少批准或批准过期时，apply 必须失败。

## 0.3 确认安装 Skill

这些 Skills 由项目负责人预先安装或复制到当前项目/用户 Skill 目录。第零步只检查它们存在，不下载、不复制、不更新 Skill：

```text
spec-workflow-setup
spec-to-api-contract
spec-to-environment-contract
secret-delivery-safety
tdd-engineering-workflow
project-documentation
delivery-verification
```

在 Codex 中执行：

```text
$spec-workflow-setup 请检查当前项目是否已经安装 Spec 工作流。先执行 check；缺少配置时创建配置示例并停止，让我审核。不要覆盖现有项目脚本。
```

`$secret-delivery-safety` 缺失时，第零步必须停止并提示项目负责人手工放入 `.agents/skills/secret-delivery-safety/` 或用户 Skill 目录。`$spec-workflow-setup` 只根据已经存在的 Skill 规则生成项目本地 `scripts/verify-secrets.sh`，不负责安装 Skill 本身。

## 0.4 创建并审核显式配置

项目根目录缺少 `spec-workflow.config.toml` 时，Skill 会执行等价命令：

```bash
python3 .agents/skills/spec-workflow-setup/scripts/install.py \
  --project-root . --init-config
```

逐项核对：

- 前后端目录；
- 测试、lint、类型和构建命令；
- Compose 文件和后端服务名；
- 用户入口、健康路径和预期响应。

配置必须来自当前项目。不要因为示例接近就直接接受。

## 0.5 初始化并配置 OpenSpec

必须先完成本节，再执行 0.6。安装器需要读取 `openspec/config.yaml`，项目尚未执行 `openspec init` 时，dry-run 和 apply 都应停止。

项目还没有 `openspec/` 时执行：

```bash
openspec init
```

编辑 `openspec/config.yaml`，写入真实技术栈、交付方式和三个脚本入口。此时 PRD 尚未存在就不要填写虚假路径。

配置 OpenSpec Profile：

```bash
openspec config profile
openspec update
```

保留 `propose`、`explore`、`apply`、`update`、`sync` 和 `archive`，并启用 `verify`。确认 Verify Skill 存在：

```bash
test -f .agents/skills/openspec-verify-change/SKILL.md \
  || test -f .codex/skills/openspec-verify-change/SKILL.md
```

## 0.6 预览工作流

审核配置后执行：

```text
$spec-workflow-setup 请读取 spec-workflow.config.toml 和 openspec/config.yaml，执行 dry-run 并报告将创建、保留或阻止的文件，然后停止，不要 apply。
```

本地调试 Skill 时，对应命令是：

```bash
python3 .agents/skills/spec-workflow-setup/scripts/install.py \
  --project-root . --dry-run
```

到这里必须停止。

## 0.7 人工批准并安装工作流

本步骤只能由人执行。AI 不得运行批准脚本，也不得创建或修改 `.bootstrap/approvals/`。

用户检查 dry-run 后，在自己的交互式终端执行：

```bash
python3 .agents/skills/spec-workflow-setup/scripts/approve_config.py
```

需要编辑时，先确认 `$EDITOR` 的首个命令在当前终端可用；不可用时用一次性覆盖重试，不修改全局配置：

```bash
editor_command="${EDITOR:-vi}"
command -v "${editor_command%% *}"
EDITOR=vi python3 .agents/skills/spec-workflow-setup/scripts/approve_config.py
```

脚本会依次打印完整的 `spec-workflow.config.toml` 和 `openspec/config.yaml`。逐项阅读后再回答 `Approve these configurations? [y/N]`：两份配置都正确时输入 `y` 或 `yes`；直接回车或其他输入都会拒绝。批准记录同时绑定两个配置文件的 SHA-256；任一文件变化都必须重新批准。用户明确报告已批准后，AI 才能执行：

```bash
python3 .agents/skills/spec-workflow-setup/scripts/install.py \
  --project-root . --apply
```

缺少批准或批准过期时，apply 必须失败。

安装器默认保留已有 `scripts/spec-approval.py`、`verify.sh`、`verify-delivery.sh` 和 `archive-check.sh`。`spec-workflow.config.toml` 是首次安装或显式重建基础脚本的输入，运行时以项目脚本为准。脚本已经加入业务 GWT 后，不要使用 `--force` 重建；只有明确决定丢弃这些定制并审核差异后才允许强制替换。

安装器会在 `AGENTS.md` 中维护 `SPEC_WORKFLOW_SETUP` 标记块。该块属于合法项目扩展，`bootstrap-project` 后续检查必须保留并接受它，不能将其覆盖或判为 repository 漂移。

## 0.8 检查安装

```bash
python3 .agents/skills/spec-workflow-setup/scripts/install.py \
  --project-root . --check
```

检查会验证配置、六个工程 Skills、`AGENTS.md` 管理块、脚本权限、Shell 语法和 Python 审批脚本语法。失败时修复具体原因，不用 `--force` 掩盖问题。

## 0.9 执行基线检查

```bash
./scripts/verify-secrets.sh
./scripts/verify.sh
./scripts/verify-delivery.sh
```

`verify-secrets.sh` 检查待提交和已跟踪文件、环境示例、Dockerfile 与已有前端产物，不读取被忽略的真实 `.env`。`verify.sh` 在 OpenSpec、前后端测试、lint、类型和生产构建之后再次调用秘密检查。`verify-delivery.sh` 使用独立的 Compose project，构建容器、扫描最终镜像并通过 Nginx 请求 `/api/v1/health`；失败时只打印容器状态，不自动转储可能包含秘密的日志，退出时清理本次验证资源。

Docker 交付环境默认通过 `http://localhost:8080` 访问 Nginx。需要修改本地端口或 Compose 运行参数时，复制根目录示例并编辑未提交的 `.env`：

```bash
cp .env.example .env
```

例如将 `FRONTEND_PORT` 改为其他空闲端口。Docker Compose 会自动读取根目录 `.env`；`verify-delivery.sh` 会从 Docker 查询实际映射端口，无需同步修改脚本。不要把真实 `.env` 提交到版本库。

两个命令都成功后，第零步完成。此后项目脚本归当前项目所有：技术栈、命令或 Docker 拓扑变化时修改配置和对应脚本，不修改主流程。

项目要求 Gitleaks 时，必须用强制模式证明外部扫描器确实被调用，而不是只运行内置规则：

```bash
SECRET_SCAN_REQUIRE_GITLEAKS=1 ./scripts/verify-secrets.sh
```

成功输出必须包含 `Gitleaks: enabled`。`gitleaks-required: executable not found` 表示当前执行环境的 `PATH` 找不到 Gitleaks，不能当作通过。负向测试只在安装器的隔离临时 Git 仓库中使用一次性假凭据，禁止把测试凭据写进当前工程或历史：

```bash
python3 .agents/skills/spec-workflow-setup/scripts/test_install.py
```

第零步只验证项目基线，不要求先创建 PRD 或其他需求来源。`verify.sh` 和无参数的 `verify-delivery.sh` 不执行业务审批检查。

# 第一步：准备并批准需求来源

这是语义整理工作，使用自然语言交给 AI 执行，不使用固定 Shell 命令。已有原始 PRD 时执行：

```text
请执行工作流第一步。读取 <原始 PRD 路径>，按业务能力拆分到 docs/product/；保留全部需求和 GWT，不增加实现、API 或环境设计，修正重复和冲突。完成后列出能力、GWT 和待确认问题，然后停止，等待人工批准。
```

没有 PRD 时执行：

```text
请执行工作流第一步。根据我提供的产品目标，通过问答整理第一个可交付业务能力，并写入 docs/product/。不要推测未来能力，不生成 API、环境契约或代码。完成后停止，等待人工批准。
```

新功能通常采用上述 PRD 流程。Bug 修复、技术债、安全或运维变更不必伪造 PRD，但必须先创建可审阅的 Markdown 来源记录，例如 `docs/issues/<id>.md`。接手旧项目时先根据代码、测试和运行行为建立基线 specs；未知的历史产品意图不得伪造成 PRD。

AI 负责整理和一致性检查，人负责确认需求来源。完成整理后，AI 先执行：

```bash
python3 scripts/spec-approval.py check-source <source-path>
```

未批准时该命令必须失败。项目负责人随后在自己的交互式终端执行：

```bash
python3 scripts/spec-approval.py approve-source <source-path>
```

脚本通过分页器逐个展示来源中的 Markdown 文件。每个文件分别提供 `[a]` 批准、`[e]` 编辑当前文件、`[r]` 重新查看、`[q]` 退出；空输入也会拒绝。编辑器退出后必须重新分页查看并批准当前文件，之后才进入下一个。全部文件依次批准后才写入整体哈希。AI 不得执行任何 `approve-*` 命令，也不得创建或修改审批文件。批准后再次运行 `check-source`，返回成功才完成第一步。来源文件中不要维护“已批准”文字状态；审批证据只认内容哈希。

## 1.1 小型项目

需求较少时创建：

```text
docs/product/prd.md
```

## 1.2 大型项目

按业务能力拆分：

```text
docs/product/
├── README.md
├── overview.md
├── shared-rules.md
└── capabilities/
    └── <capability-name>/
        └── prd.md
```

- `README.md`：能力索引、负责人、状态和链接；
- `overview.md`：产品目标、用户和总体范围；
- `shared-rules.md`：跨能力共享规则；
- `capabilities/<name>/prd.md`：一个可独立理解和交付的业务能力。

每份能力 PRD 至少包含：

```markdown
# 业务能力名称

## 目标

## 用户

## 功能范围

## 业务规则

## GWT 验收场景

## 非目标

## 完成定义

## 依赖能力
```

没有 PRD 时，先写当前要交付的能力，不一次生成全部未来需求。已有大型 PRD 时，先按能力拆分。PRD 必须经过人工确认。

# 第二步：声明长期需求入口

PRD 文件存在并批准后，在 `AGENTS.md` 的 `Product requirements` 中写入真实路径。

小型项目示例：

```markdown
## Product requirements

- Authoritative PRD: `docs/product/prd.md`
- Do not implement behavior absent from the approved PRD.
- Stop when requirements are missing, conflicting, or ambiguous.
```

大型项目示例：

```markdown
## Product requirements

- Authoritative PRD root: `docs/product/`
- Product overview: `docs/product/overview.md`
- Capability index: `docs/product/README.md`
- Source approval check: `python3 scripts/spec-approval.py check-source docs/product`
- Read the capability index before selecting requirements.
- Only approved capability PRDs define target product behavior.
```

同步修改 `openspec/config.yaml` 的 `context`，让 OpenSpec 读取相同路径。不要让两个文件指向不同的 PRD。

`AGENTS.md` 中的长期入口适用于产品功能，但每个 change 仍必须在 proposal 中记录本次实际来源路径。Explore 和 Propose 检查来源审批；Apply、Verify 和 Archive 检查 change 审批。当前 OpenSpec 只原生支持 `operations.apply` 和 `operations.archive`，因此只在 `openspec/config.yaml` 为这两个操作配置 change 检查。

# 第三步：Explore 需求和影响范围

先执行：

```bash
python3 scripts/spec-approval.py check-source <source-path>
```

失败时返回第一步，禁止 Explore。

在 Codex 中执行：

```text
$openspec-explore 请重新读取 AGENTS.md 声明的 PRD、共享规则、openspec/specs/、项目文档和当前代码，分析本次业务能力。确认 GWT、歧义、范围、非目标、依赖和受影响边界，并建议一个最小可交付 change。只分析，不创建 change，不修改文件，不编码。
```

如果项目根目录存在 `.codegraph/`，Explore 先用 CodeGraph 分析相关符号、调用路径和影响范围；不存在时使用普通项目读取和文本搜索。

Explore 不生成文件。将长期结论写回对应权威文件：

| 结论 | 保存位置 |
|---|---|
| 需求缺失、冲突、范围调整 | 对应 PRD |
| 跨能力规则 | `shared-rules.md` |
| 产品级范围 | `overview.md` |
| 长期架构约束 | 架构文档 |
| 项目执行规则 | `AGENTS.md` |

修正并重新批准需求来源后，再执行 Explore。不要依赖聊天上下文保存结论。

# 第四步：创建 OpenSpec change

再次执行本次来源审批检查；失败时不得创建 change。

确定小写、连字符分隔的 change 名称：

```text
<change-name>
```

执行：

```text
$openspec-propose 请重新读取本次已批准的来源和 AGENTS.md 声明的权威文件，为最小可交付切片创建 <change-name>。在 proposal 中记录来源路径和对应场景或问题 ID，不依赖聊天上下文，不扩大范围。只生成规划文件，生成后停止，不编码。
```

确认产物：

```text
openspec/changes/<change-name>/
├── proposal.md
├── specs/
├── design.md
└── tasks.md
```

执行严格校验：

```bash
openspec status --change <change-name>
openspec validate <change-name> --type change --strict
```

逐个评审 proposal、delta specs、design 和 tasks。规划未批准时不要编码。

# 第五步：派生工程契约

change 涉及前后端或服务边界时执行：

```text
$spec-to-api-contract 请读取 AGENTS.md、本次批准的需求来源、现有 API 约定和 openspec/changes/<change-name>/，派生并校验 API 契约。将结果写入该 change 的 contracts/，不扩大需求，不写业务代码。
```

change 涉及配置、代理、CORS、容器、秘密、持久化或部署时执行：

```text
$spec-to-environment-contract 请读取 AGENTS.md、本次批准的需求来源、现有配置和 openspec/changes/<change-name>/，派生并校验环境契约。只使用安全示例，不读取或复制真实 .env，不写业务代码。
```

环境契约出现 `sensitive: true`，或者新增、修改秘密注入边界时，紧接着执行：

```text
$secret-delivery-safety 请读取已批准来源、本次 change 的环境契约、实际配置读取器、Dockerfile、Compose、环境示例和部署文档。只检查变量名称、消费方、生命周期、外部注入来源和失败行为；不得读取真实 .env 或秘密值。更新安全示例与项目秘密门禁计划，发现秘密进入前端、构建参数、镜像或仓库时停止。
```

敏感变量必须由后端或基础设施在运行时消费，示例值为空，来源为仓库外文件或秘密管理平台。`VITE_*`、Docker `ARG`、Dockerfile `ENV` 和提交到 Git 的 `.env` 都不得承载秘密。没有敏感变量时不创建虚假的 API Key，只保留项目级基线扫描。

不存在对应边界时跳过，不创建空契约。首次生成 `contracts/` 时，必须同时创建可执行的 `scripts/check-contracts.sh`，使用项目选定的 OpenAPI、JSON Schema 或配置 schema 工具检查所有活动 change。禁止使用永远返回成功的占位脚本。

契约确认后执行：

```text
$openspec-update-change 请读取 openspec/changes/<change-name>/contracts/，更新 design.md 和 tasks.md，使规划与契约一致。不修改需求范围，不写业务代码。
```

再次严格校验 change。

规划、任务和契约都最终确认后，AI 先执行：

```bash
python3 scripts/spec-approval.py check-change <change-name>
```

未批准时必须失败。项目负责人随后在交互式终端执行：

```bash
python3 scripts/spec-approval.py approve-change <change-name>
```

脚本通过分页器逐个展示 change 中的规划和契约文件。当前文件批准后才进入下一个；选择 `[e]` 只编辑当前文件，返回后重新查看该文件。全部文件依次批准后，脚本才原子写入整个 change 的审批哈希。批准哈希忽略 `verification-report.md`，并归一化 `tasks.md` 的完成勾选；因此正常执行任务和生成验证报告不会使审批失效，其他规划或契约变化都会失效。批准后再次运行 `check-change`，成功后才进入 Apply。

# 第六步：按 TDD 实现

开始前执行：

```bash
python3 scripts/spec-approval.py check-change <change-name>
openspec validate <change-name> --type change --strict
```

然后执行：

```text
$openspec-apply-change 请重新读取 AGENTS.md 和 openspec/changes/<change-name>/ 下的全部文件，按 tasks.md 逐项实现。每项任务调用 $tdd-engineering-workflow，严格执行影响分析、Red、Green、Refactor、Verify。测试和相关检查通过后才能勾选任务；发现未批准行为时停止并返回 Propose。
```

每项任务按同一顺序完成：

1. 使用 CodeGraph 或普通代码分析确认影响范围；
2. 先写测试并确认它因目标行为缺失而失败；
3. 编写让测试通过的最小实现；
4. 测试为绿后再重构；
5. 运行相关测试、lint、类型、契约和迁移检查；
6. 涉及敏感配置时，使用假值验证缺失配置会按契约失败、运行时注入有效且日志和响应不泄漏；
7. 通过后勾选 `tasks.md`。

全部任务完成后执行：

```bash
./scripts/verify.sh
openspec status --change <change-name>
openspec validate <change-name> --type change --strict
```

## 6.1 增量维护长期项目文档

Apply 完成后、进入交付验证前执行：

```text
$project-documentation 请重新读取 AGENTS.md、已批准的 openspec/changes/<change-name>/、当前实现和现有项目文档，判断本次 change 是否影响长期开发、架构、部署、运维、API 使用或用户使用说明。只增量更新实际受影响的权威文档；没有影响时明确返回 documentation impact: none。不要修改 PRD、OpenSpec 规划、契约、代码或脚本，不要写 Final status，不要归档。
```

敏感配置受影响时，文档还必须说明变量名称、由谁创建、仓库外保存位置、运行时注入方式、缺失行为和轮换方式。文档不得包含值、环境转储或会回显秘密的诊断命令，并由 `$secret-delivery-safety` 复核。

检查结果应列出：影响判断、修改的文档或 `none`、对应 change/契约依据、实现或配置依据，以及执行过的安全检查。该结果不是交付结论；第七步必须独立复核并写入验证报告。

以下情况返回前面的阶段，不要用文档掩盖差异：

- 实现超出或违反已批准 change；
- 契约与代码不一致；
- 需要改变 PRD、spec、design、tasks 或 contracts 才能解释现状。

## 6.2 开发模式人工验收

长期文档更新后、进入第七步之前，由人使用开发模式检查页面、交互和业务结果。这里验证的是“实现是否符合人的预期”，不替代第七步对最终 Docker 交付物的独立验证。

先确认第六步的机器检查已经通过：

```bash
./scripts/verify.sh
```

然后启动本地开发环境。第一个终端启动后端：

```bash
cd backend
test -f .env || cp .env.example .env
uv sync --locked
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

第二个终端启动前端：

```bash
cd frontend
test -f .env || cp .env.example .env
corepack enable
pnpm install --frozen-lockfile
pnpm dev --host 127.0.0.1 --port 5173
```

浏览器访问 `http://localhost:5173`。按本次 change 的 delta specs 和已批准 GWT 逐项验收，不凭印象随意浏览。至少确认：

- 正常路径、空状态、错误状态和恢复操作中适用于本 change 的场景；
- 页面内容、交互和业务结果与需求一致；
- 浏览器控制台没有与本 change 相关的错误；
- 浏览器请求指向预期 API，响应状态和内容正确；
- 浏览器请求、源代码、localStorage、控制台和错误页面没有出现秘密或测试探针；
- 没有出现 change 范围外的新行为。

人工验收失败时回到第六步修复，并重新执行相关 Red → Green → Refactor、`./scripts/verify.sh` 和本节验收。修复需要改变已批准范围、design、tasks 或 contracts 时，返回第四步或第五步重新规划和批准。

人工验收通过后，由项目负责人明确记录“`<change-name>` 人工验收通过”。AI 不得自行推定通过；第七步把人工验收的范围、操作者结论和未覆盖项写入 `verification-report.md`，但仍须独立执行全部机器门禁。

停止两个开发进程后再进入第七步。开发模式中的 `--reload`、Vite dev server 和本地 CORS 只用于调试，不得作为生产交付方式。

### 生产构建参数确认

本项目的开发与生产差异由现有原生入口控制，不需要人为设置一个通用的 `PRODUCTION=true`：

| 边界 | 开发模式 | Docker 生产构建或运行 |
|---|---|---|
| React/Vite | `pnpm dev`，开发服务器和热更新 | `pnpm build` 自动使用 Vite production mode，生成静态文件并复制到 Nginx 镜像 |
| 前端 API 地址 | `frontend/.env` 中的 `VITE_API_BASE_URL` | Compose 将根目录 `.env` 的 `VITE_API_BASE_URL` 作为镜像构建参数；空值表示使用 Nginx 同源 `/api/` |
| FastAPI | Uvicorn 使用 `--reload`，加载本地开发配置 | 镜像只安装锁定的非开发依赖，Uvicorn 不带 `--reload`，`APP_ENV=production` |
| 后端配置 | `backend/.env` | Compose 在容器启动时传入 `APP_ENV`、`DATABASE_URL` 和 `PERSISTENCE_ADAPTER` |
| 数据库 | 本地 SQLite 文件 | `backend-data` volume 中的 SQLite 文件，启动后执行 Alembic 迁移 |

进入第七步前检查根目录 `.env`；不存在时从安全示例创建：

```bash
test -f .env || cp .env.example .env
docker compose config
```

注意：

- `VITE_*` 会写入浏览器可见的前端产物，只能放公开配置，不能存放秘密；
- `VITE_API_BASE_URL` 是构建期参数，修改后必须重新构建前端镜像，单纯重启容器不会生效；
- `DATABASE_URL` 等后端变量是运行时参数，可以在创建容器时注入；真实凭据不得提交到 `.env.example`；
- 生产秘密使用仓库外的后端环境文件或秘密管理平台，在容器启动时注入；参考 `deploy/backend.env.example`、`deploy/compose.production.yaml` 和 `docs/secret-management.md`；
- 当前 `compose.yaml` 用于本地、生产形态的交付验收，不等同于已经完成公网生产加固；公网部署仍需单独处理 TLS、秘密管理、访问控制、备份和可观测性。

第七步的 `./scripts/verify-delivery.sh <change-name>` 会从干净的临时 Compose 环境重新构建镜像、启动容器并验证实际交付边界。不要因为第六步运行过 `pnpm build` 或人工验收通过而跳过它。

# 第七步：验证实际交付

只有第 6.2 节人工验收通过后才进入本步。`scripts/verify.sh` 负责项目质量，不绑定某一需求来源。`scripts/verify-delivery.sh <change-name>` 会先检查 change 审批；审批过期时交付验证必须停止。

先让 `$delivery-verification` 独立复核第 6.1 步的文档影响判断，再根据 change 的 GWT 和实际 Docker 架构确认 `scripts/verify-delivery.sh` 已覆盖必需边界。文档缺失、内容与当前代码或配置矛盾时必须阻止 PASS。当前基线验证秘密边界、前端、Nginx 和 FastAPI 健康路径；具体 change 应按已批准场景增加必要的业务、错误、持久化、重启和敏感配置检查。

执行 OpenSpec Verify：

```text
$openspec-verify-change 请重新读取 AGENTS.md、openspec/changes/<change-name>/、契约、当前实现和长期项目文档。使用 $delivery-verification；存在敏感配置时同时使用 $secret-delivery-safety。独立复核文档影响并执行 ./scripts/verify.sh 和 ./scripts/verify-delivery.sh <change-name>；前者调用秘密门禁检查源码与前端产物，后者调用同一门禁检查最终镜像。验证所有适用的 GWT、迁移、生产构建、Docker、Nginx、服务网络、持久化和秘密边界。只记录变量名和脱敏失败证据，不记录秘密或探针值。任何必需检查失败时返回 FAIL 或 BLOCKED，不要归档。
```

人工复核后再次执行：

```bash
./scripts/verify.sh
./scripts/verify-delivery.sh <change-name>
```

生产或 CI 明确要求 Gitleaks 时执行：

```bash
SECRET_SCAN_REQUIRE_GITLEAKS=1 ./scripts/verify.sh
SECRET_SCAN_REQUIRE_GITLEAKS=1 ./scripts/verify-delivery.sh <change-name>
```

两个命令成功，且全部必需证据完整时，报告只能包含一个最终字段：

```text
Final status: PASS
```

失败使用 `Final status: FAIL`，环境条件不足使用 `Final status: BLOCKED`。修复后重新执行第七步。

# 第八步：归档 change

`scripts/archive-check.sh` 会在读取 change 前检查 change 审批，并通过 `verify.sh` 再次确认项目质量。

先运行本地归档门禁：

```bash
./scripts/archive-check.sh <change-name>
```

它会检查：

- change 名称和目录；
- change 人工审批有效且规划、契约未变化；
- `tasks.md` 没有未完成任务；
- 验证报告存在且只有一个 `Final status: PASS`；
- change 通过 OpenSpec 严格校验；
- 基础质量和本地 Docker 交付检查重新通过。

门禁成功后执行：

```text
$openspec-archive-change 请归档 <change-name>。归档前重新读取 AGENTS.md 和完整 change，确认本地归档门禁已经通过。同步 delta specs，并保留规划、契约和验证报告；任何条件不满足时停止。
```

Archive 先汇总 delta specs 对正式 specs 的影响。满足以下全部条件时自动同步并归档，不再询问：

- 本地归档门禁已经通过；
- 只有已验证的 `ADDED` 或无歧义 `MODIFIED` Requirement；
- 与现有正式 specs 没有冲突。

出现以下任一情况时，必须在写入正式 specs 前停止并等待人工确认：

- delta 与正式 spec 冲突；
- 存在 `REMOVED` Requirement；
- 能力退役；
- `RENAMED` Requirement 含义或目标不明确；
- tasks 未完成；
- 验证报告缺失、不是 PASS 或必需证据不完整。

归档完成后执行：

```bash
openspec validate --specs --strict
openspec validate --archived --strict
```

确认以下结果存在：

```text
openspec/specs/<domain>/spec.md
openspec/changes/archive/<date>-<change-name>/
```

正式 specs 和归档记录都通过严格校验后，本次生命周期结束。

# 修改边界

以后根据变化修改对应位置：

| 变化 | 修改位置 |
|---|---|
| PRD 目录 | `AGENTS.md`、`openspec/config.yaml` |
| 来源或 change 审批政策 | `scripts/spec-approval.py`、`AGENTS.md`、`openspec/config.yaml` |
| 项目骨架或生成器 | `$bootstrap-project` |
| Spec 工作流安装方式或模板 | `$spec-workflow-setup` |
| 技术栈或项目参数 | `project.config.toml`、`spec-workflow.config.toml`、相关运行配置 |
| 测试、lint、类型或构建命令 | `spec-workflow.config.toml`、`scripts/verify.sh` |
| 契约格式 | `scripts/check-contracts.sh`、对应契约 Skill |
| 秘密分类、示例、注入或泄漏门禁 | `$secret-delivery-safety`、`scripts/verify-secrets.sh`、部署文件和秘密管理文档 |
| Docker 拓扑或业务验收路径 | `scripts/verify-delivery.sh`、`$delivery-verification` |
| 长期开发、架构、部署、运维或使用文档 | `$project-documentation`、对应 `docs/` 权威文件 |
| 归档政策 | `scripts/archive-check.sh` |
| 工程方法 | 对应 Skill |

主 README 的八步生命周期不随这些实现细节变化。
