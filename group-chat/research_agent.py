#!/usr/bin/env python3
"""
群聊调研调度器：当人物在讨论中需要事实数据时，自动启动定向调研。

架构：
1. 接收人物提出的调研问题
2. 判断调研是否必要（通过标准见SKILL.md）
3. 拆解问题为搜索维度
4. 调用 MCP web_search 获取信息
5. 汇总结果返回给所有人

这与女娲本体的Phase 1（6-Agent并行采集）共享底层逻辑，
但调研更聚焦、更快（单个主题而非全维度覆盖）。
"""

from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime
import asyncio
import json

from web_search import search as web_search


@dataclass
class ResearchTask:
    """一个调研任务"""
    id: str
    requester: str              # 哪个角色提出的
    question: str               # 调研问题
    context: str                # 为什么需要
    dimensions: list[str]       # 拆解出的搜索维度
    status: str = "pending"     # pending / approved / searching / done / failed
    results: dict = field(default_factory=dict)
    error: Optional[str] = None


# ============================================================
# 调研通过标准（来自SKILL.md）
# ============================================================

def should_approve_research(task: ResearchTask, conversation_context: str) -> tuple[bool, str]:
    """
    判断是否应该通过一个调研请求。

    通过标准：
    1. 缺少这个事实会导致判断悬空
    2. 事实可以通过WebSearch获取
    3. 事实直接影响多个人的判断

    不通过的情况：
    - 人物只是出于好奇
    - 属于不可验证的推测
    - 只影响一个人的边缘细节
    """
    # 检查是否只是好奇心驱动（关键词检测）
    curiosity_patterns = ["想知道", "好奇", "顺便看看", "了解一下"]
    if any(p in task.question for p in curiosity_patterns):
        return False, "问题属于好奇心驱动，不影响核心判断"

    # 检查是否可验证
    unverifiable_patterns = ["未来", "会不会", "如果", "预测", "趋势"]
    if all(p in task.question for p in unverifiable_patterns[:2]):
        return False, "问题属于不可验证的推测/预测"

    # 默认通过
    return True, "调研通过：该事实影响核心判断"


# ============================================================
# 搜索维度拆解
# ============================================================

def decompose_question(question: str, requester_domain: list[str]) -> list[str]:
    """
    将一个调研问题拆解为2-4个具体的搜索维度。

    拆解策略：
    - 识别问题中的实体（公司名、产品名、人名、市场名）
    - 根据提问人物的擅长领域调整搜索方向
    - 确保每个维度聚焦一个可搜索的具体方向
    """
    dimensions = []

    # 基础维度：数据事实
    if any(kw in question for kw in ["多少", "数量", "价格", "收入", "用户", "规模"]):
        dimensions.append("具体数字与数据")

    # 基础维度：市场/行业背景
    if any(kw in question for kw in ["行业", "市场", "竞品", "对手"]):
        dimensions.append("行业格局与竞品分析")

    # 基础维度：案例参照
    dimensions.append("相关成功/失败案例")

    # 如果人物擅长某个领域，增加该领域维度的深度
    if "产品" in requester_domain:
        dimensions.append("产品体验与用户反馈")
    if "工程" in requester_domain or "技术" in requester_domain:
        dimensions.append("技术实现与约束")
    if "投资" in requester_domain or "商业" in requester_domain:
        dimensions.append("商业模式与财务数据")

    # 去重并限制数量
    seen = set()
    unique = []
    for d in dimensions:
        if d not in seen:
            seen.add(d)
            unique.append(d)

    return unique[:4]  # 最多4个维度


# ============================================================
# MCP web_search 集成
# ============================================================

def build_search_queries(question: str, dimensions: list[str]) -> dict[str, str]:
    """
    将调研问题和维度拆解为具体的搜索查询字符串。

    返回 {维度名: 搜索query} 的字典。
    每个 query 是可直接传给 MCP web_search 工具的搜索字符串。
    """
    queries = {}
    for dim in dimensions:
        if dim == "具体数字与数据":
            queries[dim] = f"{question} 数据 统计 2025 2026"
        elif dim == "行业格局与竞品分析":
            queries[dim] = f"{question} 市场格局 竞争分析 市场份额"
        elif dim == "相关成功/失败案例":
            queries[dim] = f"{question} 案例 成功 失败 经验"
        elif dim == "产品体验与用户反馈":
            queries[dim] = f"{question} 用户评价 体验 反馈"
        elif dim == "技术实现与约束":
            queries[dim] = f"{question} 技术方案 实现 架构"
        elif dim == "商业模式与财务数据":
            queries[dim] = f"{question} 商业模式 收入 盈利 财务"
        else:
            queries[dim] = question
    return queries


async def search_dimension(
    dimension: str,
    query: str,
    num_results: int = 5,
    model_config=None,
) -> list[str]:
    """对单个维度执行实际 Web 搜索，返回格式化结果列表。"""
    try:
        results = web_search(query=query, max_results=num_results, model_config=model_config)
    except Exception as e:
        return [f"搜索失败：{str(e)}"]

    formatted = []
    for r in results:
        title = r.get("title", "未知来源")
        url = r.get("url", "")
        snippet = r.get("snippet", "")
        short = snippet.split("。")[0][:120] + "。" if "。" in snippet else snippet[:120]
        formatted.append(f"{short}（{title}, {url}）")

    return formatted


async def execute_research(
    task: ResearchTask,
    timeout: int = 30,
    model_config=None,
) -> ResearchTask:
    """执行完整调研：拆解维度 → 并行搜索 → 汇总结果。"""
    task.status = "searching"

    if not task.dimensions:
        task.dimensions = decompose_question(task.question, [])

    queries = build_search_queries(task.question, task.dimensions)

    try:
        async with asyncio.timeout(timeout):
            coros = [
                search_dimension(dim, query, model_config=model_config)
                for dim, query in queries.items()
            ]
            all_results = await asyncio.gather(*coros, return_exceptions=True)

        # 组装结果
        for dim, result in zip(queries.keys(), all_results):
            if isinstance(result, Exception):
                task.results[dim] = [f"⚠️ 搜索异常：{str(result)}"]
            else:
                task.results[dim] = result

        task.status = "done"
    except asyncio.TimeoutError:
        task.status = "failed"
        task.error = f"调研超时（{timeout}秒）"
    except Exception as e:
        task.status = "failed"
        task.error = str(e)

    return task


# ============================================================
# 搜索模板与策略
# ============================================================

RESEARCH_PROMPT_TEMPLATE = """
你的任务：为一个多人物群聊讨论提供事实调研。

讨论主题：{topic}
调研问题（由{requester}提出）：{question}
调研背景：{context}

搜索维度：
{dimensions}

要求：
1. 每个维度搜索2-3个可靠来源
2. 优先使用权威媒体和官方数据，不用知乎/微信公众号/百度百科
3. 将结果整理为简洁的要点（不是长文）
4. 标注每条信息的来源URL和时间
5. 区分事实和推测
6. 如有矛盾数据，如实保留不调和

输出格式（Markdown）：
## 调研结果：{question}

### {维度1}
- [事实]（[来源](URL)，[时间]）
- ...

### {维度2}
- ...
"""

# ============================================================
# 调研结果公告（注入到群聊上下文）
# ============================================================

def build_research_announcement(task: ResearchTask) -> str:
    """
    构建调研结果公告——直接注入到角色 Agent 的 prompt [Context] 中。

    格式符合 interaction-design.md 2.5.3 的定义。
    """
    if task.status != "done":
        return f"[Research Result]\n❌ 调研失败：{task.error or '未知错误'}\n---\n"

    lines = [
        "[Research Result]",
        f"由 {task.requester} 在第 {task.id.split('_')[1] if '_' in task.id else '?'} 轮提出的调研请求已完成。",
        "",
        f"调研问题：{task.question}",
        f"调研背景：{task.context}",
        "",
        "调研结果：",
    ]

    for dim, findings in task.results.items():
        lines.append(f"**{dim}**：")
        for finding in findings[:3]:
            lines.append(f"- {finding}")
        lines.append("")

    lines.extend([
        "---",
        "以上数据现在可用于所有后续发言。如果你需要基于这些数据调整你的立场，请在发言中说明。",
    ])

    return "\n".join(lines)


# ============================================================
# 调研结果处理
# ============================================================

def format_research_result(task: ResearchTask) -> str:
    """格式化调研结果为群聊可读的简短摘要（给用户看的 UI 版本）"""
    if task.status != "done":
        return f"❌ 调研失败：{task.error or '未知错误'}"

    lines = [
        f"📊 **调研结果**（由{task.requester}请求）",
        f"",
    ]

    for dim, findings in task.results.items():
        lines.append(f"**{dim}**：")
        for finding in findings[:3]:  # 每个维度最多3条
            lines.append(f"- {finding}")
        lines.append("")

    return "\n".join(lines)


# ============================================================
# CLI 演示
# ============================================================

if __name__ == "__main__":
    # 演示：张一鸣在讨论AI时请求调研
    task = ResearchTask(
        id="req_001",
        requester="张一鸣",
        question="2025年中国AI应用市场的用户规模和主要玩家的市场份额",
        context="需要知道当前市场格局才能判断新进入者的机会窗口",
        dimensions=[],
    )

    # 拆解
    task.dimensions = decompose_question(task.question, ["产品", "算法", "全球化"])

    # 判断是否通过
    approved, reason = should_approve_research(task, "讨论AI创业机会")
    print(f"调研审批：{'✅ 通过' if approved else '❌ 拒绝'} — {reason}")
    print(f"搜索维度：{task.dimensions}")
    print(f"\n搜索查询：")
    queries = build_search_queries(task.question, task.dimensions)
    for dim, query in queries.items():
        print(f"  {dim}: {query}")
    print(f"\n（实际搜索由主持 Agent 通过 MCP web_search 执行）")
