from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException

from app.llm.base import AIProviderError
from app.schemas.chess import (
    MoveRequest,
    MoveResponse,
    BoardResponse,
)
from app.services.chess_service import ChessService


router = APIRouter()


@lru_cache(maxsize=1)
def get_chess_service() -> ChessService:
    return ChessService()


@router.get("/board", response_model=BoardResponse)
def get_board(service: ChessService = Depends(get_chess_service)):
    return service.get_board_state()


@router.post("/move", response_model=MoveResponse)
def make_move(
    request: MoveRequest,
    service: ChessService = Depends(get_chess_service),
):
    try:
        return service.make_move(request.move)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )
    except AIProviderError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc


@router.post("/reset", response_model=BoardResponse)
def reset_game(service: ChessService = Depends(get_chess_service)):
    return service.reset_game()