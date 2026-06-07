import re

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
