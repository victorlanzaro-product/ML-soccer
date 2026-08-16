#!/usr/bin/env python3
"""Generate deterministic, obviously synthetic Radar do 9 source fixtures."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
SEED = 9
GENERATED_AT = "2026-08-15T12:00:00Z"

COMPETITIONS = (
    ("ar-primera", "Liga Sintética Argentina", "AR"),
    ("co-primera", "Liga Sintética Colômbia", "CO"),
    ("uy-primera", "Liga Sintética Uruguai", "UY"),
)
YEARS = (2023, 2024, 2025)


def stable_json(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def metric_counts(country_index: int, player_index: int, year_index: int, minutes: int) -> dict[str, float | None]:
    """Create coherent counts without pretending they are observed football data."""
    exposure = minutes / 90.0
    ability = 0.42 + player_index * 0.095 + country_index * 0.025 + year_index * 0.018
    goals = max(0, round(exposure * ability))
    penalty_goals = 1 if goals >= 4 and (player_index + year_index) % 3 == 0 else 0
    shots = max(goals, round(exposure * (2.15 + player_index * 0.34)))
    shots_on_target = min(shots, max(goals, round(shots * (0.38 + player_index * 0.025))))
    aerial_attempted = round(exposure * (2.2 + (3 - player_index) * 0.65))
    aerial_won = min(aerial_attempted, round(aerial_attempted * (0.42 + player_index * 0.045)))
    xg = round(exposure * (ability + 0.045), 3)
    penalty_xg = round(penalty_goals * 0.78, 3)
    # Deliberate provider-like gap: xG family absent for one league-season.
    if country_index == 2 and year_index == 0:
        xg = None
        penalty_xg = None
    return {
        "goals": goals,
        "penalty_goals": penalty_goals,
        "assists": max(0, round(exposure * (0.08 + 0.035 * ((player_index + 1) % 3)))),
        "xg": xg,
        "penalty_xg": penalty_xg,
        "xa": None if (country_index == 1 and player_index == 0) else round(exposure * (0.07 + player_index * 0.025), 3),
        "shots": shots,
        "shots_on_target": shots_on_target,
        "shots_in_box": min(shots, round(shots * 0.78)),
        "touches_in_box": round(exposure * (4.1 + player_index * 0.55)),
        "key_passes": round(exposure * (0.48 + player_index * 0.11)),
        "aerial_duels_won": aerial_won,
        "aerial_duels_attempted": aerial_attempted,
        "possessions_lost": round(exposure * (7.4 - player_index * 0.35)),
        "successful_hold_ups": round(exposure * (1.15 + player_index * 0.18)),
        "hold_ups_attempted": round(exposure * (2.05 + player_index * 0.24)),
        "pressures": round(exposure * (10.5 + player_index * 1.15)),
        "offensive_recoveries": round(exposure * (1.0 + player_index * 0.17)),
    }


def scale_metrics(metrics: dict[str, float | None], ratio: float) -> dict[str, float | None]:
    scaled: dict[str, float | None] = {}
    for name, value in metrics.items():
        scaled[name] = None if value is None else round(value * ratio, 3)
    return scaled


def build_fixture() -> dict[str, object]:
    competitions = [
        {"competition_id": cid, "name": name, "country_code": cc, "tier": 1, "provider_ids": {}}
        for cid, name, cc in COMPETITIONS
    ]
    seasons: list[dict[str, object]] = []
    teams: list[dict[str, object]] = []
    players: list[dict[str, object]] = []
    spells: list[dict[str, object]] = []

    for cidx, (competition_id, _, country_code) in enumerate(COMPETITIONS):
        for team_index in range(1, 5):
            teams.append(
                {
                    "team_id": f"{country_code.lower()}-synthetic-team-{team_index}",
                    "name": f"Clube Sintético {country_code} {team_index}",
                    "country_code": country_code,
                    "provider_ids": {},
                }
            )

        for pidx in range(5):
            kind = "Atacante" if pidx < 4 else "Ponta"
            player_id = f"syn-{country_code.lower()}-{kind.lower()}-{pidx + 1:02d}"
            players.append(
                {
                    "player_id": player_id,
                    "display_name": f"{kind} Sintético {country_code} {pidx + 1:02d}",
                    "birth_date": f"{1997 + pidx}-{2 + cidx:02d}-{10 + pidx:02d}",
                    "nationality_codes": [country_code],
                    "preferred_foot": ("left" if pidx % 2 else "right"),
                    "provider_ids": {},
                }
            )

        for yidx, year in enumerate(YEARS):
            season_id = f"{competition_id}-{year}"
            seasons.append(
                {
                    "season_id": season_id,
                    "competition_id": competition_id,
                    "label": str(year),
                    "start_date": f"{year}-01-15",
                    "end_date": f"{year}-12-15",
                    "is_complete": True,
                }
            )
            for pidx in range(5):
                kind = "atacante" if pidx < 4 else "ponta"
                player_id = f"syn-{country_code.lower()}-{kind}-{pidx + 1:02d}"
                if pidx == 0 and yidx == 0:
                    minutes = 899
                elif pidx == 1 and yidx == 0:
                    minutes = 900
                else:
                    minutes = 1260 + 180 * pidx + 90 * yidx + 30 * cidx
                metrics = metric_counts(cidx, pidx, yidx, minutes)
                if pidx == 4:
                    # Adversarial high-scoring winger: performance must not define position.
                    metrics["goals"] = int(metrics["goals"] or 0) + 8
                    metrics["shots_on_target"] = max(int(metrics["shots_on_target"] or 0), int(metrics["goals"] or 0))
                    metrics["shots"] = max(int(metrics["shots"] or 0), int(metrics["shots_on_target"] or 0))
                primary_team = f"{country_code.lower()}-synthetic-team-{(pidx % 4) + 1}"
                base = {
                    "player_id": player_id,
                    "competition_id": competition_id,
                    "season_id": season_id,
                    "position_code": "CF" if pidx < 4 else "LW",
                    "role_profile": ("box_finisher", "target_forward", "link_forward", "pressing_forward", "mobile_forward")[pidx],
                    "position_evidence": {
                        "source": "radar9_fixture_generator",
                        "original_label": "synthetic_cf" if pidx < 4 else "synthetic_lw",
                        "central_forward_minutes_ratio": 0.82 if pidx < 4 else 0.08,
                    },
                    "appearances": max(1, round(minutes / 72)),
                    "starts": max(0, round(minutes / 90 * 0.72)),
                    "accessibility_proxy": 72 - pidx * 11 + yidx * 2 - cidx,
                    "available_at": f"{year}-12-16T00:00:00Z",
                    "data_kind": "synthetic",
                    "data_origin": "synthetic_fixture",
                    "is_synthetic": True,
                }
                # One explicit transfer: two source spells, one published season_total.
                if country_code == "AR" and pidx == 2 and year == 2024:
                    first_minutes = round(minutes * 0.55)
                    second_minutes = minutes - first_minutes
                    for spell_no, (team_id, spell_minutes, ratio) in enumerate(
                        (
                            (primary_team, first_minutes, first_minutes / minutes),
                            ("ar-synthetic-team-4", second_minutes, second_minutes / minutes),
                        ),
                        start=1,
                    ):
                        spells.append(
                            {
                                **base,
                                "player_season_id": f"spell-{player_id}-{season_id}-{spell_no}",
                                "spell_id": f"{season_id}-spell-{spell_no}",
                                "team_id": team_id,
                                "aggregation_scope": "team_spell",
                                "minutes": spell_minutes,
                                "metrics": scale_metrics(metrics, ratio),
                            }
                        )
                else:
                    spells.append(
                        {
                            **base,
                            "player_season_id": f"spell-{player_id}-{season_id}-1",
                            "spell_id": f"{season_id}-spell-1",
                            "team_id": primary_team,
                            "aggregation_scope": "team_spell",
                            "minutes": minutes,
                            "metrics": metrics,
                        }
                    )

    payload: dict[str, object] = {
        "fixture_version": "synthetic-v1",
        "schema_version": "0.1.0",
        "seed": SEED,
        "generated_at": GENERATED_AT,
        "data_kind": "synthetic",
        "data_origin": "synthetic_fixture",
        "is_synthetic": True,
        "source_name": "radar9_fixture_generator",
        "license_basis": "synthetic_internal_fixture",
        "competitions": competitions,
        "seasons": seasons,
        "teams": teams,
        "players": players,
        "player_seasons": spells,
    }
    return payload


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    payload = build_fixture()
    rendered = stable_json(payload) + "\n"
    fixture_path = RAW_DIR / "synthetic_fixtures.json"
    fixture_path.write_text(rendered, encoding="utf-8")
    content_hash = hashlib.sha256(rendered.encode("utf-8")).hexdigest()
    manifest = {
        "source_snapshot_id": f"radar9-synthetic-{content_hash[:16]}",
        "source_name": "radar9_fixture_generator",
        "source_url": None,
        "retrieved_at": GENERATED_AT,
        "coverage_start": "2023-01-15",
        "coverage_end": "2025-12-15",
        "license_basis": "synthetic_internal_fixture",
        "data_kind": "synthetic",
        "data_origin": "synthetic_fixture",
        "is_synthetic": True,
        "content_hash": content_hash,
        "hash_algorithm": "sha256",
        "hash_scope": "exact bytes of data/raw/synthetic_fixtures.json",
        "schema_version": "0.1.0",
        "notes": "Fixture determinística; não representa atletas, clubes ou desempenho reais.",
    }
    (RAW_DIR / "manifest.json").write_text(stable_json(manifest) + "\n", encoding="utf-8")
    print(f"wrote {fixture_path.relative_to(ROOT)} sha256={content_hash}")


if __name__ == "__main__":
    main()
