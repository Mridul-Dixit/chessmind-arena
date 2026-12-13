import json
import logging
import os
from typing import Sequence

import chess
from dotenv import load_dotenv
from openai import APIError, OpenAI

from app.llm.base import AIProviderError, ChessDecision
from chessmind_policy import PolicyCandidate


load_dotenv()
logger = logging.getLogger(__name__)


def parse_model_decision(
    content: str,
    candidates: Sequence[PolicyCandidate],
) -> ChessDecision:
    try:
        response = json.loads(content)
    except json.JSONDecodeError as exc:
        raise AIProviderError("Groq returned invalid JSON") from exc

    if not isinstance(response, dict):
        raise AIProviderError("Groq response must be a JSON object")

    move = response.get("move")
    explanation = response.get("explanation")
    if not isinstance(move, str) or not isinstance(explanation, str):
        raise AIProviderError("Groq response must include move and explanation")

    move = move.strip()
    explanation = " ".join(explanation.split())
    allowed_moves = {candidate.move for candidate in candidates}
    if move not in allowed_moves:
        raise AIProviderError("Groq selected a move outside the policy candidates")
    if not explanation:
        raise AIProviderError("Groq returned an empty move explanation")
    if len(explanation) > 180:
        raise AIProviderError("Groq explanation must be no more than 180 characters")

    return ChessDecision(move=move, explanation=explanation)


class GroqMoveChooser:
    def __init__(
        self,
        model_name: str | None = None,
        client: OpenAI | None = None,
    ):
        api_key = os.getenv("GROQ_API_KEY")
        if client is None and not api_key:
            raise ValueError("GROQ_API_KEY is not set")

        self.model_name = model_name or os.getenv(
            "GROQ_MODEL",
            "openai/gpt-oss-20b",
        )
        self.client = client or OpenAI(
            base_url="https://api.groq.com/openai/v1",
            api_key=api_key,
            timeout=45.0,
            max_retries=1,
        )

    def choose_move(
        self,
        fen: str,
        candidates: Sequence[PolicyCandidate],
    ) -> ChessDecision:
        if not candidates:
            raise AIProviderError("No policy candidates were supplied to Groq")

        board = chess.Board(fen)
        candidate_details = []
        for candidate in candidates:
            try:
                move = chess.Move.from_uci(candidate.move)
            except ValueError as exc:
                raise AIProviderError(
                    "Policy supplied a candidate with invalid UCI notation"
                ) from exc
            if move not in board.legal_moves:
                raise AIProviderError(
                    "Policy supplied a move that is illegal for the position"
                )
            candidate_details.append(
                {"uci": candidate.move, "san": board.san(move)}
            )
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Choose the strongest move only from the supplied candidates. "
                            "Do not provide detailed analysis. Return one JSON object with "
                            'exactly these fields: "move" (candidate UCI) and '
                            '"explanation" (one brief, natural sentence for the '
                            "human opponent, at most 180 characters). "
                            "Mention a simple strategic idea when relevant."
                        ),
                    },
                    {
                        "role": "user",
                        "content": (
                            f"Position (FEN): {fen}\n"
                            "Candidate moves:\n"
                            f"{json.dumps(candidate_details)}"
                        ),
                    },
                ],
                temperature=0.2,
                max_completion_tokens=512,
                reasoning_effort="low",
                response_format={"type": "json_object"},
            )
        except APIError as exc:
            logger.exception("Groq move selection request failed")
            raise AIProviderError("Groq could not select a move. Try again.") from exc

        if not response.choices:
            raise AIProviderError("Groq returned an empty response")
        content = response.choices[0].message.content
        if not content:
            raise AIProviderError("Groq returned an empty response")
        return parse_model_decision(
            content,
            candidates,
        )
