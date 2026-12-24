"""What the agent read before its first edit (PLAN.md §11 row 31, reading c; sessions.py)."""

import json

from placement_choice import sessions

ROOT = "/home/daniel/sandbox"
J = "src/main/java/p/"


def _session(*calls, cwd=ROOT, junk=False):
    lines = [json.dumps({"type": "system", "subtype": "init", "cwd": cwd})]
    if junk:
        lines.append("{not json")
    for i, (name, inp) in enumerate(calls):
        lines.append(json.dumps({"type": "assistant", "message": {"content": [
            {"type": "text", "text": "looking"}, {"type": "tool_use", "id": f"t{i}", "name": name, "input": inp}]}}))
        lines.append(json.dumps({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": f"t{i}"}]}}))
    return sessions.parse(lines)


def bash(c):
    return ("Bash", {"command": c})


def test_read_cat_and_sed_n_count_grep_l_and_listing_do_not():
    s = _session(("Read", {"file_path": f"{ROOT}/{J}Owner.java"}),
                 bash(f"cat {J}Pet.java {J}Vet.java"),
                 bash(f"sed -n '1,40p' {J}Visit.java"),
                 bash(f"grep -l Owner {J}Clinic.java; find src -name '*.java'; ls {J}; wc -l {J}Wc.java"),
                 bash("git status"))
    assert s.parsed and not s.edited
    assert s.read == {f"{J}Owner.java", f"{J}Pet.java", f"{J}Vet.java", f"{J}Visit.java"}


def test_grep_printing_content_on_a_named_file_counts_its_pattern_does_not():
    s = _session(bash(f'grep -n "Owner|Pet" {J}Owner.java'), bash(f"grep -rn Owner src/main/java"),
                 bash(f"grep -A 3 -e Pet.java {J}Pet.java"), bash(f"grep -c x {J}Count.java"))
    # the pattern (even one naming a .java file) is no file; -r on a directory is not read; -c only counts
    assert s.read == {f"{J}Owner.java", f"{J}Pet.java"}


def test_a_read_after_the_first_edit_does_not_count():
    s = _session(bash(f"cat {J}Owner.java"), ("Edit", {"file_path": f"{ROOT}/{J}Owner.java"}),
                 ("Read", {"file_path": f"{ROOT}/{J}Pet.java"}), bash(f"cat {J}Vet.java"))
    assert s.edited and s.read == {f"{J}Owner.java"}


def test_a_shell_edit_is_the_first_edit_and_output_outside_the_repository_is_not():
    s = _session(bash("./mvnw test > /tmp/build.log 2>&1 | tail -5"), bash(f"head -20 {J}A.java"),
                 bash(f"cat > {J}New.java <<'EOF'\nclass New {{}}\nEOF\ncat {J}After.java"),
                 bash(f"cat {J}Late.java"))
    assert s.edited and s.read == {f"{J}A.java"}
    s = _session(bash(f"sed -i 's/a/b/' {J}A.java && cat {J}B.java"))
    assert s.edited and s.read == set()


def test_paths_outside_java_and_outside_the_root_are_not_kept():
    s = _session(bash("cat src/main/resources/openapi.yml pom.xml /etc/hosts ../other/X.java"),
                 ("Read", {"file_path": "/elsewhere/Y.java"}))
    assert s.read == set()


# ---- globs, against the tree before the checkpoint

TREE = [f"{J}Owner.java", f"{J}Pet.java", f"{J}PetType.java", f"{J}.Hidden.java", f"{J}web/OwnerController.java",
        "src/main/resources/application.yml", "pom.xml"]


def _globbed(*calls):
    lines = [json.dumps({"type": "system", "subtype": "init", "cwd": ROOT})]
    for i, (name, inp) in enumerate(calls):
        lines.append(json.dumps({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "id": f"t{i}", "name": name, "input": inp}]}}))
    asked = []
    return sessions.parse(lines, lambda: asked.append(1) or TREE), asked


def test_a_glob_expands_against_the_tree_within_one_segment():
    s, asked = _globbed(bash(f"cat {J}*.java"))
    # * stays within its segment (not web/) and does not match a leading dot
    assert s.read == {f"{J}Owner.java", f"{J}Pet.java", f"{J}PetType.java"}
    assert (s.globs_expanded, s.globs_unmatched, s.globs_unresolvable) == (1, 0, 0) and asked == [1]


def test_question_mark_brackets_and_negation():
    s, _ = _globbed(bash(f"head {J}Pe?.java {J}[OP]wner.java"))
    assert s.read == {f"{J}Pet.java", f"{J}Owner.java"}
    s, _ = _globbed(bash(f"cat {J}[!O]*.java"))
    assert s.read == {f"{J}Pet.java", f"{J}PetType.java"}
    s, _ = _globbed(bash(f"cat {J}[^O]*.java"))
    assert s.read == {f"{J}Pet.java", f"{J}PetType.java"}


def test_double_star_is_one_segment_as_bash_without_globstar():
    s, _ = _globbed(bash("cat src/main/java/**/Owner.java"))
    assert s.read == {f"{J}Owner.java"}                   # p/Owner.java, not p/web/... (two segments)
    s, _ = _globbed(bash("cat src/**/OwnerController.java"))
    assert s.read == set() and s.globs_unmatched == 1


def test_a_glob_matching_nothing_counts_nothing_and_a_quoted_glob_is_not_expanded():
    s, _ = _globbed(bash(f"cat {J}*.kt"), bash(f'cat "{J}*.java"'), bash(f"grep -n 'Own*' {J}Owner.java"))
    assert s.read == {f"{J}Owner.java"}                    # grep's file; its quoted pattern is no file
    assert (s.globs_expanded, s.globs_unmatched) == (0, 1)


def test_a_glob_relative_to_cd_and_one_with_no_tree_or_outside_the_root():
    s, _ = _globbed(bash(f"cd {J} && cat Pet*.java"))
    assert s.read == {f"{J}Pet.java", f"{J}PetType.java"}
    s = _session(bash(f"cat {J}*.java"))                   # no tree given
    assert s.read == set() and s.globs_unresolvable == 1
    s, asked = _globbed(bash("cat /etc/*.java"))
    assert s.read == set() and s.globs_unresolvable == 1 and asked == []


def test_a_glob_only_names_files_and_a_session_without_one_reads_no_tree():
    s, _ = _globbed(bash(f"cat {J}w*"))                      # web is a directory: cat prints nothing of it
    assert s.read == set() and s.globs_unmatched == 1
    s, asked = _globbed(bash(f"cat {J}Owner.java"))
    assert asked == []


def test_cd_moves_the_directory_relative_paths_resolve_against():
    s = _session(bash(f"cd {J} && cat Owner.java"), bash("tail -n 5 Pet.java"), bash("cd .. ; cat p/Vet.java"))
    assert s.read == {f"{J}Owner.java", f"{J}Pet.java", "src/main/java/p/Vet.java"}


def test_unparseable_lines_are_skipped_and_a_session_without_init_is_not_parsed():
    s = _session(bash(f"cat {J}A.java"), junk=True)
    assert s.parsed and s.bad_lines == 1 and s.read == {f"{J}A.java"}
    assert not sessions.parse([json.dumps({"type": "assistant", "message": {"content": []}})]).parsed


def test_a_chain_directory_gets_reads_and_coverage(tmp_path):
    s = _session(bash(f"cat {J}A.java"))
    cov = sessions.write_chain(tmp_path, {1: s, 2: None}, {"sha": "abc"})
    assert (tmp_path / "sessions" / "reads.csv").read_text() == f"cp,path\n1,{J}A.java\n"
    assert cov == {"checkpoints": 2, "found": 1, "parsed": 1, "with reads": 1, "globs_expanded": 0,
                   "globs_unmatched": 0, "globs_unresolvable": 0, "share parsed": 0.5}
    m = json.loads((tmp_path / "sessions" / "manifest.json").read_text())
    assert m["chain"] == {"sha": "abc", "reader_version": sessions.READER_VERSION}
    assert set(m["outputs"]) == {"reads.csv", "sessions.json"}


def test_the_reader_goes_through_the_lock_and_a_history_has_no_sessions():
    import pytest
    from placement_choice import registry
    reg = registry.load()
    locked = registry.names(reg, role="confirmation", kind="chains")
    if locked and not registry.registered(reg["registration_tag"]):
        with pytest.raises(registry.Locked):
            sessions.dataset(locked[0])
    hist = registry.names(reg, role="exploration", kind="history")
    if hist:
        assert "not available" in sessions.dataset(hist[0])["note"]
