from pathlib import Path

from placement_choice import nextstep, stream

ROOT = Path(__file__).resolve().parent.parent


def test_stream_parse():
    s = stream.parse("checkpoints:\n  - id: a\n    spec: one\n  - id: b\n    type: mutative\n    mutates: [1]\n    spec: two\n")
    assert s[1] == {"id": "a", "type": "additive", "mutates": [], "spec": "one"}
    assert s[2]["type"] == "mutative" and s[2]["mutates"] == [1]


def test_every_step_script_exists_and_says_what_follows():
    for step, (script, _) in nextstep.STEPS.items():
        assert (ROOT / script).exists(), script
        text = (ROOT / script).read_text()
        assert f"placement_choice.nextstep {step}" in text, script
        assert isinstance(nextstep.after(step), list)
