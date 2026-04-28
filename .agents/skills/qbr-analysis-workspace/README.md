# qbr-analysis-workspace

Repo-local skill for analysts and Codex agents working in this directory.

## Contents

- `SKILL.md` — trigger and operating rules
- `.agents/AGENTS.md` — canonical workspace knowledge for all agents
  (Layer 1 + Layer 2)
- `.agents/datasets/<workbook-stem>.md` — canonical Layer 3 facts for the
  active dataset; the column glossary is linked from there

## Notes

This skill is versioned with the repo. For Codex native auto-discovery, place a
copy or symlink of this skill under `~/.agents/skills/`.
