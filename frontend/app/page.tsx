"use client";

import { useEffect, useState } from "react";
import { Chess } from "chess.js";
import { Chessboard } from "react-chessboard";
import {
  getBoard,
  makeMove,
  resetGame,
  type BoardState,
  type MoveResponse,
} from "../lib/api";

const resultLabels: Record<string, string> = {
  white_wins: "You win!",
  black_wins: "The AI wins",
  draw_stalemate: "Draw by stalemate",
  draw_insufficient_material: "Draw by insufficient material",
  draw_fifty_moves: "Draw by the fifty-move rule",
  draw_repetition: "Draw by repetition",
  draw: "Draw",
};

export default function Home() {
  const [game, setGame] = useState(new Chess());
  const [boardState, setBoardState] = useState<BoardState | null>(null);
  const [lastAiTurn, setLastAiTurn] = useState<{
    move: string;
    explanation: string;
  } | null>(null);
  const [error, setError] = useState("");
  const [isThinking, setIsThinking] = useState(false);

  useEffect(() => {
    async function loadBoard() {
      try {
        const state = await getBoard();
        setBoardState(state);
        setGame(new Chess(state.fen));
        const previousAiMove = [...state.move_history]
          .reverse()
          .find((entry) => entry.player === "black" && entry.explanation);
        setLastAiTurn(
          previousAiMove
            ? {
                move: previousAiMove.move,
                explanation: previousAiMove.explanation ?? "",
              }
            : null,
        );
      } catch {
        setError("Could not connect to the chess server.");
      }
    }

    void loadBoard();
  }, []);

  function handleMove({
    sourceSquare,
    targetSquare,
  }: {
    piece: unknown;
    sourceSquare: string;
    targetSquare: string | null;
  }) {
    if (!targetSquare) return false;
    if (boardState?.turn !== "white" || isThinking || boardState.is_game_over) {
      return false;
    }

    setError("");
    const gameCopy = new Chess(game.fen());

    try {
      const move = gameCopy.move({
        from: sourceSquare,
        to: targetSquare,
        promotion: "q",
      });
      if (!move) return false;

      const uciMove = `${sourceSquare}${targetSquare}${move.promotion ?? ""}`;
      setGame(gameCopy);
      setIsThinking(true);

      makeMove(uciMove)
        .then((state: MoveResponse) => {
          setBoardState(state);
          setGame(new Chess(state.fen));
          setLastAiTurn(
            state.ai_move && state.ai_explanation
              ? {
                  move: state.ai_move,
                  explanation: state.ai_explanation,
                }
              : null,
          );
        })
        .catch((requestError: unknown) => {
          setError(
            requestError instanceof Error
              ? requestError.message
              : "Failed to make move",
          );
          if (boardState) {
            setGame(new Chess(boardState.fen));
          }
        })
        .finally(() => setIsThinking(false));

      return true;
    } catch {
      return false;
    }
  }

  async function handleReset() {
    if (isThinking) return;

    try {
      setError("");
      const state = await resetGame();
      setBoardState(state);
      setGame(new Chess(state.fen));
      setLastAiTurn(null);
    } catch {
      setError("Failed to reset game.");
    }
  }

  const chessboardOptions = {
    position: game.fen(),
    onPieceDrop: handleMove,
  };
  const turnLabel = isThinking
    ? "AI thinking"
    : boardState?.turn === "white"
      ? "Your move"
      : "AI to move";

  return (
    <main className="min-h-screen bg-[#0b1110] text-stone-100">
      <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:py-10">
        <header className="mb-8 flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.3em] text-emerald-400">
              ChessMind Arena
            </p>
            <h1 className="mt-2 text-3xl font-semibold tracking-tight sm:text-4xl">
              Your next move matters.
            </h1>
            <p className="mt-2 max-w-xl text-sm text-stone-400">
              Play White against an AI that combines policy-ranked candidates
              with LLM-powered move commentary.
            </p>
          </div>
          <div className="rounded-full border border-emerald-900 bg-emerald-950/60 px-4 py-2 text-sm text-emerald-300">
            Policy + Groq
          </div>
        </header>

        <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,1.35fr)_minmax(300px,0.65fr)]">
          <section className="rounded-2xl border border-white/10 bg-[#121a18] p-3 shadow-2xl shadow-black/30 sm:p-5">
            <div className="mb-4 flex items-center justify-between gap-3 px-1">
              <div>
                <p className="text-sm font-medium text-stone-200">
                  White <span className="text-stone-500">· You</span>
                </p>
              </div>
              <div
                className={`rounded-full px-3 py-1 text-xs font-medium ${
                  isThinking
                    ? "bg-amber-950 text-amber-300"
                    : boardState?.turn === "white"
                      ? "bg-emerald-950 text-emerald-300"
                      : "bg-white/5 text-stone-400"
                }`}
                aria-live="polite"
              >
                {turnLabel}
              </div>
              <p className="text-sm font-medium text-stone-200">
                Black <span className="text-stone-500">· AI</span>
              </p>
            </div>
            <div className="overflow-hidden rounded-lg">
              <Chessboard options={chessboardOptions} />
            </div>
            <p className="mt-3 px-1 text-xs text-stone-500">
              Drag a piece to make your move. Promotion currently defaults to a
              queen.
            </p>
          </section>

          <aside className="space-y-5">
            <section className="rounded-2xl border border-white/10 bg-[#121a18] p-5">
              <div className="flex items-center justify-between">
                <h2 className="text-lg font-semibold">Game status</h2>
                <span className="text-xs uppercase tracking-wider text-stone-500">
                  {boardState?.is_check ? "Check" : "In play"}
                </span>
              </div>

              {isThinking && (
                <div
                  className="mt-4 rounded-xl border border-amber-900/70 bg-amber-950/40 p-4"
                  aria-live="polite"
                >
                  <p className="font-medium text-amber-200">
                    The AI is choosing from its top candidate moves…
                  </p>
                  <p className="mt-1 text-sm text-amber-200/60">
                    Your move is being checked and the response is on its way.
                  </p>
                </div>
              )}

              {lastAiTurn && (
                <div className="mt-4 rounded-xl border border-emerald-900/70 bg-emerald-950/40 p-4">
                  <p className="text-xs font-semibold uppercase tracking-wider text-emerald-400">
                    AI played {lastAiTurn.move}
                  </p>
                  <p className="mt-2 text-sm leading-6 text-emerald-50">
                    “{lastAiTurn.explanation}”
                  </p>
                </div>
              )}

              {boardState?.is_game_over && (
                <div className="mt-4 rounded-xl border border-white/10 bg-white/5 p-4">
                  <p className="font-semibold">
                    {resultLabels[boardState.result ?? "draw"] ?? "Game over"}
                  </p>
                </div>
              )}

              {error && (
                <p
                  className="mt-4 rounded-xl border border-red-900 bg-red-950/60 p-3 text-sm text-red-200"
                  role="alert"
                >
                  {error}
                </p>
              )}

              <button
                onClick={handleReset}
                disabled={isThinking}
                className="mt-5 w-full rounded-xl bg-emerald-400 px-4 py-3 font-semibold text-emerald-950 transition hover:bg-emerald-300 disabled:cursor-not-allowed disabled:opacity-50"
              >
                New game
              </button>
            </section>

            <section className="rounded-2xl border border-white/10 bg-[#121a18] p-5">
              <div className="flex items-center justify-between">
                <h2 className="text-lg font-semibold">Move history</h2>
                <span className="text-xs text-stone-500">
                  {boardState?.move_history.length ?? 0} half-moves
                </span>
              </div>
              {boardState?.move_history.length ? (
                <ol className="mt-4 max-h-72 space-y-1 overflow-y-auto pr-1">
                  {boardState.move_history.map((entry, index) => (
                    <li
                      key={`${index}-${entry.move}`}
                      className="rounded-lg px-3 py-2 text-sm odd:bg-white/[0.03]"
                    >
                      <div className="flex items-center justify-between">
                        <span className="text-stone-500">
                          {String(index + 1).padStart(2, "0")}
                        </span>
                        <span className="font-medium text-stone-200">
                          {entry.san}
                        </span>
                        <span className="text-xs capitalize text-stone-500">
                          {entry.player === "white" ? "You" : "AI"}
                        </span>
                      </div>
                      {entry.explanation && (
                        <p className="mt-1 text-xs leading-5 text-emerald-100/60">
                          {entry.explanation}
                        </p>
                      )}
                    </li>
                  ))}
                </ol>
              ) : (
                <p className="mt-4 rounded-lg bg-white/[0.03] p-4 text-sm text-stone-500">
                  Your moves will appear here. Make the first move when you’re
                  ready.
                </p>
              )}
            </section>
          </aside>
        </div>
      </div>
    </main>
  );
}
