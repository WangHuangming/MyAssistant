# Multi-Agent Trading System 多 Agent 管理分析

分析对象：`F:\Projects\Multi_Agent_Trading_System`

分析日期：2026-07-15

## 1. 结论摘要

这个项目最有价值的部分不是“用了 LangGraph”，而是它已经形成了一个清晰的分层模型：

```text
周期调度器
  -> Portfolio Agent（顶层协调者）
    -> Token Team Manager（团队协调者）
      -> Data -> Strategy -> Risk -> Order（固定流水线）
```

这对 MyAssistant 的直接启示是：Orchestrator 不应亲自实现 Gmail、Memory、SkillOpt、Eval、Git 的业务逻辑，而应负责注册、选择、调度、确认、追踪和聚合结果。每个下游 Agent 应有统一协议，并将实际副作用交给确定性工具。

不过，MATS 当前实现仍是一个早期原型。它的 Agent 通信依赖字符串解析，共享状态的并行合并容易重复或覆盖数据，依赖在模块导入和 Agent 构造时创建，测试目前无法正常收集。仓库里的 Harness 重构文档比当前代码成熟，其中“Agents decide, Harness governs, Adapters execute, Analytics evaluate”最值得 MyAssistant 采用。

建议吸收其架构思想和 Harness 约束，不直接复制其 Agent 基类、字符串消息格式或并行状态合并实现，也暂时不为 MyAssistant 引入 LangGraph。

## 2. 当前代码中的多 Agent 管理

### 2.1 配置驱动的 Agent 拓扑

`src/config/trading_config.yaml` 定义：

- 顶层 Portfolio Manager。
- BTC、SOL、DOGE 三个团队。
- 每个团队包含 Data、Strategy、Risk、Order 四种 Agent。
- 团队内部执行顺序为 `Data -> Strategy -> Risk -> Order`。
- Graph 入口为 `portfolio`。

`AgentFactory` 将配置里的 Agent 类型映射到具体类。`TeamManager` 根据配置创建团队内部 Agent，因此增加同构团队时不需要修改主图代码。

这是一种有效的“角色模板 + 配置实例化”模式。它适合大量结构相同、参数不同的团队。

### 2.2 两级协调结构

顶层 `PortfolioAgent` 负责：

- 初始化本轮任务。
- 找出所有 Team Manager。
- 并发运行各团队。
- 汇总各分支状态。

`TeamManager` 负责：

- 管理一个交易标的下的 Agent 集合。
- 按配置顺序调用 Data、Strategy、Risk、Order。
- 标记团队工作流开始和结束。

这种结构避免顶层协调者理解每个领域步骤。对 MyAssistant 可映射为：

```text
Orchestrator
  -> Gmail
  -> Maintenance
       -> Memory
       -> SkillOpt
       -> Eval Gate
       -> Git
```

Gmail 是用户业务请求；Memory、SkillOpt、Eval、Git 是控制面维护链。二者不应共用同一套授权策略。

### 2.3 共享状态

MATS 使用 `AgentState` TypedDict，集中保存：

- `messages`
- `message_history`
- `task_status`
- `parallel_tasks`
- `trading_teams`
- `current_agent`
- `current_workflow`

优点是所有节点使用同一个状态契约，Graph 可以按状态决定下一节点。

问题是当前状态同时承担消息总线、执行游标、审计记录和领域结果四种职责。类型也较宽，例如 `Dict[str, bool]` 和 `Dict[str, Dict[str, bool]]` 无法表达每类结果的真实结构。

MyAssistant 应保留“统一状态契约”，但拆分为：

```text
Request       用户请求与来源
Intent        路由决定
Result        标准结果
Workflow      维护工作流状态机
Event         追加式审计事件
Context       工具与存储依赖
```

不要建立一个包含所有数据的万能字典。

### 2.4 并发模型

MATS 在 Portfolio Agent 中使用：

```python
results = await asyncio.gather(
    *[
        manager.process(copy.deepcopy(state))
        for manager in pending_tasks
    ]
)
```

每个团队获得独立状态副本，完成后由 Portfolio Agent 合并 `messages`、`message_history`、`task_status` 和 `trading_teams`。

值得借鉴的是“并行前复制隔离，结束后集中归并”。但当前实现不能直接复用：

- 每个结果都带有完整初始消息，`extend` 可能重复已有消息。
- `task_status.update` 和 `trading_teams.update` 是最后写入者覆盖，不是显式 reducer。
- `current_agent` 和 `current_workflow` 没有定义并行后的语义。
- `asyncio.gather` 未设置分支级错误隔离，一个异常可能使整批失败。

MyAssistant 第一阶段只应并行运行相互独立、只读、声明为 concurrency-safe 的调用。每个 Agent 返回增量 `Result`，Orchestrator 使用字段级 reducer 聚合，禁止合并完整上下文副本。

### 2.5 消息协议

MATS 使用 `AIMessage` 承载如下文本：

```text
TO: BTC Risk Agent
SIGNAL: BUY
PRICE: 50000
STRATEGY: BOLLINGER
ACTION: Assess risk and proceed with order
```

下游 Agent 再用 `split("\n")` 和 `startswith(...)` 解析。这看起来像 Agent 对话，但实际上是确定性字符串协议，并没有 LLM 参与。

这个模式不适合 MyAssistant：字段顺序、冒号、大小写或正文内容变化都可能破坏解析。应使用 dataclass/Pydantic 等结构化对象；自然语言只用于最终展示和 LLM 提示，不作为 Agent 间权威协议。

### 2.6 生命周期与持续运行

`run_continuous_workflow` 每轮：

1. 调用 LangGraph chain。
2. 保留最后 10 条 messages 和最后 50 条历史。
3. 重置执行状态。
4. 等待配置的时间间隔。
5. 失败后等待 5 秒重试。

这提供了简单的周期边界和上下文上限。值得借鉴的是：

- 每轮工作必须有明确边界。
- 历史不能无限增长。
- 周期状态与长期状态应分开。
- 失败不应直接终止常驻服务。

不足是没有 `run_id`、检查点、退避上限、失败分类、幂等键和恢复游标，无法可靠重放某一轮。

## 3. Harness 设计文档中的高价值经验

仓库的 `docs/Harness_design/` 描述的是目标设计，不是当前已经实现的功能。以下思想对 MyAssistant 很有价值。

### 3.1 Agents decide, Harness governs, Adapters execute, Analytics evaluate

这是最值得采用的原则：

- Agent 负责理解目标和产生结构化决策。
- Harness/Orchestrator 负责权限、生命周期、状态、追踪和恢复。
- Adapter/Tool 负责真实外部动作。
- Eval 负责判断结果和候选变更是否合格。

它与 MyAssistant 当前架构完全一致：

```text
Personal Assistant / Agent       理解和路由
Tool Runtime                     Gmail/Git 等真实动作
Eval Gate                        质量和安全判断
Trace + Memory                   证据与长期知识
```

### 3.2 每次运行独立的 Run 目录与 Trace

目标设计为每次 cycle 创建唯一目录，并保存：

- 请求快照。
- 状态快照。
- JSONL trace。
- 日志。
- 产物。

MyAssistant 已有 TraceStore、SessionStore 和 workflow metadata，但缺少统一 `run_id` 将它们关联。建议每个 Orchestrator 请求生成 `run_id`，并让主调用、子 Agent sidechain、工具调用、Eval 报告和 Git workflow 都引用它。

### 3.3 Tool Registry 元数据

Harness 设计为工具声明：

- 名称。
- 参数模式。
- `is_readonly`。
- `repeatable`。

MyAssistant 可以扩展为：

- `read_only`
- `destructive`
- `concurrency_safe`
- `requires_confirmation`
- `idempotency_scope`
- `allowed_agents`

这比让 Agent 根据提示词自行判断权限更可靠。

### 3.4 进度和 Heartbeat

设计文档为耗时工具增加 heartbeat 和结构化进度事件。对 Personal Assistant 同样有价值：Gmail 大批量分类、Eval、SkillOpt、本地模型生成和 Git 检查都可能持续较久。

建议由 Orchestrator 记录：

```text
agent_started
tool_started
tool_progress
tool_heartbeat
tool_completed / tool_failed
agent_completed
```

这会让 Web UI、微信入口和未来语音入口共享同一套进度机制。

### 3.5 同一业务链切换 Adapter

MATS 目标设计强调 live、paper、backtest 使用同一 Graph，只替换 Data 和 Execution Adapter。

对 MyAssistant 的对应经验是：生产 Gmail、Fake Gmail、dry-run Gmail 都应经过同一个 Gmail Agent 和 Orchestrator；CLI、Web、Hermes 也应只替换 Entry Adapter，不复制业务流程。

### 3.6 Skills 是可发现插件，不是 Agent 内部私有方法

目标设计把交易策略从 `StrategyAgent` 中移到独立目录，通过 `SKILL.md` 和稳定代码入口发现。对 MyAssistant 可采用：

```text
skills/<domain>/SKILL.md        自然语言操作知识
src/.../<domain>_agent.py       Agent 适配器
src/.../<domain>_tools.py       确定性动作
eval/<domain>/                  领域评估
```

新增领域时通过注册表接入，不继续扩大 Orchestrator 的条件分支。

## 4. 当前实现中的反例与风险

### 4.1 不应把框架使用等同于智能多 Agent

当前 Agent 没有调用 LLM。`AIMessage` 是固定模板，LangGraph 主要承担确定性流程编排。因此它更接近“有 Agent 命名的异步工作流”。

这不是缺点，但提醒 MyAssistant：只有在需要动态循环、条件图、检查点或复杂并行时才引入 LangGraph。当前 Gmail + 维护链可以先用小型、显式、可测试的 Orchestrator。

### 4.2 BaseAgent 没有强制生命周期模板

BaseAgent 定义 `process`，但各子类直接覆盖它，因此基础日志、前后置钩子和统一错误处理不会自动执行。

MyAssistant 应让公共入口固定，例如：

```python
async def run(...):
    validate()
    trace_start()
    try:
        return await _run(...)
    finally:
        trace_end()
```

子类只实现 `_run`。这样权限和追踪无法被无意绕过。

### 4.3 Agent 自己创建外部依赖

Data、Strategy、Risk、Order Agent 在构造时直接创建 MongoDB、Email 或 Exchange 客户端，配置也在模块导入时加载。这导致：

- 测试导入即产生副作用。
- 无法轻松切换 fake/paper/live adapter。
- 生命周期和连接关闭难以统一管理。
- 配置错误在导入阶段爆炸。

MyAssistant 的 Agent 应通过 `Context` 或构造参数接收 Gmail、Git、存储和 LLM 依赖，并尽量延迟创建。

### 4.4 Risk Agent 不是实际闸门

当前 Risk Agent 始终返回 `LOW / PROCEED`。这说明“设置一个 Risk Agent 名称”并不等于实现安全控制。

MyAssistant 的 Eval Gate 和 Git Agent 必须由代码状态机强制：未经接受的 SkillOpt candidate 无法进入 commit，未经匹配 confirmation ID 的 Git 操作无法执行。不能只依靠 Agent prompt 说“请先评估”。

### 4.5 测试和仓库卫生不足

本次运行 `python -m pytest --collect-only -q` 时，在加载 `conftest.py` 阶段失败：日志模块在导入时尝试写 `logs/trading.log`，触发 `PermissionError`。因此没有得到有效的测试通过证据。

进一步静态检查发现：

- 测试从 `agents.multi_agent_system` 或 `src.agents.multi_agent_system` 导入并未由该模块导出的 Agent 类型。
- 多个测试断言仅检查 `len(messages) >= 0`，无法证明行为正确。
- README 仍包含未解决的 Git 冲突标记。
- `token/` 下存在被 Git 跟踪的运行产物。
- 日志配置在 import 时写文件，导致收集测试也有副作用。

MyAssistant 不应复制该测试结构。应坚持依赖注入、无副作用导入、真实状态转换断言，以及临时目录中的 Git/Gmail fake 集成测试。

## 5. 对 MyAssistant 可直接取用的经验

| MATS 经验 | MyAssistant 用法 | 采用方式 |
|---|---|---|
| 顶层 Agent + Team Manager | Orchestrator + Maintenance | 直接采用分层思想 |
| 配置驱动 AgentFactory | Registry + allowlisted factory | 改造成类型安全注册表 |
| 固定团队流水线 | SkillOpt -> Eval Gate -> Git | 采用显式状态机 |
| 并行团队 | 并行只读 Agent/工具 | 仅在声明 concurrency-safe 后使用 |
| AgentState | Request/Intent/Result/Workflow/Trace 分离 | 不使用万能共享字典 |
| 周期边界和历史裁剪 | session/run 边界与上下文压缩 | 采用 run_id 和保留策略 |
| HarnessSession | Context | 高优先级采用 |
| Tool Registry | Gmail/Git/Memory 工具权限元数据 | 高优先级采用 |
| 每轮 trace 和 artifacts | 每请求 trace、eval、candidate、commit 关联 | 高优先级采用 |
| Heartbeat/progress | Web/微信/语音统一进度事件 | 第二阶段采用 |
| Adapter 切换 | Gmail real/fake/dry-run；entry adapter 切换 | 直接采用 |
| SkillsLoader | Domain Skill registry | 与现有 SKILL.md 合并 |
| LangGraph | 复杂动态维护图 | 暂缓引入 |

## 6. 对现有 Orchestrator 执行计划的建议修订

当前 `2026-07-15-orchestrator-agent-linking.md` 的方向正确。参考 MATS 后，建议执行时增加以下约束。

### P0：第一轮必须加入

1. `Request` 增加 `run_id`；未提供时由 Orchestrator 生成。
2. `Result` 只返回增量结果，不返回完整共享状态。
3. `Handler` 统一使用不可绕过的生命周期包装器，具体 Agent 实现 `_run`。
4. `Registry` 保存 Agent 能力和权限元数据，不只保存 handler 实例。
5. `Workflow Store` 使用显式转换表，禁止 SkillOpt 跳过 Eval Gate 直接进入 Git。
6. 所有外部依赖通过 `Context` 注入；Agent 模块导入不得连接 Gmail、Ollama、Git 或写日志。
7. `Event` 必须同时携带 `run_id`、`session_id`、`agent`、`event_type`、`timestamp`。

### P1：内部链路稳定后加入

1. 为耗时 Agent 和工具增加 heartbeat/progress 事件。
2. 为只读 Agent 增加受控并发；写操作保持串行。
3. 定义字段级 reducer，而不是对 dict 做通用 `update`。
4. 为失败分类：validation、permission、dependency、timeout、tool、internal。
5. 为可重试工具增加幂等键和最大重试次数。

### P2：暂缓

1. LangGraph。
2. 通用事件总线或消息队列。
3. 长驻多进程 Agent 服务。
4. 自动动态生成 Agent 图。

这些能力在只有 Gmail 和维护链时会增加复杂度。等出现多个并行领域、长期后台任务或可恢复分支工作流后再评估。

## 7. 推荐的 MyAssistant 内部拓扑

```text
Entry Adapter
  -> Request(run_id, session_id, source, text, confirmation_id)
  -> Orchestrator
       -> Registry
       -> Permission Gate
       -> Trace + Session + Workflow Stores

       Business route:
         -> Gmail
              -> Gmail deterministic tools

       Maintenance route:
         -> Maintenance
              -> Memory
              -> SkillOpt (candidate only)
              -> Eval Gate (accept/reject)
              -> Git (confirmed accepted artifacts only)

  <- Result(status, text, artifacts, workflow_id, confirmation_id)
```

这个拓扑保留了 MATS 的“顶层协调者 + 团队协调者 + 专业 Agent”优点，同时避免字符串消息协议和万能共享状态。

## 8. 最终判断

MATS 值得学习，但应学习它的分层和其 Harness 重构方向，而不是照搬当前实现。

最值得取用的五点：

1. 顶层 Orchestrator 不理解所有业务细节，团队协调者管理固定领域流水线。
2. Agent 创建和能力声明配置化、注册化。
3. 每次运行有独立 ID、状态、trace 和 artifacts。
4. Agents decide，Harness governs，Adapters execute，Analytics evaluate。
5. 同一业务链通过 Adapter 切换真实、模拟、测试和 dry-run 环境。

最应避免的五点：

1. 用自然语言字符串作为 Agent 间权威协议。
2. 并行分支返回并合并完整共享状态。
3. 在模块导入或 Agent 构造时创建外部连接和写文件。
4. 只有 Agent 名称而没有代码强制的安全闸门。
5. 因为使用了 LangGraph 就假设系统已经具备可靠的多 Agent 管理能力。

对 MyAssistant 当前阶段，最合理的路线仍是先实现小型、类型安全、可追踪、可确认的 Orchestrator；在内部 Agent 链稳定后，再接 Hermes/微信入口，最后根据真实复杂度决定是否需要 LangGraph。
