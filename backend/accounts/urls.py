from django.urls import path

from . import views

# Each line is one address the React site can call, e.g. /api/login/
urlpatterns = [
    path("csrf/", views.csrf, name="csrf"),
    path("me/", views.me, name="me"),
    path("signup/", views.signup, name="signup"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("delete-account/", views.delete_account, name="delete_account"),
    path("games/search/", views.search_games, name="search_games"),
    path("forgot-password/", views.forgot_password, name="forgot_password"),
    path("reset-password/", views.reset_password, name="reset_password"),
    path("journal/", views.journal, name="journal"),
    path("journal/<str:entry_id>/delete/", views.journal_delete, name="journal_delete"),
    path("media/", views.media, name="media"),
    path("media/<str:item_id>/delete/", views.media_delete, name="media_delete"),
    path("reviews/", views.reviews, name="reviews"),
    path("reviews/<str:review_id>/delete/", views.review_delete, name="review_delete"),
    path("library/", views.library, name="library"),
    path("library/<int:igdb_id>/delete/", views.library_delete, name="library_delete"),
]
