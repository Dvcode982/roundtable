from typing import Any

from pydantic import BaseModel, Field


class ModelConfig(BaseModel):
    provider_name: str = "OpenAI-compatible"
    api_key: str = Field(default="", repr=False)
    base_url: str = ""
    model_id: str = ""
    temperature: float = 0.8
    max_tokens: int = 8192
    timeout_seconds: int = 60
    stream: bool = True
    enable_thinking: bool = False


class StartChatRequest(BaseModel):
    topic: str
    characters: list[str]
    selected_mental_models: dict[str, list[str]] = Field(default_factory=dict)
    runtime_model_config: ModelConfig | None = Field(default=None, alias="model_config")
    allow_research: bool = False
    first_speaker: str | None = None
    max_rounds: int = 5


class AppendQuestionRequest(BaseModel):
    question: str
    target_characters: list[str] = Field(default_factory=list)


class AddCharactersRequest(BaseModel):
    characters: list[str]
    entry_mode: str = "respond_to_existing_disagreement"


class NextRoundRequest(BaseModel):
    runtime_model_config: ModelConfig | None = Field(default=None, alias="model_config")


class DistillRequest(BaseModel):
    name: str
    english_name: str = ""
    description: str = ""
    domains: list[str] = Field(default_factory=list)
    content: str


class ErrorPayload(BaseModel):
    code: str
    message: str
    detail: str = ""
    retryable: bool = False


class ApiErrorResponse(BaseModel):
    error: ErrorPayload


class StreamEvent(BaseModel):
    type: str
    session_id: str
    payload: dict[str, Any] = Field(default_factory=dict)
