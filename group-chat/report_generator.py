#!/usr/bin/env python3
"""
群聊报告生成器：将多轮讨论记录编译为结构化报告。

输出格式：Markdown报告，包含：
1. 讨论摘要
2. 共识结论
3. 核心分歧（人物×立场矩阵）
4. 关键洞察（被引用的心智模型、被反驳的假设）
5. 调研数据附录
6. 完整对话记录引用
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from pathlib import Path
import json


@dataclass
class ReportConfig:
    """报告生成配置"""
    title: str
    topic: str
    participants: list[str]
    rounds: int
    mode: str
    conversation_log_path: str
    output_dir: str = "reports"


class ReportGenerator:
    """报告生成器"""

    def __init__(self, config: ReportConfig):
        self.config = config

    def generate(self, consensus: Optional[str], disagreements: list[str],
                 insights: list[str], research_summaries: list[str],
                 model_usage: dict, position_changes: list[str]) -> str:
        """
        生成完整报告。

        参数：
        - consensus: 共识结论（如有）
        - disagreements: 核心分歧列表
        - insights: 关键洞察列表
        - research_summaries: 调研摘要列表
        - model_usage: {人物名: [被引用的心智模型]}
        - position_changes: 立场变化记录
        """

        sections = []

        # 标题与基本信息
        sections.append(f"# 群聊报告：{self.config.topic}")
        sections.append("")
        sections.append(self._build_metadata_table())

        # 共识结论
        sections.append("---")
        sections.append("")
        sections.append("## 共识结论")
        sections.append("")
        if consensus:
            sections.append(consensus)
        else:
            sections.append("本次讨论**未达成完全共识**。各人物在根本判断上存在分歧（详见下方）。")

        # 人物立场矩阵
        sections.append("")
        sections.append("---")
        sections.append("")
        sections.append("## 人物立场总览")
        sections.append("")
        sections.append(self._build_position_matrix())

        # 核心分歧
        sections.append("")
        sections.append("---")
        sections.append("")
        sections.append("## 核心分歧")
        sections.append("")
        if disagreements:
            for i, d in enumerate(disagreements, 1):
                sections.append(f"### 分歧 {i}")
                sections.append(f"{d}")
                sections.append("")
        else:
            sections.append("各方在核心问题上观点一致，无重大分歧。")

        # 关键洞察
        sections.append("")
        sections.append("---")
        sections.append("")
        sections.append("## 关键洞察")
        sections.append("")
        sections.append(self._build_insights_section(insights, model_usage, position_changes))

        # 调研数据
        if research_summaries:
            sections.append("")
            sections.append("---")
            sections.append("")
            sections.append("## 调研数据附录")
            sections.append("")
            sections.append("> 讨论过程中，人物通过调研Agent获取了以下事实数据。")
            sections.append("")
            for summary in research_summaries:
                sections.append(summary)
                sections.append("")

        # 完整记录
        sections.append("")
        sections.append("---")
        sections.append("")
        sections.append("## 附录：完整对话记录")
        sections.append("")
        sections.append(f"详见 [`{self.config.conversation_log_path}`]({self.config.conversation_log_path})")

        # 页脚
        sections.append("")
        sections.append("---")
        sections.append("")
        sections.append(self._build_footer())

        return "\n".join(sections)

    def _build_metadata_table(self) -> str:
        return f"""| 项目 | 内容 |
|------|------|
| 讨论主题 | {self.config.topic} |
| 参与人物 | {', '.join(self.config.participants)} |
| 讨论轮次 | {self.config.rounds}轮 |
| 讨论模式 | {self.config.mode} |
| 生成时间 | {datetime.now().strftime('%Y-%m-%d %H:%M')} |"""

    def _build_position_matrix(self) -> str:
        """生成人物×立场矩阵"""
        lines = ["| 人物 | 核心立场 | 关键论据 |"]
        lines.append("|------|---------|---------|")
        for p in self.config.participants:
            lines.append(f"| {p} | （讨论中填充） | （讨论中填充） |")
        return "\n".join(lines)

    def _build_insights_section(self, insights: list[str], model_usage: dict,
                                 position_changes: list[str]) -> str:
        """生成关键洞察部分"""
        lines = []

        # 心智模型使用统计
        lines.append("### 被引用的心智模型")
        lines.append("")
        lines.append("| 人物 | 调用的心智模型 |")
        lines.append("|------|----------------|")
        for person, models in model_usage.items():
            lines.append(f"| {person} | {', '.join(models)} |")
        lines.append("")

        # 被挑战的假设
        if insights:
            lines.append("### 关键洞见")
            lines.append("")
            for i, insight in enumerate(insights, 1):
                lines.append(f"{i}. {insight}")
            lines.append("")

        # 立场变化
        if position_changes:
            lines.append("### 立场变化记录")
            lines.append("")
            for change in position_changes:
                lines.append(f"- {change}")
            lines.append("")

        return "\n".join(lines)

    def _build_footer(self) -> str:
        return f"""> 本报告由 [女娲群聊系统](https://github.com/alchaincyf/nuwa-skill/group-chat) 自动生成
> 生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
> 完整对话记录：{self.config.conversation_log_path}"""

    def save(self, report_content: str, filename: str = None) -> Path:
        """保存报告到文件"""
        output_dir = Path(__file__).parent / self.config.output_dir
        output_dir.mkdir(parents=True, exist_ok=True)

        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"report_{timestamp}.md"

        filepath = output_dir / filename
        filepath.write_text(report_content, encoding='utf-8')
        return filepath


# ============================================================
# CLI 演示
# ============================================================

if __name__ == "__main__":
    config = ReportConfig(
        title="SaaS产品免费转付费决策分析",
        topic="我的SaaS产品该从免费转为付费吗？当前月活5万，免费用户转化率约2%",
        participants=["芒格", "乔布斯", "Naval"],
        rounds=5,
        mode="standard",
        conversation_log_path="conversation_logs/groupchat_20260602_220000.json",
    )

    gen = ReportGenerator(config)
    report = gen.generate(
        consensus="三人一致认为应转向付费模式，但方式不同：乔布斯主张直接切换+聚焦核心功能，芒格建议渐进式+保留免费层，Naval认为关键在于把免费用户转化为传播杠杆。",
        disagreements=[
            "切换速度：乔布斯主张立即切换(2个月内)，芒格建议6个月渐进过渡",
            "定价策略：Naval建议按价值定价(高起价+年付折扣)，芒格建议参考竞品定价+安全边际",
        ],
        insights=[
            "乔布斯指出：5万月活但转化率仅2%，说明产品价值传递出了问题——不是定价问题，是产品不够好",
            "芒格提供了一个被忽略的逆向视角：要先分析如果转付费失败，最坏的损失是什么",
            "Naval将问题从'定价'重新框定为'杠杆'——免费用户是杠杆，转化率低说明杠杆没使对地方",
        ],
        research_summaries=[
            "📊 调研：该SaaS赛道付费转化率行业基准为3-8%，免费增值模式占比约65%",
        ],
        model_usage={
            "芒格": ["逆向思维", "激励机制"],
            "乔布斯": ["聚焦即说不", "端到端控制"],
            "Naval": ["杠杆思维", "特定知识"],
        },
        position_changes=[
            "乔布斯在Round 3被Naval说服，将'直接关闭免费版'调整为'保留极简免费版作为获客通道'",
        ],
    )

    print(report[:500] + "...")
    # gen.save(report)
