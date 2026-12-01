import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from game_rollout import GameRequest, LiveEvent, ModerationItem, PlayerAsset, decide


def test_reported_asset_is_queued_without_changing_the_bucket():
    request = GameRequest(
        user_id="player-7",
        flag_key="game-experiment",
        asset=PlayerAsset("asset-7", "player-7", "skin"),
        event=LiveEvent("event-1", "Arena", ("asset-7",)),
        moderation=ModerationItem("asset-7", "player report"),
    )

    first = decide(request, "treatment")
    second = decide(request, "treatment")

    assert first.experiment_bucket == "treatment"
    assert first.moderation_action == "queue_for_review"
    assert first == second
