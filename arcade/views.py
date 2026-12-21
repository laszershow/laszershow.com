"""Views for laszer//cade."""
import logging
from django.shortcuts import get_object_or_404, render
from arcade.models import ArcadeGame

logger = logging.getLogger(__name__)


def arcade_home(request):
    """Render the laszer//cade lobby listing published games and experiments."""
    games = list(ArcadeGame.objects.filter(is_published=True))
    playable_count = sum(1 for game in games if game.is_playable)
    logger.info("laszer//cade lobby accessed (%d games)", len(games))
    return render(
        request,
        "arcade/arcade.html",
        {
            "games": games,
            "playable_count": playable_count,
        },
    )


def play_game(request, slug):
    """Render a dedicated laszer//cade cabinet page for a single published game."""
    game = get_object_or_404(ArcadeGame, slug=slug, is_published=True)
    other_games = ArcadeGame.objects.filter(is_published=True).exclude(pk=game.pk)
    logger.info("Viewing laszer//cade cabinet: %s", game.title)
    return render(
        request,
        "arcade/game_detail.html",
        {
            "game": game,
            "other_games": other_games,
        },
    )
