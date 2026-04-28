#!/usr/bin/env python3
"""
End-to-end integration test for QBR Analyzer
Tests the complete pipeline from query to output
"""

import sys
sys.path.append('src')

from qbr_analyzer import *

def test_end_to_end():
    """Test complete pipeline with real query"""
    
    print("=" * 60)
    print("QBR ANALYZER - END-TO-END INTEGRATION TEST")
    print("=" * 60)
    
    # Step 1: Load dataset
    print("\n1️⃣ Loading dataset...")
    config = load_active_dataset()
    print(f"   ✅ Loaded: {config.dataset_name}")
    print(f"   📊 Columns: {len(config.columns)}")
    print(f"   📋 Aliases: {len(config.aliases)}")
    print(f"   🔑 Metrics: {len(config.metrics)}")
    
    # Step 2: Create session
    print("\n2️⃣ Initializing session...")
    session = SessionMemory.create_new()
    print(f"   ✅ Session: {session.session_id}")
    
    # Step 3: Parse query
    print("\n3️⃣ Parsing query...")
    query = "Show me pApp bookings by geography for Q3 FY26 with YoY comparison"
    print(f'   📝 Query: "{query}"')
    intent = parse_query(query, config, session)
    print(f"   ✅ Parsed intent:")
    print(f"      Dimensions: {intent.dimensions}")
    print(f"      Metrics: {intent.metrics}")
    print(f"      Filters: {intent.filters}")
    print(f"      Time comparison: {intent.time_comparison}")
    print(f"      Chart requested: {intent.chart_requested}")
    
    # Step 4: Execute query
    print("\n4️⃣ Executing DuckDB query...")
    df = execute_query(intent, config)
    print(f"   ✅ Result shape: {df.shape}")
    print(f"      Columns: {list(df.columns)}")
    
    # Step 5: Calculate YoY
    print("\n5️⃣ Calculating YoY metrics...")
    df = calculate_yoy(df, config)
    df = calculate_derived_metrics(df, config)
    print(f"   ✅ YoY columns added")
    print(f"      Final columns: {list(df.columns)}")
    
    # Step 6: Generate insights
    print("\n6️⃣ Generating insights...")
    insights = generate_insights(df, config, intent)
    print(f"   ✅ Generated {len(insights)} insights:")
    for i, insight in enumerate(insights, 1):
        print(f"      {i}. {insight}")
    
    # Step 7: Format output
    print("\n7️⃣ Formatting output...")
    table_html = format_table(df, config)
    print(f"   ✅ Table HTML: {len(table_html)} bytes")
    
    chart = generate_chart(df, intent, config) if intent.chart_requested else None
    if chart:
        print(f"   ✅ Chart: {chart.__class__.__name__}")
    else:
        print(f"   ℹ️  No chart (not requested)")
    
    # Step 8: Verify results
    print("\n8️⃣ Verifying results...")
    assert len(insights) >= 3, "Should have at least 3 insights"
    assert len(insights) <= 4, "Should have at most 4 insights"
    assert 'LEVEL_1_NAME' in df.columns, "Should have geography dimension"
    assert any('yoy' in col.lower() for col in df.columns), "Should have YoY columns"
    assert len(table_html) > 100, "Table HTML should be substantial"
    print("   ✅ All assertions passed")
    
    # Step 9: Test save/load session
    print("\n9️⃣ Testing session persistence...")
    session.learn_mapping("revenue", "ACTUAL_BOOKINGS")
    save_session(session)
    loaded = load_session(session.session_id)
    assert loaded.get_mapping("revenue") == "ACTUAL_BOOKINGS", "Session should persist"
    print(f"   ✅ Session saved and loaded successfully")
    
    print("\n" + "=" * 60)
    print("✅ END-TO-END TEST PASSED")
    print("=" * 60)
    print("\nSystem is ready for production use!")
    print("Next step: Open notebooks/qbr_analyzer.ipynb in Jupyter")

if __name__ == "__main__":
    try:
        test_end_to_end()
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
