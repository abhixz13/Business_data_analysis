# .agents

Repo-local workspace for Codex agent artifacts in this QBR analysis project.
The main knowledge file for all agents in this repo is `.agents/AGENTS.md`.

## Purpose

- Keep project-specific agent context versioned with the repo.
- Store reusable local skills that encode this workspace's rules.
- Separate agent planning material from business outputs in `outputs/`.

## Structure

- `AGENTS.md` — canonical knowledge file for all agents in this repo.
- `skills/` — repo-local skills, one directory per skill.
- `plans/` — dated implementation or analysis plans.
- `notes/` — short working notes and run logs.

## Important

Codex natively discovers personal skills from `~/.agents/skills/` at startup.
This repo-local `.agents/skills/` tree is for project versioning and reuse. If
you want these skills auto-discovered globally, symlink or copy them into
`~/.agents/skills/`.

Do not store raw row exports, cache files, or deliverables here.
