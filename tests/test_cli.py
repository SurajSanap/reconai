import json
from pathlib import Path

from reconai.__main__ import main
from reconai.fixtures import generate
from reconai.inputs import csv_bytes


def test_scheduler_exit_codes(tmp_path, capsys):
    folder = tmp_path / "batch"
    assert main(["generate", str(folder)]) == 0
    assert main(["generate", str(folder)]) == 2
    a, b = str(folder / "source.csv"), str(folder / "target.csv")
    assert main(["compare", a, b]) == 1
    assert json.loads(capsys.readouterr().out)["decision"] == "hold"
    assert main(["compare", a, a]) == 0
    assert main(["compare", a, a + "x"]) == 2


def test_examples():
    for domain in ("telecom", "finance"):
        for name, rows in zip(("source", "target"), generate(domain), strict=True):
            assert Path(f"examples/{domain}/{name}.csv").read_bytes() == csv_bytes(rows)
