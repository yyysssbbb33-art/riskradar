from __future__ import annotations

import numpy as np
import pandas as pd

from riskradar import telegram_client as TG


def _matrix() -> pd.DataFrame:
    rows = [
        ("VIX", 18.4, "index", 2.1, -0.4, "pt", "calm", False, 62.0, 58.0, None),
        ("HYOAS", 345.0, "bp", 12.0, 28.0, "bp", "neutral", False, None, None, 71.0),
        ("T10Y3M", 55.0, "bp", 18.0, 42.0, "bp", "re_normalizing", False, None, None, None),
        ("DGS30", 4.72, "%", 24.0, 41.0, "bp", "rise_watch", False, None, None, None),
        ("DGS2", 3.81, "%", -31.0, -45.0, "bp", "stable", True, None, None, None),
        ("DFII10", 2.18, "%", 14.0, 29.0, "bp", "stable", False, None, None, None),
    ]
    return pd.DataFrame([
        {
            "key": key,
            "latest_value": value,
            "value_unit": unit,
            "change_20obs": c20,
            "change_60obs": c60,
            "change_unit": change_unit,
            "state_code": state,
            "state_label": state,
            "drop_flag": drop,
            "percentile_3y": p3,
            "percentile_5y": p5,
            "percentile_10y": p10,
            "latest_observed_date": "2026-11-25",
        }
        for key, value, unit, c20, c60, change_unit, state, drop, p5, p10, p3 in rows
    ])


def _frames() -> dict[str, pd.DataFrame]:
    out = {}
    for _, row in _matrix().iterrows():
        latest = float(row["latest_value"])
        step = 1.0 if row["value_unit"] == "bp" else 0.01
        values = [latest - step * (9 - i) for i in range(10)]
        out[str(row["key"])] = pd.DataFrame({
            "date": pd.date_range("2026-11-12", periods=10, freq="B"),
            "value": values,
        })
    return out


def _aux() -> pd.DataFrame:
    values = {
        "BREAKEVEN": (2.36, "%", 7.0, "bp", "상승", 68.0),
        "TERMPREM": (0.42, "%", -9.0, "bp", "하락", 62.0),
        "BBBOAS": (132.0, "bp", 14.0, "bp", "상승", 77.0),
        "AOAS": (84.0, "bp", 3.0, "bp", "보합", 55.0),
        "CPSPREAD": (46.0, "bp", 11.0, "bp", "상승", 82.0),
        "NFCI": (-0.18, "지수", 0.12, "지수", "상승", 74.0),
        "STLFSI": (-0.31, "지수", -0.08, "지수", "하락", 28.0),
    }
    return pd.DataFrame([
        {
            "key": key,
            "latest_value": value,
            "value_unit": unit,
            "change_1m": change,
            "change_unit": change_unit,
            "direction": direction,
            "level_pct": pct,
            "history_years": 3.0 if key not in {"NFCI", "STLFSI"} else 10.0,
            "n_obs": 750 if key not in {"NFCI", "STLFSI"} else 520,
            "latest_date": "2026-11-25",
            "staleness_label": "normal",
            "fetch_status": "ok",
        }
        for key, (value, unit, change, change_unit, direction, pct) in values.items()
    ])


def _credit() -> dict:
    nodes = {}
    for node in ("HY", "BBB", "A", "CP"):
        nodes[node] = {
            "available": True,
            "state": "rising_persistent",
            "movement_strength": 93.0,
            "baseline": 120.0,
            "peak_value": 150.0,
            "residual_change": 22.0,
            "residual_ratio": 0.44,
            "estimated_onset": "2026-11-01",
            "confirmed_at": "2026-11-05",
            "peak_at": "2026-11-20",
        }
    return {
        "current": {
            "episode": {
                "state": "active",
                "episode_id": "ep-test",
                "participants": ["HY", "BBB", "CP"],
                "started_at": "2026-11-01",
                "last_meaningful_activity_at": "2026-11-25",
            },
            "nodes": nodes,
        },
        "lens": {
            "available": True,
            "state": "together",
            "latest_date": "2026-11-25",
            "latest_value_bp": 213.0,
            "change_1m_bp": -2.0,
            "change_magnitude_pct_recent_data": 45.0,
        },
    }


def _rate() -> dict:
    return {
        "status": "ok",
        "observation_date": "2026-11-25",
        "latest": {"DGS30": 4.72, "DFII30": 2.10, "INFLCOMP30": 2.62},
        "primary": {"DGS30_change_bp": 24.0, "DFII30_change_bp": 15.0, "INFLCOMP30_change_bp": 9.0},
        "context": {"DGS30_change_bp": 41.0, "DFII30_change_bp": 29.0, "INFLCOMP30_change_bp": 12.0},
        "curve": {"DGS30_change_bp": 24.0, "DGS2_change_bp": -31.0, "slope_change_bp": 55.0, "code": "long_up_short_down"},
    }


def _diff(extra: str = "") -> dict:
    return {
        "previous_cache_version": "2026-11-28T07-30-00KST",
        "market_transitions": [{
            "section": "core",
            "key": "VIX",
            "previous": {"state_code": "calm"},
            "current": {"state_code": "watch", "note": extra},
            "current_observed_date": "2026-11-25",
        }],
        "data_quality_transitions": [],
    }


def test_llm_data_pack_is_rich_numeric_and_copy_ready():
    text = TG.build_success(
        "2026-11-29 07:30 KST",
        "2026-11-29T07-30-40KST",
        _matrix(),
        {"synced_date": "2026-11-25", "synced_staleness_days": 2},
        [],
        aux_df=_aux(),
        credit_episode=_credit(),
        rate_composition=_rate(),
        frames=_frames(),
        decision_diff=_diff(),
    )

    assert text.startswith("📊 RiskRadar LLM DATA PACK")
    assert "Δ1/5/20/60obs=" in text
    assert "pct=p3=71" in text
    assert "HY-BBB | 2.13%p" in text
    assert "episode=active" in text and "baseline=120.0bp" in text
    assert "30Y composition | nominal=4.72%" in text
    assert "curve20obs | DGS30=24.0bp | DGS2=-31.0bp | slope=55.0bp" in text
    assert "NFCI | -0.18" in text and "STLFSI | -0.31" in text
    assert "previous_snapshot=2026-11-28T07-30-00KST" in text
    assert "눈에 띄는 조합과 해석" not in text
    assert "여러 지표를 같이 보면" not in text
    assert text.endswith(TG.LLM_COPY_PROMPT)
    assert len(text) <= TG.TELEGRAM_TEXT_LIMIT


def test_axes_and_readings_are_ignored_by_data_pack():
    text = TG.build_success(
        "2026-11-29 07:30 KST",
        "cv",
        _matrix(),
        {"synced_date": "2026-11-25", "synced_staleness_days": 0},
        [],
        axes={"label": "SHOULD_NOT_APPEAR"},
        readings=[{"label": "SHOULD_NOT_APPEAR"}],
        aux_df=_aux(),
    )
    assert "SHOULD_NOT_APPEAR" not in text


def test_partial_pack_marks_failed_and_carried_data():
    text = TG.build_partial(
        "cv",
        _matrix(),
        {"synced_date": "2026-11-25", "synced_staleness_days": 2},
        ["HYOAS"],
        ["HYOAS"],
        aux_df=_aux(),
        batch_kst="2026-11-29 07:30 KST",
    )
    assert "PARTIAL" in text
    assert "failed=HYOAS" in text
    assert "carried_core=HYOAS" in text
    assert text.endswith(TG.LLM_COPY_PROMPT)


def test_long_optional_detail_is_removed_by_section_not_raw_mid_sentence_cut():
    huge = "x" * 6000
    text = TG.build_success(
        "2026-11-29 07:30 KST",
        "cv",
        _matrix(),
        {"synced_date": "2026-11-25", "synced_staleness_days": 2},
        [],
        aux_df=_aux(),
        credit_episode=_credit(),
        rate_composition=_rate(),
        frames=_frames(),
        decision_diff=_diff(huge),
    )
    assert len(text) <= TG.TELEGRAM_TEXT_LIMIT
    assert text.endswith(TG.LLM_COPY_PROMPT)
    assert huge not in text
