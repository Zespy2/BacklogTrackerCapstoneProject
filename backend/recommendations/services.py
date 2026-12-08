
import json
import os
from pathlib import Path

from google import genai
import time

from google.genai import errors as genai_errors


PROMPT_PATH = (
    Path(__file__).resolve().parent.parent
    / "prompts"
    / "recommendation_v1.txt"
)


def fallback_recommendation(games):
    """Return a safe fallback without calling Gemini."""
    if not games:
        return {
            "game": None,
            "reason": "Add games to your backlog to get recommendations.",
            "source": "fallback",
        }

    return {
        "game": None,
        "reason": (
            "AI is unavailable right now. Please try again later "
            "for a new game recommendation."
        ),
        "source": "fallback",
    }


def recommend_game(games, favorite_genres=None, previous_recommendations=None):
    """Recommend a new game outside the user's library using Gemini."""

    valid_games = [
        game
        for game in games
        if isinstance(game, dict)
        and isinstance(game.get("title"), str)
        and game["title"].strip()
    ]

    if not valid_games:
        return fallback_recommendation([])

    api_key = os.environ.get("GEMINI_API_KEY")

    if not api_key:
        return fallback_recommendation(valid_games)

    try:
        prompt = PROMPT_PATH.read_text(encoding="utf-8")

        payload = {
            "games": valid_games,
            "favorite_genres": favorite_genres or [],
            "previous_recommendations": previous_recommendations or [],
        }

        client = genai.Client(api_key=api_key)

        response = None
        for attempt in range(3):
            try:
                response = client.models.generate_content(
                    model=os.environ.get(
                        "GEMINI_MODEL",
                        "gemini-3.1-flash-lite"
                    ),
                    contents=(
                        prompt
                        + "\n\nUser backlog data:\n"
                        + json.dumps(payload)
                    ),
                    config={"response_mime_type": "application/json"},
                )
                break
            except genai_errors.ServerError:
                # Gemini is overloaded (503) or had a hiccup: wait a moment and try again
                if attempt == 2:
                    raise
                time.sleep(1 + attempt)
        result = json.loads(response.text)        

        result = json.loads(response.text)

        if not isinstance(result, dict):
            raise ValueError("AI response must be a JSON object")

        game_title = result.get("game")
        reason = result.get("reason")

        if not isinstance(game_title, str):
            raise ValueError("Invalid game title")

        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("Invalid explanation")

        recommended_title = game_title.strip()

        if not recommended_title:
            raise ValueError("AI returned an empty game title")

        # Games already in the user's library
        backlog_titles = {
            game["title"].strip().casefold()
            for game in valid_games
        }

        # Games Gemini previously recommended
        previous_titles = {
            title.strip().casefold()
            for title in (previous_recommendations or [])
            if isinstance(title, str)
        }

        # Reject games already in the library
        if recommended_title.casefold() in backlog_titles:
            raise ValueError(
                "AI recommended a game already in the backlog"
            )

        # Reject previously recommended games
        if recommended_title.casefold() in previous_titles:
            raise ValueError(
                "AI recommended a previously suggested game"
            )

        return {
            "game": recommended_title,
            "reason": reason.strip(),
            "source": "gemini",
        }

    ##except Exception:
        # Handle API errors, timeouts, and invalid AI responses.
        # return fallback_recommendation(valid_games)

    except Exception as error:
        print("Gemini error type:", type(error).__name__)
        print("Gemini error:", str(error))
        return fallback_recommendation(valid_games)
