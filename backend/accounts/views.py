"""
The sign-in / sign-up API.

The React site sends JSON to these addresses and gets JSON back. Signing in
uses Django's normal session system: after a successful login, Django sets a
cookie in the browser so later requests know who the user is.

Every POST must include a CSRF token (a security measure against other
websites submitting forms as your users). The React code gets one from
/api/csrf/ and sends it back in the X-CSRFToken header.
"""
import json
import logging
import urllib.error
import urllib.parse
import urllib.request
import resend

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.password_validation import validate_password
from django.core.cache import cache
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.http import JsonResponse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.views.decorators.csrf import ensure_csrf_cookie
from django.db.models import Sum
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .models import JournalEntry, LibraryGame, MediaItem, Review

resend.api_key = settings.RESEND_API_KEY

User = get_user_model()
logger = logging.getLogger(__name__)


def user_data(user):
    """The account details we send to the React site (never the password)."""
    return {"id": str(user.id), "username": user.username, "email": user.email}


def read_json(request):
    """Read the JSON body the React site sent. Returns {} if it's missing or invalid."""
    try:
        data = json.loads(request.body or b"{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def error(message, status=400):
    return JsonResponse({"error": message}, status=status)


@require_GET
@ensure_csrf_cookie
def csrf(request):
    """GET /api/csrf/ - gives the browser a CSRF cookie to use on later POSTs."""
    return JsonResponse({"ok": True})


@require_GET
def me(request):
    """GET /api/me/ - who is signed in right now? (user is null if nobody)."""
    if request.user.is_authenticated:
        return JsonResponse({"user": user_data(request.user)})
    return JsonResponse({"user": None})


@require_POST
def signup(request):
    """POST /api/signup/ with {email, password, username} - create an account."""
    data = read_json(request)
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    username = str(data.get("username", "")).strip()

    if not email or not password or not username:
        return error("Please fill in your email, password and username.")

    try:
        validate_email(email)
    except ValidationError:
        return error("Please enter a valid email address.")

    if len(username) > 150:
        return error("Usernames can be at most 150 characters.")

    if User.objects.filter(email__iexact=email).exists():
        return error("An account with that email already exists.")

    if User.objects.filter(username__iexact=username).exists():
        return error("That username is taken. Try another one.")

    # Check the password against the rules in settings.AUTH_PASSWORD_VALIDATORS
    # (at least 8 characters, not too common, not all numbers, not too similar
    # to the username or email).
    try:
        validate_password(password, user=User(username=username, email=email))
    except ValidationError as exc:
        return error(" ".join(exc.messages))

    # create_user hashes the password before saving it to the database.
    user = User.objects.create_user(username=username, email=email, password=password)
    login(request, user)
    return JsonResponse({"user": user_data(user)}, status=201)


@require_POST
def login_view(request):
    """POST /api/login/ with {email, password} - sign in."""
    data = read_json(request)
    email = str(data.get("email", "")).strip()
    password = str(data.get("password", ""))

    if not email or not password:
        return error("Please enter your email and password.")

    # Django signs people in by username, so look up the account by email
    # first. We give the same message whether the email or the password was
    # wrong, so nobody can use this form to find out who has an account.
    account = User.objects.filter(email__iexact=email).first()
    user = None
    if account is not None:
        user = authenticate(request, username=account.username, password=password)

    if user is None:
        return error("Incorrect email or password.", status=401)

    login(request, user)
    return JsonResponse({"user": user_data(user)})


@require_POST
def logout_view(request):
    """POST /api/logout/ - sign out."""
    logout(request)
    return JsonResponse({"ok": True})

@require_POST
def delete_account(request):
    """POST /api/delete-account/ with {password} - permanently delete the signed-in account."""
    if not request.user.is_authenticated:
        return error("You need to be signed in to delete your account.", status=401)

    data = read_json(request)
    password = str(data.get("password", ""))

    # Ask for the password again so nobody can delete an account from a
    # computer that was just left signed in.
    if not request.user.check_password(password):
        return error("Incorrect password. Your account was not deleted.")

    user = request.user
    logout(request)
    user.delete()  # removes the row from the accounts table
    return JsonResponse({"ok": True})

def igdb_access_token():
    cache_key = f"igdb_access_token:{settings.IGDB_CLIENT_ID}"
    token = cache.get(cache_key)
    if token:
        return token

    token_request = urllib.request.Request(
        "https://id.twitch.tv/oauth2/token",
        data=urllib.parse.urlencode(
            {
                "client_id": settings.IGDB_CLIENT_ID,
                "client_secret": settings.IGDB_CLIENT_SECRET,
                "grant_type": "client_credentials",
            }
        ).encode(),
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    with urllib.request.urlopen(token_request, timeout=10) as response:
        token_data = json.loads(response.read())

    if not isinstance(token_data, dict):
        raise ValueError("IGDB returned an invalid token response.")

    token = token_data.get("access_token")
    if not isinstance(token, str) or not token:
        raise ValueError("IGDB returned an invalid access token.")

    expires_in = token_data.get("expires_in", 3600)
    timeout = max(60, int(expires_in) - 60)
    cache.set(cache_key, token, timeout=timeout)
    return token


def igdb_game_data(game):
    cover = game.get("cover")
    image = cover.get("url", "") if isinstance(cover, dict) else ""
    if not isinstance(image, str):
        image = ""
    if image.startswith("//"):
        image = f"https:{image}"
    image = image.replace("/t_thumb/", "/t_cover_big/")
    genres = game.get("genres")
    platforms = game.get("platforms")
    genre = next(
        (
            item["name"]
            for item in genres or []
            if isinstance(item, dict) and isinstance(item.get("name"), str)
        ),
        "Genre unavailable",
    )
    platform = next(
        (
            item["name"]
            for item in platforms or []
            if isinstance(item, dict) and isinstance(item.get("name"), str)
        ),
        "Platform unavailable",
    )
    rating = game.get("rating")

    result = {
        "id": game["id"],
        "title": game["name"],
        "genre": genre,
        "platform": platform,
        "progress": 0,
        "hours": 0,
        "status": "Backlog",
        "image": image,
        "color": "#6f4be5",
    }
    if isinstance(rating, (int, float)):
        result["score"] = round(rating / 20, 1)
    return result


@require_GET
def search_games(request):
    if not request.user.is_authenticated:
        return error("Sign in to search games.", status=401)

    query = " ".join(request.GET.get("q", "").split())
    if not query:
        return error("Enter a game title to search.")
    if len(query) > 100:
        return error("Search terms must be 100 characters or fewer.")
    if not settings.IGDB_CLIENT_ID or not settings.IGDB_CLIENT_SECRET:
        return error("IGDB is not configured.", status=503)

    escaped_query = query.replace("\\", "\\\\").replace('"', '\\"')
    igdb_query = (
        f'search "{escaped_query}"; '
        "fields id,name,genres.name,platforms.name,cover.url,rating; "
        "limit 20;"
    )

    try:
        token = igdb_access_token()
        games_request = urllib.request.Request(
            "https://api.igdb.com/v4/games",
            data=igdb_query.encode(),
            headers={
                "Client-ID": settings.IGDB_CLIENT_ID,
                "Authorization": f"Bearer {token}",
                "Content-Type": "text/plain",
            },
            method="POST",
        )
        with urllib.request.urlopen(games_request, timeout=10) as response:
            games_data = json.loads(response.read())
        if not isinstance(games_data, list):
            raise ValueError("IGDB returned an invalid games response.")
        games = [
            igdb_game_data(game)
            for game in games_data
            if isinstance(game, dict)
            and isinstance(game.get("id"), int)
            and isinstance(game.get("name"), str)
        ]
    except (
        urllib.error.URLError,
        TimeoutError,
        ValueError,
        json.JSONDecodeError,
        UnicodeDecodeError,
        KeyError,
        TypeError,
    ):
        logger.exception("IGDB game search failed.")
        return error("IGDB search is temporarily unavailable. Please try again.", status=502)

    return JsonResponse({"games": games})

    # Same message whether or not the email has an account, so nobody can use the
# "Forgot password?" form to find out who is signed up.
RESET_SENT_MESSAGE = "If an account uses that email, we've sent a link to reset your password."
RESET_LINK_INVALID = "This reset link is invalid or has expired. Please request a new one."


@require_POST
def forgot_password(request):
    """POST /api/forgot-password/ with {email} - email the user a password reset link."""
    data = read_json(request)
    email = str(data.get("email", "")).strip()

    if not email:
        return error("Please enter your email address.")

    user = User.objects.filter(email__iexact=email, is_active=True).first()
    if user is not None and user.has_usable_password():
        # uid = the user's id, encoded so it is safe to put in a link.
        # token = a one-time code made from the user's current password hash and
        # last login, so it stops working once the password changes. It also
        # expires after settings.PASSWORD_RESET_TIMEOUT seconds.
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        link = f"{settings.FRONTEND_URL}/reset-password?uid={uid}&token={token}"
        if settings.DEBUG:
            # The printed email wraps long lines and turns "=" into "=3D", which
            # breaks the link. Print a clean copy so it can be clicked while testing.
            print(f"\nPassword reset link for {user.email}:\n{link}\n", flush=True)
        try:
            reset_password_text = (
                f"Hi {user.username},\n\n"
                "Someone asked to reset the password for your Inventory account. "
                f"To choose a new password, open this link:\n\n{link}\n\n"
                "The link works once and expires in "
                f"{settings.PASSWORD_RESET_TIMEOUT // 60} minutes. "
                "If you didn't ask for this, you can ignore this email."
            )
            resend.Emails.send({
                "from": settings.DEFAULT_FROM_EMAIL,
                "to": [user.email],
                "subject": "Reset your Inventory password",
                "text": reset_password_text,
            })
        except Exception:
            # Log it for us, but don't show a different reply to the user.
            logger.exception("Could not send password reset email")

    return JsonResponse({"message": RESET_SENT_MESSAGE})


@require_POST
def reset_password(request):
    """POST /api/reset-password/ with {uid, token, new_password} - set a new password."""
    data = read_json(request)
    uid = str(data.get("uid", ""))
    token = str(data.get("token", ""))
    new_password = str(data.get("new_password", ""))

    try:
        user = User.objects.get(pk=urlsafe_base64_decode(uid).decode())
    except (TypeError, ValueError, OverflowError, ValidationError, User.DoesNotExist):
        return error(RESET_LINK_INVALID)

    if not default_token_generator.check_token(user, token):
        return error(RESET_LINK_INVALID)

    if not new_password:
        return error("Please enter a new password.")

    # Same password rules as sign-up (settings.AUTH_PASSWORD_VALIDATORS)
    try:
        validate_password(new_password, user=user)
    except ValidationError as exc:
        return error(" ".join(exc.messages))

    # set_password hashes the new password. Changing it also makes this link
    # (and any other reset links already sent) stop working.
    user.set_password(new_password)
    user.save()
    return JsonResponse({"message": "Your password has been reset. You can sign in now."})



# ---------------------------------------------------------------------------
# Journal and media (screenshots / videos)
#
#   GET  /api/journal/                list your entries (newest first)
#   POST /api/journal/                JSON {igdb_id, game_title, game_image, body}
#   POST /api/journal/<id>/delete/
#   GET  /api/media/                  list your uploads (newest first)
#   POST /api/media/                  multipart form: file, igdb_id, game_title, game_image, caption
#   POST /api/media/<id>/delete/
#
# Every query is filtered by request.user, so nobody can see or delete
# another player's content. Ids go out as strings so they keep working
# when MongoDB switches them to ObjectIds.
# ---------------------------------------------------------------------------

MAX_JOURNAL_LENGTH = 5000
MAX_CAPTION_LENGTH = 300

# Accepted types, worked out from the file's first bytes (names and the
# browser's claimed type are easy to fake). type -> (kind, extension to save as)
ALLOWED_UPLOAD_TYPES = {
    "image/jpeg": (MediaItem.IMAGE, ".jpg"),
    "image/png": (MediaItem.IMAGE, ".png"),
    "image/gif": (MediaItem.IMAGE, ".gif"),
    "image/webp": (MediaItem.IMAGE, ".webp"),
    "video/mp4": (MediaItem.VIDEO, ".mp4"),
    "video/quicktime": (MediaItem.VIDEO, ".mov"),
    "video/webm": (MediaItem.VIDEO, ".webm"),
}


def sniff_content_type(upload):
    head = upload.read(16)
    upload.seek(0)
    if head.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if head[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "image/webp"
    if head.startswith(b"\x1a\x45\xdf\xa3"):
        return "video/webm"
    if head[4:8] == b"ftyp":
        return "video/quicktime" if head[8:10] == b"qt" else "video/mp4"
    return None


def owned(model, object_id, user):
    """The signed-in user's own object with this id, or None."""
    try:
        return model.objects.filter(pk=object_id, user=user).first()
    except (ValueError, TypeError, ValidationError):
        return None


def read_game(data):
    """Read the game fields from a request. Returns (fields, error message)."""
    try:
        igdb_id = int(data.get("igdb_id", ""))
    except (TypeError, ValueError):
        return None, "Choose a game first."
    title = str(data.get("game_title", "")).strip()[:255]
    if igdb_id <= 0 or not title:
        return None, "Choose a game first."
    image = str(data.get("game_image", "") or "").strip()
    if not image.startswith("https://") or len(image) > 500:
        image = ""
    return {"igdb_id": igdb_id, "game_title": title, "game_image": image}, None


def journal_data(entry):
    return {
        "id": str(entry.pk),
        "igdbId": entry.igdb_id,
        "gameTitle": entry.game_title,
        "gameImage": entry.game_image,
        "body": entry.body,
        "createdAt": entry.created_at.isoformat(),
    }


def media_data(item):
    return {
        "id": str(item.pk),
        "igdbId": item.igdb_id,
        "gameTitle": item.game_title,
        "gameImage": item.game_image,
        "kind": item.kind,
        "url": item.file.url,
        "size": item.size,
        "caption": item.caption,
        "createdAt": item.created_at.isoformat(),
    }


@require_http_methods(["GET", "POST"])
def journal(request):
    if not request.user.is_authenticated:
        return error("Please sign in first.", status=401)

    if request.method == "GET":
        entries = JournalEntry.objects.filter(user=request.user)
        return JsonResponse({"entries": [journal_data(e) for e in entries]})

    data = read_json(request)
    game, problem = read_game(data)
    if problem:
        return error(problem)
    body = str(data.get("body", "")).strip()
    if not body:
        return error("Write something before saving.")
    if len(body) > MAX_JOURNAL_LENGTH:
        return error(f"Journal entries can be at most {MAX_JOURNAL_LENGTH} characters.")

    entry = JournalEntry.objects.create(user=request.user, body=body, **game)
    return JsonResponse({"entry": journal_data(entry)}, status=201)


@require_POST
def journal_delete(request, entry_id):
    if not request.user.is_authenticated:
        return error("Please sign in first.", status=401)
    entry = owned(JournalEntry, entry_id, request.user)
    if entry is None:
        return error("That journal entry doesn't exist.", status=404)
    entry.delete()
    return JsonResponse({"ok": True})


@require_http_methods(["GET", "POST"])
def media(request):
    if not request.user.is_authenticated:
        return error("Please sign in first.", status=401)

    if request.method == "GET":
        items = MediaItem.objects.filter(user=request.user)
        return JsonResponse({"items": [media_data(i) for i in items]})

    game, problem = read_game(request.POST)
    if problem:
        return error(problem)
    upload = request.FILES.get("file")
    if upload is None:
        return error("Choose a screenshot or video to upload.")

    content_type = sniff_content_type(upload)
    if content_type is None:
        return error("That file type isn't supported. Use JPG, PNG, GIF, WEBP, MP4, MOV or WEBM.")
    kind, extension = ALLOWED_UPLOAD_TYPES[content_type]
    upload.name = "upload" + extension  # never keep the user's own filename

    limit = settings.CONTENT_MAX_VIDEO_BYTES if kind == MediaItem.VIDEO else settings.CONTENT_MAX_IMAGE_BYTES
    if upload.size > limit:
        label = "Videos" if kind == MediaItem.VIDEO else "Screenshots"
        return error(f"{label} can be at most {limit // (1024 * 1024)} MB.")

    used = MediaItem.objects.filter(user=request.user).aggregate(total=Sum("size"))["total"] or 0
    if used + upload.size > settings.CONTENT_USER_QUOTA_BYTES:
        return error("You've reached your storage limit. Delete some uploads to make room.", status=413)

    item = MediaItem.objects.create(
        user=request.user,
        kind=kind,
        file=upload,
        content_type=content_type,
        size=upload.size,
        caption=str(request.POST.get("caption", "")).strip()[:MAX_CAPTION_LENGTH],
        **game,
    )
    return JsonResponse({"item": media_data(item)}, status=201)


@require_POST
def media_delete(request, item_id):
    if not request.user.is_authenticated:
        return error("Please sign in first.", status=401)
    item = owned(MediaItem, item_id, request.user)
    if item is None:
        return error("That upload doesn't exist.", status=404)
    item.delete()  # the post_delete handler in models.py removes the file too
    return JsonResponse({"ok": True})



# ---------------------------------------------------------------------------
# Reviews
#
#   GET  /api/reviews/                list your reviews (most recently edited first)
#   POST /api/reviews/                JSON {igdb_id, game_title, game_image, positive, contains_spoilers, body}
#                                     (posting again for the same game updates your review)
#   POST /api/reviews/<id>/delete/
# ---------------------------------------------------------------------------

MAX_REVIEW_LENGTH = 5000


def review_data(review):
    return {
        "id": str(review.pk),
        "igdbId": review.igdb_id,
        "gameTitle": review.game_title,
        "gameImage": review.game_image,
        "positive": review.positive,
        "containsSpoilers": review.contains_spoilers,
        "body": review.body,
        "createdAt": review.created_at.isoformat(),
        "updatedAt": review.updated_at.isoformat(),
    }


@require_http_methods(["GET", "POST"])
def reviews(request):
    if not request.user.is_authenticated:
        return error("Please sign in first.", status=401)

    if request.method == "GET":
        items = Review.objects.filter(user=request.user)
        return JsonResponse({"reviews": [review_data(r) for r in items]})

    data = read_json(request)
    game, problem = read_game(data)
    if problem:
        return error(problem)
    if not isinstance(data.get("positive"), bool):
        return error("Choose Positive or Negative.")
    body = str(data.get("body", "")).strip()
    if not body:
        return error("Write something before publishing.")
    if len(body) > MAX_REVIEW_LENGTH:
        return error(f"Reviews can be at most {MAX_REVIEW_LENGTH} characters.")

    review, created = Review.objects.update_or_create(
        user=request.user,
        igdb_id=game["igdb_id"],
        defaults={
            "game_title": game["game_title"],
            "game_image": game["game_image"],
            "positive": data["positive"],
            "contains_spoilers": data.get("contains_spoilers") is True,
            "body": body,
        },
    )
    return JsonResponse({"review": review_data(review)}, status=201 if created else 200)


@require_POST
def review_delete(request, review_id):
    if not request.user.is_authenticated:
        return error("Please sign in first.", status=401)
    review = owned(Review, review_id, request.user)
    if review is None:
        return error("That review doesn't exist.", status=404)
    review.delete()
    return JsonResponse({"ok": True})

# ---------------------------------------------------------------------------
# Game library
#   GET  /api/library/                    list your games
#   POST /api/library/                    JSON Game object (adds it, or updates it if already there)
#   POST /api/library/<igdb id>/delete/
# ---------------------------------------------------------------------------

GAME_STATUSES = {"Playing", "Backlog", "Completed", "On hold"}


def library_game_data(game):
    data = {
        "id": game.igdb_id,
        "title": game.title,
        "genre": game.genre,
        "platform": game.platform,
        "progress": game.progress,
        "hours": game.hours,
        "status": game.status,
        "image": game.image,
        "color": game.color,
    }
    if game.score is not None:
        data["score"] = game.score
    return data


@require_http_methods(["GET", "POST"])
def library(request):
    if not request.user.is_authenticated:
        return error("Please sign in first.", status=401)

    if request.method == "GET":
        games = LibraryGame.objects.filter(user=request.user)
        return JsonResponse({"games": [library_game_data(g) for g in games]})

    data = read_json(request)
    game, problem = read_game({"igdb_id": data.get("id"), "game_title": data.get("title"), "game_image": data.get("image")})
    if problem:
        return error(problem)
    status = data.get("status", "Backlog")
    if status not in GAME_STATUSES:
        return error("Unknown game status.")
    try:
        progress = max(0, min(100, int(data.get("progress", 0))))
        hours = max(0.0, float(data.get("hours", 0)))
    except (TypeError, ValueError):
        return error("Progress and hours must be numbers.")
    score = data.get("score")

    entry, created = LibraryGame.objects.update_or_create(
        user=request.user,
        igdb_id=game["igdb_id"],
        defaults={
            "title": game["game_title"],
            "image": game["game_image"],
            "genre": str(data.get("genre", ""))[:100],
            "platform": str(data.get("platform", ""))[:100],
            "color": str(data.get("color", "#6f4be5"))[:20],
            "score": float(score) if isinstance(score, (int, float)) else None,
            "status": status,
            "progress": progress,
            "hours": hours,
        },
    )
    return JsonResponse({"game": library_game_data(entry)}, status=201 if created else 200)


@require_POST
def library_delete(request, igdb_id):
    if not request.user.is_authenticated:
        return error("Please sign in first.", status=401)
    LibraryGame.objects.filter(user=request.user, igdb_id=igdb_id).delete()
    return JsonResponse({"ok": True})