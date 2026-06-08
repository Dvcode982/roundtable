#!/usr/bin/env python3
"""
群聊主持人 —— 纯固定程序，不依赖 LLM。

职责：
Phase 0: 解析用户输入 → 确认角色 → 确定发言顺序 → 展示配置
Phase 1: 按需调研（research_agent.py）
Phase 2: 5 轮讨论循环（硬编码 prompt 模板填充 → 输出 prompt 供 LLM 调用 → 接收 JSON → 记录状态）
Phase 3: 强制写文件（JSON 日志 + MD 报告）→ 展示收敛结果

流程参见 interaction-design.md。
"""

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).parent))

from config import (
    get_character, list_characters, auto_select_first_speaker,
    Character,
)
from research_agent import build_research_announcement


# ============================================================
# 数据模型
# ============================================================

@dataclass
class Speech:
    """一次发言"""
    round_num: int
    speaker: str
    content: str
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    def __repr__(self):
        return f"[Round {self.round_num}] {self.speaker}: {self.content[:80]}..."


@dataclass
class ConversationState:
    """群聊运行时状态"""
    topic: str = ""
    characters: list[str] = field(default_factory=list)
    rounds_completed: int = 0
    max_rounds: int = 5
    speeches: list[Speech] = field(default_factory=list)
    research_requests: list[dict] = field(default_factory=list)
    character_positions: dict = field(default_factory=dict)
    consensus_reached: bool = False
    consensus_statement: str = ""
    key_disagreements: list[str] = field(default_factory=list)
    key_insights: list[str] = field(default_factory=list)
    blackboard: dict = field(default_factory=lambda: {
        "consensus": [],
        "disagreements": [],
        "round_abstracts": [],
    })
    host_summary: str = ""
    research_result_announcement: str = ""


# ============================================================
# Round 1-5 Prompt 模板（源自 interaction-design.md 2.1）
# ============================================================

ROUND_PROMPTS = {
    1: {
        "title": "Round 1 \u00b7 \u5f00\u573a\u9648\u8ff0",
        "context": (
            "\u8ba8\u8bba\u4e3b\u9898\uff1a{topic}\n"
            "\u5f53\u524d\u8f6e\u6b21\uff1aRound 1 / 5\n"
            "\u4f60\u7684\u53d1\u8a00\u987a\u5e8f\uff1a\u4f60\u662f\u672c\u8f6e\u7684\u7b2c {speaker_index} \u4f4d\u53d1\u8a00\u8005\uff08\u5171 {total_speakers} \u4eba\uff09"
        ),
        "history_fmt": lambda si, speeches: "\uff08\u672c\u8f6e\u5c1a\u672a\u6709\u53d1\u8a00\uff09" if si == 1 else _format_current_round(speeches, 1),
        "instruction": [
            "\u4f60\u662f\u7b2c {speaker_index} \u4f4d\u53d1\u8a00\u8005\u3002\u7b2c 1 \u8f6e\u5f00\u573a\u9648\u8ff0\u3002",
            "",
            "1. \u7528\u7b2c\u4e00\u4eba\u79f0\u201c\u6211\u201d\u53d1\u8a00\u3002",
            "2. \u7b26\u5408\u4f60\u7684\u89d2\u8272\u6027\u683c\u4e0e\u8868\u8fbe\u98ce\u683c\u3002",
            "3. \u4e0d\u8bf4\u65e0\u610f\u4e49\u7684\u5957\u8bdd\u3002",
            "4. {speaker_specific_rule}",
        ],
    },
    2: {
        "title": "Round 2 \u00b7 \u4ea4\u950b",
        "context": (
            "\u8ba8\u8bba\u4e3b\u9898\uff1a{topic}\n"
            "\u5f53\u524d\u8f6e\u6b21\uff1aRound 2 / 5\n"
            "\u4f60\u7684\u53d1\u8a00\u987a\u5e8f\uff1a\u4f60\u662f\u672c\u8f6e\u7684\u7b2c {speaker_index} \u4f4d\u53d1\u8a00\u8005\uff08\u5171 {total_speakers} \u4eba\uff09"
        ),
        "history_fmt": lambda si, speeches: _format_current_round(speeches, 2) + "\n\n" + _format_previous_rounds(speeches, 2),
        "instruction": [
            "\u7b2c 2 \u8f6e\u4ea4\u950b\u3002",
            "",
            "1. \u7528\u7b2c\u4e00\u4eba\u79f0\u201c\u6211\u201d\u53d1\u8a00\u3002",
            "2. \u7b26\u5408\u4f60\u7684\u89d2\u8272\u6027\u683c\u4e0e\u8868\u8fbe\u98ce\u683c\u3002",
            "3. \u4e0d\u8bf4\u65e0\u610f\u4e49\u7684\u5957\u8bdd\u3002",
        ],
    },
    3: {
        "title": "Round 3 \u00b7 \u6df1\u5165",
        "context": (
            "\u8ba8\u8bba\u4e3b\u9898\uff1a{topic}\n"
            "\u5f53\u524d\u8f6e\u6b21\uff1aRound 3 / 5\n"
            "\u4f60\u7684\u53d1\u8a00\u987a\u5e8f\uff1a\u4f60\u662f\u672c\u8f6e\u7684\u7b2c {speaker_index} \u4f4d\u53d1\u8a00\u8005\uff08\u5171 {total_speakers} \u4eba\uff09"
        ),
        "history_fmt": lambda si, speeches: _format_current_round(speeches, 3) + "\n\n" + _format_previous_rounds(speeches, 3),
        "instruction": [
            "\u7b2c 3 \u8f6e\u6df1\u5165\u8ba8\u8bba\u3002",
            "",
            "1. \u7528\u7b2c\u4e00\u4eba\u79f0\u201c\u6211\u201d\u53d1\u8a00\u3002",
            "2. \u7b26\u5408\u4f60\u7684\u89d2\u8272\u6027\u683c\u4e0e\u8868\u8fbe\u98ce\u683c\u3002",
            "3. \u4e0d\u8bf4\u65e0\u610f\u4e49\u7684\u5957\u8bdd\u3002",
        ],
    },
    4: {
        "title": "Round 4 \u00b7 \u5bfb\u627e\u516c\u7ea6\u6570",
        "context": (
            "\u8ba8\u8bba\u4e3b\u9898\uff1a{topic}\n"
            "\u5f53\u524d\u8f6e\u6b21\uff1aRound 4 / 5\n"
            "\u4f60\u7684\u53d1\u8a00\u987a\u5e8f\uff1a\u4f60\u662f\u672c\u8f6e\u7684\u7b2c {speaker_index} \u4f4d\u53d1\u8a00\u8005\uff08\u5171 {total_speakers} \u4eba\uff09"
        ),
        "history_fmt": lambda si, speeches: _format_current_round(speeches, 4) + "\n\n" + _format_previous_rounds(speeches, 4),
        "instruction": [
            "\u7b2c 4 \u8f6e\u5bfb\u627e\u5171\u8bc6\u3002",
            "",
            "1. \u7528\u7b2c\u4e00\u4eba\u79f0\u201c\u6211\u201d\u53d1\u8a00\u3002",
            "2. \u7b26\u5408\u4f60\u7684\u89d2\u8272\u6027\u683c\u4e0e\u8868\u8fbe\u98ce\u683c\u3002",
            "3. \u4e0d\u8bf4\u65e0\u610f\u4e49\u7684\u5957\u8bdd\u3002",
            "4. \u8bf7\u5c1d\u8bd5\u7efc\u5408\u5df2\u6709\u7684\u4e0d\u540c\u89c2\u70b9\u2014\u2014\u5982\u679c\u524d\u9762\u5b58\u5728\u5bf9\u7acb\u7acb\u573a\uff0c\u5c1d\u8bd5\u627e\u5230\u4e00\u4e2a\u66f4\u9ad8\u7ef4\u5ea6\u7684\u6846\u67b6\u628a\u53cc\u65b9\u7edf\u4e00\u8d77\u6765\u3002\u8fd9\u4e0d\u662f\u8c03\u548c\uff0c\u662f\u5347\u7ef4\u3002",
        ],
    },
    5: {
        "title": "Round 5 \u00b7 \u603b\u7ed3",
        "context": (
            "\u8ba8\u8bba\u4e3b\u9898\uff1a{topic}\n"
            "\u5f53\u524d\u8f6e\u6b21\uff1aRound 5 / 5\n"
            "\u6700\u7ec8\u8f6e\u6b21\u3002\n"
            "\u4f60\u7684\u53d1\u8a00\u987a\u5e8f\uff1a\u4f60\u662f\u672c\u8f6e\u7684\u7b2c {speaker_index} \u4f4d\u53d1\u8a00\u8005\uff08\u5171 {total_speakers} \u4eba\uff09"
        ),
        "history_fmt": lambda si, speeches: _format_current_round(speeches, 5) + "\n\n" + _format_previous_rounds(speeches, 5),
        "instruction": [
            "\u7b2c 5 \u8f6e\u603b\u7ed3\uff0c\u6700\u540e\u4e00\u8f6e\u3002",
            "",
            "1. \u7528\u7b2c\u4e00\u4eba\u79f0\u201c\u6211\u201d\u53d1\u8a00\u3002",
            "2. \u7b26\u5408\u4f60\u7684\u89d2\u8272\u6027\u683c\u4e0e\u8868\u8fbe\u98ce\u683c\u3002",
            "3. \u4e0d\u8bf4\u65e0\u610f\u4e49\u7684\u5957\u8bdd\u3002",
        ],
    },
}

ROUND_WORD_LIMITS = {1: "500", 2: "600", 3: "500", 4: "500", 5: "500"}

SPEAKER_SPECIFIC_RULES = {
    1: (
        "你必须先拆解问题本身，而不是直接给出结论。明确界定讨论边界——"
        "什么是今天要讨论的、什么不讨论。提出 2-3 个最核心的维度，"
        "为后续讨论搭建框架。禁止把有争议的结论当作理所当然的前提。"
    ),
    2: (
        "你必须首先直接回应前一位发言者的核心观点（可以是挑战、补充或修正）。"
        "绝对不能像没听见一样自说自话。在回应的基础上，提出一个前一位发言者"
        "完全忽略的新维度——必须说明这个新维度为什么重要。"
        "禁止简单说\"我还有一个角度\"。"
    ),
}


def _format_current_round(speeches: list[Speech], round_num: int) -> str:
    """格式化当前轮次的前序发言，突出需要回应的发言人"""
    current = [s for s in speeches if s.round_num == round_num]
    if not current:
        return "（暂无）"
    lines = []
    for i, s in enumerate(current):
        tag = " ← 请重点回应" if i == len(current) - 1 else ""
        lines.append(f"**{s.speaker}**{tag}: {s.content}")
    return "\n\n".join(lines)


def _format_previous_rounds(speeches: list[Speech], current_round: int) -> str:
    """格式化前几轮的发言摘要"""
    prev = [s for s in speeches if s.round_num < current_round]
    if not prev:
        return ""
    by_round = {}
    for s in prev:
        by_round.setdefault(s.round_num, []).append(s)
    lines = ["前几轮主要观点："]
    for rn in sorted(by_round):
        for s in by_round[rn]:
            lines.append(f"  {s.speaker}: {s.content[:120]}{'...' if len(s.content) > 120 else ''}")
    return "\n".join(lines)


# ============================================================
# 群聊主持人 —— 固定程序
# ============================================================

class GroupChatOrchestrator:
    """
    群聊主持人。纯固定程序，不调用 LLM 做决策。

    使用方式:
        orch = GroupChatOrchestrator(topic="...", characters=["A","B","C"])
        orch.setup()

        for r in range(1, 6):
            for i, name in enumerate(orch.speaking_order, 1):
                prompt = orch.build_prompt(r, i)
                response = llm_generate(prompt)   # 外部 LLM 调用
                orch.handle_response(r, name, response)
            if orch.check_convergence()[0]:
                break

        json_path, report_path = orch.finalize()
        print(orch.format_convergence_display())
    """

    def __init__(self, topic: str, characters: list[str]):
        self.state = ConversationState(
            topic=topic,
            characters=characters,
            max_rounds=5,
        )
        self.characters: dict[str, Character] = {}
        self.speaking_order: list[str] = []

    # ---- Phase 0 ----

    def setup(self) -> bool:
        """加载角色元数据 + 确认存在 + 确定发言顺序。返回 False 表示角色缺失。"""
        for name in self.state.characters:
            char = get_character(name)
            if char is None:
                print(f"[ERROR] 角色 '{name}' 未在注册表中找到。可用角色: "
                      f"{[c.name for c in list_characters()]}")
                return False
            self.characters[name] = char
            self.state.character_positions[name] = ""

        first = auto_select_first_speaker(self.state.topic, self.state.characters)
        self.speaking_order = [first] if first in self.characters else []
        self.speaking_order += [n for n in self.state.characters if n != first]
        return True

    def format_opening(self) -> str:
        """生成开场信息"""
        lines = [
            "群聊配置",
            "-" * 30,
            f"主题：{self.state.topic}",
            f"人物：{' · '.join(self.speaking_order)}",
            f"轮次：5 轮固定",
            "-" * 30,
            "",
            "[Participants]",
        ]
        for name in self.speaking_order:
            c = self.characters[name]
            lines.append(f"**{c.name}** · {c.english_name} — {c.style_brief}")
        lines.append("")
        lines.append(f"[Speaking Order] {' -> '.join(self.speaking_order)}")
        return "\n".join(lines)

    # ---- Phase 2: Prompt 构建 ----

    def build_prompt(self, round_num: int, speaker_index: int) -> str:
        """
        构建发给角色 Agent LLM 的完整 prompt 字符串。

        参数:
            round_num: 当前轮次 (1-5)
            speaker_index: 发言者在 speaking_order 中的位置 (1-based)

        返回: 完整 prompt（Context + History + Instruction + Output Format）
        """
        template = ROUND_PROMPTS[round_num]
        speaker_name = self.speaking_order[speaker_index - 1]
        total = len(self.speaking_order)

        # 占位字段值
        values = {
            "character_name": speaker_name,
            "topic": self.state.topic,
            "round_num": str(round_num),
            "speaker_index": str(speaker_index),
            "total_speakers": str(total),
            "speaker_specific_rule": "",
        }

        if round_num == 1:
            idx = 1 if speaker_index == 1 else 2
            values["speaker_specific_rule"] = SPEAKER_SPECIFIC_RULES.get(idx, "")

        history = template["history_fmt"](speaker_index, self.state.speeches)

        # 组装 Instruction
        instruction_lines = []
        for line in template["instruction"]:
            for k, v in values.items():
                line = line.replace("{" + k + "}", v)
            instruction_lines.append(line)

        # 组装完整 prompt
        context_text = template["context"]
        for k, v in values.items():
            context_text = context_text.replace("{" + k + "}", v)

        prompt = f"[Context]\n{context_text}"

        # 共享白板：前序轮次的结构化共识/分歧/摘要（替代冗长历史记录）
        bb = self.state.blackboard
        if round_num > 1 and (bb["consensus"] or bb["disagreements"] or bb["round_abstracts"]):
            prompt += "\n\n[Blackboard]\n"
            if bb["consensus"]:
                prompt += "已达成共识：\n" + "\n".join(f"- {c}" for c in bb["consensus"]) + "\n"
            if bb["disagreements"]:
                prompt += "核心分歧：\n" + "\n".join(f"- {d}" for d in bb["disagreements"]) + "\n"
            if bb["round_abstracts"]:
                prompt += "各轮摘要：\n" + "\n".join(
                    f"Round {i+1}: {a}" for i, a in enumerate(bb["round_abstracts"]))

        if self.state.research_result_announcement:
            prompt += f"\n{self.state.research_result_announcement}"

        prompt += (
            f"\n\n[History]\n{history}\n\n"
            f"[Instruction]\n{chr(10).join(instruction_lines)}\n\n"
            f"[Output Format]\n"
            f"- 发言字数：建议不超过 {ROUND_WORD_LIMITS.get(round_num, '500')} 字。需要详细解释时可适当超过，不设下限\n"
            f"- 只返回 JSON：{{\"content\": \"你的发言内容\"}}"
        )
        return prompt

    def build_supplement_prompt(self, target: str, other: str, quoted: str) -> str:
        """构建补充发言 prompt"""
        return (
            f"{target}，{other} 刚才针对你的观点说：「{quoted}」。\n"
            f"如果你觉得有必要回应，可以做一次简短补充（不超过150字）。\n"
            f"如果没有必要，返回 {{\"content\": \"\"}}。"
        )

    # ---- Phase 2: 发言处理 ----

    def handle_response(
        self,
        round_num: int,
        speaker: str,
        response: dict,
    ) -> None:
        """
        处理角色 Agent 返回的 JSON Response。

        参数:
            round_num: 当前轮次
            speaker: 发言者名称
            response: JSON 字典，包含 content
        """
        content = response.get("content", "")
        if not content:
            return

        speech = Speech(
            round_num=round_num,
            speaker=speaker,
            content=content,
        )
        self.state.speeches.append(speech)

    def formatted_speech(self, round_num: int, speaker: str, content: str) -> str:
        """格式化一次发言为可显示文本"""
        return f"**{speaker}**：{content}"

    # ---- Prompt 构建: 轮次摘要 ----

    def build_round_summary_prompt(self, round_num: int) -> str:
        """构建本轮摘要 + 白板更新的 prompt"""
        speeches = [s for s in self.state.speeches if s.round_num == round_num]
        history = "\n".join(f"{s.speaker}：{s.content}" for s in speeches)
        bb = self.state.blackboard
        prev_consensus = "\n".join(f"- {c}" for c in bb["consensus"]) if bb["consensus"] else "无"
        prev_disagreements = "\n".join(f"- {d}" for d in bb["disagreements"]) if bb["disagreements"] else "无"
        return (
            f"你是讨论主持人。请基于本轮发言和之前的白板状态，输出更新后的白板。\n\n"
            f"之前的白板状态：\n"
            f"共识：\n{prev_consensus}\n"
            f"分歧：\n{prev_disagreements}\n\n"
            f"本轮发言：\n{history}\n\n"
            f"输出 JSON（不要其他内容）：\n"
            f'{{"consensus": ["新的或仍有效的共识点"], '
            f'"disagreements": ["新的或仍在持续的分歧点"], '
            f'"abstract": "本轮一句话摘要"}}'
        )

    def build_host_summary_prompt(self) -> str:
        """构建最终主持总结的 prompt"""
        all_speeches = "\n\n".join(
            f"[Round {s.round_num}] {s.speaker}：{s.content}"
            for s in self.state.speeches
        )
        summaries = "\n".join(
                f"Round {i+1}: {a}"
                for i, a in enumerate(self.state.blackboard.get("round_abstracts", []))
            )
        return (
            f"你是讨论主持人。请基于以下完整群聊记录，输出结构化共识：\n\n"
            f"## 讨论主题\n{self.state.topic}\n\n"
            f"## 各轮摘要\n{summaries}\n\n"
            f"## 完整发言记录\n{all_speeches}\n\n"
            f"请输出（markdown格式，不要JSON）：\n"
            f"### 核心结论\n（1-2句）\n\n"
            f"### 共识要点\n1. ...\n\n"
            f"### 根本分歧\n1. ...\n\n"
            f"### 可执行建议\n1. ..."
        )

    # ---- 收敛检测 ----

    def check_convergence(self) -> tuple[bool, str]:
        """返回 (converged, reason)"""
        s = self.state

        if s.rounds_completed >= s.max_rounds:
            s.consensus_reached = True
            return True, f"达到最大轮数({s.max_rounds})"

        return False, "讨论仍在进行中"

    # ---- Phase 3: 文件写入 ----

    def save_log(self) -> Path:
        """仅写入 JSON 日志（不含报告），讨论完成时自动保存。"""
        now = datetime.now()
        date_str = now.strftime("%Y%m%d")
        keyword = "".join(
            c for c in self.state.topic[:20] if c.isalnum() or c in " _-"
        ).strip().replace(" ", "_")

        base = Path(__file__).parent
        logs_dir = base / "conversation_logs"
        logs_dir.mkdir(parents=True, exist_ok=True)

        json_path = logs_dir / f"groupchat_{date_str}_{keyword}.json"
        extension_questions = [ins for ins in self.state.key_insights if ins.startswith("追加问题")]
        log_data = {
            "metadata": {
                "topic": self.state.topic,
                "characters": self.state.characters,
                "rounds_completed": self.state.rounds_completed,
                "extension_rounds": len(extension_questions),
                "timestamp": now.isoformat(),
            },
            "speeches": [
                {
                    "round": s.round_num, "speaker": s.speaker,
                    "content": s.content,
                }
                for s in self.state.speeches
            ],
            "research_requests": self.state.research_requests,
            "outcome": {
                "consensus_reached": self.state.consensus_reached,
                "consensus_statement": self.state.consensus_statement,
                "key_disagreements": self.state.key_disagreements,
                "key_insights": self.state.key_insights,
            },
        }
        json_path.write_text(
            json.dumps(log_data, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return json_path

    def finalize(self) -> tuple[Path, Path]:
        """
        写入 JSON 日志和 MD 报告。
        先写文件，验证成功后才返回路径。
        """
        now = datetime.now()
        date_str = now.strftime("%Y%m%d")
        keyword = "".join(
            c for c in self.state.topic[:20] if c.isalnum() or c in " _-"
        ).strip().replace(" ", "_")

        base = Path(__file__).parent
        logs_dir = base / "conversation_logs"
        reports_dir = base / "reports"
        logs_dir.mkdir(parents=True, exist_ok=True)
        reports_dir.mkdir(parents=True, exist_ok=True)

        # A: JSON
        json_path = logs_dir / f"groupchat_{date_str}_{keyword}.json"
        # 拆分基础轮次洞察与追加问题
        base_insights = [ins for ins in self.state.key_insights if not ins.startswith("追加问题")]
        extension_questions = [ins for ins in self.state.key_insights if ins.startswith("追加问题")]
        log_data = {
            "metadata": {
                "topic": self.state.topic,
                "characters": self.state.characters,
                "rounds_completed": self.state.rounds_completed,
                "extension_rounds": len(extension_questions),
                "timestamp": now.isoformat(),
            },
            "speeches": [
                {
                    "round": s.round_num, "speaker": s.speaker,
                    "content": s.content,
                }
                for s in self.state.speeches
            ],
            "research_requests": self.state.research_requests,
            "outcome": {
                "consensus_reached": self.state.consensus_reached,
                "consensus_statement": self.state.consensus_statement,
                "key_disagreements": self.state.key_disagreements,
                "key_insights": self.state.key_insights,
            },
        }
        json_path.write_text(
            json.dumps(log_data, ensure_ascii=False, indent=2), encoding="utf-8"
        )

        # B: MD
        report_path = reports_dir / f"report_{date_str}_{keyword}.md"
        report = self._build_report(json_path.relative_to(base))
        report_path.write_text(report, encoding="utf-8")

        return json_path, report_path

    def _build_report(self, log_rel_path: Path) -> str:
        """生成 Markdown 报告"""
        now = datetime.now()
        s = self.state

        # 主持总结
        summary_section = s.host_summary if s.host_summary else "讨论未达成共识。"

        # 各轮摘要（来自白板）
        round_summary_lines = ""
        for i, a in enumerate(s.blackboard.get("round_abstracts", []), 1):
            round_summary_lines += f"- **Round {i}**：{a}\n"

        insights_lines = "\n".join(
            f"{i}. {ins}" for i, ins in enumerate(s.key_insights, 1)
        ) if s.key_insights else "无"

        extension_section = ""
        extension_questions = [ins for ins in s.key_insights if ins.startswith("追加问题")]
        if extension_questions:
            extension_section = "\n## 追加讨论\n\n" + "\n".join(f"- {q}" for q in extension_questions) + "\n\n"

        return (
            f"# 群聊报告：{s.topic}\n\n"
            f"| 项目 | 内容 |\n|------|------|\n"
            f"| 讨论主题 | {s.topic} |\n"
            f"| 参与人物 | {', '.join(s.characters)} |\n"
            f"| 讨论轮次 | {s.rounds_completed} 轮 |\n"
            f"| 生成时间 | {now.strftime('%Y-%m-%d %H:%M')} |\n\n---\n\n"
            f"## 主持总结\n\n{summary_section}\n\n---\n\n"
            f"## 各轮摘要\n\n{round_summary_lines}\n\n---\n\n"
            f"{extension_section}"
            f"## 关键洞见\n\n{insights_lines}\n\n---\n\n"
            f"## 附录：完整对话记录\n\n详见 `{log_rel_path}`\n\n---\n\n"
            f"> 本报告由 [女娲群聊系统](https://github.com/alchaincyf/nuwa-skill/group-chat) 自动生成\n"
        )

    def format_convergence_display(self) -> str:
        """格式化收敛结果展示"""
        s = self.state
        if s.consensus_reached:
            return (
                f"\n[Consensus Reached] ({s.rounds_completed} rounds)\n"
                f"{'='*40}\n{s.consensus_statement}\n{'='*40}\n"
            )
        return (
            f"\n[No Full Consensus] ({s.rounds_completed} rounds)\n"
            f"{'='*40}\n"
            + "\n".join(f"- {d}" for d in s.key_disagreements)
            + f"\n{'='*40}\n"
        )

# ============================================================
# CLI
# ============================================================

if __name__ == "__main__":
    orch = GroupChatOrchestrator(
        topic="要不要做独立开发者",
        characters=["Naval", "Paul Graham", "费曼"],
    )
    if not orch.setup():
        sys.exit(1)

    print(orch.format_opening())
    print()

    for r in range(1, 6):
        for i, name in enumerate(orch.speaking_order, 1):
            prompt = orch.build_prompt(r, i)
            print(f"--- {ROUND_PROMPTS[r]['title']}, Speaker {i}: {name} ---")
            print(f"Prompt: {len(prompt)} chars")
            print(prompt[:150], "...\n")
            # 实际 LLM 调用: response = llm(prompt); orch.handle_response(r, name, response)
            # 在此演示中，只展示 prompt 构建
        orch.state.rounds_completed = r
        converged, reason = orch.check_convergence()
        print(f"  Convergence: {converged} ({reason})\n")
        if converged:
            break

    # orch.finalize()
    print("Done.")
