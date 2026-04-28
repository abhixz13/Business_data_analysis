# Datasets Registry

This directory holds dataset knowledge files for QBR analyses. Each dataset has a `*_knowledge.md` file containing:
- **YAML frontmatter**: Dataset metadata, source paths, active status
- **Dataset adapter**: Schema mappings, metrics, insight patterns, business rules
- **Validation rules**: Expected row counts, reconciliation queries
- **Query templates**: Common SQL patterns

## Active Dataset Selection

The system automatically uses the dataset marked with `active: true` in its YAML frontmatter.

To switch datasets:
1. Set `active: false` in the current knowledge file
2. Set `active: true` in the target knowledge file

The `qbr_runner.py` script auto-detects the active dataset.

## Registered Datasets

| Dataset | Status | Rows | Date | Knowledge File |
| ------- | ------ | ---- | ---- | -------------- |
| `intersight_bookings_2026-04-27` | **active** | 458,241 | 2026-04-27 | [intersight_bookings_2026-04-27_knowledge.md](./intersight_bookings_2026-04-27_knowledge.md) |
| `intersight_bookings_2026-04-24` | archived | 455,994 | 2026-04-24 | [intersight_bookings_2026-04-24_knowledge.md](./intersight_bookings_2026-04-24_knowledge.md) |

## Adding a New Dataset

1. **Prepare source data**: Place Excel file in `data/`
2. **Build DuckDB cache**: `python3 scripts/build_duckdb_cache.py data/your_file.xlsx`
3. **Create knowledge file**: Copy an existing `*_knowledge.md` and update:
   - YAML frontmatter (dataset name, source paths, `active: true`)
   - Dataset adapter (if schema changed)
4. **Deactivate old dataset**: Set `active: false` in previous knowledge file
5. **Test**: Run `python3 scripts/qbr_runner.py "test query"`
