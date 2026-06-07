from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class ResearchState:
    requests: list[dict] = field(default_factory=list)

    def add_request(self, question: str, requester: str, urgency: str = "medium") -> str:
        task_id = f"research_{datetime.now().strftime('%H%M%S')}_{requester[:4]}"
        self.requests.append({
            "id": task_id,
            "question": question,
            "requester": requester,
            "urgency": urgency,
            "status": "pending",
            "result": None,
        })
        return task_id


def extract_research_requests(speech_responses: list[dict]) -> list[dict]:
    return [
        s["research_request"]
        for s in speech_responses
        if s.get("research_request") not in (None, "null", "")
        and isinstance(s.get("research_request"), dict)
    ]


def format_research_not_available(question: str, requester: str) -> str:
    return f"[调研未启用] {requester} 请求了调研：「{question}」。当前核心版本调研工具不可用，不会伪造结果。讨论将基于现有信息继续。"
