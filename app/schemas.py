from typing import Literal
from pydantic import BaseModel, Field

class Ask(BaseModel):
    question: str = Field(min_length=3, max_length=500)

class Citation(BaseModel):
    doc: str
    quote: str
    start: int
    end: int

class Answer(BaseModel):
    status: Literal["answered", "refused"]
    answer: str
    citations: list[Citation] = []
    tool: str | None = None
    chunk_ids: list[str] = []
    input_tokens: int = 0
    output_tokens: int = 0
    llm_ms: float = 0
