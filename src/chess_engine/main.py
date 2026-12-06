"""Application entry point for launching the Pygame chess GUI."""

from __future__ import annotations

from chess_engine.gui.app import ChessApp


def main() -> None:
    """Launch the Python Chess Engine desktop application."""
    app = ChessApp()
    app.run()


if __name__ == "__main__":
    main()
