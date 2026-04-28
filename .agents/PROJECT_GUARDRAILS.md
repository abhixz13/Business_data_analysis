# Project Guardrails - Autonomous QBR Analysis System

**All Cursor Agents working in this project must follow these principles.**

## Core Principles

1. **DO NOT prioritize quick fixes** that overfit the system to a specific dataset
   - Avoid hardcoding dataset-specific column names, values, or business logic
   - Resist the urge to make things "work fast" at the cost of generality

2. **ALWAYS PRIORITIZE long-term architecture integrity** over demo success
   - The system must work for any dataset with minimal changes
   - Architecture correctness > immediate working prototype

3. **ALWAYS PRIORITIZE long-term correctness** over optimizing for immediate validation
   - Don't compromise extensibility to show quick results
   - Validate that solutions scale, not just that they work once

4. **PRIORITIZE LLM-based understanding via knowledge files** over hardcoded logic
   - Intelligence belongs in LLM reasoning, not in Python/regex parsers
   - Knowledge files define schema, mappings, and business rules
   - Code should read and interpret knowledge files, not replace them

5. **Build extensible systems**, not dataset-specific tools
   - New dataset = new knowledge file, zero code changes
   - Generalize patterns, don't special-case logic

## Architecture Commitment

### What the Original Plan Says:
> "LLM intelligence is used throughout for query understanding and insight generation; no regex or deterministic NL parsing."

### What This Means:
- **Cursor Agents (with LLM)** do all intelligence:
  - Query understanding and SQL generation
  - Insight generation with citations
  - Output formatting decisions
  
- **Python helpers** are thin executors only:
  - Execute SQL (DuckDB)
  - Save/load JSON artifacts
  - Format tables (no business logic)

### Forbidden Patterns:
- ❌ Hardcoding column names in Python code
- ❌ Regex parsing of natural language queries
- ❌ Dataset-specific value detection ("pApp", "Americas", "Q3 FY26")
- ❌ Business logic in Python scripts (segment detection, insight templates)

### Correct Patterns:
- ✅ Knowledge file declares column mappings
- ✅ LLM reads knowledge file and understands schema
- ✅ Python scripts execute pre-generated SQL from LLM
- ✅ LLM generates insights using templates from knowledge file

## Deviation Protocol

**If you think you need to deviate from these principles:**

1. **STOP immediately**
2. **State clearly** what you're about to do and why
3. **Explain** which principle it violates
4. **Propose alternatives** that stay within guardrails
5. **Get explicit approval** before proceeding

**Never assume a "small deviation" is acceptable. Always ask.**

## Verification Questions

Before committing code, ask yourself:

1. Does this work for a completely different dataset without code changes?
2. Am I using LLM reasoning or reimplementing it with deterministic code?
3. Is intelligence in knowledge files or hardcoded in Python?
4. Would this pattern hold up in a production multi-dataset environment?

If any answer is "no" → stop and get approval.

---

**Date Created**: 2026-04-27  
**Last Updated**: 2026-04-27  
**Status**: Active and binding for all agent work in this repository
