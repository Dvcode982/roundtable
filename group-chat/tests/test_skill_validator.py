import pytest
import re
import sys
from pathlib import Path

# 内联 skill_validator 逻辑（原模块已合并到 server.py，无副作用可测试）
REQUIRED_SECTIONS = [
    ("身份", r"##\s*身份"),
    ("核心心智模型", r"##\s*核心心智模型"),
    ("决策启发式", r"##\s*决策启发式"),
    ("表达 DNA", r"##\s*表达\s*DNA"),
    ("标志性故事", r"##\s*标志性故事"),
    ("诚实边界", r"##\s*诚实边界"),
    ("反模式", r"##\s*反模式"),
    ("内在张力", r"##\s*内在张力"),
    ("参考资料", r"##\s*参考资料"),
]


class SkillValidationError(Exception):
    def __init__(self, missing: list[str]):
        self.missing = missing
        super().__init__(f"SKILL.md 缺少必需章节: {', '.join(missing)}")


def validate_skill_content(content: str) -> None:
    missing = [name for name, pattern in REQUIRED_SECTIONS if not re.search(pattern, content)]
    if missing:
        raise SkillValidationError(missing)


VALID_SKILL = """---
name: 测试人物
english_name: Test Character
description: 测试描述
---

## 身份
我是测试人物。

## 核心心智模型
第一性原理。

## 决策启发式
优先验证假设。

## 表达 DNA
直接、简洁。

## 标志性故事
一个真实故事。

## 诚实边界
不擅长金融。

## 反模式
不说废话。

## 内在张力
理想与现实。

## 参考资料
公开演讲。
"""


def test_valid_skill_passes():
    validate_skill_content(VALID_SKILL)


def test_missing_identity_section_raises():
    content = VALID_SKILL.replace("## 身份\n我是测试人物。", "")
    with pytest.raises(SkillValidationError, match="身份"):
        validate_skill_content(content)


def test_missing_mental_model_section_raises():
    content = VALID_SKILL.replace("## 核心心智模型\n第一性原理。", "")
    with pytest.raises(SkillValidationError, match="核心心智模型"):
        validate_skill_content(content)


def test_missing_expression_dna_raises():
    content = VALID_SKILL.replace("## 表达 DNA\n直接、简洁。", "")
    with pytest.raises(SkillValidationError, match="表达.*DNA"):
        validate_skill_content(content)


def test_returns_missing_section_names():
    content = "只有一点内容"
    with pytest.raises(SkillValidationError) as exc:
        validate_skill_content(content)
    assert len(exc.value.missing) > 0
