"""The paper scripts end to end on synthetic results: every table and figure is gathered from the
analysis outputs, and nothing is computed anew."""

from placement_choice import paper, paths
from placement_choice.model import analyse
from placement_choice.model.data import load_cluster
from placement_choice.model.synth import Truth, dataset

SETTINGS = {"horizon_share": 0.5, "equivalence_band": [0.8, 1.25], "adds_little_share": 0.1, "simulations": 4,
            "forecast_split": 0.6}
NAME = "petclinic-just-solve-202608100006"          # an exploration data set with arms spring, officefloor


def test_paper_drafts(tmp_path, monkeypatch):
    truths = {"spring": Truth(checkpoints=30), "officefloor": Truth(checkpoints=30, birth={"one": 0.5, "mutative": -0.5, "stage": -1.0})}
    root = dataset(tmp_path / "data", truths, 3, seed=9)
    arms = {a: [load_cluster(p, a, split=0.6) for p in sorted(root.glob(f"{a}-chain*"))] for a in truths}
    model = tmp_path / "results" / "model"
    ds = {"name": NAME, "kind": "chains", "role": "exploration", "sources": [{"arm": "spring"}, {"arm": "officefloor"}]}
    analyse.write(ds, arms, SETTINGS, model / NAME, B=10, seed=1, registered=False)
    monkeypatch.setattr(paths, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(paper, "MODEL", model)
    from paperA import tables as a_tables
    from paperB import tables as b_tables
    for mod, key in ((a_tables, "A"), (b_tables, "B")):
        p = paper.Paper(key, [NAME])
        mod.build(p)
        __import__(f"paper{key}.figures", fromlist=["build"]).build(p)
        p.finish("test")
        out = tmp_path / "results" / f"paper{key}-draft"
        assert (out / "INDEX.md").exists() and (out / "table2_tests.md").exists()
        assert "Draft from exploration data" in (out / "table2_tests.md").read_text()
        assert list((out / "figures").glob("*.png"))
        assert not p.missing, p.missing
    t2 = (tmp_path / "results" / "paperA-draft" / "table2_tests.md").read_text()
    assert "H1" in t2 and "H3" in t2 and "H4" in t2


def test_new_class_kinds():
    """paperICSA.interceptors sorts a new class by what it declares, never by its name."""
    from paperICSA.interceptors import kind
    assert kind("@Order(3)\n@ControllerAdvice\npublic class PhoneAdvice extends RequestBodyAdviceAdapter {}", "PhoneAdvice") == "body advice"
    assert kind("public class A implements ResponseBodyAdvice<Map<String, Object>> {}", "A") == "body advice"
    assert kind("import x.Y;\n@Component\nclass DailyLimitFilter extends OncePerRequestFilter {", "DailyLimitFilter") == "filter"
    assert kind("import x.Y;\n@Aspect\n@Component\npublic class CapAspect {", "CapAspect") == "aspect"
    assert kind("public class OwnerLimitException extends RuntimeException {", "OwnerLimitException") == "exception"
    assert kind("class P implements ConstraintValidator<Phone, String> {", "P") == "bean validator"
    # the name says advice, the declaration does not: an ordinary class
    assert kind("/** not a class OwnerAdvice extends Filter { */\npublic final class OwnerAdvice {", "OwnerAdvice") == "other"
    assert kind("public record Limit(Filter f) implements Comparable<Limit> {", "Limit") == "other"
    assert kind("@Aspect\nclass Outer {}\nclass Plain {", "Plain") == "other"
    assert kind("class Other {}", "Missing") == "not read"
    from paperICSA.interceptors import simple
    assert simple("src/main/java/x/rest/advice/OwnerAdvice.MissingException") == "MissingException"
    assert simple("src/main/java/x/rest/OwnerAdvice") == "OwnerAdvice"
    # who names a new class: other Java (it is called), the wiring, or nothing
    from paperICSA.interceptors import namers
    assert namers(["a/Owner.java", "a/Rule.java"], "a/Rule.java", nested=False) == "java"
    assert namers(["a/Rule.java", "res/app.woof"], "a/Rule.java", nested=False) == "wiring"
    assert namers(["a/Rule.java"], "a/Rule.java", nested=False) == "nothing"
    assert namers(["a/Advice.java"], "a/Advice.java", nested=True) == "java"
    assert namers([], "a/Rule.java", nested=False) == "nothing"
    # when a chain's first request interceptor was born, and what its later changes opened
    from paperICSA.interceptors import first_row
    kinds = {"A": "other", "F": "filter", "B": "body advice", "C": "body advice", "D": "aspect", "E": "exception"}
    at = {"A": 1, "F": 2, "B": 2, "C": 4, "D": 5, "E": 5}
    assert first_row(kinds, at, [1, 2, 3, 4, 5, 6]) == [
        6, 4, 2, "body advice and filter", 4, 2, 0.5, 3, 2, 0.67, 1, "2 4 5"]
    assert first_row({"A": "other", "E": "exception"}, {"A": 1, "E": 3}, [1, 3]) is None
    last = first_row({"F": "filter"}, {"F": 9}, [1, 9])  # born at the last change: nothing later to share
    assert last[2] == 9 and last[4] == 0 and last[6] is None and last[9] is None
