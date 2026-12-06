# Contributing to Python Chess Engine

Thank you for your interest in contributing! Please follow these guidelines to keep the codebase clean, modular, and well-tested.

## Development Setup

1. Clone the repository and create a virtual environment:
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .\.venv\Scripts\Activate.ps1
   # Linux/macOS:
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. Run the automated test suite before and after making changes:
   ```bash
   pytest
   ```

## Engineering Standards

- **Separation of Concerns:** Keep chess rules (`core/`), AI search (`search/`), position evaluation (`evaluation/`), game orchestration (`controller/`), and UI (`gui/`) strictly decoupled.
- **No External Engine Delegation:** All move selection, search, and evaluation logic must remain custom-implemented within this repository.
- **Type Hints & Docstrings:** Add type annotations and concise docstrings for all public classes and methods.
- **Testing:** Add unit or integration tests in `tests/` for any new feature or bug fix. Ensure all 76+ tests pass before opening a pull request.
