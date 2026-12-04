
import json

from django.http import JsonResponse
from django.views.decorators.http import require_POST

from .services import recommend_game


@require_POST
def game_recommendation(request):
    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"error": "Invalid JSON request."},
            status=400,
        )

    if not isinstance(data, dict):
        return JsonResponse(
            {"error": "Request must be a JSON object."},
            status=400,
        )

    games = data.get("games", [])
    favorite_genres = data.get("favorite_genres", [])
    previous_recommendations = data.get("previous_recommendations", [])

    if not isinstance(games, list):
        return JsonResponse(
            {"error": "Games must be a list."},
            status=400,
        )

    if not isinstance(favorite_genres, list) or not all(
        isinstance(genre, str) for genre in favorite_genres
    ):
        return JsonResponse(
            {"error": "Favorite genres must be a list of strings."},
            status=400,
        )

    if not isinstance(previous_recommendations, list) or not all(
        isinstance(title, str) for title in previous_recommendations
    ):
        return JsonResponse(
            {"error": "Previous recommendations must be a list of strings."},
            status=400,
        )

    if len(games) > 100:
        return JsonResponse(
            {"error": "Maximum of 100 games allowed."},
            status=400,
        )

    if len(previous_recommendations) > 100:
        return JsonResponse(
            {"error": "Maximum of 100 previous recommendations allowed."},
            status=400,
        )

    result = recommend_game(
        games,
        favorite_genres,
        previous_recommendations,
    )

    return JsonResponse(result)
