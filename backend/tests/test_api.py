import chess
import pytest
from fastapi.testclient import TestClient

from app.api.chess import get_chess_service
from app.llm.base import AIProviderError, ChessDecision
from app.main import app
from app.services.chess_service import ChessService
from chessmind_policy import PolicyCandidate


class FakePolicy:
    def get_candidate_moves(self, board, top_k=5):
        return [PolicyCandidate(move="e7e5", score=1.0)]


class FakeChooser:
    def choose_move(self, fen, candidates):
        return ChessDecision("e7e5", "I am taking the center.")


@pytest.fixture
def api_client():
    service = ChessService(FakePolicy(), FakeChooser())
    app.dependency_overrides[get_chess_service] = lambda: service
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def test_move_endpoint_returns_ai_move_commentary_and_history(api_client):
    response = api_client.post("/chess/move", json={"move": "e2e4"})

    assert response.status_code == 200
    assert response.json()["ai_move"] == "e7e5"
    assert response.json()["ai_explanation"] == "I am taking the center."
    assert response.json()["move_history"][1]["explanation"] == (
        "I am taking the center."
    )


def test_ai_provider_failure_returns_gateway_error_without_committing(api_client):
    service = api_client.app.dependency_overrides[get_chess_service]()

    class FailedChooser:
        def choose_move(self, fen, candidates):
            raise AIProviderError("Groq could not select a move. Try again.")

    service.move_chooser = FailedChooser()
    initial_fen = chess.Board().fen()

    response = api_client.post("/chess/move", json={"move": "e2e4"})

    assert response.status_code == 502
    assert api_client.get("/chess/board").json()["fen"] == initial_fen
