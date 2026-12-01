
import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from recommendations.services import recommend_game


GOLDEN_SET = Path(__file__).with_name("golden_set.json")

HALLUCINATION_THRESHOLD = 1.0
CONSISTENCY_THRESHOLD = 0.95
REPEATS = 3


def fake_gemini_response(game_title):
    """Create a predictable mocked Gemini response."""
    response = MagicMock()
    response.text = json.dumps({
        "game": game_title,
        "reason": "This game matches your preferences.",
    })
    return response


def evaluate():
    cases = json.loads(GOLDEN_SET.read_text(encoding="utf-8"))

    validity_passes = 0
    validity_total = 0
    consistency_passes = 0
    consistency_total = 0

    for case in cases:
        backlog_titles = {
            game["title"].strip().casefold()
            for game in case["games"]
        }

        expected_games = case["expected_games"]
        results = []

        for _ in range(REPEATS):
            with patch.dict(
                "os.environ",
                {"GEMINI_API_KEY": "fake-test-key"},
            ):
                with patch(
                    "recommendations.services.genai.Client"
                ) as mock_client:

                    if expected_games:
                        fake_response = fake_gemini_response(
                            expected_games[0]
                        )
                        mock_client.return_value.models.generate_content.return_value = (
                            fake_response
                        )

                    result = recommend_game(
                        case["games"],
                        case["favorite_genres"],
                    )

            results.append(result)

            validity_total += 1

            if not case["games"]:
                valid = (
                    result["game"] is None
                    and result["source"] == "fallback"
                )
            else:
                recommended = result["game"]

                valid = (
                    isinstance(recommended, str)
                    and recommended.strip().casefold()
                    not in backlog_titles
                    and recommended in expected_games
                    and result["source"] == "gemini"
                )

            if valid:
                validity_passes += 1

        first_result = results[0]

        for result in results:
            consistency_total += 1

            if result == first_result:
                consistency_passes += 1

    validity_score = validity_passes / validity_total
    consistency_score = consistency_passes / consistency_total

    print(f"Golden cases: {len(cases)}")
    print(f"Repeated runs per case: {REPEATS}")
    print(f"Recommendation validity score: {validity_score:.2%}")
    print(f"Consistency score: {consistency_score:.2%}")

    passed = (
        validity_score >= HALLUCINATION_THRESHOLD
        and consistency_score >= CONSISTENCY_THRESHOLD
    )

    if passed:
        print("EVALUATION PASSED")
        return 0

    print("EVALUATION FAILED")
    return 1


if __name__ == "__main__":
    sys.exit(evaluate())
