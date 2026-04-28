# AGENTS.md Decoupling — Phase 1–4 Summary

> **NOTE**: This document describes the OLD dataset registration system using `<dataset>.md` files.  
> **SUPERSEDED**: System now uses `*_knowledge.md` files with YAML frontmatter and dataset adapters.  
> References to `intersight_bookings_2026-04-24.md` are historical only.

**Date:** 2026-04-26  
**Status:** Complete (superseded by knowledge file system)  
**Objective:** Decouple `.agents/AGENTS.md` from dataset-specific facts to make it durable across quarterly workbook changes.

---

## Problem Statement

`.agents/AGENTS.md` was too tightly coupled to the current quarter's dataset (`intersight_bookings_2026-04-24.xlsx`). It contained:

- Hard-coded workbook filename, sheet name, row count, column count
- Specific sentinel values (`-999`, `-6666`, `-81183.99…`)
- Specific anonymized column names (`SALES_REPRESENTATIVE_NAME`, `EMAIL_ADDRESS`)
- Specific low-cardinality dtype hints (`PRODUCT_FAMILY`, `LEVEL_1_NAME`, `PARTNER_TIER`)
- Specific fiscal column names (`FISCAL_DATE`, `DATE_NAME`, `ENRICHED_SERVICE_CONTRACT_END_DATE`)
- Hard-coded cache path, knowledge file path, and attribution string

This meant that when the workbook changed next quarter, `AGENTS.md` (and three related skill files) would require manual edits across ~13 distinct sites. The file was supposed to be the durable behavioral memory for the workspace but instead acted as a dataset-specific config file.

---

## Solution Architecture

### Three-layer memory model

Split the monolithic `AGENTS.md` into three distinct layers:

| Layer | Content | Durability | Location |
|-------|---------|------------|----------|
| **L1** | Universal analyst discipline (THINK / DECLARE / ACT loop, hygiene rules, reporting standards, Definition of Done) | Outlives any specific project | `.agents/AGENTS.md` |
| **L2** | Project conventions for QBR-style work on Intersight bookings (fiscal-vs-calendar precedence, Excel 1900 base, output naming, sub-agent handoff rules) | Tied to this project, not to a quarter's file | `.agents/AGENTS.md` |
| **L3** | Active-dataset facts (workbook path, sheet, shape, sentinels, anonymized columns, cache path, dtype hints, attribution string) | Changes per quarter | `.agents/datasets/<workbook-stem>.md` |

**Key insight:** L1 + L2 belong together in `AGENTS.md` because they define *how to work*, which is stable. L3 is *what to work on*, which is volatile.

### Dataset registration system

Created a new directory `.agents/datasets/` with:

1. **`README.md`** — index of registered datasets with status enum (`active | archived | reference-only`) and a multi-active-dataset resolution rule (if >1 dataset is `active`, agent must ask one clarifying question before touching data).
2. **`<workbook-stem>.md`** — per-dataset registration file with eight standard sections:
   - Status
   - Source (workbook path, sheet, shape, grain)
   - Column glossary (pointer to the per-dataset `*_knowledge.md` file)
   - Local cache (path, build script, refresh policy)
   - Sentinel values (table of sentinel → affected columns → treatment)
   - Anonymized / hashed columns (list)
   - Memory / dtype hints (category-safe columns)
   - Source attribution string (for charts and captions)

---

## Phase-by-Phase Execution

### Phase 1 — Audit and map (human-approved)

**Deliverable:** Decoupling map identifying all 13 L3 leakage sites in `AGENTS.md` and classifying each as `MOVE`, `REPHRASE`, or `STRIP`.

**Key findings:**
- §0 Workspace Purpose: dataset-specific block → `MOVE` to registration file
- §1.1 THINK steps 3–4, §1.2 DECLARE sentinel example: hard-coded glossary path + sentinel examples → `REPHRASE` to generic pointers
- §2.1, §2.2, §2.3: hard-coded workbook path, cache path, glossary path → `REPHRASE`
- §2.4, §2.5: sentinel values, anonymized columns, fiscal column names, dtype hints → `REPHRASE`
- §3.3, §3.4: memory strategy, SQL-first workflow → `REPHRASE`
- §4.2: source attribution string → `REPHRASE`
- §7.4: sub-agent memory promotion rules → expand to name L1/L2/L3 targets
- §8: Definition of Done → `REPHRASE` glossary append rule
- §9.4: source hierarchy → `REPHRASE` with layer annotations

**Edge cases resolved (6 questions, user-approved defaults):**
1. Glossary location → stays at repo root for now (deferred)
2. Cache location → stays at `cache/`
3. Build script → stays at `scripts/build_bookings_duckdb_cache.py`
4. Excel 1900 base → stays in AGENTS.md as L2 project default
5. Status enum → `active | archived | reference-only`
6. Multi-active ambiguity → one clarifying question rule

**Skill-file audit (separate from AGENTS.md but same principle):**
- `.agents/skills/qbr-analysis-workspace/SKILL.md` — 2 L3 leaks
- `.agents/skills/qbr-analysis-workspace/README.md` — 1 L3 leak
- `.agents/skills/SKILLS_LOOKUP.md` — 1 L3 leak

### Phase 2 — Create L3 registration files (additive only)

**Created:**
1. `.agents/datasets/` directory
2. `.agents/datasets/README.md` (50 lines) — index + status enum + multi-active rule
3. `.agents/datasets/intersight_bookings_2026-04-24.md` (70 lines) — first dataset registration

**Content moved from AGENTS.md to the registration file:**
- Workbook: `data/intersight_bookings_2026-04-24.xlsx` (~250 MB)
- Sheet: `Bookings`
- Shape: ~456,994 rows × 125 columns
- Grain: one booking line item / order line per row
- Column glossary: `intersight_bookings_2026-04-24_knowledge.md` (repo root)
- Cache path: `cache/intersight_bookings_2026-04-24.duckdb`
- Cache build script: `scripts/build_bookings_duckdb_cache.py`
- Sentinel table (4 rows: `-6666`, `-999.000000`, `-81183.99…`, `-999`)
- Anonymized columns: `SALES_REPRESENTATIVE_NAME`, `EMAIL_ADDRESS`
- Dtype hints: `PRODUCT_FAMILY`, `LEVEL_1_NAME`, `PARTNER_TIER`
- Attribution string: `Source: intersight_bookings_2026-04-24.xlsx, sheet=Bookings`

**Verification:** No changes to existing files yet; all additive.

### Phase 3 — Apply the redline to AGENTS.md (15 edits, user-approved)

**Applied:**
1. §0 Workspace Purpose: replaced dataset-specific block with L1/L2/L3 layering primer + pointer to `.agents/datasets/`
2. §1.1 THINK step 3: glossary path → "active dataset's registered glossary"
3. §1.1 THINK step 4: example sentinels → "sentinel-to-null rules from registration file"
4. §1.1 THINK step 6: `125 columns` → `available columns` (bonus catch during verification)
5. §1.2 DECLARE sentinel handling: example → "sourced from registration file"
6. §2.1 source workbook: hard-coded filename → "active source workbook (registered under `.agents/datasets/`)"
7. §2.2 first-load conversion: cache path → "cache path and build script recorded in registration file"
8. §2.3 column glossary: glossary path + example column name → "active dataset's registered glossary" + stripped example
9. §2.4 sentinel & date handling: sentinel list + fiscal column names → "sentinel values listed in registration file" + "fiscal columns (e.g. …)"
10. §2.5 anonymized fields: column list → "list recorded in registration file"
11. §3.3 memory strategy: dtype examples → "per-dataset list lives in registration file"
12. §3.4 SQL-first workflow: glossary path + cache path → "active dataset's registered glossary" + "cache path recorded in registration file"
13. §4.2 Charts source annotation: hard-coded string → "use attribution string from registration file"
14. §7.4 Sub-agent operating rules: memory promotion targets → expanded with L1/L2/L3 layer destinations
15. §8 Definition of Done: glossary append path → "appended to active dataset's registered column glossary"
16. §9.4 Source hierarchy: monolithic → layered (L1+L2 in AGENTS.md, L3 in datasets/, glossary linked from there)

**Result:** `AGENTS.md` reduced from 438 lines (with L3 leakage) to 460 lines (generic, with layer annotations). Line count increased slightly due to richer explanations, but all dataset-specific tokens removed.

**Verification grep across `AGENTS.md` after Phase 3:**
- `intersight_bookings` → 0 hits
- `-999`, `-6666`, `-81183` → 0 hits
- `456,994`, `125 columns` → 0 hits
- Hardcoded column names → 0 hits
- `knowledge.md` (bare reference) → 0 hits
- Only hit: line 119 `cache/<source-stem>.duckdb` (generic L2 pattern, intentional)

### Phase 4 — Decouple skill files (4 edits)

**Applied:**
1. `.agents/skills/qbr-analysis-workspace/SKILL.md` — Overview block: `intersight_bookings_2026-04-24_knowledge.md` → "active dataset's registered column glossary (linked from `.agents/datasets/`)"
2. `.agents/skills/qbr-analysis-workspace/SKILL.md` — Required Sources list: glossary path → expanded with layer annotations
3. `.agents/skills/qbr-analysis-workspace/README.md` — Contents bullet: glossary path → "canonical Layer 3 facts; glossary linked from there"
4. `.agents/skills/SKILLS_LOOKUP.md` — preamble: glossary path → "active dataset's registered glossary (linked from `.agents/datasets/`)"

**Final verification grep across entire `.agents/` tree:**
- All L3 tokens (workbook stem, sentinels, anonymized columns, dtype hints, `knowledge.md`) appear **only** inside `.agents/datasets/` — exactly where they belong.
- `AGENTS.md`, all three skill files, `skills/README.md`, top-level `.agents/README.md` — **all clean**.

---

## Results

### Files modified (6 total)

| File | Before | After | Change |
|------|--------|-------|--------|
| `.agents/AGENTS.md` | 438 lines, 13 L3 leakage sites | 460 lines, 0 L3 leakage | 15 edits + 1 bonus |
| `.agents/skills/qbr-analysis-workspace/SKILL.md` | 56 lines, 2 L3 leaks | 59 lines, 0 L3 leaks | 2 edits |
| `.agents/skills/qbr-analysis-workspace/README.md` | 14 lines, 1 L3 leak | 16 lines, 0 L3 leaks | 1 edit |
| `.agents/skills/SKILLS_LOOKUP.md` | 87 lines, 1 L3 leak | 87 lines, 0 L3 leaks | 1 edit |

### Files created (3 total)

| File | Lines | Purpose |
|------|-------|---------|
| `.agents/datasets/README.md` | 50 | Index + status enum + multi-active resolution rule |
| `.agents/datasets/intersight_bookings_2026-04-24.md` | 70 | First dataset registration (L3 facts) |
| `.agents/notes/2026-04-26-AGENTS-decoupling-summary.md` | (this file) | Phase summary |

---

## Behavioral Guarantees

### Multi-dataset support

When multiple datasets are `active`, `.agents/datasets/README.md` forces one clarifying question before touching data:

> If more than one dataset is `active`, the agent must ask one clarifying question to identify which dataset the current ask belongs to **before** touching data.

This matches §5 Communication Conventions in `AGENTS.md` (ask one clarifying question when ambiguous scope).

### Promotion rules (§7.4 of AGENTS.md)

Sub-agents now have explicit L1/L2/L3 targets when discovering durable truths:

```markdown
- workflow / behavior -> `.agents/AGENTS.md` (Layer 1 + Layer 2)
- active-dataset facts (workbook path, sentinels, anonymized columns,
  dtype hints) -> `.agents/datasets/<workbook-stem>.md` (Layer 3)
- column semantics / routing -> the active dataset's registered column
  glossary (linked from `.agents/datasets/`)
- temporary but cross-session useful context -> `.agents/notes/`
```

### Source-of-truth hierarchy (§9.4 of AGENTS.md)

```markdown
- This `.agents/AGENTS.md` file is the canonical operating contract for
  Layer 1 (universal analyst discipline) and Layer 2 (project
  conventions).
- `.agents/datasets/<workbook-stem>.md` is the canonical record for
  Layer 3 (active-dataset facts) for that dataset.
- The active dataset's registered column glossary is canonical for column
  semantics for that dataset.
- Repo-local skills may summarize durable rules, but must not conflict
  with this file.
```

---

## Next-Quarter Workflow (Q4 / next file)

When the workbook changes, the agent's flow is now a **3-step swap** with zero edits to `AGENTS.md` or skills:

### Step 1 — Archive the current dataset

Edit `.agents/datasets/intersight_bookings_2026-04-24.md`:

```diff
- Status: `active`
+ Status: `archived`
```

Edit `.agents/datasets/README.md`:

```diff
-| `intersight_bookings_2026-04-24` | active | booking line item / order line | 456,994 | 2026-04-26 | [link](./intersight_bookings_2026-04-24.md) |
+| `intersight_bookings_2026-04-24` | archived | booking line item / order line | 456,994 | 2026-04-26 | [link](./intersight_bookings_2026-04-24.md) |
```

### Step 2 — Create the new dataset registration

Copy `.agents/datasets/intersight_bookings_2026-04-24.md` → `.agents/datasets/<new-stem>.md` and update the eight sections:

- Status: `active`
- Source: new workbook path, sheet, shape, grain
- Column glossary: `<new-stem>_knowledge.md` (repo root)
- Local cache: `cache/<new-stem>.duckdb`
- Sentinel values: (validate against new glossary; may differ per quarter)
- Anonymized columns: (validate against new glossary)
- Memory / dtype hints: (validate for new dataset's cardinality)
- Source attribution string: `Source: <new-workbook>, sheet=<sheet>`

### Step 3 — Update the registry index

Edit `.agents/datasets/README.md`:

```diff
+| `<new-stem>` | active | <grain> | <rows> | 2026-<MM-DD> | [link](./<new-stem>.md) |
```

**Everything else stays untouched:** `AGENTS.md`, `qbr-analysis-workspace/SKILL.md`, `qbr-analysis-workspace/README.md`, `SKILLS_LOOKUP.md`.

---

## Open Follow-Ups (Flagged, Not Pursued)

### 1. Column glossary filename convention

The repo-root `intersight_bookings_2026-04-24_knowledge.md` is **untouched** by this work, by design — it's the L3 column glossary, and dataset-specific is correct.

**Recommendation:** When you generate next quarter's glossary, name it `<workbook-stem>_knowledge.md` (matching the workbook stem) so the registration file's `File:` line stays predictable across quarters.

### 2. qbr-analysis-workspace skill description (frontmatter)

Line 3 of `.agents/skills/qbr-analysis-workspace/SKILL.md` still says "Intersight bookings workbook":

```yaml
description: Use when working in the Appliance QBR analysis repository on analyses, notebooks, scripts, or deliverables derived from the Intersight bookings workbook
```

This is **L2 (project-level)**, not L3, so I left it. If you ever generalize the project beyond Intersight bookings data (e.g., to other Cisco product lines), that line becomes the next decoupling target.

### 3. DuckDB build script defaults

`scripts/build_bookings_duckdb_cache.py` defaults to:

```python
"--source-file", default="data/intersight_bookings_2026-04-24.xlsx"
"--db-path", default="cache/intersight_bookings_2026-04-24.duckdb"
```

These defaults are convenient now but will need updating per quarter — or you could change the script to read from the active dataset's registration file via a small lookup function. Not in scope for this round; flagging only.

---

## Summary Stats

| Metric | Value |
|--------|-------|
| Total files modified | 6 |
| Total files created | 3 |
| Total edits applied | 19 (15 in AGENTS.md + 1 bonus + 3 skill files) |
| L3 leakage sites removed | 17 (13 in AGENTS.md + 4 in skill files) |
| Lines added (net) | +142 (AGENTS.md: +22, datasets/: +120) |
| Grep verification runs | 4 (pre-Phase 3, post-Phase 3, post-Phase 4, final) |

**Bottom line:** `.agents/AGENTS.md` and all supporting skill files are now durable across quarterly workbook changes. The three-layer architecture (L1/L2/L3) is explicit, enforced, and documented. The next-quarter swap is a 3-file, 3-step operation with zero edits to the core behavioral memory.
