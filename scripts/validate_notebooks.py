#!/usr/bin/env python3
"""Validate Al ver Kaggle/Colab notebook structure and Python cells."""
import ast
import json
from pathlib import Path

NOTEBOOKS = (
    Path("notebooks/kaggle_silo_worker.ipynb"),
    Path("notebooks/colab_silo_research.ipynb"),
)

for path in NOTEBOOKS:
    notebook = json.loads(path.read_text(encoding="utf-8"))
    if notebook.get("nbformat") != 4 or not isinstance(notebook.get("cells"), list):
        raise SystemExit(str(path) + ": invalid notebook format")
    all_source = "\\n".join(
        "".join(cell.get("source", [])) if isinstance(cell.get("source", []), list) else cell.get("source", "")
        for cell in notebook["cells"]
    )
    if path.name == "kaggle_silo_worker.ipynb" and "Kaggle execution temporarily disabled" in all_source:
        if any(cell.get("cell_type") == "code" for cell in notebook["cells"]):
            raise SystemExit(str(path) + ": disabled Kaggle notebook must not contain executable cells")
        print(str(path) + ": disabled as requested; no executable cells")
        continue
    code_cells = [cell for cell in notebook["cells"] if cell.get("cell_type") == "code"]
    if len(code_cells) < 4:
        raise SystemExit(str(path) + ": missing runtime cells")
    for index, cell in enumerate(code_cells):
        source = cell.get("source", "")
        source = "".join(source) if isinstance(source, list) else source
        python_lines = []
        for line in source.splitlines():
            stripped = line.lstrip()
            if stripped.startswith("!") or stripped.startswith("%"):
                python_lines.append("# notebook shell/magic command omitted from Python syntax check")
            else:
                python_lines.append(line)
        try:
            ast.parse("\n".join(python_lines), filename=str(path) + ":cell-" + str(index))
        except SyntaxError as exc:
            raise SystemExit(str(path) + ":cell-" + str(index) + ": " + str(exc)) from exc
    all_source = "\n".join(
        "".join(cell.get("source", [])) if isinstance(cell.get("source", []), list) else cell.get("source", "")
        for cell in notebook["cells"]
    )
    if "alver_results.zip" not in all_source or "paper_portfolio.json" not in all_source:
        raise SystemExit(str(path) + ": missing downloadable paper portfolio artifact workflow")
    print(str(path) + ": " + str(len(code_cells)) + " code cells validated")
