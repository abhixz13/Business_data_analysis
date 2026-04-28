# QBR Analyzer - Quick Start Guide

**Universal Analytics Pipeline**: Natural Language → Insights + Data + Charts

---

## 🚀 Getting Started (5 Minutes)

### 1. Open Notebook
```bash
cd /Users/abhijeetsinghx2/Documents/Appliance\ QBR/QBR_analysis
source .venv/bin/activate
jupyter notebook notebooks/qbr_analyzer.ipynb
```

### 2. Run Setup Cell (Cell 1)
- Click on Cell 1
- Press `Shift + Enter`
- Wait for "✅ QBR Analyzer loaded successfully"

### 3. Confirm Dataset (Cell 2)
- Default dataset: `intersight_bookings_2026-04-24`
- If correct, press `Shift + Enter`
- If wrong, edit dataset name and run

### 4. Ask Your Question (Cell 3)
```python
query = """
Show me pApp bookings by geography for Q3 FY26
"""

run_analysis(query)
```
- Edit the query text
- Press `Shift + Enter`
- Output appears below in 3 sections

---

## 📊 Output Structure (Always the Same)

Every query produces:

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 KEY INSIGHTS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• 3-4 auto-generated bullet points
• Specific numbers and findings
• Icons for quick scanning

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📋 DATA TABLE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
[Interactive sortable table]
- Click columns to sort
- Use search box to filter
- Pagination if many rows

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📈 CHART (if requested)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
[Interactive plotly chart]
- Hover for exact values
- Zoom and pan
- Download as PNG
```

---

## 💬 Example Queries

### Basic Questions
```python
"Show me pApp bookings for Q3 FY26"
"What are total bookings by geography?"
"Count unique customers in EMEA"
```

### Comparisons
```python
"Compare Q3 FY26 vs Q3 FY25 bookings"
"Show YoY growth by segment"
"Which geography grew the most?"
```

### Drill-Downs
```python
"Top customers in EMEA Enterprise segment"
"Which partners drove Americas growth?"
"Show customer concentration in APJ"
```

### With Charts
```python
"Show quarterly trends with a line chart"
"Bookings by geography with a bar chart"
"Geography vs segment heatmap"
```

---

## 🤔 What If System Doesn't Understand?

If you use a term the system doesn't recognize, it will ask:

```
❓ I don't recognize 'territory'. Did you mean:
  1. geography (LEVEL_1_NAME)
  2. segment (SCMS_NAME)
  3. country (COUNTRY)
  4. Something else

Select 1-3 or describe:
```

**What to do**:
1. Type the number of your choice
2. Or describe what you meant
3. System learns and remembers for this session
4. Next query with "territory" works automatically

---

## 🔄 Running Multiple Queries

**Option 1: Same Cell (Replace)**
```python
# Edit query and re-run
query = "New question here"
run_analysis(query)
```

**Option 2: New Cell (Keep History)**
```python
# Insert new cell below (press B)
query = "Another question"
run_analysis(query)
```

**Both work the same way. Choose based on if you want to keep old results.**

---

## 💾 Saving Your Work

### Save Current Notebook
- `Cmd + S` (Mac) or `Ctrl + S` (Windows)
- Saves all queries and results

### Save as Specialized Notebook
```
File → Save As → "intersight_q3_fy26_qbr.ipynb"
```

**Use Case**: You run 5 queries for Q3 QBR. Save as specialized notebook. Next quarter, open it, change Q3 to Q4 in queries, re-run. Done.

---

## 🔀 Switching Datasets

When you get a new dataset:

**In Cell 2**:
```python
use_dataset("sales_pipeline_2026_04")
```

System will:
- Load new knowledge file
- Validate structure
- Connect to DuckDB
- Display dataset summary
- All future queries use new dataset

---

## 📝 Common Terms You Can Use

### Metrics (What to Measure)
- bookings, revenue, sales, amount
- deals, count, volume
- customers, accounts

### Dimensions (How to Group)
- geography, region, geo, territory
- segment, customer type, market
- quarter, period, Q3, fiscal quarter
- customer, account, client
- partner, reseller, channel

### Time Comparisons
- YoY (year over year)
- QoQ (quarter over quarter)
- vs, versus, compared to
- trend, progression, over time

### Charts
- "with a chart"
- "show me a graph"
- "line chart"
- "bar chart"
- "heatmap"

---

## ⚠️ Troubleshooting

### "No output appears"
- Check if Cell 1 (setup) was run
- Restart kernel: `Kernel → Restart & Run All`

### "Column not found"
- Term not in knowledge file
- System will ask clarifying question
- Answer and retry

### "Query returns no data"
- Check filters match data exactly
- Example: "pApp" not "papp" (case-sensitive)
- Try without filters first

### "Chart not showing"
- Charts only appear if explicitly requested
- Add "with a chart" to your query

---

## 📚 Where to Learn More

**For Users**:
- This guide (QUICK_START_GUIDE.md) ← You are here
- Knowledge file template (KNOWLEDGE_FILE_TEMPLATE.md)
- Full implementation spec (IMPLEMENTATION_SPEC.md)

**For Developers**:
- Implementation spec (IMPLEMENTATION_SPEC.md)
- Module documentation in `src/qbr_analyzer/`
- Test suite in `tests/`

---

## 🎯 Best Practices

### 1. Start Simple
```python
# Good first query
"Show me pApp bookings for Q3 FY26"

# Then add complexity
"Show me pApp bookings by geography for Q3 FY26 with YoY comparison"
```

### 2. Be Specific About Time
```python
# Vague
"Show me bookings"

# Specific
"Show me bookings for Q3 FY26"
```

### 3. Request Charts When Needed
```python
# Text only (default)
"Compare Q3 vs Q4 bookings"

# With chart (when visual helps)
"Compare Q3 vs Q4 bookings with a line chart"
```

### 4. Save Often
- Save after completing a good analysis
- Save before switching datasets
- Name files descriptively

---

## 🆘 Getting Help

1. **Check error message**: System provides specific guidance
2. **Try validation**: `python scripts/validate_knowledge.py`
3. **Review examples**: Look at example queries in this guide
4. **Check logs**: `.session/` folder has debug info

---

## ⏱️ Performance Expectations

| Operation | Expected Time |
|-----------|---------------|
| Load notebook | < 2 seconds |
| Run setup cell | < 1 second |
| Switch dataset | < 1 second |
| Simple query | 2-3 seconds |
| Complex query (YoY, multiple dimensions) | 3-5 seconds |

If slower, check:
- DuckDB file size (large files take longer)
- Network connection (if on remote storage)
- Available memory

---

## 🎓 Learning Path

### Day 1: Basic Queries
- [ ] Open notebook and run setup
- [ ] Try 3 simple queries
- [ ] Experiment with different dimensions

### Day 2: Comparisons
- [ ] Try YoY queries
- [ ] Compare different segments
- [ ] Add charts to queries

### Day 3: Drill-Downs
- [ ] Find top customers
- [ ] Analyze partner contributions
- [ ] Create specialized notebook

### Day 4: New Dataset
- [ ] Create knowledge file for new dataset
- [ ] Validate and fix errors
- [ ] Query new dataset

---

**Ready to start? Open `notebooks/qbr_analyzer.ipynb` and run your first query!**
