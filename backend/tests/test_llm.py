import pytest

from app.llm.base import AIProviderError
from app.llm.groq import parse_model_decision
from chessmind_policy import PolicyCandidate


def test_groq_response_must_choose_a_candidate_and_explain_it():
    candidates = [
        PolicyCandidate(move="e7e5", score=1.2),
        PolicyCandidate(move="c7c5", score=0.8),
    ]

    decision = parse_model_decision(
        '{"move": "e7e5", "explanation": "  I am taking the center.  "}',
        candidates,
    )

    assert decision.move == "e7e5"
    assert decision.explanation == "I am taking the center."


@pytest.mark.parametrize(
    "content",
    [
        "not json",
        '{"move": "d7d5", "explanation": "I am taking the center."}',
        '{"move": "e7e5", "explanation": ""}',
    ],
)
def test_groq_response_rejects_malformed_or_unsupported_decisions(content):
    candidates = [PolicyCandidate(move="e7e5", score=1.2)]

    with pytest.raises(AIProviderError):
        parse_model_decision(content, candidates)
