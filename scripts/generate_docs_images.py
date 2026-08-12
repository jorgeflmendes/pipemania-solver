"""Generate the solver screenshots embedded in the project documentation."""

from __future__ import annotations

from pathlib import Path

from PIL import Image

from pipemania.board import Board
from pipemania.problem import solve
from visualizer.visualizer import visualize_grid

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "docs" / "assets"
FIXTURE = ROOT / "tests" / "fixtures" / "inputs" / "test-15x15.txt"


def render_preprocessing_story(
    story: list[tuple[str, str]], solution_grid: str
) -> None:
    """Render local propagation, AC-3, and the resulting search solution."""
    stages = [*story, ("After search (solved)", solution_grid)]
    temporary_paths: list[Path] = []
    try:
        for index, (title, grid) in enumerate(stages):
            path = ASSETS / f".preprocessing-step-{index}.png"
            visualize_grid(
                grid,
                figsize=(4.5, 4.5),
                output_path=path,
                title=title,
                show=False,
                dpi=120,
            )
            temporary_paths.append(path)

        panels = [Image.open(path).convert("RGB") for path in temporary_paths]
        try:
            width = max(panel.width for panel in panels)
            height = max(panel.height for panel in panels)
            combined = Image.new("RGB", (width * 3, height * 2), "white")
            for index, panel in enumerate(panels[:3]):
                combined.paste(panel, (index * width, 0))
            for index, panel in enumerate(panels[3:]):
                combined.paste(panel, ((index * width) + width // 2, height))
            combined.save(ASSETS / "preprocessing-ac3-15x15.png", optimize=True)
        finally:
            for panel in panels:
                panel.close()
    finally:
        for path in temporary_paths:
            path.unlink(missing_ok=True)


def main() -> None:
    """Render the input, preprocessing, and solved-board documentation images."""
    lines = FIXTURE.read_text(encoding="utf-8").splitlines()
    ASSETS.mkdir(parents=True, exist_ok=True)
    story = Board.build_preprocessing_story(lines)

    node = solve(Board.from_lines(lines))
    if node is None:
        raise RuntimeError("The documentation fixture did not produce a solution.")

    render_preprocessing_story(story, str(node.state.board))
    visualize_grid(
        story[0][1],
        figsize=(6, 6),
        output_path=ASSETS / "input-15x15-ac3.png",
        title="15x15 input",
        show=False,
        dpi=140,
    )
    visualize_grid(
        str(node.state.board),
        figsize=(6, 6),
        output_path=ASSETS / "solved-15x15-ac3.png",
        title="15x15 solved board",
        show=False,
        dpi=140,
    )


if __name__ == "__main__":
    main()
