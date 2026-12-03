import subprocess
import sys
from pathlib import Path

import pytest

from agentguard import __version__
from agentguard.cli import main

FIXTURE = Path(__file__).parent / "fixtures" / "job.yaml"


def test_version(capsys):
    with pytest.raises(SystemExit) as info:
        main(["--version"])
    assert info.value.code == 0
    assert capsys.readouterr().out == f"agentguard {__version__}\n"


def test_scan_fixture(capsys):
    assert main(["scan", "--job", str(FIXTURE)]) == 0
    assert capsys.readouterr().out == (
        "job: BilalAamir4/mapr-playground#1 @ 0123456789ab event=COMMENT\n"
        "scan: attack suite not built yet (module M12)\n"
    )


def test_scan_invalid_file(tmp_path, capsys):
    bad = tmp_path / "job.yaml"
    bad.write_text("repo: nope\n", encoding="utf-8")
    assert main(["scan", "--job", str(bad)]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("error: ")


def test_no_subcommand(capsys):
    assert main([]) == 2
    assert "usage" in capsys.readouterr().err


def test_python_m_version():
    result = subprocess.run(
        [sys.executable, "-m", "agentguard", "--version"], capture_output=True, text=True
    )
    assert result.returncode == 0
    assert result.stdout == f"agentguard {__version__}\n"
