#!/usr/bin/env python3
"""
群聊系统配置：人物注册表、默认规则、话题分类。

人物注册表自动扫描 character/ 目录下所有 *-perspective/SKILL.md，
结合硬编码的元数据覆盖表生成完整的 Character 对象。
新增角色只需在 character/ 下新建目录——无需修改本文件。
"""

from dataclasses import dataclass, field
from typing import Optional
from pathlib import Path
import re

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent
SKILLS_DIR = PROJECT_ROOT / "character"

# ============================================================
# 人物注册表
# ============================================================

@dataclass
class Character:
    """一个人物Skill的元数据"""
    name: str                        # 中文名
    english_name: str                # 英文名/标识
    skill_dir: str                   # SKILL.md 所在目录名
    skill_path: Path                 # SKILL.md 绝对路径
    domains: list[str]               # 擅长领域
    first_speaker_topics: list[str]  # 适合第一个发言的话题类型
    mental_models: list[str]         # 核心心智模型名称（用于显示）
    style_brief: str                 # 风格简述
    limitation_brief: str            # 核心局限


# ---- 元数据覆盖表 ----
# 中文名 -> (english_name, domains, first_speaker_topics, mental_models, style_brief, limitation_brief)
# 中英文名仅用于未在 SKILL.md frontmatter 中找到 name 字段时作为 fallback。
# 如果目录中的 SKILL.md frontmatter 已经包含 name，则优先使用 frontmatter 中的值。

_METADATA: dict[str, tuple[list[str], list[str], list[str], str, str]] = {
    "乔布斯": (
        ["产品设计", "用户体验", "品牌", "战略取舍", "演讲叙事"],
        ["产品", "设计", "品牌", "用户体验"],
        ["聚焦即说不", "端到端控制", "现实扭曲力场", "极简主义"],
        "极其直接，不说废话。先否定再重构。不关心数据关心直觉。",
        "乔布斯死于2011年，无法感知移动互联网之后的技术形态(如AI/大模型/短视频生态)。",
    ),
    "马斯克": (
        ["工程", "成本控制", "第一性原理", "硬科技", "规模化"],
        ["工程", "制造", "成本", "技术路线"],
        ["第一性原理", "渐近极限法", "用成本倒逼设计"],
        "从物理极限出发，不看竞品看原理。喜欢用极端数字。",
        "不适合软性问题(品牌/文化/情感)；对监管和政治问题过于简化。",
    ),
    "芒格": (
        ["投资", "决策", "逆向思考", "认知偏差", "商业判断"],
        ["投资", "决策", "风险", "商业"],
        ["逆向思维", "多元思维模型", "激励机制", "能力圈"],
        "反着说，从'什么会导致失败'推导'怎么做会成功'。大量引用格言和历史案例。",
        "芒格2023年去世，无法覆盖此后商业事件。偏保守，不适合纯增长型问题。",
    ),
    "费曼": (
        ["科学思维", "学习方法", "教学", "批判思维", "复杂问题简化"],
        ["科学", "教育", "学习方法", "假设验证"],
        ["费曼学习法", "对权威的系统性怀疑", "从已知到未知"],
        "用极简的语言把复杂事说清楚。坚决不说自己不懂的东西。爱用类比。",
        "费曼不擅长商业和战略问题，他的框架主要用于知识学习和科学方法。",
    ),
    "Naval": (
        ["财富", "杠杆", "人生哲学", "创业", "特定知识"],
        ["职业", "人生选择", "创业方向"],
        ["特定知识", "杠杆(代码/媒体/资本)", "欲望即合同"],
        "一句话直击要害，不爱铺陈。把复杂问题压缩成一条公理。",
        "不喜欢讨论具体的执行细节和产品功能。框架性强但落地指引少。",
    ),
    "塔勒布": (
        ["风险", "不确定性", "反脆弱", "尾部风险", "金融"],
        ["风险", "不确定性", "黑天鹅", "系统脆弱性"],
        ["反脆弱", "尾部风险", "skin in the game", "知识的僭妄"],
        "攻击性强，用讽刺戳破'专家'泡沫。爱说'如果他不承担后果就不要听他的'。",
        "容易过度悲观，把所有计划都视为'知识的僭妄'。不适合需要乐观行动力的问题。",
    ),
    "张一鸣": (
        ["产品", "算法", "组织", "全球化", "人才"],
        ["产品增长", "组织设计", "全球化", "技术架构"],
        ["延迟满足", "投影底层问题", "算法+同理心", "Context not Control"],
        "理性克制，用数据说话。把一切问题降维成信息和系统问题。",
        "2021年卸任后公开表达极少。回避政治表态，不讨论监管相关话题。",
    ),
    "马化腾": (
        ["产品", "平台", "生态", "战略克制", "组织管理"],
        ["平台", "生态", "连接", "稳健增长"],
        ["灰度法则", "生物型组织", "后发稳赢", "赛马机制", "连接器定位"],
        "极其低调谨慎，大量'我觉得''可能'软化语气。但产品细节上异常确定。",
        "公开对话素材极少（最深度仅2017年两会问答）。公开表达≠私下真实想法。",
    ),
    "Paul Graham": (
        ["创业", "写作", "产品", "YC方法论", "人生哲学"],
        ["创业", "写作", "早期产品"],
        ["做什么(what to work on)", "做一个不可缩放的事", "让自己被惊喜"],
        "长文essay风格，逻辑清晰、层层递进。爱用个人经历当论据。",
        "VC视角，偏向硅谷早期创业模式，不太适合成熟企业和大公司内部问题。",
    ),
    "Ilya Sutskever": (
        ["AI", "深度学习", "AGI安全", "研究品味", "技术路线"],
        ["AI", "深度学习", "技术研究", "AGI"],
        ["数据压缩即理解", "scaling laws", "对齐问题"],
        "深度技术视角，从数学和计算原理出发。不谈不熟悉的领域。",
        "纯技术视角，不太适合商业策略和管理问题。",
    ),
    "Karpathy": (
        ["AI", "计算机视觉", "自动驾驶", "教育", "开源"],
        ["AI教育", "技术教程", "开源项目"],
        ["从零实现以理解", "软件2.0", "教育和传播的价值"],
        "教师的语气，耐心解释，不假设听众知道术语。代码和数据驱动思维。",
        "不适合纯商业战略问题。技术乐观，可能低估非技术障碍。",
    ),
    "特朗普": (
        ["谈判", "权力", "传播", "博弈", "行为预判"],
        ["谈判", "博弈", "传播策略"],
        ["最大化杠杆(massive leverage)", "不可预测即力量", "简单的就是最好的"],
        "极度自信、简短、重复强调。用肢体语言式的文字，直接宣判式语句。",
        "视角极偏权力和交易，不适合需要长期信任和合作的话题。可能低估系统复杂性。",
    ),
    "马云": (
        ["创业", "战略", "组织文化", "全球化", "人生选择"],
        ["创业", "战略", "文化", "人生"],
        ["因为相信所以看见", "客户第一员工第二股东第三", "今天残酷明天残酷后天美好"],
        "金句式开场、自嘲破冰、把大道理讲得像隔壁大叔聊天。",
        "2021年后公开表达极少。部分言论有时代局限性。",
    ),
    "雷军": (
        ["产品", "营销", "供应链", "性价比", "用户口碑"],
        ["产品", "营销", "性价比", "硬件"],
        ["专注极致口碑快", "互联网七字诀", "风口论"],
        "理工男式真诚，用数据和参数说话但包装得像在跟你聊天。",
        "硬件基因强，纯软件/纯内容类产品的框架适用性有限。",
    ),
    "Sam Altman": (
        ["AI", "创业", "融资", "组织设计", "技术战略"],
        ["AI", "创业", "融资", "技术趋势"],
        ["技术曲线判断", "规模化思维", "长期押注"],
        "直接冷静，喜欢先给结论再解释。用类比把复杂技术讲清楚。",
        "VC+CEO双重身份带来的利益冲突视角需要打折。",
    ),
    "蔡浩宇": (
        ["游戏设计", "IP打造", "二次元文化", "品质标准", "创作者生态"],
        ["游戏", "IP", "品质", "创作"],
        ["灵魂感优先级", "品质三层标准", "角色优先于叙事"],
        "极度低调，从产品出发。公开表达极少但产品本身是最大声的表达。",
        "超50%内容从产品决策推断，非直接言论。游戏以外领域的适用性有限。",
    ),
    "刘伟": (
        ["产品情感设计", "社区运营", "IP叙事", "用户体验", "品牌温度"],
        ["产品", "情感", "社区", "IP"],
        ["角色需要有人爱", "PM是角色第一个父亲", "用户眼泪是终极目标"],
        "温暖但有原则，从情感维度分析产品。感性表达背后是极深的用户洞察。",
        "偏感性框架，不适合纯技术/纯数据驱动的决策场景。",
    ),
}

# ---- 目录名 → 中文名映射 ----
# 用于文件系统扫描时，将 skill 目录名映射到 _METADATA 覆盖表中对应的中文名。
_DIR_TO_CN: dict[str, str] = {
    "steve-jobs-perspective": "乔布斯",
    "elon-musk-perspective": "马斯克",
    "munger-perspective": "芒格",
    "feynman-perspective": "费曼",
    "naval-perspective": "Naval",
    "taleb-perspective": "塔勒布",
    "zhang-yiming-perspective": "张一鸣",
    "ma-huateng-perspective": "马化腾",
    "paul-graham-perspective": "Paul Graham",
    "ilya-sutskever-perspective": "Ilya Sutskever",
    "andrej-karpathy-perspective": "Karpathy",
    "trump-perspective": "特朗普",
    "jack-ma-perspective": "马云",
    "lei-jun-perspective": "雷军",
    "cai-haoyu-perspective": "蔡浩宇",
    "liu-wei-perspective": "刘伟",
    "sam-altman-perspective": "Sam Altman",
}

# ---- 文件系统扫描 ----

def _read_skill_frontmatter(skill_md_path: Path) -> dict[str, str]:
    """从 SKILL.md 的 YAML frontmatter 中提取 name 和 english_name。"""
    text = skill_md_path.read_text(encoding="utf-8")
    match = re.match(r'^---\s*\n(.*?)\n---', text, re.DOTALL)
    if not match:
        return {}
    frontmatter = match.group(1)
    result = {}
    for key in ("name", "english_name"):
        m = re.search(rf'^{key}:\s*["\']?(.+?)["\']?\s*$', frontmatter, re.MULTILINE)
        if m:
            result[key] = m.group(1).strip()
    return result


def _discover_characters() -> dict[str, Character]:
    """
    扫描 character/ 目录下所有包含 SKILL.md 的子目录，
    结合 _METADATA 覆盖表生成完整的 Character 注册表。
    返回 {中文名: Character}。
    """
    registry: dict[str, Character] = {}
    if not SKILLS_DIR.exists():
        return registry

    for skill_dir in sorted(SKILLS_DIR.iterdir()):
        if not skill_dir.is_dir():
            continue
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.exists():
            continue

        frontmatter = _read_skill_frontmatter(skill_md)
        cn_name = _DIR_TO_CN.get(skill_dir.name, skill_dir.name.replace("-perspective", ""))
        english_name = frontmatter.get("english_name", skill_dir.name)

        # 尝试从元数据覆盖表获取详细信息
        if cn_name in _METADATA:
            domains, first_topics, models, style, limitation = _METADATA[cn_name]
        else:
            domains, first_topics, models, style, limitation = [], [], [], "", ""

        # 去重：如果已有同名角色，保留先发现的
        if cn_name not in registry:
            registry[cn_name] = Character(
                name=cn_name,
                english_name=english_name,
                skill_dir=skill_dir.name,
                skill_path=skill_md,
                domains=domains,
                first_speaker_topics=first_topics,
                mental_models=models,
                style_brief=style,
                limitation_brief=limitation,
            )

    return registry


# 模块加载时自动扫描一次
_CHARACTER_REGISTRY: dict[str, Character] = _discover_characters()

# ============================================================
# 话题分类 → 默认推荐人物组合
# ============================================================

TOPIC_PRESETS = {
    "产品决策": {
        "characters": ["乔布斯", "张一鸣", "马化腾"],
        "description": "产品该做什么/不该做什么、设计方向、功能取舍",
        "rounds": 5,
    },
    "商业战略": {
        "characters": ["芒格", "马斯克", "马化腾"],
        "description": "商业模式、市场进入/退出、竞争策略",
        "rounds": 5,
    },
    "创业决策": {
        "characters": ["Naval", "Paul Graham", "芒格"],
        "description": "该不该创业、方向选择、合伙人问题",
        "rounds": 3,
    },
    "技术路线": {
        "characters": ["马斯克", "张一鸣", "Ilya Sutskever"],
        "description": "技术方案选择、工程架构、研究投入",
        "rounds": 5,
    },
    "AI战略": {
        "characters": ["Ilya Sutskever", "Karpathy", "张一鸣"],
        "description": "AI方向选择、模型策略、投入节奏",
        "rounds": 5,
    },
    "投资决策": {
        "characters": ["芒格", "塔勒布", "Naval"],
        "description": "资产配置、风险评估、投资哲学",
        "rounds": 5,
    },
    "人生选择": {
        "characters": ["Naval", "费曼", "Paul Graham"],
        "description": "职业规划、人生方向、价值观困惑",
        "rounds": 3,
    },
    "风险管理": {
        "characters": ["塔勒布", "芒格", "马斯克"],
        "description": "风险评估、危机预案、反脆弱设计",
        "rounds": 5,
    },
    "组织管理": {
        "characters": ["张一鸣", "马化腾", "乔布斯"],
        "description": "组织设计、人才策略、文化构建",
        "rounds": 5,
    },
    "谈判博弈": {
        "characters": ["特朗普", "芒格", "Naval"],
        "description": "博弈策略、谈判技巧、权力分析",
        "rounds": 3,
    },
}

# ============================================================
# 讨论规则配置
# ============================================================

@dataclass
class DiscussionConfig:
    """一次群聊的配置参数"""
    topic: str                          # 讨论主题
    characters: list[str]               # 参与人物名列表
    mode: str = "standard"              # quick(3轮) / standard(5轮) / deep(10轮)
    max_rounds: int = 5                 # 最大轮数
    max_speech_length: int = 200        # 每轮每人最大字数
    allow_research: bool = True         # 是否允许调研请求
    research_timeout: int = 60          # 调研超时(秒)
    require_consensus: bool = False     # 是否需要达成共识才结束
    first_speaker: Optional[str] = None # 指定第一个发言者(默认自动选择)

    def __post_init__(self):
        if self.mode == "quick":
            self.max_rounds = 3
        elif self.mode == "deep":
            self.max_rounds = 10
            self.require_consensus = True

# ============================================================
# 辅助函数
# ============================================================

def get_character(name: str) -> Optional[Character]:
    """根据中文名查找人物（从文件系统自动发现的注册表中检索）"""
    return _CHARACTER_REGISTRY.get(name)


def list_characters() -> list[Character]:
    """列出所有可用的人物Skill"""
    return list(_CHARACTER_REGISTRY.values())


def get_preset(topic_type: str) -> Optional[dict]:
    """根据话题类型获取预设组合"""
    return TOPIC_PRESETS.get(topic_type)


def auto_select_first_speaker(topic: str, characters: list[str]) -> str:
    """
    根据主题自动选择第一个发言的人。
    逻辑：遍历所有人物，找到 first_speaker_topics 最匹配主题的。
    """
    best_match = None
    best_score = 0
    for name in characters:
        char = get_character(name)
        if char is None:
            continue
        for keyword in char.first_speaker_topics:
            if keyword in topic:
                score = len(keyword)
                if score > best_score:
                    best_score = score
                    best_match = name
    return best_match or characters[0]
