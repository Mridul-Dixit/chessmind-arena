import chess
import torch


INPUT_CHANNELS = 18
NUM_MOVE_CLASSES = 20_480
BASE_MOVE_CLASSES = 64 * 64

PROMOTION_TO_INDEX = {
    chess.KNIGHT: 0,
    chess.BISHOP: 1,
    chess.ROOK: 2,
    chess.QUEEN: 3,
}


def encode_board(board: chess.Board) -> torch.Tensor:
    encoded = torch.zeros(
        (INPUT_CHANNELS, 8, 8),
        dtype=torch.float32,
    )

    for square, piece in board.piece_map().items():
        row = 7 - chess.square_rank(square)
        col = chess.square_file(square)
        channel = piece.piece_type - 1
        if piece.color == chess.BLACK:
            channel += 6
        encoded[channel, row, col] = 1.0

    if board.turn == chess.BLACK:
        encoded[12, :, :] = 1.0

    castling_rights = (
        board.has_kingside_castling_rights(chess.WHITE),
        board.has_queenside_castling_rights(chess.WHITE),
        board.has_kingside_castling_rights(chess.BLACK),
        board.has_queenside_castling_rights(chess.BLACK),
    )
    for channel, has_right in enumerate(castling_rights, start=13):
        if has_right:
            encoded[channel, :, :] = 1.0

    if board.ep_square is not None:
        row = 7 - chess.square_rank(board.ep_square)
        col = chess.square_file(board.ep_square)
        encoded[17, row, col] = 1.0

    return encoded


def encode_move(move: chess.Move) -> int:
    base_index = move.from_square * 64 + move.to_square
    if move.promotion is None:
        return base_index

    try:
        promotion_index = PROMOTION_TO_INDEX[move.promotion]
    except KeyError as exc:
        raise ValueError(f"Unsupported promotion move: {move.uci()}") from exc

    return BASE_MOVE_CLASSES + promotion_index * BASE_MOVE_CLASSES + base_index
