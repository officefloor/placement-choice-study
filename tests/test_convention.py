"""Convention or mass (PLAN.md §11 row 31): role, kind and kin from the raw declarations, and the
readings beside the core model, which they leave unchanged."""

import numpy as np
import pytest

from placement_choice import registry
from placement_choice.model import analyse, convention
from placement_choice.model.data import (CONVENTION_IGNORE, Convention, convention_of, kind_of, load_cluster,
                                         method_kinds, role_of)
from placement_choice.model.recovery import CONVENTION
from placement_choice.model.synth import Truth, dataset

C = Convention()


def test_a_method_carrying_only_override_is_plain():
    assert kind_of(["Override"], [], C) == "plain"
    assert kind_of(["Override", "Nullable"], ["NonNull"], Convention(kind_params=True)) == "plain"
    assert kind_of([], [], C) == "plain"


METHOD_ONLY = Convention(kind_params=False)


def test_kind_is_the_methods_and_its_parameters_annotations_the_methods_alone_beside_it():
    # row 31 as amended: the parameters' annotations count, by default, in both forms
    assert kind_of(["GetMapping", "Override"], ["PathVariable"], C) == "GetMapping|PathVariable"
    assert kind_of(["GetMapping"], ["RequestParam", "PathVariable"], C) == "GetMapping|PathVariable+RequestParam"
    # OfficeFloor's function service(@Val Owner owner, PetMapper m, Out<Pet> built): kind {Val}, not plain
    assert kind_of([], ["Val"], C) == "|Val"
    # the reading beside it: the method's own annotations alone
    assert kind_of([], ["Val"], METHOD_ONLY) == "plain"
    assert kind_of(["GetMapping", "Override"], ["PathVariable"], METHOD_ONLY) == "GetMapping"


def test_role_is_declaration_annotations_and_supertypes_none_when_a_plain_class_declares_neither():
    assert role_of("class", "", "", C) == "none"
    assert role_of("class", "Deprecated SuppressWarnings", "", C) == "none"     # mark no role
    assert role_of("interface", "", "", C) == "interface"
    assert role_of("class", "RestController RequestMapping", "OwnersApi", C) == "class@RequestMapping+RestController:OwnersApi"
    assert role_of("record", "", "Api", C) == "record@:Api"


def test_a_classes_methods_are_counted_by_kind():
    decls = "GetMapping|PathVariable=1;GetMapping|PathVariable+RequestParam=1;Override|=2;|Val=3"
    assert method_kinds(decls, C) == {"GetMapping|PathVariable": 1, "GetMapping|PathVariable+RequestParam": 1,
                                      "plain": 2, "|Val": 3}
    assert method_kinds(decls, METHOD_ONLY) == {"GetMapping": 2, "plain": 5}
    assert method_kinds("", C) == {}


def test_the_ignore_list_is_a_setting_and_runs_yaml_gives_the_rows_list():
    s = registry.model(registry.load())
    assert tuple(s["convention_ignore"]) == CONVENTION_IGNORE
    assert s["convention_min_role_classes"] == 5 and s["convention_kind_params"] is True
    assert convention_of({}).kind_params is True
    assert convention_of({"convention_ignore": ["Override"]}).ignore == frozenset({"Override"})
    assert convention_of({}).ignore == frozenset(CONVENTION_IGNORE)


def _synthetic(tmp_path, conv, chains=4):
    root = dataset(tmp_path, {"a": Truth(convention=CONVENTION, checkpoints=40)}, chains, 7)
    return [load_cluster(p, "a", convention=conv) for p in sorted(root.iterdir())], root


def test_role_and_kin_leave_the_core_features_as_they_were(tmp_path):
    clusters, root = _synthetic(tmp_path, Convention(min_role_classes=1))
    plain = [load_cluster(p, "a") for p in sorted(root.iterdir())]
    for a, b in zip(clusters, plain):
        assert a.declared and not b.declared
        assert len(a.choices) == len(b.choices)
        for x, y in zip(a.choices, b.choices):
            assert x.cand == y.cand and x.feats.keys() == y.feats.keys()
            assert all(np.array_equal(x.feats[k], y.feats[k]) for k in x.feats)
            if not x.born:
                assert len(x.roles) == len(x.cand) == len(x.kin)


def test_rare_roles_are_pooled_into_other(tmp_path):
    clusters, _ = _synthetic(tmp_path, Convention(min_role_classes=10_000), chains=1)
    assert {r for ch in clusters[0].choices for r in ch.roles} == {"other"}


def test_the_readings_run_and_find_the_roles_and_kin(tmp_path):
    clusters, _ = _synthetic(tmp_path, Convention(min_role_classes=1), chains=4)
    arms = {"a": clusters}
    st = convention.stats(arms)
    assert st["a: mass, core"] is not None and st["a: mass ratio"] is not None
    assert st["a: kin"] > 0                                   # drawn at 0.8
    # the synthetic code carries no parameter annotations, so the kind beside it reads the same
    assert st["a: mass ratio, kind beside"] == pytest.approx(st["a: mass ratio"])
    out = convention.reading(arms, 10, 1, analyse.bootstrap, analyse.interval)
    v = out["a"]
    assert v["reference role"] == "none" and v["choices"] > 0
    assert 0 < v["share with a rival"] <= 1
    assert v["second classes"] > 0
    names = [t["term"] for t in v["with role and kin"]]
    assert "kin" in names and "role:class@Service:" in names
    assert v["kind"] == "method and parameter annotations" and v["kind beside"] == "method annotations alone"
    lines = convention.report_lines(out, analyse.fmt)
    assert lines[0].startswith("## Convention or mass")
    at = [i for i, x in enumerate(lines) if x.startswith("| mass ratio")]
    assert lines[at[0]].startswith("| mass ratio |")
    assert lines[at[1]].startswith("| mass ratio, kind beside (method annotations alone) |")    # the second line


def test_tables_without_declarations_say_so(tmp_path):
    root = dataset(tmp_path, {"a": Truth(checkpoints=20)}, 2, 3)
    # the synthetic tables carry the columns, empty: roles none, kinds plain; a table with no such
    # columns (MEASURE_VERSION 8) reads as not measured
    for p in sorted(root.iterdir()):
        f = p / "classes.csv"
        rows = f.read_text().splitlines()
        head = rows[0].split(",")
        keep = [i for i, h in enumerate(head) if h not in ("decl", "annotations", "supers", "method_decls")]
        f.write_text("\n".join(",".join(r.split(",")[i] for i in keep) for r in rows) + "\n")
    arms = {"a": [load_cluster(p, "a", convention=Convention()) for p in sorted(root.iterdir())]}
    assert not any(c.declared for c in arms["a"])
    assert "not measured" in convention.reading(arms, 5, 1, analyse.bootstrap, analyse.interval)["note"]


# ---- reading c: salience (sessions.py)

def test_salience_finds_the_read_term_and_the_pull_of_mass_on_looking(tmp_path):
    clusters, _ = _synthetic(tmp_path, Convention(min_role_classes=1), chains=4)
    assert all(c.sessions and all(c.sessions.values()) for c in clusters)
    assert any(ch.read is not None and ch.read.sum() > 0 for c in clusters for ch in c.choices if not ch.born)
    st = convention.stats({"a": clusters})
    assert st["a: salience, read"] > 0                       # drawn at 0.9
    assert st["a: salience, read on log(1 + mass)"] > 0       # drawn at 0.6
    assert st["a: salience, chance read at mass 16"] > st["a: salience, chance read at mass 0"]
    assert st["a: salience, mass ratio"] is not None
    v = convention.reading({"a": clusters}, 10, 1, analyse.bootstrap, analyse.interval)["a"]
    assert v["salience"]["coverage"]["share"] == pytest.approx(1.0)
    assert "read" in [t["term"] for t in v["salience"]["with read"]]
    text = "\n".join(convention.report_lines({"a": v}, analyse.fmt))
    assert "A bound, not a separation" in text


def test_without_sessions_salience_is_not_available(tmp_path):
    root = dataset(tmp_path, {"a": Truth(convention={**CONVENTION, "read": None}, checkpoints=30)}, 2, 5)
    clusters = [load_cluster(p, "a", convention=Convention(min_role_classes=1)) for p in sorted(root.iterdir())]
    assert not any(c.sessions for c in clusters)
    st = convention.stats({"a": clusters})
    assert not any("salience" in k for k in st)
    v = convention.reading({"a": clusters}, 5, 1, analyse.bootstrap, analyse.interval)["a"]
    assert "not available" in v["salience"]["note"]


def test_a_read_file_marks_every_class_it_holds(tmp_path):
    clusters, root = _synthetic(tmp_path, Convention(min_role_classes=1), chains=1)
    d = sorted(root.iterdir())[0]
    rows = (d / "classes.csv").read_text().splitlines()
    head = rows[0].split(",")
    pi, ci = head.index("path"), head.index("cls")
    first_cp = rows[1].split(",")[0]
    # a nested class in C0's file: same path, its own key
    nested = rows[1].split(",")
    nested[ci], nested[pi] = "pkg/C0.Inner", "pkg/C0.java"
    (d / "classes.csv").write_text("\n".join(rows + [",".join(nested)]) + "\n")
    (d / "sessions" / "reads.csv").write_text("cp,path\n" + "".join(f"{cp},pkg/C0.java\n" for cp in range(1, 41)))
    c = load_cluster(d, "a", convention=Convention(min_role_classes=1))
    ch = next(ch for ch in c.choices if not ch.born and str(ch.cp) == first_cp and "pkg/C0.Inner" in ch.cand)
    got = {n for n, r in zip(ch.cand, ch.read) if r}
    assert got == {"pkg/C0", "pkg/C0.Inner"}
