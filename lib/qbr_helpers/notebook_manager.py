"""Jupyter notebook management utilities for autonomous QBR agent system.

Handles programmatic notebook manipulation using nbformat.
Agents may use these or write their own Python.
"""

from pathlib import Path
from typing import Any, Dict, List, Optional

import nbformat
from nbformat.v4 import new_code_cell, new_markdown_cell


def load_notebook(path: str | Path) -> nbformat.NotebookNode:
    """Load Jupyter notebook from file.
    
    Args:
        path: Path to .ipynb file
        
    Returns:
        Notebook object
    """
    return nbformat.read(str(path), as_version=4)


def save_notebook(nb: nbformat.NotebookNode, path: str | Path) -> None:
    """Save Jupyter notebook to file.
    
    Args:
        nb: Notebook object
        path: Path to .ipynb file
    """
    nbformat.write(nb, str(path))


def add_markdown_cell(
    nb: nbformat.NotebookNode, 
    content: str, 
    *, 
    tags: Optional[List[str]] = None
) -> int:
    """Append markdown cell to notebook.
    
    Args:
        nb: Notebook object (mutated in place)
        content: Markdown content
        tags: Optional list of cell tags
        
    Returns:
        Index of newly added cell
    """
    cell = new_markdown_cell(content)
    if tags:
        cell.metadata['tags'] = tags
    nb.cells.append(cell)
    return len(nb.cells) - 1


def add_code_cell(
    nb: nbformat.NotebookNode,
    code: str,
    *,
    tags: Optional[List[str]] = None,
    metadata: Optional[Dict[str, Any]] = None
) -> int:
    """Append code cell to notebook.
    
    Args:
        nb: Notebook object (mutated in place)
        code: Python code content
        tags: Optional list of cell tags
        metadata: Optional additional metadata dict
        
    Returns:
        Index of newly added cell
    """
    cell = new_code_cell(code)
    
    if tags:
        cell.metadata['tags'] = tags
    
    if metadata:
        cell.metadata.update(metadata)
    
    nb.cells.append(cell)
    return len(nb.cells) - 1


def execute_notebook_cell(
    nb_path: str | Path,
    cell_index: int,
    *,
    timeout: int = 60,
    kernel_name: str = "python3"
) -> None:
    """Execute a specific notebook cell in place.
    
    Args:
        nb_path: Path to .ipynb file
        cell_index: Index of cell to execute
        timeout: Execution timeout in seconds (default 60)
        kernel_name: Kernel to use (default 'python3')
        
    Note:
        Requires nbconvert: pip install nbconvert
    """
    from nbconvert.preprocessors import ExecutePreprocessor
    
    nb = load_notebook(nb_path)
    
    ep = ExecutePreprocessor(timeout=timeout, kernel_name=kernel_name)
    
    # Execute only the specified cell
    ep.preprocess_cell(nb.cells[cell_index], {}, cell_index)
    
    save_notebook(nb, nb_path)


def create_empty_notebook(
    path: str | Path,
    *,
    title: Optional[str] = None,
    setup_code: Optional[str] = None
) -> nbformat.NotebookNode:
    """Create a new empty notebook with optional title and setup cell.
    
    Args:
        path: Path to save .ipynb file
        title: Optional markdown title for first cell
        setup_code: Optional Python setup code for second cell
        
    Returns:
        Created notebook object
    """
    nb = nbformat.v4.new_notebook()
    
    if title:
        add_markdown_cell(nb, f"# {title}")
    
    if setup_code:
        add_code_cell(nb, setup_code, tags=['setup'])
    
    save_notebook(nb, path)
    return nb


def find_cells_by_tag(nb: nbformat.NotebookNode, tag: str) -> List[int]:
    """Find all cell indices with a specific tag.
    
    Args:
        nb: Notebook object
        tag: Tag to search for
        
    Returns:
        List of cell indices that have the specified tag
    """
    indices = []
    for i, cell in enumerate(nb.cells):
        tags = cell.metadata.get('tags', [])
        if tag in tags:
            indices.append(i)
    return indices
