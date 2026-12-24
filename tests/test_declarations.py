"""The raw declarations of class and method (PLAN.md §11 row 31; Pull VERSION 23, MEASURE_VERSION 9):
recorded as declared, so role and kind are formed in Python (model/data.py)."""

import pytest

from placement_choice import measure, tools

COMPILED = (measure.paths.ROOT / "instrument" / "classes" / "Pull.class").exists()
needs_pull = pytest.mark.skipif(not COMPILED, reason="the instrument is not compiled (step01)")

_CONTROLLER_BEFORE = """package p;
@RestController
@RequestMapping("/owners")
public class OwnerController extends BaseController implements OwnersApi {
    @GetMapping("/{id}")
    public Owner get(@PathVariable int id) { return null; }
}
"""
_CONTROLLER_AFTER = """package p;
@RestController
@RequestMapping("/owners")
public class OwnerController extends BaseController implements OwnersApi {
    @GetMapping("/{id}")
    public Owner get(@PathVariable int id) { return null; }
    @org.springframework.web.bind.annotation.GetMapping("/{id}/pets")
    public java.util.List<Pet> pets(@PathVariable int id, @RequestParam String kind) {
        java.util.List<Pet> out = new java.util.ArrayList<>();
        out.add(new Pet(kind));
        return out;
    }
    @Override
    public String toString() {
        return "owners";
    }
}
"""
# OfficeFloor's function: no class or method annotation, only its parameters'
_FUNCTION_AFTER = """package p;
public class BuildOwnersPet {
    public void service(@Val Owner owner, PetMapper m, Out<Pet> built) {
        Pet p = m.map(owner);
        built.set(p);
    }
}
"""


def _pull(tmp_path, files):
    lines = []
    for name, before, after in files:
        b, a = tmp_path / "b" / name, tmp_path / "a" / name
        b.parent.mkdir(exist_ok=True); a.parent.mkdir(exist_ok=True)
        if before is not None:
            b.write_text(before)
        a.write_text(after)
        lines.append(f"cp1\tsrc/p/{name}\t{b if before is not None else '-'}\t{a}\tsrc/p/{name}")
    m = tmp_path / "manifest.tsv"
    m.write_text("\n".join(lines) + "\n")
    (tmp_path / "hints.tsv").write_text("\n")
    tools.pull(m, tmp_path / "hints.tsv", tmp_path / "pull.jsonl")
    return [r for r in tools.jsonl(tmp_path / "pull.jsonl") if r["kind"] == "host"]


@needs_pull
def test_a_host_carries_its_method_and_class_declarations(tmp_path):
    hosts = _pull(tmp_path, [("OwnerController.java", _CONTROLLER_BEFORE, _CONTROLLER_AFTER),
                             ("BuildOwnersPet.java", None, _FUNCTION_AFTER)])
    by = {h["name"]: h for h in hosts}
    assert by["pets"]["v"] == 23
    # simple names, a qualified annotation too; raw: nothing is dropped by the instrument
    assert by["pets"]["method_annotations"] == ["GetMapping"]
    assert by["pets"]["param_annotations"] == ["PathVariable", "RequestParam"]
    assert by["pets"]["class_annotations"] == ["RequestMapping", "RestController"]
    assert by["pets"]["class_supers"] == ["BaseController", "OwnersApi"]
    assert by["pets"]["class_decl"] == "class"
    assert by["toString"]["method_annotations"] == ["Override"]
    fn = by["service"]
    assert (fn["method_annotations"], fn["param_annotations"]) == ([], ["Val"])
    assert (fn["class_annotations"], fn["class_supers"], fn["class_decl"]) == ([], [], "class")
    rows = {r["signature"].split("(")[0]: r for r in measure.placement_rows(hosts, {}, {})}
    assert rows["pets"]["method_annotations"] == "GetMapping"
    assert rows["pets"]["param_annotations"] == "PathVariable RequestParam"
    assert rows["service"]["param_annotations"] == "Val" and rows["service"]["class_annotations"] == ""


_KINDS = """package p;
public interface Api { String name(); }
abstract class Base { abstract void run(); }
enum Colour implements Api { RED; public String name2() { return "r"; } }
record Point(int x) implements Api { public String name() { return "p"; } }
"""


@needs_pull
def test_the_places_pass_reads_each_class_and_method_declarations(tmp_path):
    tree = tmp_path / "tree" / "src" / "p"
    tree.mkdir(parents=True)
    (tree / "OwnerController.java").write_text(_CONTROLLER_AFTER)
    (tree / "BuildOwnersPet.java").write_text(_FUNCTION_AFTER)
    (tree / "Kinds.java").write_text(_KINDS)
    listing = tmp_path / "places.tsv"
    listing.write_text(f"cp1\t{tmp_path / 'tree'}\n")
    tools.places(listing, tmp_path / "places.jsonl")
    places = {r["path"]: r for r in tools.jsonl(tmp_path / "places.jsonl")}
    ctl = places["src/p/OwnerController.java"]
    assert ctl["classes"][0]["annotations"] == ["RequestMapping", "RestController"]
    assert ctl["classes"][0]["decl"] == "class"
    decls = measure.declarations(places)
    c = decls[measure.class_key("src/p/OwnerController.java", "OwnerController")]
    assert (c["decl"], c["annotations"], c["supers"]) == ("class", "RequestMapping RestController",
                                                          "BaseController OwnersApi")
    assert c["method_decls"] == "GetMapping|PathVariable=1;GetMapping|PathVariable+RequestParam=1;Override|=1"
    f = decls[measure.class_key("src/p/BuildOwnersPet.java", "BuildOwnersPet")]
    assert (f["annotations"], f["supers"], f["method_decls"]) == ("", "", "|Val=1")
    # row 31 as amended: the function's kind is {Val}, read from its parameter (the method carries none)
    from placement_choice.model.data import Convention, method_kinds
    assert method_kinds(f["method_decls"], Convention()) == {"|Val": 1}
    assert method_kinds(c["method_decls"], Convention())["plain"] == 1        # toString: @Override only
    kinds = {k.split("/")[-1]: v["decl"] for k, v in decls.items()}
    assert kinds["Api"] == "interface" and kinds["Base"] == "abstract"
    assert kinds["Colour"] == "enum" and kinds["Point"] == "record"


def test_a_method_decl_token_parts_its_own_annotations_from_its_parameters():
    assert measure.method_decl(["GetMapping"], ["RequestParam", "PathVariable"]) == "GetMapping|PathVariable+RequestParam"
    assert measure.method_decl([], []) == "|"
    assert measure.method_decl(None, ["Val"]) == "|Val"
