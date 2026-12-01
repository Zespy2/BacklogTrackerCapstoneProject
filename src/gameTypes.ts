export const gameStatuses = ["Playing", "Backlog", "Completed", "On hold"] as const;
export type GameStatus = (typeof gameStatuses)[number];

export type Game = {
  id: number;
  title: string;
  genre: string;
  platform: string;
  progress: number;
  hours: number;
  status: GameStatus;
  image: string;
  color: string;
  score?: number;
};

// Journal entries and uploads saved by Django (backend/accounts/views.py).
// Ids are strings so they still work after the move to MongoDB ObjectIds.
export type JournalEntry = {
  id: string;
  igdbId: number;
  gameTitle: string;
  gameImage: string;
  body: string;
  createdAt: string;
};

export type MediaItem = {
  id: string;
  igdbId: number;
  gameTitle: string;
  gameImage: string;
  kind: "image" | "video";
  url: string;
  size: number;
  caption: string;
  createdAt: string;
};

export type Review = {
  id: string;
  igdbId: number;
  gameTitle: string;
  gameImage: string;
  positive: boolean;
  containsSpoilers: boolean;
  body: string;
  createdAt: string;
  updatedAt: string;
};