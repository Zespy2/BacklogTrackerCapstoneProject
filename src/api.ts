// Helpers for talking to the Django backend (backend/accounts/views.py).
// In development, Vite forwards every request that starts with /api to
// Django at http://127.0.0.1:8000 (see the "proxy" setting in vite.config.ts).
import { gameStatuses, type Game, type JournalEntry, type MediaItem, type Review } from "./gameTypes";
export type User = { id: string; username: string; email: string };

function isGame(value: unknown): value is Game {
  if (typeof value !== "object" || value === null) return false;
  const game = value as Record<string, unknown>;
  return (
    typeof game.id === "number" &&
    typeof game.title === "string" &&
    typeof game.genre === "string" &&
    typeof game.platform === "string" &&
    typeof game.progress === "number" &&
    typeof game.hours === "number" &&
    gameStatuses.some(status => status === game.status) &&
    typeof game.image === "string" &&
    typeof game.color === "string" &&
    (game.score === undefined || typeof game.score === "number")
  );
}

export async function searchGames(query: string): Promise<Game[]> {
  const response = await fetch(`/api/games/search/?q=${encodeURIComponent(query)}`, {
    credentials: "same-origin",
  });
  const data: unknown = await response.json().catch(() => null);

  if (!response.ok) {
    const message =
      typeof data === "object" &&
      data !== null &&
      "error" in data &&
      typeof data.error === "string"
        ? data.error
        : "Game search failed. Please try again.";
    throw new Error(message);
  }

  if (
    typeof data !== "object" ||
    data === null ||
    !("games" in data) ||
    !Array.isArray(data.games) ||
    !data.games.every(isGame)
  ) {
    throw new Error("Game search returned an invalid response. Please try again.");
  }

  return data.games;
}

// Django sends the CSRF token as a cookie; we copy it into a header on POSTs.
function getCookie(name: string): string {
  const match = document.cookie.split("; ").find(row => row.startsWith(name + "="));
  return match ? decodeURIComponent(match.split("=")[1]) : "";
}

async function ensureCsrfCookie() {
  if (!getCookie("csrftoken")) await fetch("/api/csrf/", { credentials: "same-origin" });
}

async function post<T = { user?: User | null; message?: string }>(path: string, body: object = {}): Promise<T> {
  await ensureCsrfCookie();
  let response: Response;
  try {
    response = await fetch(path, {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json", "X-CSRFToken": getCookie("csrftoken") },
      body: JSON.stringify(body),
    });
  } catch {
    throw new Error("Can't reach the server. Is Django running?");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    if (response.status === 403) throw new Error("Security check failed. Refresh the page and try again.");
    throw new Error(data.error || "Can't reach the server. Is Django running?");
  }
  return data;
}

/** Who is signed in right now (null if nobody, or if Django isn't running). */
export async function getCurrentUser(): Promise<User | null> {
  try {
    const response = await fetch("/api/me/", { credentials: "same-origin" });
    if (!response.ok) return null;
    const data = await response.json();
    return data.user ?? null;
  } catch {
    return null;
  }
}

export async function signUp(email: string, password: string, username: string): Promise<User> {
  const data = await post("/api/signup/", { email, password, username });
  return data.user as User;
}

export async function signIn(email: string, password: string): Promise<User> {
  const data = await post("/api/login/", { email, password });
  return data.user as User;
}

export async function signOut(): Promise<void> {
  await post("/api/logout/");
}

export async function deleteAccount(password: string): Promise<void> {
  await post("/api/delete-account/", { password });
}

// Gemini AI game recommendation
export type AIRecommendation = {
  game: string | null;
  reason: string;
  source: string;
};


export async function getAIRecommendation(
  games: { title: string; genre?: string; status?: string }[],
  favoriteGenres: string[] = [],
  previousRecommendations: string[] = []
): Promise<AIRecommendation> {
  console.log("Recommendation history being sent:", previousRecommendations);
  return post<AIRecommendation>("/api/recommendations/", {
    games,
    favorite_genres: favoriteGenres,
    previous_recommendations: previousRecommendations,
  });
}
/** Ask Django to email a password reset link. Returns the message to show. */
export async function requestPasswordReset(email: string): Promise<string> {
  const data = await post("/api/forgot-password/", { email });
  return data.message ?? "If an account uses that email, we've sent a link to reset your password.";
}

/** Set a new password using the uid and token from the reset link. Returns the message to show. */
export async function confirmPasswordReset(uid: string, token: string, newPassword: string): Promise<string> {
  const data = await post("/api/reset-password/", { uid, token, new_password: newPassword });
  return data.message ?? "Your password has been reset. You can sign in now.";
}

// ---- Journal and media -------------------------------------------------

async function getJson<T>(path: string): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, { credentials: "same-origin" });
  } catch {
    throw new Error("Can't reach the server. Is Django running?");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || "Something went wrong. Please try again.");
  return data as T;
}

// Like post(), but sends a file. No Content-Type header: the browser sets it
// (with the multipart boundary) when the body is FormData.
async function postForm<T>(path: string, form: FormData): Promise<T> {
  await ensureCsrfCookie();
  let response: Response;
  try {
    response = await fetch(path, {
      method: "POST",
      credentials: "same-origin",
      headers: { "X-CSRFToken": getCookie("csrftoken") },
      body: form,
    });
  } catch {
    throw new Error("Can't reach the server. Is Django running?");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    if (response.status === 403) throw new Error("Security check failed. Refresh the page and try again.");
    throw new Error(data.error || "Upload failed. Please try again.");
  }
  return data as T;
}

export async function listJournal(): Promise<JournalEntry[]> {
  return (await getJson<{ entries: JournalEntry[] }>("/api/journal/")).entries;
}

export async function createJournal(game: Game, body: string): Promise<JournalEntry> {
  const data = await post<{ entry: JournalEntry }>("/api/journal/", {
    igdb_id: game.id,
    game_title: game.title,
    game_image: game.image,
    body,
  });
  return data.entry;
}

export async function deleteJournal(id: string): Promise<void> {
  await post(`/api/journal/${encodeURIComponent(id)}/delete/`);
}

export async function listMedia(): Promise<MediaItem[]> {
  return (await getJson<{ items: MediaItem[] }>("/api/media/")).items;
}

export async function uploadMedia(game: Game, file: File, caption: string): Promise<MediaItem> {
  const form = new FormData();
  form.append("file", file);
  form.append("igdb_id", String(game.id));
  form.append("game_title", game.title);
  form.append("game_image", game.image);
  form.append("caption", caption);
  return (await postForm<{ item: MediaItem }>("/api/media/", form)).item;
}

export async function deleteMedia(id: string): Promise<void> {
  await post(`/api/media/${encodeURIComponent(id)}/delete/`);
}

export async function listReviews(): Promise<Review[]> {
  return (await getJson<{ reviews: Review[] }>("/api/reviews/")).reviews;
}

// Saves a new review, or updates your existing review of the same game.
export async function saveReview(game: Game, positive: boolean, containsSpoilers: boolean, body: string): Promise<Review> {
  const data = await post<{ review: Review }>("/api/reviews/", {
    igdb_id: game.id,
    game_title: game.title,
    game_image: game.image,
    positive,
    contains_spoilers: containsSpoilers,
    body,
  });
  return data.review;
}

export async function deleteReview(id: string): Promise<void> {
  await post(`/api/reviews/${encodeURIComponent(id)}/delete/`);
}
// ---- Game library ------------------------------------------------------

export async function listLibrary(): Promise<Game[]> {
  return (await getJson<{ games: Game[] }>("/api/library/")).games;
}

// Adds the game, or updates it (status, progress...) if it's already in the library.
export async function saveLibraryGame(game: Game): Promise<Game> {
  return (await post<{ game: Game }>("/api/library/", game)).game;
}

export async function removeLibraryGame(id: number): Promise<void> {
  await post(`/api/library/${id}/delete/`);
}