# RiskRadar — Current Project State

## 1. Baseline

Current completed baseline: **v0.9.0**

The v0.8.1 release was validated with:

- 241 passing tests,
- fresh extraction verification,
- synthetic refresh success,
- Gradio `Blocks` creation,
- rate composition output,
- decision ledger generation,
- Telegram sample generation.

The current repository must still be inspected before assuming it exactly matches the release package.

---

## 2. What RiskRadar is

RiskRadar is a macro and corporate-credit risk monitoring system.

It collects data, computes state and change logic, stores versioned cache data, records decision snapshots and a permanent decision ledger, renders a Gradio dashboard, and sends a structured Telegram data pack for external LLM analysis.

The tool is designed to help the user understand:

- current credit conditions,
- rate conditions,
- volatility conditions,
- recent direction,
- the relationship between important indicators.

It is not intended to produce a single risk score or a deterministic market forecast.

---

## 3. Current architecture at a high level

### Data and refresh

The Python backend is the analytical source of truth.

Major responsibilities include:

- FRED collection,
- transformations,
- core states,
- auxiliary indicators,
- credit episode state machine,
- 30Y rate analysis,
- versioned cache publication,
- decision snapshots/diffs,
- permanent decision ledger,
- pruning,
- Telegram output.

### Cache publication

The system uses versioned cache data and pointer-last activation semantics.

The active pointer should only move after the new version is successfully written.

### Decision history

The permanent decision ledger preserves authoritative stored decision snapshots.

It must not fabricate historical decisions by recomputing old raw data with current logic.

The ledger is intentionally outside ordinary version pruning.

---

## 4. Important completed milestones

### v0.7.0

- change-first first page,
- mobile UI improvements.

### v0.7.1

- 30Y US Treasury analysis,
- same-maturity decomposition context,
- long-rate detail.

### v0.7.2

- recent 90-day corporate-credit timeline,
- past credit records,
- major user-facing wording audit.

### v0.7.3

- permanent decision ledger.

### v0.7.4

- scan-first UI.

### v0.8.0

- numeric information restored to cards,
- state/trend separation,
- dedicated rate tab,
- date-select comparison,
- card/table-first information structure.

### v0.9.0

- Telegram narrative interpretation removed.
- Telegram now exports a copy-ready structured LLM data pack.
- Core 1/5/20/60-observation changes, historical positions, machine states, credit episode internals, 30Y composition, data quality, and previous-snapshot transitions are included when available.
- A single fixed LLM copy prompt is appended.
- Collection, thresholds, state transitions, cache/ledger semantics, and the existing web UI remain unchanged.

### v0.8.1

- broad copy audit,
- CP `하락 전환` summary contradiction fixed,
- HY level labels separated from credit episode labels,
- direct-but-not-overcertain market-impact wording,
- shared copy centralization,
- credit/rate detail placement corrected,
- visual polish and state styling,
- web/Telegram terminology alignment.

---

## 5. Current user-facing state language

### Credit episode process

- 특이 신호 없음
- 상승 조짐
- 상승 확인
- 높은 수준 지속
- 하락 전환
- 신호 해제

### Core HY level concept

The core card is a level regime, not an episode trend.

Use level-oriented wording rather than `상승 신호` wording.

### Rates

Rate cards describe the relevant rate state and recent direction separately.

### Volatility

Volatility state is a warning/state concept, not a generic `평소` concept.

The old generic `평소` wording was rejected because each engine state has a different meaning.

---

## 6. Current Gradio tab structure

Current tabs:

1. 오늘
2. 신용
3. 금리
4. 흐름
5. 비교
6. 설명

### 오늘

Contains the overall summary/overview experience.

Its exact future structure is now under reconsideration.

### 신용

Contains:

- HY−BBB,
- HY/BBB/A/CP credit state displays,
- 90-day credit timeline,
- past credit records,
- BBB/A/CP-related detailed interpretation.

### 금리

Contains:

- rate overview cards,
- curve context,
- 30Y detail,
- real 10Y,
- 10Y−3M,
- same-maturity Treasury/TIPS difference,
- Term Premium.

### 흐름

Shows time-oriented views.

### 비교

Contains latest comparison and date-select comparison.

### 설명

Contains methodology/reference explanations and broader indicators such as NFCI/STLFSI.

---

## 7. Latest accepted product direction

The current approved direction is to separate **deterministic market-data production** from **LLM interpretation**.

RiskRadar should:
- collect and validate the market data,
- compute deterministic changes, percentiles, states, credit-episode features, and rate composition,
- expose freshness and failure status,
- send a dense but copyable Telegram data pack.

Telegram should not:
- write a long market report,
- repeat the same signal in multiple prose sections,
- choose a single causal story from combo rules,
- act as the final analyst.

The external LLM project is responsible for the concise final interpretation. The Telegram payload ends with one fixed instruction:
`위 데이터를 RiskRadar 프로젝트 지침에 따라 분석해 주세요.`

The web dashboard is unchanged in v0.9.0. Removing or simplifying its interpretation layers is a separate follow-up and must be treated as a distinct scope.

---

## 8. Leading first-screen concept under discussion

The most promising direction is a summary matrix/card view first, followed by very short relational prose.

Concept example:

| 영역 | 현재 | 상태 | 최근 흐름 |
|---|---|---|---|
| 신용 | HY 4.05%p | 높은 수준 지속 | HY ↑ · CP ↓ |
| 금리 | 30Y 4.99% | 급격한 상승 없음 | 실질 10Y ↑ · TP ↓ |
| 변동성 | VIX 17.4 | 경계 신호 없음 | 1개월 방향 |

Then a short `전체 흐름` section of only 1–2 sentences.

The sentence should explain relationships, for example:

- HY remains high while CP is easing.
- A rise in real yields is partly offset by a fall in Term Premium.
- VIX does not show broad market stress.

The prose must not simply repeat the table.

This concept is not yet approved for implementation.

---

## 9. Important wording principles

### Goal

Be clear, not vague; precise, not over-defensive; direct, not falsely certain.

### Direct mechanical relationship

State directly.

Example:

- `CP Spread가 오르면 신용도가 낮은 기업의 단기 조달금리가 우량 기업보다 더 높아집니다.`

### Effect on another market indicator

Use `요인` or `압력`.

Example:

- `Term Premium 상승은 10년·30년 장기금리를 끌어올리는 요인입니다.`

### Secondary macro outcome

Use conditional wording.

Example:

- `상승이 오래 이어지면 기업의 차입과 투자를 제약할 수 있습니다.`

### Avoid

- 설명을 지지합니다
- 잘 맞습니다
- 방향과 부합합니다
- 부담 확대
- 힘과 맞을 수 있습니다
- 결과가 달라지면

Prefer naming the actual result.

---

## 10. Important bugs and lessons already learned

### CP contradiction

A previous UI summary grouped `하락 전환` with active upward states and could say:

- `CP 하락 전환`
- while also saying `상승 신호가 확인됩니다`

This was fixed in v0.8.1.

Do not reintroduce state grouping that collapses `하락 전환` into `상승 확인` language.

### State vs trend confusion

A positive one-month change does not mean the current state must be an upward state.

A recent decline does not mean a high level regime disappears.

### 30Y overemphasis

A prior UI made the 30Y panel disproportionately large on the first screen.

That was rejected. Detailed 30Y analysis belongs in the rate tab.

### Numbers disappeared in v0.7.4

The scan-first redesign became too verbal.

v0.8.0 restored:

- current value,
- state,
- recent 1-month change.

Do not remove the numbers again in pursuit of a cleaner UI.

### Generic `평소`

A universal normal state was misleading because each indicator's engine state means something different.

Do not restore generic `평소` wording across unrelated domains.

---

## 11. Protected technical areas

Do not change without explicit approval:

- collection,
- FRED series mapping,
- thresholds,
- state rules,
- credit episode transitions,
- 30Y decomposition calculations,
- refresh ordering,
- cache activation semantics,
- decision snapshot semantics,
- decision ledger semantics,
- pruning behavior,
- Telegram notification conditions.

UI/copy work should not modify these areas.

---

## 12. Testing baseline and release discipline

v0.8.1 release validation included:

- 241 passing tests,
- fresh extraction test run,
- synthetic refresh success,
- Gradio app smoke,
- Telegram sample output,
- patch-to-full tree equality.

The next agent should inspect the current repository before assuming the exact same test count.

For every substantial change:

- run focused tests,
- run the full suite,
- review final diff,
- report changed files,
- report whether protected engine files changed,
- test a real render/app path when UI changes.

---

## 13. Known repository hygiene debt

This has been discussed but not executed.

Current v0.8.1 package includes approximately:

- 22 migration documents,
- 36 test files.

Desired direction:

- stop accumulating migration documents,
- preserve regression behavior while consolidating tests by domain,
- reduce README duplication,
- consider a compact `OPERATIONS.md`.

Do not delete tests just because they are old.

Do not claim cleanup is complete.

---

## 14. Immediate next task for Codex

Validate the v0.9.0 Telegram data-pack contract before expanding scope:

1. verify full pytest,
2. verify Gradio smoke,
3. verify a representative success and partial Telegram payload,
4. confirm no axes/readings prose leaks into Telegram,
5. confirm the fixed LLM copy prompt survives length compaction,
6. confirm protected collection/state/credit/rate/cache logic is unchanged.

After that, web interpretation cleanup may be reviewed separately if the user requests it.
