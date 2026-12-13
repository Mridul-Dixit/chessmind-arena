import chess
import pytest
import torch
from torch import nn

from app.llm.base import AIProviderError, ChessDecision
from app.services.chess_service import ChessService
from chessmind_policy import PolicyCandidate
from chessmind_policy.encoding import encode_move
from chessmind_policy.inference import ChessPolicyService


class FakePolicy:
    def get_candidate_moves(self, board, top_k=5):
        candidate = "e7e5"
        if chess.Move.from_uci(candidate) not in board.legal_moves:
            return []
        return [PolicyCandidate(move=candidate, score=1.0)]


class FakeChooser:
    def choose_move(self, fen, candidates):
        return ChessDecision(
            move=candidates[0].move,
            explanation="I am claiming space in the center.",
        )


def create_service(policy=None, move_chooser=None):
    return ChessService(
        policy=policy or FakePolicy(),
        move_chooser=move_chooser or FakeChooser(),
    )


def test_new_game_starts_with_white():
    state = create_service().get_board_state()

    assert state["turn"] == "white"
    assert state["is_check"] is False
    assert state["is_game_over"] is False
    assert state["move_history"] == []


def test_human_and_ai_moves_return_history_and_explanation():
    result = create_service().make_move("e2e4")

    assert result["move"] == "e2e4"
    assert result["ai_move"] == "e7e5"
    assert result["ai_explanation"] == "I am claiming space in the center."
    assert result["turn"] == "white"
    assert [entry["san"] for entry in result["move_history"]] == ["e4", "e5"]
    assert [entry["player"] for entry in result["move_history"]] == [
        "white",
        "black",
    ]
    assert result["move_history"][1]["explanation"] == (
        "I am claiming space in the center."
    )


def test_illegal_move():
    with pytest.raises(ValueError, match="Illegal move"):
        create_service().make_move("e2e5")


def test_invalid_move_format():
    with pytest.raises(ValueError, match="Invalid UCI move"):
        create_service().make_move("hello")


def test_failed_ai_turn_does_not_commit_human_move():
    class FailedChooser:
        def choose_move(self, fen, candidates):
            raise AIProviderError("Groq unavailable")

    service = create_service(move_chooser=FailedChooser())
    starting_fen = service.get_board_state()["fen"]

    with pytest.raises(AIProviderError, match="Groq unavailable"):
        service.make_move("e2e4")

    assert service.get_board_state()["fen"] == starting_fen
    assert service.get_board_state()["move_history"] == []


def test_rejects_move_outside_policy_candidates_without_committing():
    class InvalidChooser:
        def choose_move(self, fen, candidates):
            return ChessDecision("d7d5", "I am taking the center.")

    service = create_service(move_chooser=InvalidChooser())
    starting_fen = service.get_board_state()["fen"]

    with pytest.raises(AIProviderError, match="outside the policy candidates"):
        service.make_move("e2e4")

    assert service.get_board_state()["fen"] == starting_fen


def test_reset_game():
    service = create_service()
    service.make_move("e2e4")
    state = service.reset_game()

    assert state["turn"] == "white"
    assert state["move_history"] == []


def test_policy_returns_top_k_legal_moves_in_score_order():
    class FixedLogits(nn.Module):
        def __init__(self):
            super().__init__()
            self.logits = torch.zeros(20_480)
            self.logits[encode_move(chess.Move.from_uci("e2e4"))] = 3.0
            self.logits[encode_move(chess.Move.from_uci("d2d4"))] = 2.0

        def forward(self, board_tensor):
            return self.logits.unsqueeze(0)

    board = chess.Board()
    policy = ChessPolicyService(model=FixedLogits(), device=torch.device("cpu"))
    candidates = policy.get_candidate_moves(board, top_k=2)

    assert [candidate.move for candidate in candidates] == ["e2e4", "d2d4"]
    assert all(
        chess.Move.from_uci(candidate.move) in board.legal_moves
        for candidate in candidates
    )
