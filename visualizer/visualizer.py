import os
import sys

import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

VOID_CODE_LENGTH = 1
AMBIGUOUS_CODE_LENGTH = 5
UNRESTRICTED_CODE_LENGTH = 6

ORIENTATION_UP = np.uint8(0)
ORIENTATION_DOWN = np.uint8(1)
ORIENTATION_LEFT = np.uint8(2)
ORIENTATION_RIGHT = np.uint8(3)
ORIENTATION_HORIZONTAL = np.uint8(4)
ORIENTATION_VERTICAL = np.uint8(5)

TYPE_LOCK = np.uint8(6)
TYPE_JUNCTION = np.uint8(7)
TYPE_TURN = np.uint8(8)
TYPE_CONNECTION = np.uint8(9)

STYLE_NORMAL = "NORMAL"
STYLE_CONSTRAINED = "CONSTRAINED"
STYLE_UNRESTRICTED = "UNRESTRICTED"


def orientation_code_from_value(orientation):
    if orientation == ORIENTATION_UP:
        return "C"
    elif orientation == ORIENTATION_DOWN:
        return "B"
    elif orientation == ORIENTATION_LEFT:
        return "E"
    elif orientation == ORIENTATION_RIGHT:
        return "D"
    elif orientation == ORIENTATION_HORIZONTAL:
        return "H"
    elif orientation == ORIENTATION_VERTICAL:
        return "V"


def orientations_from_mask(mask):
    if mask == 0b0000:
        return np.array([], dtype=np.uint8)
    elif mask == 0b1000:
        return np.array([ORIENTATION_UP], dtype=np.uint8)
    elif mask == 0b0100:
        return np.array([ORIENTATION_LEFT], dtype=np.uint8)
    elif mask == 0b0010:
        return np.array([ORIENTATION_RIGHT], dtype=np.uint8)
    elif mask == 0b0001:
        return np.array([ORIENTATION_DOWN], dtype=np.uint8)
    elif mask == 0b0110:
        return np.array([ORIENTATION_LEFT, ORIENTATION_RIGHT], dtype=np.uint8)
    elif mask == 0b1010:
        return np.array([ORIENTATION_UP, ORIENTATION_RIGHT], dtype=np.uint8)
    elif mask == 0b0011:
        return np.array([ORIENTATION_RIGHT, ORIENTATION_DOWN], dtype=np.uint8)
    elif mask == 0b1100:
        return np.array([ORIENTATION_UP, ORIENTATION_LEFT], dtype=np.uint8)
    elif mask == 0b0101:
        return np.array([ORIENTATION_LEFT, ORIENTATION_DOWN], dtype=np.uint8)
    elif mask == 0b1001:
        return np.array([ORIENTATION_UP, ORIENTATION_DOWN], dtype=np.uint8)
    elif mask == 0b0111:
        return np.array(
            [ORIENTATION_LEFT, ORIENTATION_RIGHT, ORIENTATION_DOWN], dtype=np.uint8
        )
    elif mask == 0b1011:
        return np.array(
            [ORIENTATION_UP, ORIENTATION_RIGHT, ORIENTATION_DOWN], dtype=np.uint8
        )
    elif mask == 0b1101:
        return np.array(
            [ORIENTATION_UP, ORIENTATION_LEFT, ORIENTATION_DOWN], dtype=np.uint8
        )
    elif mask == 0b1110:
        return np.array(
            [ORIENTATION_UP, ORIENTATION_LEFT, ORIENTATION_RIGHT], dtype=np.uint8
        )
    elif mask == 0b1111:
        return np.array(
            [
                ORIENTATION_UP,
                ORIENTATION_LEFT,
                ORIENTATION_RIGHT,
                ORIENTATION_DOWN,
            ],
            dtype=np.uint8,
        )


def piece_code_from_type(piece_type):
    if piece_type == TYPE_LOCK:
        return "F"
    elif piece_type == TYPE_JUNCTION:
        return "B"
    elif piece_type == TYPE_TURN:
        return "V"
    elif piece_type == TYPE_CONNECTION:
        return "L"


def load_image(image_path, style):
    try:
        image = Image.open(image_path)
        image_array = np.array(image)

        bright_pixels = np.all((image_array > 200) & (image_array <= 255), axis=-1)

        if style == STYLE_CONSTRAINED:
            replacement_color = np.array([255, 183, 55, 50])
            image_array[bright_pixels] = (
                np.ones_like(image_array[bright_pixels]) * replacement_color
            )
        elif style == STYLE_UNRESTRICTED:
            replacement_color = np.array([50, 50, 50, 255])
            image_array[bright_pixels] = (
                np.ones_like(image_array[bright_pixels]) * replacement_color
            )
        elif style == STYLE_NORMAL:
            replacement_color = np.array([0, 100, 0, 255])
            image_array[bright_pixels] = (
                np.ones_like(image_array[bright_pixels]) * replacement_color
            )

        return Image.fromarray(image_array)
    except FileNotFoundError:
        print(f"Image {image_path} not found.")
        return None


def parse_grid(grid_string):
    rows = grid_string.strip().split("\n")
    return [row.replace("\t", " ").split() for row in rows]


def visualize_grid(
    grid_string=None,
    images_directory="images/",
    figsize=(8, 8),
    output_path=None,
    title=None,
    show=True,
):
    """Render a grid of pipe images from a string or stdin."""
    if grid_string is None:
        grid_string = sys.stdin.read().strip()

    grid = parse_grid(grid_string)
    if not grid or not grid[0]:
        raise ValueError("Grid input is empty.")

    rows = grid_string.split("\n")

    row_count = len(grid)
    column_count = len(grid[0])

    fig, axes = plt.subplots(row_count, column_count, figsize=figsize)
    if row_count == 1 and column_count == 1:
        axes = np.array([[axes]])
    elif row_count == 1:
        axes = np.array([axes])
    elif column_count == 1:
        axes = np.array([[axis] for axis in axes])

    if title:
        fig.suptitle(title, fontsize=16, fontweight="bold")

    for row_index, row in enumerate(grid):
        for column_index, image_code in enumerate(row):
            image_code = image_code.strip()

            if len(image_code) == 2:
                style = STYLE_NORMAL
            elif len(image_code) == AMBIGUOUS_CODE_LENGTH:
                orientation_mask = int(image_code[1:], 2)
                image_code = image_code[0] + orientation_code_from_value(
                    orientations_from_mask(orientation_mask)[0]
                )
                style = STYLE_CONSTRAINED
            elif len(image_code) == UNRESTRICTED_CODE_LENGTH:
                orientation_mask = int(image_code[2:], 2)
                image_code = image_code[0]
                image_code += "V" if image_code[0] == "L" else "C"
                style = STYLE_UNRESTRICTED
            else:
                continue

            image_path = os.path.join(images_directory, f"{image_code}.png")
            if os.path.exists(image_path):
                image = load_image(image_path, style)
                if image is not None:
                    axes[row_index, column_index].imshow(image)
                    axes[row_index, column_index].axis("off")
            else:
                print(f"Image {image_code}.png not found.")

    plt.tight_layout(rect=(0, 0, 1, 0.97) if title else None)

    if output_path:
        fig.savefig(output_path, dpi=220, bbox_inches="tight", facecolor="white")

    if show:
        plt.show()
    else:
        plt.close(fig)


if __name__ == "__main__":
    visualize_grid()
