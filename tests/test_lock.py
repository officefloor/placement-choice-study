"""The lock on the confirmatory data (PLAN.md §8.3): proven here, in phase 0."""

import subprocess
from pathlib import Path

import pytest

from placement_choice import histories, registry


def git(root, *a):
    subprocess.run(["git", "-C", str(root), *a], check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.email", "t@example.com")
    git(tmp_path, "config", "user.name", "t")
    (tmp_path / "PLAN.md").write_text("plan\n")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-qm", "first")
    return tmp_path


REG = {"registration_tag": "plan-v1"}


def test_exploration_is_always_open(repo):
    registry.unlock(REG, "x", "exploration", repo)


def test_confirmation_refused_without_the_tag(repo):
    with pytest.raises(registry.Locked):
        registry.unlock(REG, "x", "confirmation", repo)


def test_confirmation_opens_once_the_tag_is_an_ancestor(repo):
    git(repo, "tag", "plan-v1")
    registry.unlock(REG, "x", "confirmation", repo)
    (repo / "notes.txt").write_text("later\n")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "after the tag")
    registry.unlock(REG, "x", "confirmation", repo)


def test_a_tag_not_on_this_history_does_not_open_it(repo):
    git(repo, "checkout", "-qb", "side")
    (repo / "a.txt").write_text("a\n")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "side")
    git(repo, "tag", "plan-v1")
    git(repo, "checkout", "-q", "-")
    with pytest.raises(registry.Locked):
        registry.unlock(REG, "x", "confirmation", repo)


def test_uncommitted_frozen_files_keep_it_shut(repo):
    git(repo, "tag", "plan-v1")
    (repo / "PLAN.md").write_text("changed\n")
    with pytest.raises(registry.Locked):
        registry.unlock(REG, "x", "confirmation", repo)


def test_every_confirmation_set_in_runs_yaml_is_locked_here():
    """In this repository, before the registration, every confirmation data set and sample is refused
    by the routes the steps use."""
    reg = registry.load()
    if registry.registered(reg["registration_tag"]):
        pytest.skip("registered: the lock is open by design")
    for d in reg["datasets"]:
        if d["role"] == "confirmation":
            with pytest.raises(registry.Locked):
                registry.dataset(reg, d["name"])
    for name, s in reg["samples"].items():
        if s["role"] == "confirmation":
            with pytest.raises(registry.Locked):
                registry.sample(reg, name)
            with pytest.raises(registry.Locked):
                histories.draw(reg, name)


def test_the_confirmation_sets_are_the_plans():
    reg = registry.load()
    conf = {d["name"] for d in reg["datasets"] if d["role"] == "confirmation"}
    assert {"ui-primary", "open-source-human-confirm", "open-source-agent"} <= conf
    assert reg["samples"]["open-source-human"]["role"] == "confirmation"
