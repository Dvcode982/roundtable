import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from orchestrator import GroupChatOrchestrator


def test_finalize_includes_extension_rounds_when_present():
    orch = GroupChatOrchestrator(topic="测试", characters=["费曼", "Naval"])
    assert orch.setup()

    orch.state.key_insights.append("追加问题 E1: 如果我只有三个月现金流？")
    orch.state.key_insights.append("追加问题 E2: 团队该分多少股权？")
    orch.state.rounds_completed = 5

    json_path, _ = orch.finalize()

    data = json.loads(json_path.read_text(encoding="utf-8"))
    insights = data["outcome"]["key_insights"]
    assert len(insights) >= 2
    assert any("E1" in line for line in insights)
    assert any("E2" in line for line in insights)
