from dataclasses import dataclass
from typing import Protocol, Sequence

import chess

from chessmind_policy import PolicyCandidate


@dataclass(frozen=True)
class ChessDecision:
    move: str
    explanation: str


class CandidateProvider(Protocol):
    def get_candidate_moves(
        self,
        board: chess.Board,
        top_k: int = 5,
    ) -> list[PolicyCandidate]:
        ...


class MoveChooser(Protocol):
    def choose_move(
        self,
        fen: str,
        candidates: Sequence[PolicyCandidate],
    ) -> ChessDecision:
        ...


class AIProviderError(RuntimeError):
    pass
