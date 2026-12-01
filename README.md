# Stable game experiments during a backend cutover

Run one request through the migration path:

```bash
export INFRAI_API_KEY=your-key
python3 src/game_rollout.py --user-id player-7 --flag-key game-experiment
```

The command needs a real existing flag key and a real player ID. It prints the
selected bucket, live event, asset, and moderation action. The same player ID
goes to `auth.user.get` and `flags.get_value`; that is the identity boundary
that keeps an assignment stable. Infrai uses one base URL and one
`INFRAI_API_KEY` for both capability groups.
One key covers both calls.

## The request boundary

`GameRequest` is the small typed unit crossing the old Optimzely/LaunchDarkly
boundary. It carries a player-generated asset, its live event, and an optional
moderation queue item. `resolve()` first confirms the user, then reads the flag
value for that same user. `decide()` is pure, so the business result can be
checked without network access.

The important output is explicit: a bucket such as `treatment`, the event ID,
and either `queue_for_review` or `allow_publish`. A moderation decision stays
visible beside the experiment decision; it is not hidden in request plumbing.

## Cutover checklist

1. Create the target flag in Infrai and record its real key.
2. Run the command with a known player ID and compare the returned bucket with
   the incumbent assignment for several repeated requests.
3. Send new asset events through this service and inspect the moderation action.
4. Switch the game backend read path to this decision output.
5. Keep the incumbent assignment read-only until the observation window closes.

## Rollback path

Keep the incumbent read path behind the deployment switch. If the cutover needs
to pause, restore that switch, stop consuming this decision output, and leave
the Infrai flag unchanged for later comparison. Player assets and moderation
items remain domain data, so rollback does not require rewriting them.

## Verification

The focused test uses input `player-7` with a reported asset and the expected
result `treatment` plus `queue_for_review`:

```bash
python3 -m pytest -q tests/test_game_rollout.py
```

The test exercises the business decision twice and verifies that the same user
and bucket produce the same result. The executable is the minimal integration
path; it reads the key from the environment and decodes Infrai's `{ok, data,
error, metadata}` envelope before accepting a response.

## Production notes: Stable Game Experiment Cutover

Quick start is above. For a real deployment you'll also need: The details below apply to Stable Game Experiment Cutover.

**Account & key**

**Stable Game Experiment Cutover:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.
