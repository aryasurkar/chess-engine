"""Procedural vector chess piece renderer with surface caching."""

from __future__ import annotations

import chess
import pygame


class PieceRenderer:
    """Draws crisp vector-style chess pieces onto cached ``pygame.Surface`` objects."""

    def __init__(self, square_size: int) -> None:
        self._size = square_size
        self._cache: dict[tuple[chess.PieceType, chess.Color], pygame.Surface] = {}

    def get_surface(
        self, piece_type: chess.PieceType, color: chess.Color
    ) -> pygame.Surface:
        """Return a cached transparent surface for the requested piece."""
        key = (piece_type, color)
        if key not in self._cache:
            self._cache[key] = self._render_piece(piece_type, color)
        return self._cache[key]

    def _render_piece(
        self, piece_type: chess.PieceType, color: chess.Color
    ) -> pygame.Surface:
        s = self._size
        surf = pygame.Surface((s, s), pygame.SRCALPHA)
        fill = (248, 248, 244) if color == chess.WHITE else (34, 37, 43)
        stroke = (32, 35, 40) if color == chess.WHITE else (220, 224, 232)
        detail = (60, 64, 72) if color == chess.WHITE else (175, 182, 195)
        w = max(2, s // 32)

        def pt(nx: float, ny: float) -> tuple[int, int]:
            return round(nx * s), round(ny * s)

        def draw_poly(points: list[tuple[float, float]]) -> None:
            pts = [pt(x, y) for x, y in points]
            pygame.draw.polygon(surf, fill, pts)
            pygame.draw.polygon(surf, stroke, pts, w)

        if piece_type == chess.PAWN:
            draw_poly([(0.28, 0.84), (0.72, 0.84), (0.64, 0.72), (0.36, 0.72)])
            draw_poly([(0.39, 0.72), (0.61, 0.72), (0.55, 0.44), (0.45, 0.44)])
            pygame.draw.circle(surf, fill, pt(0.50, 0.34), round(0.13 * s))
            pygame.draw.circle(surf, stroke, pt(0.50, 0.34), round(0.13 * s), w)

        elif piece_type == chess.ROOK:
            draw_poly([(0.24, 0.84), (0.76, 0.84), (0.68, 0.72), (0.32, 0.72)])
            draw_poly([(0.34, 0.72), (0.66, 0.72), (0.63, 0.36), (0.37, 0.36)])
            draw_poly([
                (0.28, 0.36), (0.28, 0.20), (0.37, 0.20), (0.37, 0.27),
                (0.45, 0.27), (0.45, 0.20), (0.55, 0.20), (0.55, 0.27),
                (0.63, 0.27), (0.63, 0.20), (0.72, 0.20), (0.72, 0.36),
            ])

        elif piece_type == chess.KNIGHT:
            draw_poly([(0.24, 0.84), (0.76, 0.84), (0.68, 0.72), (0.32, 0.72)])
            draw_poly([
                (0.34, 0.72), (0.66, 0.72), (0.68, 0.48), (0.60, 0.26),
                (0.46, 0.18), (0.42, 0.24), (0.26, 0.38), (0.30, 0.48),
                (0.46, 0.44), (0.38, 0.58),
            ])
            pygame.draw.circle(surf, detail, pt(0.42, 0.32), max(2, round(0.03 * s)))

        elif piece_type == chess.BISHOP:
            draw_poly([(0.25, 0.84), (0.75, 0.84), (0.66, 0.72), (0.34, 0.72)])
            draw_poly([
                (0.36, 0.72), (0.64, 0.72), (0.62, 0.48), (0.50, 0.26), (0.38, 0.48)
            ])
            pygame.draw.circle(surf, fill, pt(0.50, 0.21), round(0.06 * s))
            pygame.draw.circle(surf, stroke, pt(0.50, 0.21), round(0.06 * s), w)
            pygame.draw.line(surf, detail, pt(0.44, 0.50), pt(0.56, 0.40), w)

        elif piece_type == chess.QUEEN:
            draw_poly([(0.24, 0.84), (0.76, 0.84), (0.68, 0.72), (0.32, 0.72)])
            draw_poly([
                (0.32, 0.72), (0.68, 0.72), (0.76, 0.34), (0.60, 0.48),
                (0.50, 0.26), (0.40, 0.48), (0.24, 0.34),
            ])
            for cx, cy in ((0.24, 0.32), (0.50, 0.23), (0.76, 0.32)):
                pygame.draw.circle(surf, fill, pt(cx, cy), round(0.045 * s))
                pygame.draw.circle(surf, stroke, pt(cx, cy), round(0.045 * s), w)

        elif piece_type == chess.KING:
            draw_poly([(0.24, 0.84), (0.76, 0.84), (0.68, 0.72), (0.32, 0.72)])
            draw_poly([
                (0.32, 0.72), (0.68, 0.72), (0.72, 0.42), (0.58, 0.34),
                (0.42, 0.34), (0.28, 0.42),
            ])
            # Crown cross
            pygame.draw.line(surf, stroke, pt(0.50, 0.14), pt(0.50, 0.34), max(3, w + 1))
            pygame.draw.line(surf, stroke, pt(0.41, 0.22), pt(0.59, 0.22), max(3, w + 1))

        return surf
