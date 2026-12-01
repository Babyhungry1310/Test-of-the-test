import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator
from ruamel.yaml import YAML


ROOT = Path(__file__).resolve().parents[2]


def read_schema(name):
    return json.loads((ROOT / "harness/schemas" / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize(("path", "accepted"), [
    (".github/workflows/verify.yml", True),
    (".secrets.baseline", False),
    (".git/config", False),
    ("../x", False),
])
def test_run_output_path(path, accepted):
    schema = read_schema("run.schema.json")
    assert schema["$defs"]["path"] == read_schema("task.schema.json")["$defs"]["path"]
    record = YAML(typ="safe").load(
        (ROOT / "02_work/runs/TK-0055_R1_DONE.md").read_text(encoding="utf-8").split("---", 2)[1]
    )
    record["outputs"] = [path]
    assert Draft202012Validator(schema).is_valid(record) == accepted
