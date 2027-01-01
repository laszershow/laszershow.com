"""URL routes for laszer//cade."""
from django.urls import path
from arcade import views

urlpatterns = [
    path("", views.arcade_home, name="arcade"),
    path("api/cipher-score/daily/", views.cipher_score_daily, name="cipher_score_daily"),
    path("api/cipher-score/submit/", views.cipher_score_submit, name="cipher_score_submit"),
    path("api/cipher-shift/daily/", views.cipher_shift_daily, name="cipher_shift_daily"),
    path("api/cipher-shift/submit/", views.cipher_shift_submit, name="cipher_shift_submit"),
    path("api/callsign/reroll/", views.reroll_callsign, name="arcade_reroll_callsign"),
    path("api/play-token/<slug:slug>/", views.play_token, name="arcade_play_token"),
    path("api/leaderboard/<slug:slug>/", views.leaderboard, name="arcade_leaderboard"),
    path("<slug:slug>/archive/", views.previous_puzzles, name="arcade_archive"),
    path("<slug:slug>/", views.play_game, name="arcade_game"),
]
