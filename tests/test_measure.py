from placement_choice import chains, measure


def test_gini():
    assert measure.gini([1, 1, 1]) == 0
    assert abs(measure.gini([0, 0, 10]) - 0) < 1e-9          # one positive value: no spread among them
    assert measure.gini([1, 3]) > 0


def test_class_key_follows_package_and_name():
    assert measure.class_key("src/a/B.java", "B") == "src/a/B"
    assert measure.class_key("src/a/B.java", "B$Inner") == "src/a/B.Inner"


def test_choice_class():
    r = {"type": "A", "field_types": {"repo": "Repo"}}
    places = {"B.java": {"classes": [{"name": "B", "injected_types": ["Repo"]}]}}
    assert measure.choice_class(r, [], [], [], places) is None             # bound to nothing of its class
    assert measure.choice_class(r, ["state"], [], [], places) == 0          # its own state: forced
    assert measure.choice_class(r, [], [], ["helper"], places) == 0         # its own method: forced
    assert measure.choice_class(r, ["repo"], ["repo"], [], places) == 1     # an injected dependency B also has


def test_sinew_counts_distinct_members_and_changes():
    p = [{"cp": 1, "cls": "A", "placed": True, "edits": 0, "removed": 0, "members": "x y"},
         {"cp": 2, "cls": "A", "placed": True, "edits": 0, "removed": 0, "members": "y z"},
         {"cp": 3, "cls": "A", "placed": False, "edits": 1, "removed": 0, "members": ""}]
    rows = measure.sinew_rows(p)
    assert [(r["cp"], r["sinew"], r["gained"], r["changes"]) for r in rows] == [(1, 2, 2, 1), (2, 3, 1, 2), (3, 3, 0, 3)]


def test_spring_mappings_skip_class_level_request_mapping():
    text = '@RestController\n@RequestMapping("/api")\npublic class C {\n @GetMapping("/a") public X a() {}\n' \
           ' @PostMapping(value = "/b") @Valid public X b() {}\n}'
    assert chains.spring_mappings(text) == 2


def test_stack_roots():
    doc = {"layers": {"backend": {"root": "backend/src/main/java", "config_globs": ["backend/src/main/resources/officefloor/**"]}}}
    r = chains.roots_from_stack(doc)
    assert r == {"java_src": "backend/src/main/java/", "wiring_root": "backend/src/main/resources/officefloor/"}


def test_metric_units_include_split_and_end():
    units = [measure.Unit(n, "c", "p") for n in range(1, 61)]
    at = measure.metric_units(units, 0.6, every=5)
    assert {1, 6, 37, 60} <= at
