from io import StringIO
from pathlib import Path
from unittest.mock import patch

import pytest

from pipemania.cli import main

TESTS_DIR = Path(__file__).parent
FIXTURES_DIR = TESTS_DIR / "fixtures"
INPUTS_DIR = FIXTURES_DIR / "inputs"
OUTPUTS_DIR = FIXTURES_DIR / "outputs"


def run_case(test_name: str) -> None:
    input_data = (INPUTS_DIR / f"{test_name}.txt").read_text(encoding="utf-8").strip()
    expected_output = (
        (OUTPUTS_DIR / f"{test_name}.out").read_text(encoding="utf-8").strip()
    )

    simulated_input = StringIO(input_data)
    simulated_output = StringIO()

    with patch("sys.stdin", simulated_input), patch("sys.stdout", simulated_output):
        main()

    assert simulated_output.getvalue().strip() == expected_output


@pytest.mark.parametrize(
    "test_name",
    [f"test-{index:02d}" for index in range(1, 10)]
    + [
        "test-10x10",
        "test-15x15",
        "test-20x20",
        "test-25x25",
        "test-30x30",
        "test-35x35",
        "test-40x40",
        "test-45x45",
        "test-50x50",
    ],
)
def test_reference_cases(test_name: str) -> None:
    run_case(test_name)
