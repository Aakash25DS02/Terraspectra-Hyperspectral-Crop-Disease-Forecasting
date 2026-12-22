
from pydantic import BaseModel, Field
from fastapi import APIRouter

from backend.app.services.ai_assistant_service import (
    generate_assistant_response,
)


router = APIRouter(tags=["AI Assistant"])


class AIQuestion(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    zone: dict | None = None
    zones: list[dict] = Field(default_factory=list)


@router.post("/ai/ask")
def ask_ai(request: AIQuestion):
    """Answer crop-monitoring questions using rule-based guidance."""

    return generate_assistant_response(
        question=request.question,
        zone=request.zone,
        zones=request.zones,
    )