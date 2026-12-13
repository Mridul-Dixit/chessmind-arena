import chess

from app.llm.base import (
    AIProviderError,
    CandidateProvider,
    MoveChooser,
)
from app.llm.model_factory import build_chess_components
from chessmind_policy import DEFAULT_TOP_K


class ChessService:
    def __init__(
        self,
        policy: CandidateProvider | None = None,
        move_chooser: MoveChooser | None = None,
    ):
        if (policy is None) != (move_chooser is None):
            raise ValueError("Policy and move chooser must be provided together")

        if policy is None:
            policy, move_chooser = build_chess_components()
        if policy is None or move_chooser is None:
            raise RuntimeError("Could not initialize chess AI components")

        self.board = chess.Board()
        self.policy = policy
        self.move_chooser = move_chooser
        self.ai_explanations: dict[int, str] = {}

    def get_board_state(self):
        return {
            "fen": self.board.fen(),
            "turn": self._get_turn(),
            "is_check": self.board.is_check(),
            "is_game_over": self.board.is_game_over(),
            "result": self._get_result(),
            "move_history": self._get_move_history(),
        }

    def make_move(self, move: str):
        try:
            chess_move = chess.Move.from_uci(move)
        except ValueError as exc:
            raise ValueError("Invalid UCI move") from exc

        next_board = self.board.copy(stack=True)
        if chess_move not in next_board.legal_moves:
            raise ValueError("Illegal move")

        next_board.push(chess_move)
        ai_move = None
        ai_explanation = None
        ai_move_index = None

        if not next_board.is_game_over() and next_board.turn == chess.BLACK:
            candidates = self.policy.get_candidate_moves(
                next_board,
                top_k=DEFAULT_TOP_K,
            )
            if not candidates:
                raise AIProviderError("Policy model returned no candidate moves")

            decision = self.move_chooser.choose_move(
                next_board.fen(),
                candidates,
            )
            candidate_moves = {candidate.move for candidate in candidates}
            if decision.move not in candidate_moves:
                raise AIProviderError(
                    "Move chooser selected a move outside the policy candidates"
                )

            try:
                ai_chess_move = chess.Move.from_uci(decision.move)
            except ValueError as exc:
                raise AIProviderError(
                    "Move chooser returned an invalid UCI move"
                ) from exc
            if ai_chess_move not in next_board.legal_moves:
                raise AIProviderError(
                    "Move chooser returned a move that is illegal for the position"
                )
            if not decision.explanation.strip():
                raise AIProviderError("Move chooser returned no explanation")

            ai_move_index = len(next_board.move_stack)
            next_board.push(ai_chess_move)
            ai_move = decision.move
            ai_explanation = decision.explanation

        self.board = next_board
        if ai_move_index is not None and ai_explanation is not None:
            self.ai_explanations[ai_move_index] = ai_explanation
        state = self.get_board_state()
        state.update(
            {
                "move": move,
                "ai_move": ai_move,
                "ai_explanation": ai_explanation,
            }
        )
        return state

    def reset_game(self):
        self.board.reset()
        self.ai_explanations.clear()
        return self.get_board_state()

    def _get_move_history(self):
        replay_board = chess.Board()
        history = []
        for index, move in enumerate(self.board.move_stack):
            history.append(
                {
                    "move": replay_board.uci(move, chess960=False),
                    "san": replay_board.san(move),
                    "player": self._get_player(replay_board.turn),
                    "explanation": self.ai_explanations.get(index),
                }
            )
            replay_board.push(move)
        return history

    @staticmethod
    def _get_player(color: chess.Color) -> str:
        return "white" if color == chess.WHITE else "black"

    def _get_turn(self):
        return self._get_player(self.board.turn)

    def _get_result(self):
        if not self.board.is_game_over():
            return None

        if self.board.is_checkmate():
            winner = "black" if self.board.turn == chess.WHITE else "white"
            return f"{winner}_wins"

        if self.board.is_stalemate():
            return "draw_stalemate"

        if self.board.is_insufficient_material():
            return "draw_insufficient_material"

        if self.board.is_fifty_moves():
            return "draw_fifty_moves"

        if self.board.is_repetition():
            return "draw_repetition"

        return "draw"
