#!/usr/bin/env python3
"""
Set the active dataset by toggling the 'active' flag in knowledge files.

Usage:
    python3 scripts/set_active_dataset.py <dataset_name>
    
Example:
    python3 scripts/set_active_dataset.py intersight_bookings_2026-04-27
"""

import sys
import re
from pathlib import Path

def set_active_dataset(dataset_name: str):
    """Set the specified dataset as active and deactivate all others."""
    
    # Normalize dataset name (remove .xlsx or _knowledge.md if present)
    dataset_name = dataset_name.replace('.xlsx', '').replace('_knowledge.md', '')
    if dataset_name.startswith('data/'):
        dataset_name = Path(dataset_name).stem
    
    datasets_dir = Path('.agents/datasets')
    
    if not datasets_dir.exists():
        print(f"❌ Error: Datasets directory not found: {datasets_dir}")
        sys.exit(1)
    
    # Find all knowledge files
    knowledge_files = list(datasets_dir.glob('*_knowledge.md'))
    
    if not knowledge_files:
        print(f"❌ Error: No knowledge files found in {datasets_dir}")
        sys.exit(1)
    
    target_file = datasets_dir / f"{dataset_name}_knowledge.md"
    
    if not target_file.exists():
        print(f"❌ Error: Dataset not found: {target_file}")
        print(f"\nAvailable datasets:")
        for kf in sorted(knowledge_files):
            stem = kf.stem.replace('_knowledge', '')
            print(f"  - {stem}")
        sys.exit(1)
    
    print(f"Setting active dataset: {dataset_name}")
    print(f"{'='*70}\n")
    
    # Update all knowledge files
    changes_made = []
    
    for kf in knowledge_files:
        content = kf.read_text()
        original_content = content
        
        if kf == target_file:
            # Set this one to active
            if 'active: false' in content:
                content = re.sub(r'active:\s*false', 'active: true', content)
                changes_made.append(f"✅ Activated: {kf.name}")
            elif 'active: true' in content:
                changes_made.append(f"ℹ️  Already active: {kf.name}")
            else:
                print(f"⚠️  Warning: No 'active' flag found in {kf.name}")
        else:
            # Set all others to inactive
            if 'active: true' in content:
                content = re.sub(r'active:\s*true', 'active: false', content)
                changes_made.append(f"📦 Deactivated: {kf.name}")
        
        # Write back if changed
        if content != original_content:
            kf.write_text(content)
    
    # Print summary
    for change in changes_made:
        print(change)
    
    print(f"\n{'='*70}")
    print(f"✅ Active dataset: {dataset_name}")
    print(f"{'='*70}")
    
    # Show cache info
    content = target_file.read_text()
    if 'duckdb:' in content:
        for line in content.split('\n'):
            if 'duckdb:' in line:
                cache_path = line.split('duckdb:')[1].strip()
                cache_file = Path(cache_path)
                if cache_file.exists():
                    size_mb = cache_file.stat().st_size / 1024 / 1024
                    print(f"Cache file: {cache_path} ({size_mb:.1f} MB)")
                else:
                    print(f"⚠️  Cache file not found: {cache_path}")
                    print(f"Run: python3 scripts/build_duckdb_cache.py data/{dataset_name}.xlsx")
                break
    
    print(f"\nReady to run queries:")
    print(f'  python3 scripts/qbr_runner.py "Show me bookings by geography for Q3 FY26"')

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 scripts/set_active_dataset.py <dataset_name>")
        print("\nExample:")
        print("  python3 scripts/set_active_dataset.py intersight_bookings_2026-04-27")
        print("\nOr with full path:")
        print("  python3 scripts/set_active_dataset.py data/intersight_bookings_2026-04-27.xlsx")
        sys.exit(1)
    
    set_active_dataset(sys.argv[1])
