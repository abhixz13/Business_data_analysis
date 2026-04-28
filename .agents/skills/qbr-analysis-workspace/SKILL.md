---
name: qbr-analysis-workspace
description: Use when working in the Appliance QBR analysis repository on analyses, notebooks, scripts, or deliverables derived from the Intersight bookings workbook
---

# QBR Analysis Workspace

## Overview

This skill applies the non-negotiable operating rules for the Appliance QBR
analysis repo. Treat `.agents/AGENTS.md` as the shared agent knowledge file
for workspace behavior (Layer 1 + Layer 2). Treat the active dataset's
registered column glossary (linked from `.agents/datasets/`) as the shared
workbook knowledge file for field semantics (Layer 3).

## Use This Skill To

- Restate the business question before reading data
- Identify the answer grain before aggregating
- Pull column meanings from the canonical glossary, not memory
- Follow the required THINK -> DECLARE -> ACT loop
- Keep source workbooks read-only and put outputs in `outputs/`

## Required Sources

- `.agents/AGENTS.md` (Layer 1 + Layer 2)
- The active dataset's registration file in `.agents/datasets/` (Layer 3)
- The active dataset's registered column glossary (linked from its
  registration file)
- Source workbook named in the active quarter

Read those before producing analysis code or business numbers. Do not create
duplicate summaries of those files unless the user explicitly asks for a new,
durable artifact.

## Working Rules

1. Never load the whole workbook by default. Start with projected columns.
2. Prefer fiscal fields over calendar fields for QBR reporting.
3. Treat documented sentinel values as missing, never as zero.
4. Do not expose hashed rep identifiers in deliverables.
5. Stop when a validation check fails and report the failure explicitly.

## Standard Output

Before execution, write a compact contract with:

- Question
- Grain of answer
- Inputs
- Transformations
- Sentinel handling
- Date handling
- Output shape
- Validation checks

Write that contract directly in the response, notebook, or script header using
the format defined in `.agents/AGENTS.md`.
