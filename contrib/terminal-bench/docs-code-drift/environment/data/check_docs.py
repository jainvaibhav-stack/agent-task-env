#!/usr/bin/env python3
"""First pass at the docs check. It only looks at function signatures.

Usage: check_docs.py <package_dir> <docs_dir>
"""
import argparse
import importlib.util
import inspect
import json
import re
import sys
from pathlib import Path

SIGNATURE = re.compile(r"^`(?P<name>[a-z_]+)\((?P<params>[^`]*)\)`")


def load_package(package_dir):
    spec = importlib.util.spec_from_file_location(
        "_checked_pkg", Path(package_dir) / "__init__.py",
        submodule_search_locations=[str(package_dir)],
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["_checked_pkg"] = module
    spec.loader.exec_module(module)
    return module


def check(package_dir, docs_dir):
    pkg = load_package(package_dir)
    findings = []
    for doc in sorted(Path(docs_dir).glob("*.md")):
        for number, line in enumerate(doc.read_text().splitlines(), start=1):
            match = SIGNATURE.match(line.strip())
            if not match:
                continue
            name = match.group("name")
            function = getattr(pkg, name, None)
            if not callable(function):
                continue
            documented = [part.split("=")[0].strip() for part in match.group("params").split(",") if part.strip()]
            actual = list(inspect.signature(function).parameters)
            if documented != actual:
                findings.append({"file": doc.name, "line": number, "kind": "SIGNATURE", "symbol": name})
    return findings


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("package_dir")
    parser.add_argument("docs_dir")
    args = parser.parse_args()
    print(json.dumps(check(args.package_dir, args.docs_dir), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
