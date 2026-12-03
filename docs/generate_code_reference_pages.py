<<<<<<< HEAD
<<<<<<< HEAD
"""Generate code reference pages."""
=======
"""Generate the code reference page."""
>>>>>>> bbf6ef9 (Cookie updated targeting develop by NetworkToCode Cookie Drift Manager Tool)
=======
"""Generate the code reference page."""
>>>>>>> 985b2dc (Cookie updated targeting develop by NetworkToCode Cookie Drift Manager Tool)

from pathlib import Path

import mkdocs_gen_files

<<<<<<< HEAD
<<<<<<< HEAD
for file_path in Path("pylint-nautobot").rglob("*.py"):
    module_path = file_path.with_suffix("")
    doc_path = file_path.with_suffix(".md")
    full_doc_path = Path("code-reference", doc_path)

    parts = list(module_path.parts)
    if parts[-1] == "__init__":
        parts = parts[:-1]

    with mkdocs_gen_files.open(full_doc_path, "w") as fd:
        identifier = ".".join(parts)
        print(f"::: {identifier}", file=fd)

    mkdocs_gen_files.set_edit_path(full_doc_path, file_path)
=======
=======
>>>>>>> 985b2dc (Cookie updated targeting develop by NetworkToCode Cookie Drift Manager Tool)
PACKAGE = "pylint_nautobot"

modules = set()
for file_path in Path(PACKAGE).rglob("*.py"):
    parts = list(file_path.with_suffix("").parts)
    if parts[-1] == "__main__":
        continue
    if parts[-1] == "__init__":
        parts = parts[:-1]
    modules.add(".".join(parts))

with mkdocs_gen_files.open("dev/code_reference.md", "w") as fd:
    print("# Code Reference\n", file=fd)
    for module in sorted(modules):
        print(f"::: {module}\n", file=fd)

# The page is generated, so "edit this page" should lead to this script.
mkdocs_gen_files.set_edit_path("dev/code_reference.md", "generate_code_reference_pages.py")
<<<<<<< HEAD
>>>>>>> bbf6ef9 (Cookie updated targeting develop by NetworkToCode Cookie Drift Manager Tool)
=======
>>>>>>> 985b2dc (Cookie updated targeting develop by NetworkToCode Cookie Drift Manager Tool)
