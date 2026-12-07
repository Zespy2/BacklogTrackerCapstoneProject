import uuid
from pathlib import PurePosixPath

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.files.storage import Storage
from django.db import models, transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver


class User(AbstractUser):
    """
    One row in the accounts table = one player account.

    AbstractUser already gives us: username, password (stored hashed, never
    as plain text), first_name, last_name, is_staff, is_active, date_joined
    and last_login. We only change email so that it is required and no two
    accounts can share one, because people sign in with their email.

    Add more account fields here later (avatar, bio, favourite platform...),
    then run `python manage.py makemigrations` and `python manage.py migrate`.
    """

    email = models.EmailField("email address", unique=True)

    def __str__(self):
        return self.username



# ---------------------------------------------------------------------------
# Journal entries and uploaded screenshots / videos
#
# Games aren't saved in the database yet (the library lives in React state),
# so each record keeps its own copy of the IGDB id, title and cover URL.
# When a Game model exists, swap those three fields for a ForeignKey to it.
# ---------------------------------------------------------------------------


class JournalEntry(models.Model):
    """One note a player wrote about a game they're playing."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="journal_entries")
    igdb_id = models.PositiveBigIntegerField()
    game_title = models.CharField(max_length=255)
    game_image = models.URLField(max_length=500, blank=True)
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "journal entries"

    def __str__(self):
        return f"{self.user} - {self.game_title} - {self.created_at:%Y-%m-%d}"


def media_upload_path(instance, filename):
    """users/<user id>/games/<igdb id>/<random name>.<ext> (random so nobody can guess file URLs)."""
    extension = PurePosixPath(filename).suffix.lower()
    return f"users/{instance.user_id}/games/{instance.igdb_id}/{uuid.uuid4().hex}{extension}"

VIDEO_EXTENSIONS = {".mp4", ".m4v", ".mov", ".webm"}


class CloudinaryMediaStorage(Storage):
    """Saves uploaded screenshots and videos to Cloudinary instead of backend/media/.

    settings.py switches this on only when the CLOUDINARY_URL environment
    variable is set, so local development and the CI tests keep using the
    local folder.

    The database keeps the same kind of name as local storage, for example
    users/3/games/1942/ab12cd.mp4. The Cloudinary public ID is that name
    without the extension, and the extension says whether it's a video.
    """

    @staticmethod
    def cloudinary_parts(name):
        path = PurePosixPath(name.replace("\\", "/"))
        resource_type = "video" if path.suffix.lower() in VIDEO_EXTENSIONS else "image"
        return str(path.with_suffix("")), resource_type, path.suffix.lstrip(".").lower()

    def _save(self, name, content):
        import cloudinary.uploader

        public_id, resource_type, _ = self.cloudinary_parts(name)
        content.seek(0)
        # Large uploads are kept in a temporary file by Django; small ones in memory.
        source = content.temporary_file_path() if hasattr(content, "temporary_file_path") else content.file
        cloudinary.uploader.upload(source, public_id=public_id, resource_type=resource_type, overwrite=False)
        return name.replace("\\", "/")

    def get_available_name(self, name, max_length=None):
        return name  # media_upload_path already adds a random part, so names never clash

    def exists(self, name):
        import cloudinary.api
        import cloudinary.exceptions

        public_id, resource_type, _ = self.cloudinary_parts(name)
        try:
            cloudinary.api.resource(public_id, resource_type=resource_type)
        except cloudinary.exceptions.NotFound:
            return False
        return True

    def url(self, name):
        from cloudinary.utils import cloudinary_url

        public_id, resource_type, extension = self.cloudinary_parts(name)
        return cloudinary_url(public_id, resource_type=resource_type, format=extension, secure=True)[0]

    def delete(self, name):
        import cloudinary.uploader

        public_id, resource_type, _ = self.cloudinary_parts(name)
        cloudinary.uploader.destroy(public_id, resource_type=resource_type, invalidate=True)

class MediaItem(models.Model):
    """A screenshot or video clip a player uploaded for a game.

    The file itself goes to whatever settings.STORAGES["default"] points at
    (local disk now, S3/R2/etc. later). Only this small record is in the database.
    """

    IMAGE = "image"
    VIDEO = "video"
    KIND_CHOICES = [(IMAGE, "Screenshot"), (VIDEO, "Video")]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="media_items")
    igdb_id = models.PositiveBigIntegerField()
    game_title = models.CharField(max_length=255)
    game_image = models.URLField(max_length=500, blank=True)
    kind = models.CharField(max_length=10, choices=KIND_CHOICES)
    file = models.FileField(upload_to=media_upload_path, max_length=300)
    content_type = models.CharField(max_length=100)
    size = models.PositiveBigIntegerField()
    caption = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} - {self.game_title} - {self.kind}"


@receiver(post_delete, sender=MediaItem)
def delete_media_file(sender, instance, **kwargs):
    """Delete the stored file when its record is deleted.

    Also runs when an account is deleted, because that cascades to the
    user's MediaItems, so their uploads don't stay in storage.
    """
    if instance.file:
        storage, name = instance.file.storage, instance.file.name
        transaction.on_commit(lambda: storage.delete(name))



class Review(models.Model):
    """A player's review of a game: thumbs up/down, a spoiler flag and the text.

    One review per player per game. Posting again for the same game updates it.
    """

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews")
    igdb_id = models.PositiveBigIntegerField()
    game_title = models.CharField(max_length=255)
    game_image = models.URLField(max_length=500, blank=True)
    positive = models.BooleanField()
    contains_spoilers = models.BooleanField(default=False)
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        constraints = [
            models.UniqueConstraint(fields=["user", "igdb_id"], name="one_review_per_game_per_user"),
        ]

    def __str__(self):
        return f"{self.user} - {self.game_title} - {'positive' if self.positive else 'negative'}"

class LibraryGame(models.Model):
    """One game in a player's library (Backlog / Playing / Completed / On hold)."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="library_games")
    igdb_id = models.PositiveBigIntegerField()
    title = models.CharField(max_length=255)
    genre = models.CharField(max_length=100, blank=True)
    platform = models.CharField(max_length=100, blank=True)
    image = models.URLField(max_length=500, blank=True)
    color = models.CharField(max_length=20, default="#6f4be5")
    score = models.FloatField(null=True, blank=True)
    status = models.CharField(max_length=20, default="Backlog")
    progress = models.PositiveSmallIntegerField(default=0)
    hours = models.FloatField(default=0)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["added_at"]
        constraints = [
            models.UniqueConstraint(fields=["user", "igdb_id"], name="one_library_entry_per_game_per_user"),
        ]

    def __str__(self):
        return f"{self.user} - {self.title} - {self.status}"