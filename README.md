# Spec 驱动开发工作流

本项目使用 OpenSpec 管理需求变更生命周期，使用项目 Skills 提供可复用工程能力，使用本地脚本执行确定性检查。

完整操作命令见 [实操手册](docs/spec-driven-workflow-runbook.md)。README 只定义稳定流程、职责边界和完成条件，不保存脚本或 `AGENTS.md` 的副本。

# 权威文件

| 文件 | 职责 |
|---|---|
| `docs/product/` | 产品功能常用的需求来源；不是 Bug、技术债或安全修复的强制前置目录 |
| `openspec/specs/` | 当前已经交付的行为，说明系统现在提供什么 |
| `openspec/changes/<change-name>/` | 本次准备交付的行为增量 |
| `AGENTS.md` | 项目长期执行规则、Skill 路由和权威来源入口 |
| `openspec/config.yaml` | OpenSpec 的项目上下文、产物规则，以及官方支持的 Apply/Archive 操作约束 |
| `project.config.toml` | 项目技术栈和骨架配置 |
| `spec-workflow.config.toml` | 首次安装或显式重建基础脚本的输入 |
| `scripts/` | 本地确定性检查的唯一实现 |
| `deploy/` | 已验证镜像的生产 Compose 和不含真实秘密的运行时配置示例 |
| `docs/deployment.md`、`docs/secret-management.md` | 上线注入、轮换和泄漏处置说明 |
| `.bootstrap/approvals/sources/` | 与各需求来源路径和内容绑定的未提交人工审批证据 |
| `.bootstrap/approvals/changes/` | 与各 OpenSpec change 规划和契约绑定的未提交人工审批证据 |

需求来源不代表功能已经实现，正式 specs 描述当前行为，change specs 描述本次增量。三者冲突时停止执行，先确认来源和变更范围。

# 组件职责

## OpenSpec

OpenSpec 管理一次 change 的 Explore、Propose、Apply、Verify 和 Archive 生命周期。它负责规格产物和状态，不替代测试、构建或运行环境验证。

Explore 和 Propose 检查需求来源审批；规划与契约完成后，Apply、Verify 和 Archive 检查 change 审批。当前 OpenSpec 只原生读取 Apply 和 Archive 的 operation guidance，因此 `openspec/config.yaml` 只为这两个操作重复加固。

## Skills

| Skill | 使用阶段 |
|---|---|
| `$bootstrap-project` | 项目骨架首次初始化 |
| `$spec-workflow-setup` | 安装或检查 OpenSpec 路由、项目配置和本地脚本 |
| `$spec-to-api-contract` | 从已批准 change 派生 API 契约 |
| `$spec-to-environment-contract` | 从已批准 change 派生环境契约 |
| `$secret-delivery-safety` | 约束秘密分类、仓库外运行时注入、安全示例和泄漏门禁 |
| `$tdd-engineering-workflow` | 按 Red、Green、Refactor、Verify 实现任务 |
| `$project-documentation` | Apply 后增量维护受影响的长期项目文档 |
| `$delivery-verification` | 验证真实交付边界并生成证据 |

`bootstrap-project` 只创建项目骨架，`spec-workflow-setup` 只安装 Spec 工作流。OpenSpec 的具体命令 Skill 由 `openspec config profile` 和 `openspec update` 管理。

## 本地脚本

| 脚本 | 职责 | 修改时机 |
|---|---|---|
| `scripts/spec-approval.py` | 人工批准需求来源和 OpenSpec change；AI 只执行检查 | 审批政策变化 |
| `scripts/verify-secrets.sh` | 检查待提交/已跟踪文件、环境示例、前端产物、Dockerfile 和最终镜像的秘密泄漏 | 敏感变量、构建或部署边界变化 |
| `scripts/verify.sh` | OpenSpec、前后端测试、lint、类型和构建检查 | 基础检查命令或目录变化 |
| `scripts/check-contracts.sh` | 检查所有活动 change 的契约 | 项目首次采用具体契约格式时创建 |
| `scripts/verify-delivery.sh` | 验证 Docker、Nginx、服务网络和关键 GWT | 交付架构或业务验收边界变化 |
| `scripts/archive-check.sh` | 检查指定 change 是否允许归档 | 归档政策变化 |

Skill 中的模板和 `spec-workflow.config.toml` 用于首次生成。安装完成后，项目实际检查逻辑只保存在 `scripts/`，Skill 默认不会覆盖人工修改。配置不代替运行时脚本；脚本加入业务 GWT 后不要使用 `--force` 重建。文档不复制脚本内容。

# 稳定生命周期

## 第零步：初始化工作流

每个项目只执行一次：

- 新项目先调用 `$bootstrap-project` 生成配置和 dry-run；用户在终端批准配置后，才能创建并验证项目骨架；
- 创建 `spec-workflow.config.toml` 并执行 `openspec init`；用户批准 `spec-workflow.config.toml` 和 `openspec/config.yaml` 后，才能用 `$spec-workflow-setup` 安装管理块和本地脚本；
- 审核 `spec-workflow.config.toml` 和 `openspec/config.yaml`；
- 确认项目负责人已经把 `$secret-delivery-safety` 放入可发现的 Skill 目录；工作流不下载、不复制 Skill，只生成或检查项目本地 `scripts/verify-secrets.sh`；
- 确认安装检查、秘密检查、基础质量和交付基线通过；
- 不在这里创建虚假的 PRD 路径。

`AGENTS.md` 中由 `SPEC_WORKFLOW_SETUP` 标记包围的内容是合法扩展。`bootstrap-project` 必须保留该管理块，后续骨架检查不能把它判为漂移。

`bootstrap.py --check` 只比较第一个业务功能之前的精确骨架基线。进入业务开发后，manifest、代码和容器配置归项目所有，不再用 Bootstrap 模板判断漂移；改用工作流安装检查、`scripts/verify.sh` 和 `scripts/verify-delivery.sh`。

两次批准都会先打印待审配置的完整内容，并默认拒绝。用户确认内容正确后输入 `y` 或 `yes`；批准记录绑定配置文件的 SHA-256，配置修改后自动失效。AI 不得执行批准命令或修改 `.bootstrap/approvals/`；到达批准点必须停止，等待用户操作。

## 第一步：准备并批准需求来源

新功能通常使用 `docs/product/` 下的 PRD；Bug、技术债和安全修复可以使用各自的 Markdown 记录。项目负责人运行 `scripts/spec-approval.py approve-source <source-path>`。审批程序使用分页器逐个展示文件；当前文件可以批准、单独编辑、重新查看或退出，批准后才进入下一个文件。

## 第二步：声明需求入口

长期产品来源写入 `AGENTS.md` 和 `openspec/config.yaml`；每个 change 还必须在 proposal 中记录本次实际来源路径。后续 OpenSpec 命令重新读取文件，不依赖聊天上下文。

## 第三步：Explore

先通过本次需求来源审批检查，再读取来源、当前 specs、项目文档和代码，确认歧义、范围、依赖、影响边界及非目标。Explore 不创建 change，也不编码。长期结论写回权威文件。

## 第四步：Propose

为一个最小可交付切片创建 change。规划产物必须记录权威来源路径和对应场景或问题 ID。

## 第五步：派生契约

根据 change 的实际边界调用 API 或环境契约 Skill。契约写入 change 目录，再用 OpenSpec 更新 design 和 tasks。环境契约存在敏感值时紧接着调用 `$secret-delivery-safety`，确认它只由后端或基础设施在运行时从仓库外注入；不存在对应边界时跳过，不创建空契约或虚假秘密。

规划、任务和契约最终确定后，由项目负责人运行 `scripts/spec-approval.py approve-change <change-name>`。程序逐文件分页审阅；需要修改时选择 `e`，只打开当前文件，保存后必须重新查看并批准该文件。全部文件依次批准后才写入整体审批哈希。此后规划或契约内容变化会使批准失效；任务完成勾选和验证报告不会。

## 第六步：TDD 实现

严格校验 change 后逐项实现 tasks。每项任务先分析影响范围，再执行 Red、Green、Refactor、Verify。实现需要未批准行为时返回 Propose，不直接修改需求范围。

Apply 完成后、Verify 开始前调用 `$project-documentation`。它根据已批准 change 和实际实现判断文档影响，只增量更新受影响的开发、架构、部署、运维、API 使用或用户使用文档；没有影响时明确返回 `documentation impact: none`。涉及敏感配置时由 `$secret-delivery-safety` 复核文档只包含名称、外部注入与轮换说明，不包含值。它不修改 PRD、OpenSpec 规划、契约、代码或脚本。

开发模式人工验收仍属于第六步内部门禁。验收使用测试凭据，并确认浏览器、控制台、网络响应和存储没有出现秘密；真实生产秘密不得进入本地验收。

## 第七步：验证交付

OpenSpec Verify 调用 `$delivery-verification`，敏感配置适用时同时调用 `$secret-delivery-safety`，独立复核文档影响，再执行秘密检查、基础质量检查和本地 Docker 交付检查。文档结论、命令、环境、结果和脱敏失败证据写入 `verification-report.md`。缺失或与实现矛盾的必需文档会阻止 PASS。全部必需检查通过时才写入唯一的：

```text
Final status: PASS
```

## 第八步：归档

先运行本地归档门禁。通过后才调用 OpenSpec Archive，同步 delta specs，保留规划、契约和验证报告，并严格校验正式 specs 与归档记录。

归档门禁通过后，只有经过验证的 `ADDED` 或无歧义 `MODIFIED` Requirement，且与正式 spec 没有冲突时，Archive 才自动同步并归档，不再重复询问。存在冲突、`REMOVED`、能力退役、有歧义的 `RENAMED`、未完成任务或验证不完整时，必须在写入正式 specs 前停止并等待人工确认。

# 调用关系

```text
Approved source → Explore → Propose → Contracts → Secret boundary → Approved change
                                                    ↓
                                                TDD Apply
                                                    ↓
                                      project-documentation
                                                    ↓
                              verification-report ← Verify
                                                    ↓
                                archive-check.sh → Archive → openspec/specs/
```

来源审批回答“为什么改”，change 审批回答“这次具体改什么”，机器验证回答“代码是否实现了已批准 change”。三类证据互不替代。

```text
日常开发 → scripts/verify.sh → scripts/verify-secrets.sh
第七步   → scripts/verify.sh + scripts/verify-delivery.sh（两者按边界调用 verify-secrets.sh）
第八步   → scripts/archive-check.sh → 两个验证脚本
```

# 当前边界

本工作流只负责本地开发、Docker 交付验证和 OpenSpec 归档。是否允许合并到 `main` 属于后续独立设计的 CI 工程，不绑定 GitHub Actions。

未来修改技术栈、Docker 拓扑或检查工具时，只调整项目配置、对应脚本和 Skill。八步生命周期保持不变。

# 复用边界

```text
bootstrap-project
    创建项目骨架

spec-workflow-setup
    安装 OpenSpec 路由、显式项目配置和本地脚本

项目本地 scripts/
    保存当前项目真实检查逻辑

六个工程 Skills
    提供契约、秘密安全、TDD、项目文档和交付验证能力

OpenSpec
    管理一次 change 的生命周期
```

新项目复用 Skill 和模板，不直接复制其他项目的脚本。安装后只修改当前项目的配置与脚本；出现第二种真实技术栈后，再为 Skill 增加新的模板，不在一个脚本里堆叠万能条件。
