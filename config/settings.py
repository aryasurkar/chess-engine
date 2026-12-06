"""Application configuration, difficulty presets, and UI constants."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from chess_engine.search.config import SearchConfig


class Difficulty(str, Enum):
    """Engine difficulty levels."""

    BEGINNER = "Beginner"
    EASY = "Easy"
    MEDIUM = "Medium"
    HARD = "Hard"
    EXPERT = "Expert"


@dataclass(frozen=True)
class DifficultyPreset:
    """Search parameters associated with a difficulty level."""

    label: str
    search_config: SearchConfig
    use_opening_book: bool = True


DIFFICULTY_PRESETS: dict[Difficulty, DifficultyPreset] = {
    Difficulty.BEGINNER: DifficultyPreset(
        label="Beginner (Depth 1)",
        search_config=SearchConfig(
            depth=1,
            time_limit_seconds=0.3,
            use_quiescence=False,
            use_pvs=False,
        ),
        use_opening_book=False,
    ),
    Difficulty.EASY: DifficultyPreset(
        label="Easy (Depth 2)",
        search_config=SearchConfig(depth=2, time_limit_seconds=0.8),
        use_opening_book=False,
    ),
    Difficulty.MEDIUM: DifficultyPreset(
        label="Medium (Depth 3)",
        search_config=SearchConfig(depth=3, time_limit_seconds=2.0),
        use_opening_book=True,
    ),
    Difficulty.HARD: DifficultyPreset(
        label="Hard (Depth 4)",
        search_config=SearchConfig(depth=4, time_limit_seconds=4.0),
        use_opening_book=True,
    ),
    Difficulty.EXPERT: DifficultyPreset(
        label="Expert (Max Depth / 6s)",
        search_config=SearchConfig(depth=8, time_limit_seconds=6.0),
        use_opening_book=True,
    ),
}

WINDOW_WIDTH: int = 1040
WINDOW_HEIGHT: int = 720
BOARD_SIZE: int = 640
BOARD_OFFSET_X: int = 24
BOARD_OFFSET_Y: int = 40
SQUARE_SIZE: int = BOARD_SIZE // 8
SIDEBAR_X: int = BOARD_OFFSET_X + BOARD_SIZE + 24
SIDEBAR_WIDTH: int = WINDOW_WIDTH - SIDEBAR_X - 24
FPS: int = 60
