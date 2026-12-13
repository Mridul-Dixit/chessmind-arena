from app.llm.base import CandidateProvider, MoveChooser
from app.llm.groq import GroqMoveChooser
from chessmind_policy import ChessPolicyService


def build_chess_components() -> tuple[CandidateProvider, MoveChooser]:
    return ChessPolicyService(), GroqMoveChooser()