"""The package imports, says what version it is, and installs its command."""

import pytest

import pinwheel
from pinwheel.cli import main


def test_the_package_has_a_version() -> None:
    assert pinwheel.__version__ == "0.1.0"


def test_the_package_is_typed() -> None:
    from importlib.resources import files

    assert files("pinwheel").joinpath("py.typed").is_file()


def test_the_command_reports_its_version(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--version"]) == 0
    assert capsys.readouterr().out == "pinwheel 0.1.0\n"
