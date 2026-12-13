from typing import Literal, Optional

from pydantic import BaseModel


class MoveRequest(BaseModel):
    move: str


class MoveHistoryEntry(BaseModel):
    move: str
    san: str
    player: Literal["white", "black"]
    explanation: Optional[str] = None


class BoardResponse(BaseModel):
    fen: str
    turn: str
    is_check: bool
    is_game_over: bool
    result: Optional[str] = None
    move_history: list[MoveHistoryEntry]


class MoveResponse(BoardResponse):
    move: str
    ai_move: Optional[str] = None
    ai_explanation: Optional[str] = None
