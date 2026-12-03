import subprocess

from placement_choice import manifest


def _git(root, *args):
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, text=True)


def test_dirty_counts_code_not_generated_outputs(tmp_path):
    """The steps write results/samples/pins/labnotes while they run; only code, plan and tests make
    the manifest say dirty."""
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.email", "test@example.com")
    _git(tmp_path, "config", "user.name", "Test")
    (tmp_path / "code.py").write_text("x = 1\n")
    (tmp_path / "results").mkdir()
    (tmp_path / "results" / "r.json").write_text("1\n")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-qm", "base")

    assert manifest.commit(tmp_path)["dirty"] is False
    (tmp_path / "results" / "r.json").write_text("2\n")
    assert manifest.commit(tmp_path)["dirty"] is False
    (tmp_path / "results" / "new.txt").write_text("new\n")
    assert manifest.commit(tmp_path)["dirty"] is False

    (tmp_path / "code.py").write_text("x = 2\n")
    assert manifest.commit(tmp_path)["dirty"] is True
    (tmp_path / "code.py").write_text("x = 1\n")
    assert manifest.commit(tmp_path)["dirty"] is False
    (tmp_path / "new_code.py").write_text("y = 1\n")
    assert manifest.commit(tmp_path)["dirty"] is True
