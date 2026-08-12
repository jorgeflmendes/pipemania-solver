import sys
from functools import cache
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

from pipemania.logic import orientations_from_mask, string_from_orientation

STYLE_NORMAL = "NORMAL"
STYLE_CONSTRAINED = "CONSTRAINED"
STYLE_UNRESTRICTED = "UNRESTRICTED"


def parse_grid(grid_string):
    rows = grid_string.strip().split("\n")
    return [row.replace("\t", " ").split() for row in rows]


def image_and_style(image_code):
    """Map a debug-grid cell code to an image filename and display style."""
    if len(image_code) == 2:
        return image_code, STYLE_NORMAL
    if image_code[1] == "_":
        return image_code[0] + (
            "V" if image_code[0] == "L" else "C"
        ), STYLE_UNRESTRICTED
    orientation_mask = int(image_code[1:], 2)
    return (
        image_code[0]
        + string_from_orientation(orientations_from_mask(orientation_mask)[0]),
        STYLE_CONSTRAINED,
    )


@cache
def load_tile(image_path, style, tile_size):
    """Load an original piece image, recolour its background, and scale it."""
    with Image.open(image_path) as source:
        image = source.convert("RGBA")
    pixels = np.asarray(image).copy()
    bright = np.all(pixels[:, :, :3] > 200, axis=-1)
    background_by_style = {
        STYLE_NORMAL: (0, 100, 0, 255),
        STYLE_CONSTRAINED: (255, 183, 55, 255),
        STYLE_UNRESTRICTED: (50, 50, 50, 255),
    }
    pixels[bright] = background_by_style[style]
    tile = Image.fromarray(pixels)

    # The source sprites include a thin black frame. Cropping it before
    # scaling lets the original pipe artwork occupy the complete grid cell.
    inset = max(1, min(tile.size) // 50)
    tile = tile.crop((inset, inset, tile.width - inset, tile.height - inset))
    return np.asarray(tile.resize((tile_size, tile_size), Image.Resampling.LANCZOS))


def visualize_grid(
    grid_string=None,
    images_directory=None,
    figsize=(8, 8),
    output_path=None,
    title=None,
    show=True,
    dpi=220,
    tile_size=64,
):
    """Render a grid of pipe images from a string or stdin."""
    if grid_string is None:
        grid_string = sys.stdin.read().strip()

    images_directory = Path(images_directory or Path(__file__).with_name("images"))
    grid = parse_grid(grid_string)
    if not grid or not grid[0]:
        raise ValueError("Grid input is empty.")

    row_count = len(grid)
    column_count = len(grid[0])

    tiles = []
    for row_index, row in enumerate(grid):
        if len(row) != column_count:
            raise ValueError(f"Row {row_index} has an inconsistent column count.")
        tile_row = []
        for image_code in row:
            image_code, style = image_and_style(image_code.strip())
            image_path = images_directory / f"{image_code}.png"
            if not image_path.exists():
                raise FileNotFoundError(f"Piece image not found: {image_path}")
            tile_row.append(load_tile(str(image_path), style, tile_size))
        tiles.append(tile_row)

    canvas = np.full(
        (row_count * tile_size, column_count * tile_size, 4), 255, dtype=np.uint8
    )
    for row_index, tile_row in enumerate(tiles):
        for column_index, tile in enumerate(tile_row):
            top = row_index * tile_size
            left = column_index * tile_size
            canvas[top : top + tile_size, left : left + tile_size] = tile

    figure, axis = plt.subplots(figsize=figsize)
    axis.imshow(canvas)
    axis.axis("off")
    if title:
        axis.set_title(title, fontsize=16, fontweight="bold", pad=12)

    figure.tight_layout()

    if output_path:
        figure.savefig(output_path, dpi=dpi, bbox_inches="tight", facecolor="white")

    if show:
        plt.show()
    else:
        plt.close(figure)


if __name__ == "__main__":
    visualize_grid()
