#!/usr/bin/env python3
"""
群聊调研调度器：审批调研请求、拆解搜索维度、构建结果公告。
实际搜索执行由主持 Agent 通过 web_search.py 完成。
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ResearchTask:
    """调研任务"""
    id: str
    requester: str
    question: str
    context: str
    dimensions: list[str] = field(default_factory=list)
    results: Optional[dict] = None
    status: str = "pending"
    error: Optional[str] = None
    approve_reason: str = ""


# ============================================================
# 调研审批
# ============================================================

def should_approve_research(task: ResearchTask, conversation_context: str) -> tuple[bool, str]:
    """
    判断调研是否必要。
    拒绝标准：纯价值观讨论、纯哲学推理、不可验证的推测性问题。
    通过标准：需要具体数字、市场数据、产品事实、技术现状的问题。
    """
    rejection_keywords = [
        "应该", "要不要", "对错", "好还是不好", "哲学", "价值观",
        "如果", "假设", "猜想", "你个人认为", "直觉上",
    ]
    approval_keywords = [
        "数据", "市场份额", "用户数", "多少", "什么时候", "谁在做",
        "现状", "最新", "具体案例", "数字", "比例",
    ]

    for kw in rejection_keywords:
        if kw in task.question:
            return False, f"属于价值观/推测性问题（含'{kw}'），不需要事实调研"

    for kw in approval_keywords:
        if kw in task.question:
            return True, "需要事实数据支撑"

    return True, "默认通过"


# ============================================================
# 维度拆解
# ============================================================

def decompose_question(question: str, requester_domain: list[str]) -> list[str]:
    """
    将调研问题拆解为 2-4 个具体的搜索维度。
    根据问题中的关键词自动识别维度类型。
    """
    dimensions = []

    if any(kw in question for kw in ["多少", "数量", "规模", "数据", "数字"]):
        dimensions.append("具体数字与数据")
    if any(kw in question for kw in ["竞品", "市场", "行业", "格局"]):
        dimensions.append("行业格局与竞品分析")
    if any(kw in question for kw in ["案例", "成功", "失败", "经验"]):
        dimensions.append("相关成功/失败案例")
    if any(kw in question for kw in ["用户", "体验", "反馈", "评价"]):
        dimensions.append("产品体验与用户反馈")
    if any(kw in question for kw in ["技术", "实现", "架构", "方案"]):
        dimensions.append("技术实现与约束")
    if any(kw in question for kw in ["商业模式", "收入", "盈利", "财务"]):
        dimensions.append("商业模式与财务数据")

    return dimensions or ["综合调研"]


# ============================================================
# 调研结果公告（注入到群聊上下文）
# ============================================================

def build_research_announcement(task: ResearchTask) -> str:
    """构建调研结果公告，注入到角色 Agent 的 prompt [Context] 中。"""
    if task.status != "done":
        return f"[Research Result]\n\u274c 调研失败：{task.error or '未知错误'}\n---\n"

    lines = [
        "[Research Result]",
        f"由 {task.requester} 提出的调研请求已完成。",
        "",
        f"调研问题：{task.question}",
        f"调研背景：{task.context}",
        "",
        "调研结果：",
    ]

    for dim, findings in (task.results or {}).items():
        lines.append(f"**{dim}**：")
        for finding in findings[:3]:
            lines.append(f"- {finding}")
        lines.append("")

    lines.extend([
        "---",
        "以上数据现在可用于所有后续发言。",
    ])

    return "\n".join(lines)
