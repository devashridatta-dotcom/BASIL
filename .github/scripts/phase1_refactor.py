"""One-time fixture/schema-name conversion for the Phase 1 validation branch."""
import ast
from pathlib import Path
import re

NATIVE = {"test_phase1_authorization.py", "test_phase1_multiroot_acceptance.py",
          "test_safety_assertion.py", "test_traceability_roots.py",
          "test_phase1_migrations.py", "test_phase1_upgrade.py"}
MIGRATIONS = Path("db/models/migration")
counts = {}

def offsets(source):
    result, total = [], 0
    for line in source.splitlines(keepends=True):
        result.append(total)
        total += len(line)
    return result

for path in Path("api/test").glob("*.py"):
    if path.name == "component_fixtures.py":
        continue
    source = path.read_text()
    lines = offsets(source)
    def start(node):
        return lines[node.lineno - 1] + node.col_offset
    def end(node):
        return lines[node.end_lineno - 1] + node.end_col_offset
    edits, factory = [], False
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "ApiModel":
            if path.name in NATIVE:
                if len(node.args) == 11:
                    edits.append((start(node.args[3]), start(node.args[4]), ""))
            else:
                edits.append((start(node.func), end(node.func), "make_component_fixture"))
                factory = True
        if isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values):
                if isinstance(key, ast.Constant) and key.value in ("raw-specification-url", "raw_specification_url"):
                    first, last = start(key), end(value)
                    if source[last:last + 1] == ",":
                        last += 1
                    edits.append((first, last, ""))
    for first, last, replacement in sorted(edits, reverse=True):
        source = source[:first] + replacement + source[last:]
    if factory:
        source = "from component_fixtures import make_component_fixture\n" + source
    source = re.sub(r"^.*assert body\[.raw_specification_url.\].*\n", "", source, flags=re.M)
    if path.name == "test_user_apis.py":
        source = source.replace('    "raw_specification_url",\n', "")
    if path.name == "test_phase1_authorization.py":
        source = source.replace("component.raw_specification_url", 'str(tmp_path / "authorization-root.txt")')
    if path.name == "test_fix_new_specification_warnings.py":
        source = "from component_fixtures import root_id_for_component\n" + source
        source = source.replace('"id": component_id, "user-id": authentication.json["id"],',
                                '"id": component_id, "root-id": root_id_for_component(component_id), "user-id": authentication.json["id"],')
    source = "\n".join(line.rstrip() for line in source.splitlines()) + "\n"
    ast.parse(source)
    path.write_text(source)
    if edits:
        counts[str(path)] = len(edits)

# Rename runtime mapping tables and their foreign-key attributes together.
# Historical migrations retain their original schema names.
for top in ("api", "db", "app/src", "app/cypress"):
    for path in Path(top).rglob("*"):
        if not path.is_file() or path.suffix not in (".py", ".tsx", ".ts", ".js", ".json"):
            continue
        if MIGRATIONS in path.parents or path.name == "test_phase1_migrations.py":
            continue
        source = path.read_text()
        updated = source.replace("_mapping_api", "_mapping_root")
        if updated != source:
            path.write_text(updated)

# Core HTTP fixture metadata is now rootless. The mapping fixtures explicitly
# create document roots through component_fixtures instead.
print("FIXTURE_CONVERSION", counts)
