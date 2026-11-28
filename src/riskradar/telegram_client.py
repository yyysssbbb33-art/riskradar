"""Telegram LLM data-pack delivery.

RiskRadar computes deterministic market data and machine features here.
Telegram deliberately avoids narrative market interpretation: it sends a compact,
structured data pack that can be copied into an external LLM project.
"""
from __future__ import annotations

import json
import logging
import os
from typing import Any

import pandas as pd
import requests

log = logging.getLogger(__name__)

_AUX_SHORT_NAMES = {
    "BREAKEVEN": "10Y Breakeven",
    "TERMPREM": "10Y Term Premium",
    "BBBOAS": "BBB OAS",
    "AOAS": "A OAS",
    "CPSPREAD": "CP Spread",
    "NFCI": "NFCI",
    "STLFSI": "STLFSI",
}
_NODE_SHORT_NAMES = {"HY": "HY", "BBB": "BBB", "A": "A", "CP": "CP"}
LLM_COPY_PROMPT = "위 데이터를 RiskRadar 프로젝트 지침에 따라 분석해 주세요."
TELEGRAM_TEXT_LIMIT = 3900


def _shorten(text: str, limit: int = 220) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def send(text: str, token: str | None = None, chat_id: str | None = None) -> bool:
    token = token or os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = chat_id or os.environ.get("TELEGRAM_CHAT_ID")
    telegram_ok = False
    if not token or not chat_id:
        log.warning("telegram creds missing; skip Telegram send")
    else:
        try:
            r = requests.post(
                f"https://api.telegram.org/bot{token}/sendMessage",
                json={"chat_id": chat_id, "text": text, "disable_web_page_preview": True},
                timeout=10,
            )
            r.raise_for_status()
            telegram_ok = True
        except Exception as e:  # noqa: BLE001
            log.warning("telegram send failed: %s", e)
    try:
        from .hub_delivery import send_hub
        send_hub("riskradar", text, "RiskRadar 데이터팩")
    except Exception as e:  # noqa: BLE001
        log.warning("Notification Hub mirror failed: %s", type(e).__name__)
    return telegram_ok


def _is_missing(value: Any) -> bool:
    if value is None:
        return True
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def _plain_number(value: Any, digits: int = 1) -> str:
    if _is_missing(value):
        return "NA"
    try:
        return f"{float(value):.{digits}f}"
    except (TypeError, ValueError):
        return str(value)


def _bp_change(value: Any) -> str:
    """bp change -> signed percentage-point text for copyable LLM input."""
    if _is_missing(value):
        return "NA"
    try:
        return f"{float(value) / 100.0:+.2f}%p"
    except (TypeError, ValueError):
        return "NA"


def _json_scalar(value: Any) -> str:
    if isinstance(value, dict):
        keys = ("state_code", "state_label", "state", "label", "direction", "drop_flag", "participant")
        bits = [f"{k}={value[k]}" for k in keys if k in value and value[k] not in (None, "")]
        return ",".join(bits) if bits else json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    if isinstance(value, list):
        return ",".join(str(x) for x in value)
    return str(value)


def _frame_change(frames: dict[str, pd.DataFrame] | None, key: str, observations: int) -> float | None:
    from . import config as C

    if not frames or key not in frames:
        return None
    frame = frames[key]
    if frame is None or len(frame) <= observations:
        return None
    values = pd.to_numeric(frame["value"], errors="coerce").dropna()
    if len(values) <= observations:
        return None
    return float(values.iloc[-1] - values.iloc[-1 - observations]) * C.SERIES[key].change_to_bp


def _core_line(matrix: pd.DataFrame, key: str, frames: dict[str, pd.DataFrame] | None = None) -> str:
    from .display_text import core_name
    from .formatting import fmt_change, fmt_value

    hit = matrix.loc[matrix["key"].astype(str) == key] if matrix is not None and not matrix.empty else pd.DataFrame()
    if hit.empty:
        return f"• {core_name(key, short=True)} | NA"
    r = hit.iloc[-1]
    value = "NA" if _is_missing(r.get("latest_value")) else fmt_value(r.get("latest_value"), str(r.get("value_unit", "")))
    unit = str(r.get("change_unit", ""))
    c1 = fmt_change(_frame_change(frames, key, 1), unit)
    c5 = fmt_change(_frame_change(frames, key, 5), unit)
    c20 = fmt_change(r.get("change_20obs"), unit)
    c60 = fmt_change(r.get("change_60obs"), unit)
    pct_bits = []
    for label, field in (("p3", "percentile_3y"), ("p5", "percentile_5y"), ("p10", "percentile_10y")):
        if not _is_missing(r.get(field)):
            pct_bits.append(f"{label}={_plain_number(r.get(field), 0)}")
    pct = ",".join(pct_bits) if pct_bits else "-"
    state = str(r.get("state_code") or "NA")
    drop = "1" if bool(r.get("drop_flag", False)) else "0"
    obs = str(r.get("latest_observed_date") or "NA")
    return (
        f"• {core_name(key, short=True)} | {value} | Δ1/5/20/60obs={c1}/{c5}/{c20}/{c60}"
        f" | pct={pct} | state={state},drop={drop} | obs={obs}"
    )


def _aux_line(aux_df: pd.DataFrame | None, key: str) -> str:
    from .formatting import fmt_change, fmt_value

    if aux_df is None or aux_df.empty or "key" not in aux_df.columns:
        return f"• {_AUX_SHORT_NAMES.get(key, key)} | NA"
    hit = aux_df.loc[aux_df["key"].astype(str) == key]
    if hit.empty:
        return f"• {_AUX_SHORT_NAMES.get(key, key)} | NA"
    r = hit.iloc[-1]
    name = _AUX_SHORT_NAMES.get(key, key)
    if _is_missing(r.get("latest_value")):
        return f"• {name} | NA | source={r.get('fetch_status', 'unknown')}"
    value = fmt_value(r.get("latest_value"), str(r.get("value_unit", "")))
    change = fmt_change(r.get("change_1m"), str(r.get("change_unit", "")))
    pct = _plain_number(r.get("level_pct"), 0)
    direction = str(r.get("direction") or "NA")
    obs = str(r.get("latest_date") or "NA")
    fresh = str(r.get("staleness_label") or "unknown")
    source = str(r.get("fetch_status") or "unknown")
    hist_y = _plain_number(r.get("history_years"), 1)
    n_obs = "NA" if _is_missing(r.get("n_obs")) else str(int(float(r.get("n_obs"))))
    return (
        f"• {name} | {value} | Δ1m={change} | pct_recent={pct} | dir={direction}"
        f" | hist={hist_y}y,n={n_obs} | obs={obs} | {source}/{fresh}"
    )


def _credit_lens_line(credit_episode: dict | None) -> str:
    lens = (credit_episode or {}).get("lens") or {}
    if not lens.get("available"):
        return "• HY-BBB | NA"
    latest = lens.get("latest_value_bp")
    change = lens.get("change_1m_bp")
    latest_text = "NA" if _is_missing(latest) else f"{float(latest) / 100.0:.2f}%p"
    change_text = "NA" if _is_missing(change) else f"{float(change) / 100.0:+.2f}%p"
    mag = _plain_number(lens.get("change_magnitude_pct_recent_data"), 0)
    return (
        f"• HY-BBB | {latest_text} | Δ20obs={change_text} | change_pct_recent={mag}"
        f" | state={lens.get('state', 'NA')} | obs={lens.get('latest_date', 'NA')}"
    )


def _credit_machine_lines(credit_episode: dict | None) -> list[str]:
    if not credit_episode:
        return ["• episode=NA"]
    current = credit_episode.get("current") or {}
    episode = current.get("episode") or {}
    participants = ",".join(episode.get("participants") or []) or "-"
    lines = [
        (
            f"• episode={episode.get('state', 'NA')} | id={episode.get('episode_id') or '-'}"
            f" | participants={participants} | start={episode.get('started_at') or '-'}"
            f" | last={episode.get('last_meaningful_activity_at') or '-'}"
        )
    ]
    nodes = current.get("nodes") or {}
    for node in ("HY", "BBB", "A", "CP"):
        row = nodes.get(node) or {}
        if not row.get("available"):
            lines.append(f"• {_NODE_SHORT_NAMES[node]} machine | NA")
            continue
        lines.append(
            f"• {_NODE_SHORT_NAMES[node]} machine | state={row.get('state', 'NA')}"
            f" | strength={_plain_number(row.get('movement_strength'), 0)}"
            f" | baseline={_plain_number(row.get('baseline'), 1)}bp"
            f" | peak={_plain_number(row.get('peak_value'), 1)}bp"
            f" | residual={_plain_number(row.get('residual_change'), 1)}bp"
            f" | ratio={_plain_number(row.get('residual_ratio'), 2)}"
            f" | onset={row.get('estimated_onset') or '-'}"
            f" | confirmed={row.get('confirmed_at') or '-'}"
            f" | peak_at={row.get('peak_at') or '-'}"
        )
    return lines


def _rate_composition_lines(rate_composition: dict | None) -> list[str]:
    s = rate_composition or {}
    if s.get("status") != "ok":
        return ["• 30Y composition | 확인 불가"]
    latest = s.get("latest") or {}
    p20 = s.get("primary") or {}
    p60 = s.get("context") or {}
    curve = s.get("curve") or {}
    return [
        (
            f"• 30Y composition | nominal={_plain_number(latest.get('DGS30'), 2)}%"
            f" | real30={_plain_number(latest.get('DFII30'), 2)}%"
            f" | nominal-real={_plain_number(latest.get('INFLCOMP30'), 2)}%p"
            f" | obs={s.get('observation_date', 'NA')}"
        ),
        (
            f"• 30Y Δ20obs | nominal={_bp_change(p20.get('DGS30_change_bp'))}"
            f" | real30={_bp_change(p20.get('DFII30_change_bp'))}"
            f" | gap={_bp_change(p20.get('INFLCOMP30_change_bp'))}"
        ),
        (
            f"• 30Y Δ60obs | nominal={_bp_change(p60.get('DGS30_change_bp'))}"
            f" | real30={_bp_change(p60.get('DFII30_change_bp'))}"
            f" | gap={_bp_change(p60.get('INFLCOMP30_change_bp'))}"
        ),
        (
            f"• curve20obs | DGS30={_plain_number(curve.get('DGS30_change_bp'), 1)}bp"
            f" | DGS2={_plain_number(curve.get('DGS2_change_bp'), 1)}bp"
            f" | slope={_plain_number(curve.get('slope_change_bp'), 1)}bp"
            f" | code={curve.get('code', 'NA')}"
        ),
    ]


def _decision_change_lines(decision_diff: dict | None) -> list[str]:
    diff = decision_diff or {}
    previous = diff.get("previous_cache_version") or "-"
    events = diff.get("market_transitions") or []
    lines = [f"• previous_snapshot={previous} | market_transitions={len(events)}"]
    for event in events[:4]:
        prev = _json_scalar(event.get("previous"))
        cur = _json_scalar(event.get("current"))
        lines.append(
            f"• {event.get('section', 'NA')}/{event.get('key', 'NA')}"
            f" | {prev} -> {cur}"
            f" | obs={event.get('current_observed_date') or 'NA'}"
        )
    qevents = diff.get("data_quality_transitions") or []
    if qevents:
        lines.append(f"• data_quality_transitions={len(qevents)}")
    return lines


def _build_data_pack(
    title: str,
    matrix: pd.DataFrame,
    synced: dict,
    *,
    batch_kst: str | None = None,
    cache_version: str | None = None,
    failed: list[str] | None = None,
    stale: list[str] | None = None,
    aux_df: pd.DataFrame | None = None,
    credit_episode: dict | None = None,
    rate_composition: dict | None = None,
    frames: dict[str, pd.DataFrame] | None = None,
    decision_diff: dict | None = None,
) -> str:
    failed = failed or []
    stale = stale or []
    lines = [
        title,
        f"generated={batch_kst or 'NA'} | cache={cache_version or 'NA'}",
        (
            f"synced={synced.get('synced_date') or 'NA'}"
            f" | synced_staleness_days={synced.get('synced_staleness_days', 'NA')}"
            f" | failed={','.join(failed) or '-'} | carried_core={','.join(stale) or '-'}"
        ),
        "Δ1/5obs=실제 관측치 기준 · 20obs≈1개월 · 60obs≈3개월 · pct=과거 위치 · state=RiskRadar 규칙 feature",
        "",
        "[시장 / 경기]",
        _core_line(matrix, "VIX", frames),
        _core_line(matrix, "T10Y3M", frames),
        "",
        "[기업 신용]",
        _core_line(matrix, "HYOAS", frames),
        _aux_line(aux_df, "BBBOAS"),
        _aux_line(aux_df, "AOAS"),
        _aux_line(aux_df, "CPSPREAD"),
        _credit_lens_line(credit_episode),
        "",
        "[신용 MACHINE FEATURES]",
        *_credit_machine_lines(credit_episode),
        "",
        "[금리]",
        _core_line(matrix, "DGS2", frames),
        _core_line(matrix, "DGS30", frames),
        _core_line(matrix, "DFII10", frames),
        _aux_line(aux_df, "BREAKEVEN"),
        _aux_line(aux_df, "TERMPREM"),
        *_rate_composition_lines(rate_composition),
        "",
        "[금융여건 / 외부참고]",
        _aux_line(aux_df, "NFCI"),
        _aux_line(aux_df, "STLFSI"),
        "",
        "[직전 판정 대비 변화]",
        *_decision_change_lines(decision_diff),
        "",
        "[LLM 분석]",
        LLM_COPY_PROMPT,
    ]
    text = "\n".join(lines)
    if len(text) <= TELEGRAM_TEXT_LIMIT:
        return text

    compact = []
    skip = False
    for line in lines:
        if line == "[신용 MACHINE FEATURES]":
            skip = True
            compact.extend([line, "• 상세 machine node 수치는 길이 제한으로 생략"])
            continue
        if skip and line == "[금리]":
            skip = False
        if not skip:
            compact.append(line)
    text = "\n".join(compact)
    if len(text) <= TELEGRAM_TEXT_LIMIT:
        return text

    def drop_section(source: list[str], header: str) -> list[str]:
        if header not in source:
            return source
        start = source.index(header)
        end = start + 1
        while end < len(source):
            line = source[end]
            if line.startswith("[") and line.endswith("]"):
                break
            end += 1
        return source[:start] + source[end:]

    for header in ("[직전 판정 대비 변화]", "[금융여건 / 외부참고]"):
        if len("\n".join(compact)) <= TELEGRAM_TEXT_LIMIT:
            break
        compact = drop_section(compact, header)
    text = "\n".join(compact)
    if len(text) <= TELEGRAM_TEXT_LIMIT:
        return text

    suffix = f"\n\n[LLM 분석]\n{LLM_COPY_PROMPT}"
    budget = TELEGRAM_TEXT_LIMIT - len(suffix) - 2
    head = text[:budget].rsplit("\n", 1)[0]
    return head + "\n…" + suffix


def build_success(
    batch_kst: str,
    cache_version: str,
    matrix: pd.DataFrame,
    synced: dict,
    stale: list[str],
    *,
    axes: dict | None = None,
    readings: list[dict] | None = None,
    aux_df: pd.DataFrame | None = None,
    credit_episode: dict | None = None,
    rate_composition: dict | None = None,
    frames: dict[str, pd.DataFrame] | None = None,
    decision_diff: dict | None = None,
) -> str:
    del axes, readings
    return _build_data_pack(
        "📊 RiskRadar LLM DATA PACK",
        matrix,
        synced,
        batch_kst=batch_kst,
        cache_version=cache_version,
        stale=stale,
        aux_df=aux_df,
        credit_episode=credit_episode,
        rate_composition=rate_composition,
        frames=frames,
        decision_diff=decision_diff,
    )


def build_partial(
    cache_version: str,
    matrix: pd.DataFrame,
    synced: dict,
    failed: list[str],
    stale: list[str],
    *,
    axes: dict | None = None,
    readings: list[dict] | None = None,
    aux_df: pd.DataFrame | None = None,
    credit_episode: dict | None = None,
    rate_composition: dict | None = None,
    frames: dict[str, pd.DataFrame] | None = None,
    decision_diff: dict | None = None,
    batch_kst: str | None = None,
) -> str:
    del axes, readings
    return _build_data_pack(
        "⚠️ RiskRadar LLM DATA PACK · 부분 업데이트(PARTIAL)",
        matrix,
        synced,
        batch_kst=batch_kst,
        cache_version=cache_version,
        failed=failed,
        stale=stale,
        aux_df=aux_df,
        credit_episode=credit_episode,
        rate_composition=rate_composition,
        frames=frames,
        decision_diff=decision_diff,
    )


def build_failure(step: str, error: str) -> str:
    return f"❌ RiskRadar 데이터 업데이트 실패\n\n단계: {step}\n오류: {_shorten(error, 500)}"
