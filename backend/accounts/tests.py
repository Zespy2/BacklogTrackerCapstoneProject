"""
Automated checks for the accounts API. Run them with:

    python manage.py test

Each test uses a fresh, temporary database, so your real accounts are never touched.
"""
import json
import urllib.parse
from io import BytesIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core.cache import cache
from django.test import Client, TestCase, override_settings
from django.utils.http import urlsafe_base64_decode

from backend.config.settings import DEFAULT_FROM_EMAIL

User = get_user_model()


class AccountApiTests(TestCase):
    def setUp(self):
        # enforce_csrf_checks=True makes the test behave like a real browser.
        self.client = Client(enforce_csrf_checks=True)
        self.client.get("/api/csrf/")
        # self.token = self.client.cookies["csrftoken"].value
        # Claude suggested removing the above line, commenting it out in case it is needed later.
    def post(self, url, data):
        return self.client.post(
            url, 
            json.dumps(data), 
            content_type="application/json", 
            # HTTP_X_CSRFTOKEN=self.token
            # Claude suggested replacing the above line with the following line.
            HTTP_X_CSRFTOKEN=self.client.cookies["csrftoken"].value
        )

    def signup(self, email="sam@example.com", password="Backlog-Hero-42", username="sam"):
        return self.post("/api/signup/", {"email": email, "password": password, "username": username})

    def test_signup_creates_account_and_signs_in(self):
        response = self.signup()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["user"]["username"], "sam")
        user = User.objects.get(email="sam@example.com")
        self.assertNotEqual(user.password, "Backlog-Hero-42")  # stored hashed
        self.assertTrue(user.check_password("Backlog-Hero-42"))
        self.assertEqual(self.client.get("/api/me/").json()["user"]["email"], "sam@example.com")

    def test_duplicate_email_rejected(self):
        self.signup()
        response = self.signup(email="SAM@example.com", username="other")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(User.objects.count(), 1)

    def test_weak_password_rejected(self):
        response = self.signup(password="123")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(User.objects.count(), 0)

    def test_login_logout(self):
        self.signup()
        self.post("/api/logout/", {})
        self.assertIsNone(self.client.get("/api/me/").json()["user"])

        response = self.post("/api/login/", {"email": "sam@example.com", "password": "Backlog-Hero-42"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get("/api/me/").json()["user"]["username"], "sam")

    def test_wrong_password_rejected(self):
        self.signup()
        self.post("/api/logout/", {})
        response = self.post("/api/login/", {"email": "sam@example.com", "password": "wrong-password"})
        self.assertEqual(response.status_code, 401)
        self.assertIsNone(self.client.get("/api/me/").json()["user"])

    def test_post_without_csrf_token_rejected(self):
        response = self.client.post(
            "/api/login/", json.dumps({"email": "a@b.com", "password": "x"}), content_type="application/json"
        )
        self.assertEqual(response.status_code, 403)


class ForgotPasswordEmailTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="sam",
            email="sam@example.com",
            password="Backlog-Hero-42",
        )

    @override_settings(DEBUG=False, FRONTEND_URL="https://inventory.example")
    @patch("accounts.views.resend.Emails.send")
    def test_existing_user_receives_resend_password_reset_email(self, send_email):
        response = self.client.post(
            "/api/forgot-password/",
            json.dumps({"email": "SAM@example.com"}),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"message": "If an account uses that email, we've sent a link to reset your password."},
        )
        send_email.assert_called_once()
        email = send_email.call_args.args[0]
        self.assertEqual(email["from"], DEFAULT_FROM_EMAIL )
        self.assertEqual(email["to"], ["sam@example.com"])
        self.assertEqual(email["subject"], "Reset your Inventory password")
        self.assertIn("Hi sam,", email["text"])
        self.assertIn("The link works once and expires in 60 minutes.", email["text"])

        reset_link = email["text"].split("open this link:\n\n", 1)[1].split("\n\n", 1)[0]
        parsed_link = urllib.parse.urlparse(reset_link)
        query = urllib.parse.parse_qs(parsed_link.query)
        self.assertEqual(parsed_link.scheme, "https")
        self.assertEqual(parsed_link.netloc, "inventory.example")
        self.assertEqual(parsed_link.path, "/reset-password")
        self.assertEqual(
            urlsafe_base64_decode(query["uid"][0]).decode(),
            str(self.user.pk),
        )
        self.assertTrue(default_token_generator.check_token(self.user, query["token"][0]))

    @patch("accounts.views.resend.Emails.send")
    def test_unknown_email_gets_same_response_without_sending_email(self, send_email):
        response = self.client.post(
            "/api/forgot-password/",
            json.dumps({"email": "unknown@example.com"}),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"message": "If an account uses that email, we've sent a link to reset your password."},
        )
        send_email.assert_not_called()

    @patch("accounts.views.resend.Emails.send")
    def test_missing_email_is_rejected_without_sending_email(self, send_email):
        response = self.client.post(
            "/api/forgot-password/",
            json.dumps({"email": "  "}),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json(), {"error": "Please enter your email address."})
        send_email.assert_not_called()

    @patch("accounts.views.resend.Emails.send", side_effect=RuntimeError("Resend unavailable"))
    def test_email_failure_keeps_generic_response(self, send_email):
        response = self.client.post(
            "/api/forgot-password/",
            json.dumps({"email": self.user.email}),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"message": "If an account uses that email, we've sent a link to reset your password."},
        )
        send_email.assert_called_once()


class GameSearchApiTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client.force_login(User.objects.create_user(username="searcher", password="password"))

    def test_search_requires_sign_in(self):
        self.client.logout()

        response = self.client.get("/api/games/search/?q=zelda")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["error"], "Sign in to search games.")

    def test_search_requires_query(self):
        response = self.client.get("/api/games/search/")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"], "Enter a game title to search.")

    @override_settings(IGDB_CLIENT_ID="", IGDB_CLIENT_SECRET="")
    def test_search_reports_missing_igdb_credentials(self):
        response = self.client.get("/api/games/search/?q=zelda")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["error"], "IGDB is not configured.")

    @override_settings(IGDB_CLIENT_ID="client-id", IGDB_CLIENT_SECRET="client-secret")
    @patch("accounts.views.urllib.request.urlopen")
    def test_search_returns_igdb_games_with_backlog_defaults(self, urlopen):
        urlopen.side_effect = [
            BytesIO(b'{"access_token":"test-token","expires_in":3600}'),
            BytesIO(
                json.dumps(
                    [
                        {
                            "id": 42,
                            "name": "Example Game",
                            "genres": [{"name": "Adventure"}],
                            "platforms": [{"name": "PC"}],
                            "cover": {
                                "url": "//images.igdb.com/igdb/image/upload/t_thumb/co123.jpg"
                            },
                            "rating": 86,
                        }
                    ]
                ).encode()
            ),
        ]

        response = self.client.get("/api/games/search/?q=example")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["games"],
            [
                {
                    "id": 42,
                    "title": "Example Game",
                    "genre": "Adventure",
                    "platform": "PC",
                    "progress": 0,
                    "hours": 0,
                    "status": "Backlog",
                    "image": "https://images.igdb.com/igdb/image/upload/t_cover_big/co123.jpg",
                    "color": "#6f4be5",
                    "score": 4.3,
                }
            ],
        )



# ---------------------------------------------------------------------------
# Journal, media and review tests
#
# These use Django's normal test client (no CSRF checks) and force_login, so
# they focus on what the endpoints do rather than on signing in, which the
# tests above already cover. Uploads go to a temporary folder that's deleted
# afterwards, so backend/media/ is never touched.
# ---------------------------------------------------------------------------

import shutil
import tempfile

from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile

from .models import JournalEntry, MediaItem, Review

PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
MP4_BYTES = b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 64
GAME = {"igdb_id": 1942, "game_title": "The Witcher 3", "game_image": "https://images.igdb.com/cover.jpg"}


class ContentTestCase(TestCase):
    """Shared setup: two players (alice and bob), each with their own signed-in client."""

    def setUp(self):
        self.alice = User.objects.create_user(username="alice", email="alice@example.com", password="Backlog-Hero-42")
        self.bob = User.objects.create_user(username="bob", email="bob@example.com", password="Backlog-Hero-42")
        self.client.force_login(self.alice)
        self.bob_client = Client()
        self.bob_client.force_login(self.bob)

    def post_json(self, url, data=None, client=None):
        return (client or self.client).post(url, json.dumps(data or {}), content_type="application/json")


class JournalApiTests(ContentTestCase):
    def test_requires_sign_in(self):
        self.client.logout()
        self.assertEqual(self.client.get("/api/journal/").status_code, 401)
        self.assertEqual(self.post_json("/api/journal/", {**GAME, "body": "Hi"}).status_code, 401)

    def test_create_and_list_entry(self):
        response = self.post_json("/api/journal/", {**GAME, "body": "Reached Novigrad."})
        self.assertEqual(response.status_code, 201)
        entry = response.json()["entry"]
        self.assertEqual(entry["gameTitle"], "The Witcher 3")
        self.assertEqual(entry["body"], "Reached Novigrad.")
        self.assertIsInstance(entry["id"], str)  # strings, ready for MongoDB ObjectIds

        entries = self.client.get("/api/journal/").json()["entries"]
        self.assertEqual([e["id"] for e in entries], [entry["id"]])

    def test_rejects_empty_body_and_missing_game(self):
        self.assertEqual(self.post_json("/api/journal/", {**GAME, "body": "   "}).status_code, 400)
        self.assertEqual(self.post_json("/api/journal/", {"body": "No game"}).status_code, 400)
        self.assertEqual(self.post_json("/api/journal/", {**GAME, "body": "x" * 5001}).status_code, 400)
        self.assertEqual(JournalEntry.objects.count(), 0)

    def test_players_only_see_and_delete_their_own_entries(self):
        entry_id = self.post_json("/api/journal/", {**GAME, "body": "Alice's entry"}).json()["entry"]["id"]

        self.assertEqual(self.bob_client.get("/api/journal/").json()["entries"], [])
        response = self.post_json(f"/api/journal/{entry_id}/delete/", client=self.bob_client)
        self.assertEqual(response.status_code, 404)
        self.assertTrue(JournalEntry.objects.filter(pk=entry_id).exists())

        self.assertEqual(self.post_json(f"/api/journal/{entry_id}/delete/").status_code, 200)
        self.assertFalse(JournalEntry.objects.filter(pk=entry_id).exists())

    def test_malformed_id_is_not_found(self):
        self.assertEqual(self.post_json("/api/journal/not-a-real-id/delete/").status_code, 404)


class MediaApiTests(ContentTestCase):
    def setUp(self):
        super().setUp()
        media_root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, media_root, ignore_errors=True)
        # Always use a temporary local folder in tests, even if CLOUDINARY_URL is set,
        # so running the tests never uploads anything to Cloudinary.
        temp_media = override_settings(MEDIA_ROOT=media_root, STORAGES={
            "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
            "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
        })
        temp_media.enable()
        self.addCleanup(temp_media.disable)

    def upload(self, content=PNG_BYTES, name="shot.png", client=None, **extra):
        return (client or self.client).post("/api/media/", {
            **GAME,
            "caption": "Nice view",
            **extra,
            "file": SimpleUploadedFile(name, content),
        })

    def test_requires_sign_in(self):
        self.client.logout()
        self.assertEqual(self.client.get("/api/media/").status_code, 401)
        self.assertEqual(self.upload().status_code, 401)

    def test_upload_screenshot(self):
        response = self.upload()
        self.assertEqual(response.status_code, 201)
        item = response.json()["item"]
        self.assertEqual(item["kind"], "image")
        self.assertEqual(item["caption"], "Nice view")
        self.assertTrue(item["url"].startswith("/media/users/"))

        saved = MediaItem.objects.get()
        self.assertTrue(saved.file.name.endswith(".png"))
        self.assertNotIn("shot", saved.file.name)  # the player's own filename isn't used
        self.assertTrue(default_storage.exists(saved.file.name))

    def test_upload_video(self):
        response = self.upload(MP4_BYTES, name="clip.mp4")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["item"]["kind"], "video")

    def test_rejects_files_that_are_not_images_or_videos(self):
        # Named .png, but the contents are a Windows program, not an image.
        response = self.upload(b"MZ\x90\x00" + b"\x00" * 64, name="totally-a-screenshot.png")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(MediaItem.objects.count(), 0)

    def test_rejects_missing_file_and_missing_game(self):
        no_file = self.client.post("/api/media/", GAME)
        self.assertEqual(no_file.status_code, 400)
        no_game = self.client.post("/api/media/", {"file": SimpleUploadedFile("shot.png", PNG_BYTES)})
        self.assertEqual(no_game.status_code, 400)

    @override_settings(CONTENT_MAX_IMAGE_BYTES=32)
    def test_rejects_screenshots_over_the_size_limit(self):
        self.assertEqual(self.upload().status_code, 400)
        self.assertEqual(MediaItem.objects.count(), 0)

    @override_settings(CONTENT_USER_QUOTA_BYTES=len(PNG_BYTES) + 10)
    def test_storage_quota_per_player(self):
        self.assertEqual(self.upload().status_code, 201)
        self.assertEqual(self.upload().status_code, 413)
        # Bob has his own quota
        self.assertEqual(self.upload(client=self.bob_client).status_code, 201)

    def test_players_only_see_and_delete_their_own_uploads(self):
        item_id = self.upload().json()["item"]["id"]
        file_name = MediaItem.objects.get(pk=item_id).file.name

        self.assertEqual(self.bob_client.get("/api/media/").json()["items"], [])
        self.assertEqual(self.post_json(f"/api/media/{item_id}/delete/", client=self.bob_client).status_code, 404)
        self.assertTrue(default_storage.exists(file_name))

        with self.captureOnCommitCallbacks(execute=True):
            response = self.post_json(f"/api/media/{item_id}/delete/")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(MediaItem.objects.filter(pk=item_id).exists())
        self.assertFalse(default_storage.exists(file_name))  # file removed too

    def test_deleting_account_removes_uploads_and_content(self):
        self.upload()
        self.post_json("/api/journal/", {**GAME, "body": "Entry"})
        self.post_json("/api/reviews/", {**GAME, "positive": True, "body": "Great"})
        file_name = MediaItem.objects.get().file.name

        with self.captureOnCommitCallbacks(execute=True):
            response = self.post_json("/api/delete-account/", {"password": "Backlog-Hero-42"})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="alice").exists())
        self.assertEqual(MediaItem.objects.count(), 0)
        self.assertEqual(JournalEntry.objects.count(), 0)
        self.assertEqual(Review.objects.count(), 0)
        self.assertFalse(default_storage.exists(file_name))


class ReviewApiTests(ContentTestCase):
    def test_requires_sign_in(self):
        self.client.logout()
        self.assertEqual(self.client.get("/api/reviews/").status_code, 401)

    def test_create_and_list_review(self):
        response = self.post_json("/api/reviews/", {**GAME, "positive": False, "contains_spoilers": True, "body": "Too long."})
        self.assertEqual(response.status_code, 201)
        review = response.json()["review"]
        self.assertFalse(review["positive"])
        self.assertTrue(review["containsSpoilers"])

        reviews = self.client.get("/api/reviews/").json()["reviews"]
        self.assertEqual([r["id"] for r in reviews], [review["id"]])

    def test_reviewing_same_game_again_updates_it(self):
        first = self.post_json("/api/reviews/", {**GAME, "positive": True, "body": "Loved it"}).json()["review"]
        response = self.post_json("/api/reviews/", {**GAME, "positive": False, "body": "Changed my mind"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["review"]["id"], first["id"])
        self.assertEqual(Review.objects.count(), 1)
        self.assertEqual(Review.objects.get().body, "Changed my mind")

    def test_different_players_can_review_the_same_game(self):
        self.post_json("/api/reviews/", {**GAME, "positive": True, "body": "Alice"})
        self.post_json("/api/reviews/", {**GAME, "positive": False, "body": "Bob"}, client=self.bob_client)
        self.assertEqual(Review.objects.count(), 2)
        self.assertEqual(len(self.client.get("/api/reviews/").json()["reviews"]), 1)

    def test_requires_positive_or_negative_and_text(self):
        self.assertEqual(self.post_json("/api/reviews/", {**GAME, "body": "No verdict"}).status_code, 400)
        self.assertEqual(self.post_json("/api/reviews/", {**GAME, "positive": "yes", "body": "Wrong type"}).status_code, 400)
        self.assertEqual(self.post_json("/api/reviews/", {**GAME, "positive": True, "body": ""}).status_code, 400)
        self.assertEqual(Review.objects.count(), 0)

    def test_players_only_delete_their_own_reviews(self):
        review_id = self.post_json("/api/reviews/", {**GAME, "positive": True, "body": "Mine"}).json()["review"]["id"]
        self.assertEqual(self.post_json(f"/api/reviews/{review_id}/delete/", client=self.bob_client).status_code, 404)
        self.assertEqual(self.post_json(f"/api/reviews/{review_id}/delete/").status_code, 200)
        self.assertEqual(Review.objects.count(), 0)

        

class CloudinaryStorageTests(TestCase):
    """Checks what gets sent to Cloudinary, using fakes so nothing is really uploaded."""

    def setUp(self):
        from .models import CloudinaryMediaStorage

        self.storage = CloudinaryMediaStorage()

    @patch("cloudinary.uploader.upload")
    def test_videos_upload_as_video(self, upload):
        from django.core.files.base import ContentFile

        name = self.storage.save("users/1/games/1942/abc123.mp4", ContentFile(MP4_BYTES))
        self.assertEqual(name, "users/1/games/1942/abc123.mp4")
        upload.assert_called_once()
        self.assertEqual(upload.call_args.kwargs["public_id"], "users/1/games/1942/abc123")
        self.assertEqual(upload.call_args.kwargs["resource_type"], "video")

    @patch("cloudinary.uploader.upload")
    def test_screenshots_upload_as_image(self, upload):
        from django.core.files.base import ContentFile

        self.storage.save("users/1/games/1942/def456.png", ContentFile(PNG_BYTES))
        self.assertEqual(upload.call_args.kwargs["resource_type"], "image")

    @patch("cloudinary.uploader.destroy")
    def test_delete_removes_from_cloudinary(self, destroy):
        self.storage.delete("users/1/games/1942/abc123.mp4")
        destroy.assert_called_once_with("users/1/games/1942/abc123", resource_type="video", invalidate=True)