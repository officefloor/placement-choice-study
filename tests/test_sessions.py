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


def test_paths_outside_java_outside_the_root_and_globs_are_not_kept():
    s = _session(bash("cat src/main/resources/openapi.yml pom.xml /etc/hosts ../other/X.java"),
                 bash(f"cat {J}*.java"), ("Read", {"file_path": "/elsewhere/Y.java"}))
    assert s.read == set() and s.globs_skipped == 1


def test_cd_moves_the_directory_relative_paths_resolve_against():
    s = _session(bash(f"cd {J} && cat Owner.java"), bash("tail -n 5 Pet.java"), bash("cd .. ; cat p/Vet.java"))
    assert s.read == {f"{J}Owner.java", f"{J}Pet.java", "src/main/java/p/Vet.java"}


def test_unparseable_lines_are_skipped_and_a_session_without_init_is_not_parsed():
    s = _session(bash(f"cat {J}A.java"), junk=True)
    assert s.parsed and s.bad_lines == 1 and s.read == {f"{J}A.java"}
    assert not sessions.parse([json.dumps({"type": "assistant", "message": {"content": []}})]).parsed


def test_a_chain_directory_gets_reads_and_coverage(tmp_path):
    s = _session(bash(f"cat {J}A.java"))
    cov = sessions.write_chain(tmp_path, {1: s, 2: None})
    assert (tmp_path / "reads.csv").read_text() == f"cp,path\n1,{J}A.java\n"
    assert cov == {"checkpoints": 2, "found": 1, "parsed": 1, "with reads": 1, "share parsed": 0.5}
