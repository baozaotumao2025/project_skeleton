# Todo Demo 产品需求

本目录是 Todo Demo 的唯一产品需求来源。API、环境、实现和测试必须由已批准的能力 PRD 派生。

本目录作为来源时，审批状态以 `python3 scripts/spec-approval.py check-source docs/product` 的结果为准。

| 能力 | PRD | GWT |
|---|---|---|
| Todo 列表 | [capabilities/todo-list/prd.md](capabilities/todo-list/prd.md) | TODO-LIST-001～002、TODO-ERROR-001 |
| 创建 Todo | [capabilities/todo-create/prd.md](capabilities/todo-create/prd.md) | TODO-CREATE-001～003 |
| 切换状态 | [capabilities/todo-status/prd.md](capabilities/todo-status/prd.md) | TODO-TOGGLE-001 |
| 删除 Todo | [capabilities/todo-delete/prd.md](capabilities/todo-delete/prd.md) | TODO-DELETE-001 |
| 可靠性与持久化 | [capabilities/todo-reliability/prd.md](capabilities/todo-reliability/prd.md) | TODO-ERROR-002、TODO-PERSIST-001 |

产品目标和总体边界见 [overview.md](overview.md)，跨能力规则见 [shared-rules.md](shared-rules.md)。
