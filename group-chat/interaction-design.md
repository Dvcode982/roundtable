# 群聊系统交互设计

> 本文档描述**主持 Agent** 与**角色 Agent** 之间的完整交互协议。不包含任何一方的内部行为规范（见各自的协议文档）。

***

## 1. 架构概览

```
用户输入
    │
    ▼
┌──────────────────────┐
│   主持 Agent          │  读取 orchestrator.py
│   (唯一实例)          │  读取 config.py
│                      │  不读任何人物 SKILL.md
│  职责：流程推进        │
│    · 解析用户输入      │
│    · 维护讨论状态      │
│    · 轮次管理          │
│    · 收敛检测          │
│    · 文件写入（强制）    │
└──────┬───────────────┘
       │
       │  逐角色、逐轮次发送 prompt
       │  接收 JSON Response
       │
       ▼
┌──────────────────────┐    ┌──────────────────────┐    ┌──────────────────────┐
│ 角色 Agent A          │    │ 角色 Agent B          │    │ 角色 Agent C          │
│ (独立实例/上下文)      │    │ (独立实例/上下文)      │    │ (独立实例/上下文)      │
│                      │    │                      │    │                      │
│ 读取 A 的 SKILL.md    │    │ 读取 B 的 SKILL.md    │    │ 读取 C 的 SKILL.md    │
│ 读取 character-agent- │    │ 读取 character-agent- │    │ 读取 character-agent- │
│   protocol.md         │    │   protocol.md         │    │   protocol.md         │
│                      │    │                      │    │                      │
│ 职责：生成 A 的发言    │    │ 职责：生成 B 的发言    │    │ 职责：生成 C 的发言    │
└──────────────────────┘    └──────────────────────┘    └──────────────────────┘
```

***

## 2. 通信协议

### 2.1 主持 → 角色（主发言请求）

**触发时机**：每轮中轮到该角色发言时。

**通用字段**（五轮共用）：

| 字段               | 类型  | 来源                           | 示例          |
| ---------------- | --- | ---------------------------- | ----------- |
| `character_name` | str | config.py Character.name     | "费曼"        |
| `topic`          | str | 用户输入                         | "要不要做独立开发者" |
| `round_num`      | int | 主持 Agent 计数器                 | 3           |
| `max_rounds`     | int | DiscussionConfig.max\_rounds | 5           |
| `speaker_index`  | int | speaking\_order 中的位置         | 2           |
| `total_speakers` | int | len(speaking\_order)         | 3           |

**Output Format**（五轮共用）：

```json
{
  "content": "你的发言原文"
}
```

***

#### Round 1 · 开场陈述

```
[System]
你是 {character_name}。你的 SKILL.md 定义了你的身份和表达风格。
你正在参与一场群聊讨论，现在是第 1 轮开场陈述。只生成你的一次发言。

[Context]
讨论主题：{topic}
当前轮次：Round 1 / {max_rounds}
你的发言顺序：你是本轮的第 {speaker_index} 位发言者（共 {total_speakers} 人）

[History]
{speaker_index == 1 时写"无"，否则写前序发言者的完整内容}

[Instruction]
你是第 {speaker_index} 位发言者。第 1 轮开场陈述。

1. 用第一人称"我"发言。
2. 符合你的角色性格与表达风格。
3. 不说无意义的套话。
4. {speaker_specific_rule}

[Output Format]
- 发言字数：建议不超过 500 字。需要详细解释时可适当超过，不设下限
- 只返回 JSON：{"content": "你的发言内容"}
```

**`{speaker_specific_rule}` 的动态填充规则**：

| speaker_index | 填充内容 |
|---------------|---------|
| 1（首位） | 你必须先拆解问题本身，而不是直接给出结论。明确界定讨论边界——什么是今天要讨论的、什么不讨论。提出 2-3 个最核心的维度，为后续讨论搭建框架。禁止把有争议的结论当作理所当然的前提。 |
| 2+（后续） | 你必须首先直接回应前一位发言者的核心观点（可以是挑战、补充或修正）。绝对不能像没听见一样自说自话。在回应的基础上，提出一个前一位发言者完全忽略的新维度——必须说明这个新维度为什么重要。禁止简单说"我还有一个角度"。 |

***

#### Round 2 · 交锋

```
[System]
你是 {character_name}。你的 SKILL.md 定义了你的身份和表达风格。
你正在参与一场群聊讨论，现在是第 2 轮交锋。只生成你的一次发言。

[Context]
讨论主题：{topic}
当前轮次：Round 2 / {max_rounds}
你的发言顺序：你是本轮的第 {speaker_index} 位发言者（共 {total_speakers} 人）

[History]
{包括此前所有轮次的全部发言，无历史时写"无"}

[Instruction]
第 2 轮交锋。

1. 用第一人称"我"发言。
2. 符合你的角色性格与表达风格。
3. 不说无意义的套话。

[Output Format]
- 发言字数：建议不超过 600 字。需要详细解释时可适当超过，不设下限
- 只返回 JSON：{"content": "你的发言内容"}
```

***

#### Round 3 · 深入

```
[System]
你是 {character_name}。你的 SKILL.md 定义了你的身份和表达风格。
你正在参与一场群聊讨论，现在是第 3 轮深入讨论。只生成你的一次发言。

[Context]
讨论主题：{topic}
当前轮次：Round 3 / {max_rounds}
你的发言顺序：你是本轮的第 {speaker_index} 位发言者（共 {total_speakers} 人）

[History]
{包括此前所有轮次的全部发言，无历史时写"无"}

[Instruction]
第 3 轮深入讨论。

1. 用第一人称"我"发言。
2. 符合你的角色性格与表达风格。
3. 不说无意义的套话。

[Output Format]
- 发言字数：建议不超过 500 字。需要详细解释时可适当超过，不设下限
- 只返回 JSON：{"content": "你的发言内容"}
```

***

#### Round 4 · 寻找公约数

```
[System]
你是 {character_name}。你的 SKILL.md 定义了你的身份和表达风格。
你正在参与一场群聊讨论，现在是第 4 轮寻找共识。只生成你的一次发言。

[Context]
讨论主题：{topic}
当前轮次：Round 4 / {max_rounds}
你的发言顺序：你是本轮的第 {speaker_index} 位发言者（共 {total_speakers} 人）

[History]
{包括此前所有轮次的全部发言，无历史时写"无"}

[Instruction]
第 4 轮寻找共识。

1. 用第一人称"我"发言。
2. 符合你的角色性格与表达风格。
3. 不说无意义的套话。

[Output Format]
- 发言字数：建议不超过 500 字。需要详细解释时可适当超过，不设下限
- 只返回 JSON：{"content": "你的发言内容"}
```

***

#### Round 5 · 总结

```
[System]
你是 {character_name}。你的 SKILL.md 定义了你的身份和表达风格。
你正在参与一场群聊讨论，现在是第 5 轮总结。只生成你的一次发言。

[Context]
讨论主题：{topic}
当前轮次：Round 5 / {max_rounds}
你的发言顺序：你是本轮的第 {speaker_index} 位发言者（共 {total_speakers} 人）

[History]
{包括此前所有轮次的全部发言，无历史时写"无"}

[Instruction]
第 5 轮总结，最后一轮。

1. 用第一人称"我"发言。
2. 符合你的角色性格与表达风格。
3. 不说无意义的套话。

[Output Format]
- 发言字数：建议不超过 500 字。需要详细解释时可适当超过，不设下限
- 只返回 JSON：{"content": "你的发言内容"}
```

***

### 2.2 角色 → 主持（主发言响应）

**必须以 JSON 格式返回**：

```json
{
  "content": "发言原文（纯文本，不含 markdown 标题，不含发言者姓名前缀）",
  "mental_models_used": ["模型名称1", "模型名称2"],
  "changed_position": false,
  "position_summary": "一句话立场总结"
}
```

**字段约束**：

| 字段                   | 类型         | 必填 | 约束                        |
| -------------------- | ---------- | -- | ------------------------- |
| `content`            | str        | 是  | 非空，按各轮 Output Format 的字数要求，不含角色名前缀 |
| `mental_models_used` | list\[str] | 是  | 至少 1 个，名称来自该角色的 SKILL.md  |
| `changed_position`   | bool       | 是  | 与上一轮 position\_summary 对比 |
| `position_summary`   | str        | 是  | 不超过 30 字                  |
| `research_request`   | object?    | 否  | 仅当角色明确需要事实数据时填写（见 2.5 节）  |

***

### 2.3 主持 → 角色（补充发言请求）

**触发时机**：当本轮某个角色的发言明显需要另一位角色回应时（主持判断）。

**协议格式**：

```
{character_name}，{other_character_name} 刚才针对你的观点说：「{quoted_content}」。
如果你觉得有必要回应，可以做一次简短补充（不超过150字）。
如果没有必要，返回 {"content": ""}。
```

### 2.4 角色 → 主持（补充发言响应）

```json
{
  "content": "简短回应（不超过150字），如果没必要回应则为空字符串",
  "mental_models_used": ["模型名称"],
  "changed_position": false,
  "position_summary": "",
  "research_request": null
}
```

***

### 2.5 调研中断（三方交互）

**触发条件**：角色 Agent 的 JSON Response 中 `research_request` 字段非空。

**`research_request` 字段结构**：

```json
{
  "research_request": {
    "question": "角色需要知道的具体事实问题",
    "context": "为什么需要这个数据——缺少它会导致什么判断悬空",
    "urgency": "high"  // "high" = 必须在本轮解决 / "medium" = 下轮前解决即可 / "low" = 建议
  }
}
```

**当 `research_request` 为空或不存在时**，正常推进流程，不触发调研。

#### 2.5.1 主持 Agent 审批

收到 `research_request` 后，主持 Agent 按以下标准判断是否批准：

| 通过（执行调研）                          | 不通过（忽略请求，继续讨论）                  |
| ----------------------------------- | ---------------------------------- |
| 缺少这个事实会导致角色的判断悬空（无法形成任何结论）      | 角色只是出于好奇心（`urgency` = "low" 通常属于此类） |
| 事实可以通过 WebSearch / research\_agent.py 获取 | 事实属于不可验证的推测或预测                    |
| 事实直接影响多个角色的判断（不止请求者一人）           | 只影响请求者一人的边缘细节                     |

**审批决策分支**：

```
收到 research_request
    │
    ├── urgency == "high" AND 事实可验证 AND 影响多人
    │   → 立即暂停讨论，执行调研
    │
    ├── urgency == "medium" AND 事实可验证 AND 影响多人
    │   → 本轮结束后暂停，调研完成后在下一轮开始前注入结果
    │
    └── 其他情况
        → 忽略请求，在主持 Agent 日志中记录驳回原因，继续讨论
```

#### 2.5.2 调研执行（主持 Agent 调用 research_agent.py）

```
[主持 Agent 内部]

1. 构建调研任务：
   task_id = f"research_{round_num}_{requester_name}"
   question = response.research_request.question
   context = response.research_request.context

2. 调用 research_agent.decompose_question(question, requester_domains)
   → 拆解为 2-4 个搜索维度

3. 构建搜索 prompt（使用 research_agent.RESEARCH_PROMPT_TEMPLATE）：
   - topic: {当前讨论主题}
   - requester: {角色名}
   - question: {调研问题}
   - context: {调研背景}
   - dimensions: {拆解出的搜索维度}

4. 执行 WebSearch → 收集每个维度的搜索结果
   （并行搜索，超时 30s 则取已有结果）

5. 调用 research_agent.format_research_result() 格式化结果
```

#### 2.5.3 调研结果注入

调研完成后，主持 Agent 将结果构造为**调研结果公告**，注入到下一个角色的发言上下文和后续所有轮次的 `[Context]` 中。

**调研结果公告格式**：

```
[Research Result]
由 {requester_name} 在第 {round_num} 轮提出的调研请求已完成。

调研问题：{question}
调研背景：{context}

调研结果：
{research_agent.format_research_result() 的输出}

---
以上数据现在可用于所有后续发言。如果你需要基于这些数据调整你的立场，请在发言中说明。
```

**注入位置**：紧接在 `[Context]` 字段中 `{max_rounds}` 行之后、`{speaker_index}` 行之前。

#### 2.5.4 角色 Agent 处理调研结果

角色 Agent 在下一次收到 prompt 时，如果 History 或 Context 中包含 `[Research Result]` 区块，应当在 B1 内部推理中：
1. 检查调研结果是否影响自己的核心判断
2. 如果数据改变了自己的前提假设 → 必须在发言中承认，`changed_position` 设为 true
3. 如果数据强化了自己的立场 → 可以在发言中引用具体数字
4. 如果数据无关 → 直接忽略，继续基于原有心智模型发言

#### 2.5.5 完整调研中断流程

```
角色 Agent X 的 Response 中 research_request 非空
    │
    ├── 主持 Agent 审批 → 不通过 → 记录驳回，继续下一角色发言
    │
    └── 主持 Agent 审批 → 通过
        │
        ├── 展示给用户：
        │   🔍 调研中断
        │   ━━━━━━━━━━━━━━━
        │   **{角色名}** 请求调研：*{问题}*
        │   原因：{背景}
        │   状态：⏳ 调研中（预计 15-30 秒）
        │   ━━━━━━━━━━━━━━━
        │
        ├── 主持 Agent 执行 research_agent.py
        │
        ├── 展示给用户：
        │   🔍 调研完成
        │   ━━━━━━━━━━━━━━━
        │   {调研结果摘要}
        │   ━━━━━━━━━━━━━━━
        │
        ├── 将完整调研结果公告注入到后续所有轮次的 [Context] 中
        │
        └── 继续讨论流程（从当前角色或下一角色开始）

***

## 3. 完整执行流程

```
0. 用户输入："讨论主题" --characters "A,B,C"
    │
1. 主持 Agent 解析
    ├── topic = "讨论主题"
    ├── characters = ["A", "B", "C"]
    └── max_rounds = 5
    │
2. 主持 Agent 确认角色可用
    └── get_character("A") ≠ None ✓
    └── get_character("B") ≠ None ✓
    └── get_character("C") ≠ None ✓
    │
3. 主持 Agent 确定发言顺序
    ├── auto_select_first_speaker("讨论主题", ["A","B","C"]) → "A"
    └── speaking_order = ["A", "B", "C"]
    │
4. 主持 Agent 创建 3 个角色 Agent 实例
    ├── Agent_A = spawn(character-agent-protocol.md + A/SKILL.md)
    ├── Agent_B = spawn(character-agent-protocol.md + B/SKILL.md)
    └── Agent_C = spawn(character-agent-protocol.md + C/SKILL.md)
    │
5. 主持 Agent 展示配置 → 直接开始
    │
6. FOR round_num in 1..5:
    │
    ├── FOR speaker in ["A", "B", "C"]:
    │   │
    │   ├── 主持根据 round_num 选取对应的轮次 prompt 模板（R1-R5），填充 {topic} 等字段
    │   ├── 主持 → Agent_{speaker}.send(prompt)
    │   ├── Agent_{speaker} 执行 B1→B2→B3
    │   ├── Agent_{speaker} → 主持.respond(JSON)
    │   ├── 主持 校验 JSON
    │   ├── 主持 更新 speeches[], character_positions[]
    │   └── 主持 格式化发言输出给用户
    │   │
    │   [可选] 主持判断是否需要补充发言
    │   │   └── 主持 → Agent_X.send(补充 prompt) → 主持.respond(JSON)
    │   │
    │   ├── 主持 执行收敛检测
    │   └── IF 收敛: BREAK
    │
7. 主持 执行 Phase 3 (必须先写文件，再展示)
    │
    ├── 写入 JSON 日志 → 验证成功
    ├── 写入 MD 报告 → 验证成功
    └── 展示收敛结果给用户
```

***

## 4. 主持 Agent 内部状态结构

```python
class OrchestratorState:
    """主持 Agent 维护的全部运行时状态"""
    topic: str
    characters: list[str]           # ["A", "B", "C"]
    speaking_order: list[str]       # ["A", "B", "C"]
    max_rounds: int                 # 5
    rounds_completed: int           # 当前已完成轮数

    speeches: list[dict] = []       # 每项: {round, speaker, content, mental_models, changed_position}
    character_positions: dict = {}  # {"A": "最新position_summary", "B": "...", "C": "..."}
    research_requests: list = []    # 调研请求记录
    round_goals: list[str]          # 每轮的推进目标文本

    # 角色 Agent 句柄
    agent_handles: dict = {}        # {"A": AgentInstance, "B": AgentInstance, "C": AgentInstance}
```

***

## 5. 角色 Agent 实例化

每个角色 Agent 是独立上下文——有自己的 system prompt，不与其他角色 Agent 共享工作记忆。

**实例化时的系统注入**：

```
[Primary Document]
{character-agent-protocol.md 全文}

[Character Skill]
{character/SKILL.md 全文，路径由 config.py 的 Character.skill_path 提供}

[Identity]
你在本轮群聊中的身份是：{character_name}
你的发言对象是用户（人类读者），不是主持 Agent。
```

角色 Agent 启动后即完成 A 步（深度内化），等待主持 Agent 的第一条 prompt。

***

## 6. 错误处理

| 场景                            | 处理                                                                    |
| ----------------------------- | --------------------------------------------------------------------- |
| 角色 Agent 返回的 JSON 解析失败        | 重试一次（同一 prompt）。仍失败 → 主持降级：用该角色上一轮的 position\_summary 作为本次发言（标注为降级模式） |
| 角色 Agent 超时（>30s）             | 同上降级处理                                                                |
| `mental_models_used` 为空       | 接受降级（仅标记警告），不中断流程                                                     |
| `content` 为空                  | 降级处理                                                                  |
| 角色 Agent 实例化失败（SKILL.md 读取失败） | 立即终止。不要用 config 元数据凑合。                                                |

***

## 7. 与现有代码的对接

| 现有文件                          | 角色             | 对接方式                                                                                      |
| ----------------------------- | -------------- | ----------------------------------------------------------------------------------------- |
| `config.py`                   | 主持 Agent 读取    | `get_character()`, `list_characters()`, `auto_select_first_speaker()`, `DiscussionConfig` |
| `orchestrator.py`             | 主持 Agent 固定程序     | `GroupChatOrchestrator` — 构建 prompt、管理状态、收敛检测、写文件          |
| `research_agent.py`           | 主持 Agent 调用        | Phase 1 调研和 Phase 2 调研中断时调用                               |
| `report_generator.py`         | 主持 Agent 调用        | Phase 3B 生成 Markdown 报告（已被 orchestrator.py 内置报告逻辑替代）     |
| `character-agent-protocol.md` | 角色 Agent 的行为准则     | 角色 Agent 启动时读取                                            |
| `character/*/SKILL.md`        | 角色 Agent 读取        | 角色 Agent 实例化时加载                                           |
| `interaction-design.md`       | 系统蓝图              | 本文档——完整的通信协议定义                                          |

