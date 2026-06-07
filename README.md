# 圆桌群聊 · Roundtable

> 让乔布斯、费曼、张一鸣在同一张桌子前讨论你的问题。

基于[女娲 Skill 造人术](https://github.com/alchaincyf/nuwa-skill)构建的多 Agent 群聊系统。将 22 位名人的思维方式蒸馏为可运行的 AI Skill，让多个角色围绕同一主题讨论、交锋、收敛——生成结构化报告。

## 架构

```
浏览器 (Vue 3) ──SSE──→ FastAPI (server.py)
                           │
                    ┌──────┴──────┐
                    │  orchestrator │  固定程序，不依赖 LLM
                    │  (群聊主持人)  │  5 轮 prompt 编排
                    └──────┬──────┘
                           │  逐角色构建 prompt
                           │  + system message (protocol + SKILL.md)
                           ▼
                    ┌──────────────┐
                    │   LLM API    │  每个角色独立调用
                    │ (OpenAI 兼容) │  无状态，无上下文记忆
                    └──────┬──────┘
                           │  JSON Response（仅 content 字段）
                           ▼
                    ┌──────────────┐
                    │  validator   │  解析 + 校验
                    └──────────────┘
```

**核心设计**：角色扮演规范由精简的 `character-agent-protocol.md` 定义，注入每个 LLM 调用的 system message。角色 Agent 仅需遵守 3 条基本规则（第一人称、角色风格、不说套话），无需输出元数据。主持 Agent 负责流程推进和调研调度。

## 快速开始

### 方式一：Web UI（推荐）

```bash
# 终端 1：启动后端
cd group-chat
pip install -r requirements.txt
python server.py          # → http://localhost:8520

# 终端 2：启动前端
cd frontend
npm install
npm run dev               # → http://localhost:5173
```

打开浏览器，配置 API Key → 选择角色 → 输入主题 → 开始圆桌讨论。

### 方式二：Python API

```python
from group_chat.orchestrator import GroupChatOrchestrator
from group_chat.llm_client import generate_chat_completion
from group_chat.response_validator import parse_character_response
from group_chat.models import ModelConfig
import asyncio

async def run():
    config = ModelConfig(
        api_key="sk-xxx",
        base_url="https://api.deepseek.com",
        model_id="deepseek-chat",
        temperature=0.8, max_tokens=4096,
    )
    orch = GroupChatOrchestrator(
        topic="要不要做独立开发者",
        characters=["Naval", "Paul Graham", "费曼"],
    )
    orch.setup()
    print(orch.format_opening())

    for r in range(1, 6):
        for i, name in enumerate(orch.speaking_order, 1):
            prompt = orch.build_prompt(r, i)
            raw = await generate_chat_completion(config, prompt)
            parsed = parse_character_response(raw)
            orch.handle_response(r, name, parsed.model_dump())
        orch.state.rounds_completed = r
        if orch.check_convergence()[0]:
            break

    json_path, report_path = orch.finalize()
    print(orch.format_convergence_display())

asyncio.run(run())
```

## 项目结构

```
v2/
├── frontend/                        # Vue 3 + Vite Web 前端
│   └── src/
│       ├── components/              # 6 个组件（导航/角色/对话/状态/配置/蒸馏）
│       ├── composables/useChat.js   # 前端状态管理中心
│       └── data/index.js            # API 客户端（20+ 端点）
│
├── group-chat/                      # Python 后端
│   ├── server.py                    # FastAPI 服务（8520 端口，SSE 流式）
│   ├── orchestrator.py              # 群聊主持人（固定程序，prompt 已精简）
│   ├── session_service.py           # 会话管理 + system message 组装
│   ├── llm_client.py                # OpenAI 兼容 LLM 客户端
│   ├── response_validator.py        # LLM JSON 响应解析校验
│   ├── config.py                    # 角色注册表 + 话题预设 + 自动发现
│   ├── research_agent.py            # 调研调度器（审批/拆解/搜索/注入）
│   ├── web_search.py                # DDG 搜索 + LLM 知识库回退
│   ├── report_generator.py          # Markdown 报告生成
│   ├── storage.py                   # 安全文件 I/O
│   ├── security_utils.py            # 密钥脱敏 + 路径防越界
│   ├── skill_validator.py           # SKILL.md 结构校验
│   ├── debug_log.py                 # 调试日志（终端 + 文件双输出）
│   ├── models.py                    # Pydantic 数据模型
│   ├── requirements.txt
│   ├── character-agent-protocol.md  # 角色 Agent 行为准则（注入 system message）
│   ├── interaction-design.md        # 主持 ↔ 角色通信协议
│   ├── conversation_logs/           # JSON 对话日志
│   ├── reports/                     # Markdown 报告
│   └── tests/                       # pytest 单元测试
│
├── character/                       # 22 位角色 Skill
│   ├── steve-jobs-perspective/      # 乔布斯
│   ├── elon-musk-perspective/       # 马斯克
│   ├── feynman-perspective/         # 费曼
│   ├── naval-perspective/           # Naval
│   └── ... (共 22 位)
│       ├── SKILL.md                 # 7 层心智操作系统
│       └── references/              # 调研原始数据
│
├── nuwa-skill-main/                 # 女娲造人框架（生成 SKILL.md）
└── 项目文件作用清单.md               # 完整文件作用参考
```

## 可用角色（22 位）

| 分类 | 角色 |
|------|------|
| 科技商业 | 乔布斯、马斯克、张一鸣、马化腾、雷军、Sam Altman |
| 投资决策 | 芒格、Naval、塔勒布、Paul Graham |
| 科学思维 | 费曼、Ilya Sutskever、Karpathy |
| 产品文化 | 马云、蔡浩宇、刘伟 |
| 其他 | 特朗普、孙宇晨、MrBeast、张雪峰、张小龙、X Mastery Mentor |

**新增角色**：在 `character/` 下新建 `{name}-perspective/SKILL.md` 即可，无需修改代码。也可通过 Web UI 的「蒸馏新角色」功能由 AI 自动生成。

## 讨论流程（固定 5 轮）

每轮所有角色按顺序发言，发言规则仅 3 条：**用第一人称"我"、符合角色风格、不说套话**。字数上限为建议值（R1: 500 字, R2: 600 字, R3-5: 500 字），需要详细解释时可适当超过，不设下限。

每轮一位角色发言后，被点名的其他角色可做一次简短补充回应（`_maybe_supplement`）。

## 调研功能

调研请求由主持 Agent 统一管理和调度（通过 `research_agent.py`），不再由角色 Agent 单独发起。流程：审批 → 拆解搜索维度 → DuckDuckGo 真实搜索（3s 超时，失败回退 LLM 知识库） → 结果注入后续轮次的上下文公告。

## API 端点（核心）

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/characters` | GET | 获取所有角色 |
| `/api/chat/start` | POST | 创建新会话 |
| `/api/chat/{id}/stream` | GET | SSE 流式讨论 |
| `/api/chat/{id}/next-round` | POST | 触发下一轮（非流式） |
| `/api/chat/{id}/finalize` | POST | 结束会话 + 生成报告 |
| `/api/chat/{id}/append` | POST | 追加问题 |
| `/api/chat/{id}/add-characters` | POST | 新增角色加入 |
| `/api/conversations` | GET | 历史对话列表 |
| `/api/reports` | GET | 报告列表 |
| `/api/distill` | POST | 蒸馏新角色 |
| `/api/model/test` | POST | 测试模型连接 |
| `/api/health` | GET | 健康检查 |

## 技术要点

- **主持人**：纯固定程序，不调 LLM 做流程决策
- **角色 Agent**：`character-agent-protocol.md` + SKILL.md 全文注入 system message。协议已精简为 3 条基本规则，角色只需自然发言，无需输出元数据（如心智模型、立场变化标记等）
- **输出格式**：角色 Agent 仅返回 `{"content": "发言内容"}` 一个字段，无额外负担
- **prompt 精简**：每轮 prompt 仅含 3 条发言规则 + 字数建议，轮次管理由主持 Agent 负责
- **流式输出**：SSE 逐 token 推送，前端展示 thinking 阶段动画
- **调研**：DDG 真实搜索 + LLM 知识库回退，45s 总超时，由主持 Agent 统一调度
- **输出**：每场讨论生成 JSON 日志 + Markdown 报告，支持追加续聊

## License

MIT
