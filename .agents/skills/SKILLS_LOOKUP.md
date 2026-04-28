# Skills Lookup

Quick lookup table for the skills available to agents in this environment.
Use this as a routing aid only. It does not replace each skill's `SKILL.md`,
the workspace behavior contract in `.agents/AGENTS.md`, or the column
semantics in the active dataset's registered glossary (linked from
`.agents/datasets/`).

## Recommended Use

- Start here when an agent needs to decide which skill to use.
- Choose the smallest set of skills that fits the task.
- Open the referenced skill only after selecting it.

## Available Skills

| Skill | Brief Description |
|---|---|
| `agentic-multi-agent-design-optimizer` | Designs multi-agent architectures with orchestration flow, tradeoffs, and implementation-ready artifacts. |
| `atomic-tasks` | Breaks a request into atomic tasks and a DAG for orchestrated execution. |
| `audience-specialist` | Improves readability and accessibility for lower-to-medium AI readers without losing precision. |
| `brainstorm-me` | Stress-tests a plan or design by aggressively probing assumptions and unresolved branches. |
| `brainstorming` | Clarifies intent, constraints, and tradeoffs before execution. |
| `customer-survey-analytics` | Analyzes survey responses with statistical and qualitative rigor for product decisions. |
| `customer-survey-designer` | Designs customer surveys with strong sequencing and mixed question types. |
| `dispatching-parallel-agents` | Helps split independent work across parallel agents safely. |
| `engineering-lead` | Converts product or prototype artifacts into MVP technical specs and engineering backlogs. |
| `eval-prd-generator` | Creates eval-driven PRDs for AI products with measurable success criteria. |
| `evidence-specialist` | Validates or revises claims, evidence links, and confidence levels before publication. |
| `excel-chart-dashboard` | Builds charts, KPI scorecards, and dashboard-style Excel outputs. |
| `excel-pivot-analysis` | Produces pivot-style summaries, rollups, and drilldown-ready aggregations from workbook data. |
| `excel-statistical-reporting` | Runs statistical analysis on Excel or CSV data and writes clear interpretations. |
| `excel-workbook-analysis` | Analyzes, explains, cleans, and safely modifies Excel workbooks or CSV files. |
| `excel-workbook-qa-charts` | Answers workbook questions and creates charts directly in workbook outputs. |
| `executing-plans` | Executes an existing implementation plan with review checkpoints. |
| `failure-journal` | Records user-corrected mistakes or repeated failures into the failure journal. |
| `finishing-a-development-branch` | Guides how to wrap up completed development work for merge, PR, or cleanup. |
| `fr-to-figma-mock-loop` | Turns functional requirements into Figma mock prompts and iterative refinement loops. |
| `general-prompt-improvement` | Upgrades vague prompts into clear, task-specific, high-quality prompts. |
| `high-agency-pm` | Applies deep cross-functional PM reasoning across value, competition, and tradeoffs. |
| `integration-testing-strategy` | Designs integration and E2E tests for multi-stage or multi-agent systems. |
| `jira-feature-research-requirements` | Turns a Jira seed or idea into researched, PM-style feature requirements. |
| `narrative-specialist` | Improves article structure, argument flow, and non-generic positioning. |
| `openai-docs` | Uses official OpenAI documentation to answer product and API questions. |
| `orchestrator-agent` | Orchestrates a specialist swarm from an enhanced ask plus task DAG. |
| `pm-meetings` | Processes meeting transcripts, agendas, action items, and meeting-effectiveness workflows. |
| `pm-os` | Routes PM requests to domain-specific PM skills with shared context loading. |
| `pm-planning` | Creates daily plans, weekly priorities, reviews, and OKR-linked planning outputs. |
| `pm-prd` | Generates PRDs and related feature/spec documents with review support. |
| `publisher-specialist` | Prepares final publish-ready output with quality and template enforcement. |
| `qbr-analysis-workspace` | Applies this repo's QBR analysis rules, source hierarchy, and THINK -> DECLARE -> ACT workflow. |
| `receiving-code-review` | Evaluates review feedback critically before implementing changes. |
| `repo-outline-specialist` | Derives repository-backed evolution stories and article outlines from code and history. |
| `requesting-code-review` | Requests a structured code review before merge or completion. |
| `self-evolving-learner` | Reads failure journal patterns and updates skills to prevent repeat mistakes. |
| `skill-creator` | Creates or updates skills with proper structure and validation guidance. |
| `skill-installer` | Installs curated or external skills into the Codex skills directory. |
| `skills-readme-hub` | Central registry skill for discovering, choosing, and maintaining skills. |
| `subagent-driven-development` | Executes implementation plans with independent tasks using subagents. |
| `survey-dag-orchestrator` | Orchestrates survey and interview design work as a DAG of subtasks. |
| `systematic-debugging` | Enforces a disciplined debugging workflow before proposing fixes. |
| `test-driven-development` | Applies strict red-green-refactor before writing implementation code. |
| `ui-spec-figma-superloop` | Produces structured UI specifications and iterative Figma refinement loops. |
| `using-git-worktrees` | Creates isolated git worktrees for safer implementation sessions. |
| `using-superpowers` | Enforces skill-first operating discipline at the start of each task. |
| `ux-research-pm-bridge` | Connects PM requirements with UX research plans and synthesis. |
| `verification-before-completion` | Requires fresh verification evidence before any completion claim. |
| `visual-specialist` | Improves diagrams and charts so visuals support specific claims clearly. |
| `wireframer-architect-specialist` | Converts product intent into buildable app architecture and contracts. |
| `wireframer-artifact-auditor` | Audits wireframer outputs for completeness, consistency, and intent alignment. |
| `wireframer-builder-brief-specialist` | Compresses full architecture into a compact builder brief. |
| `wireframer-code-builder` | Implements app code in dependency-safe batches with validation between batches. |
| `wireframer-design-specialist` | Turns requirements into concrete UI design direction and interaction specs. |
| `wireframer-intent-normalizer` | Normalizes raw app ideas and multimodal seeds into structured intent artifacts. |
| `wireframer-master-orchestrator` | Runs the full wireframer specialist swarm for app-building workflows. |
| `wireframer-prd-specialist` | Produces app-build PRDs with workflows, scope, states, and acceptance criteria. |
| `wireframer-ux-flow-specialist` | Generates Mermaid UX flow and screen-transition diagrams from architecture plans. |
| `wireframer-validator` | Verifies app builds against compile, runtime, interaction, and plan expectations. |
| `writing-plans` | Writes a structured implementation plan before touching code. |
| `writing-skills` | Creates or revises skills using a TDD-style documentation discipline. |

## Notes

- This list is a practical lookup for this workspace, not the global source of
  truth for all installed skills.
- If a skill is created, renamed, or removed, update this file in the same
  turn if the change affects workspace users.
