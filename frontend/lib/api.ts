const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

export type Player = "white" | "black";

export interface MoveHistoryEntry {
  move: string;
  san: string;
  player: Player;
  explanation: string | null;
}

export interface BoardState {
  fen: string;
  turn: Player;
  is_check: boolean;
  is_game_over: boolean;
  result: string | null;
  move_history: MoveHistoryEntry[];
}

export interface MoveResponse extends BoardState {
  move: string;
  ai_move: string | null;
  ai_explanation: string | null;
}

async function getErrorMessage(response: Response, fallback: string) {
  try {
    const body = await response.json();
    return typeof body.detail === "string" ? body.detail : fallback;
  } catch {
    return fallback;
  }
}

export async function getBoard(): Promise<BoardState> {
  const response = await fetch(`${API_URL}/chess/board`);

  if (!response.ok) {
    throw new Error(await getErrorMessage(response, "Failed to fetch board"));
  }

  return response.json();
}

export async function makeMove(move: string): Promise<MoveResponse> {
  const response = await fetch(`${API_URL}/chess/move`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ move }),
  });

  if (!response.ok) {
    throw new Error(await getErrorMessage(response, "Failed to make move"));
  }

  return response.json();
}

export async function resetGame(): Promise<BoardState> {
  const response = await fetch(`${API_URL}/chess/reset`, {
    method: "POST",
  });

  if (!response.ok) {
    throw new Error(await getErrorMessage(response, "Failed to reset game"));
  }

  return response.json();
}
