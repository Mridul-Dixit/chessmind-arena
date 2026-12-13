import os
from dataclasses import dataclass
from typing import Optional

import chess
import torch
from huggingface_hub import hf_hub_download
from torch import nn

from chessmind_policy.encoding import (
    INPUT_CHANNELS,
    NUM_MOVE_CLASSES,
    encode_board,
    encode_move,
)
from chessmind_policy.model import ChessResNetPolicy


MODEL_FILENAME = "model_checkpoint.pth"
DEFAULT_TOP_K = 5


@dataclass(frozen=True)
class PolicyCandidate:
    move: str
    score: float


def load_policy_model(
    repo_id: Optional[str] = None,
    token: Optional[str] = None,
) -> tuple[nn.Module, torch.device]:
    checkpoint_path = hf_hub_download(
        repo_id=repo_id
        or os.getenv(
            "CHESS_POLICY_MODEL_REPO",
            "Mridul-Dixit/chessmind-arena-policy-model",
        ),
        filename=MODEL_FILENAME,
        token=token or os.getenv("HF_TOKEN") or None,
    )
    checkpoint = torch.load(
        checkpoint_path,
        map_location="cpu",
        weights_only=True,
    )

    if not isinstance(checkpoint, dict):
        raise ValueError("Policy checkpoint must contain a checkpoint dictionary")

    config = checkpoint.get("config")
    if not isinstance(config, dict):
        raise ValueError("Policy checkpoint is missing its model configuration")
    if config.get("architecture") != "ChessResNetPolicy":
        raise ValueError(
            "Unsupported policy architecture in checkpoint: "
            f"{config.get('architecture')!r}"
        )

    input_channels = config.get("input_channels", INPUT_CHANNELS)
    num_classes = config.get("num_classes", NUM_MOVE_CLASSES)
    channels = config.get("channels", 128)
    num_blocks = config.get("num_blocks", 6)
    if input_channels != INPUT_CHANNELS or num_classes != NUM_MOVE_CLASSES:
        raise ValueError("Policy checkpoint uses unsupported board or move encoding")

    state_dict = checkpoint.get("model_state_dict")
    if not isinstance(state_dict, dict):
        raise ValueError("Policy checkpoint is missing model_state_dict")

    model = ChessResNetPolicy(
        input_channels=input_channels,
        num_classes=num_classes,
        channels=channels,
        num_blocks=num_blocks,
    )
    model.load_state_dict(state_dict, strict=True)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)
    model.eval()
    return model, device


class ChessPolicyService:
    def __init__(
        self,
        model: Optional[nn.Module] = None,
        device: Optional[torch.device] = None,
    ):
        if model is None:
            self.model, self.device = load_policy_model()
        else:
            self.model = model
            self.device = device or torch.device("cpu")
            self.model.to(self.device)
            self.model.eval()

    @torch.inference_mode()
    def get_candidate_moves(
        self,
        board: chess.Board,
        top_k: int = DEFAULT_TOP_K,
    ) -> list[PolicyCandidate]:
        if top_k < 1:
            raise ValueError("top_k must be at least 1")
        if not board.is_valid():
            raise ValueError("Cannot rank moves for an invalid chess position")

        legal_moves = list(board.legal_moves)
        if not legal_moves:
            return []

        board_tensor = encode_board(board).unsqueeze(0).to(self.device)
        logits = self.model(board_tensor)[0]
        candidates = [
            PolicyCandidate(
                move=board.uci(move, chess960=False),
                score=float(logits[encode_move(move)].item()),
            )
            for move in legal_moves
        ]
        candidates.sort(key=lambda candidate: candidate.score, reverse=True)
        return candidates[:top_k]
