from django.urls import path

from apps.games import views

app_name = "games"

urlpatterns = [
    path("games/", views.games_catalog, name="catalog"),
    path("me/", views.me, name="me"),
    path("submit/", views.submit, name="submit"),
    path("records/", views.records, name="records"),
    path("leaderboard/", views.leaderboard, name="leaderboard"),
    path("competition/", views.competition, name="competition"),
]
