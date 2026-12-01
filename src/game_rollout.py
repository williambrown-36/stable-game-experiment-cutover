"""A stable game experiment decision during a backend migration."""

import argparse
import json
from dataclasses import asdict, dataclass, field

from infrai_client import build_infrai


@dataclass(frozen=True)
class PlayerAsset:
    asset_id: str
    owner_id: str
    kind: str


@dataclass(frozen=True)
class LiveEvent:
    event_id: str
    title: str
    asset_ids: tuple[str, ...]


@dataclass(frozen=True)
class ModerationItem:
    asset_id: str
    reason: str


@dataclass(frozen=True)
class GameRequest:
    user_id: str
    flag_key: str
    asset: PlayerAsset
    event: LiveEvent
    moderation: ModerationItem | None = None


@dataclass(frozen=True)
class GameDecision:
    user_id: str
    experiment_bucket: str
    event_id: str
    moderation_action: str
    asset_id: str


def decide(request: GameRequest, bucket: str) -> GameDecision:
    """Keep the assignment stable while making moderation visible to callers."""
    action = "queue_for_review" if request.moderation else "allow_publish"
    return GameDecision(
        user_id=request.user_id,
        experiment_bucket=bucket,
        event_id=request.event.event_id,
        moderation_action=action,
        asset_id=request.asset.asset_id,
    )


def resolve(request: GameRequest, infrai) -> GameDecision:
    infrai.auth.user.get(request.user_id)
    value = infrai.flags.get_value(request.flag_key, request.user_id)
    bucket = value.get("value", value.get("default_value", "control"))
    return decide(request, str(bucket))


def main() -> None:
    parser = argparse.ArgumentParser(description="Resolve one migrated game request")
    parser.add_argument("--user-id", required=True)
    parser.add_argument("--flag-key", required=True)
    args = parser.parse_args()
    request = GameRequest(
        user_id=args.user_id,
        flag_key=args.flag_key,
        asset=PlayerAsset("asset-17", args.user_id, "avatar"),
        event=LiveEvent("event-spring", "Spring arena", ("asset-17",)),
        moderation=ModerationItem("asset-17", "player report"),
    )
    print(json.dumps(asdict(resolve(request, build_infrai())), indent=2))


if __name__ == "__main__":
    main()
