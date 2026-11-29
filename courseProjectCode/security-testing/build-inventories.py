#
# Licensed to Crate.io GmbH ("Crate") under one or more contributor
# license agreements.  See the NOTICE file distributed with this work for
# additional information regarding copyright ownership.  Crate licenses
# this file to you under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.  You may
# obtain a copy of the License at
#
#   http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
# WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.  See the
# License for the specific language governing permissions and limitations
# under the License.
#
# However, if you have executed another commercial license agreement
# with Crate these terms will supersede the license and you may use the
# software solely pursuant to the terms of the relevant commercial agreement.

import argparse
import json
from pathlib import Path
from urllib.parse import quote

parser = argparse.ArgumentParser(description="Build OSV inventories from the Maven runtime trees.")
parser.add_argument("--after", action="store_true", help="Use the trees generated after the Jackson upgrade.")
args = parser.parse_args()

if args.after:
    output = Path("target/security-after")
    tree_name = "security-runtime-tree-after.json"
else:
    output = Path("target/security-baseline")
    tree_name = "security-runtime-tree.json"
modules = ("server", "app")
trees = {
    module: json.loads(Path(f"{module}/target/{tree_name}").read_text(encoding="utf-8"))
    for module in modules
}
# Skip modules built by this checkout when listing third-party libraries.
reactor_packages = set()
for tree_file in Path(".").rglob(tree_name):
    if tree_file.parent.name == "target":
        project = json.loads(tree_file.read_text(encoding="utf-8"))
        reactor_packages.add((project["groupId"], project["artifactId"], project["version"]))


def dependencies(project):
    for dependency in project.get("children", []):
        yield dependency
        yield from dependencies(dependency)


output.mkdir(parents=True, exist_ok=True)
for module, project in trees.items():
    components = {}
    for dependency in dependencies(project):
        if dependency["scope"] not in {"compile", "runtime"} or dependency["type"] != "jar":
            continue
        group, name, version = (dependency[key] for key in ("groupId", "artifactId", "version"))
        if (group, name, version) in reactor_packages:
            continue
        purl = f"pkg:maven/{quote(group, safe='')}/{quote(name, safe='')}@{quote(version, safe='')}"
        components[purl] = {
            "type": "library",
            "bom-ref": purl,
            "group": group,
            "name": name,
            "version": version,
            "purl": purl,
        }
    bom = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "version": 1,
        "metadata": {
            "component": {"type": "application", "name": project["artifactId"], "version": project["version"]}
        },
        "components": [components[key] for key in sorted(components)],
    }
    (output / f"{module}.cdx.json").write_text(json.dumps(bom, indent=2) + "\n", encoding="utf-8")
    print(f"{module}: {len(components)} unique third-party Maven libraries")
