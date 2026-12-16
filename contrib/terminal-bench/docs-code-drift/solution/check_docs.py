#!/usr/bin/env python3
"""Report where a package's docs disagree with the package itself.

Usage: check_docs.py <package_dir> <docs_dir>
Prints a JSON array of findings, sorted by file then line.
"""
from __future__ import annotations

import argparse
import importlib.util
import inspect
import json
import re
import sys
from decimal import Decimal
from pathlib import Path

SIGNATURE = re.compile(r"^`(?P<name>[a-z_]+)\((?P<params>[^`]*)\)`")
FLAG_DEFAULT = re.compile(r"`--(?P<flag>[a-z-]+)`[^.]*?defaults to `?(?P<value>[A-Za-z0-9.]+?)`?(?:[.,;]|$)")
FLAG_MENTION = re.compile(r"`--(?P<flag>[a-z-]+)`")
EXIT_STATUS = re.compile(r"(?P<what>[A-Za-z ]+?)(?: exits with status | exits the command line with status )(?P<code>\d+)")
LIMIT = re.compile(r"`(?P<name>[a-z_]+)\([^`]*\)`.*?between (?P<low>\d+) and (?P<high>\d+)")
CONSTANT = re.compile(r"\b(?P<region>[A-Z]{2}) is (?P<value>\d+) percent")
ILLUSTRATIVE = "<!-- illustrative -->"


def load_package(package_dir: Path):
    spec = importlib.util.spec_from_file_location("_checked_pkg", package_dir / "__init__.py",
                                                  submodule_search_locations=[str(package_dir)])
    module = importlib.util.module_from_spec(spec)
    sys.modules["_checked_pkg"] = module
    spec.loader.exec_module(module)
    return module


def parse_signature(text: str) -> list[tuple[str, str | None]]:
    """Turn 'a, b=1, c="x"' into [('a', None), ('b', '1'), ('c', 'x')]."""
    params: list[tuple[str, str | None]] = []
    for chunk in [part.strip() for part in text.split(",") if part.strip()]:
        if "=" in chunk:
            name, _, default = chunk.partition("=")
            params.append((name.strip(), default.strip().strip('"\'')))
        else:
            params.append((chunk, None))
    return params


def resolve(text: str, pkg, api) -> str:
    """A documented default may name a module constant; resolve it."""
    for holder in (api, pkg):
        candidate = getattr(holder, text, None)
        if candidate is not None and not callable(candidate):
            return normalise(candidate)
    return normalise(text)


def normalise(value) -> str:
    if isinstance(value, Decimal):
        return str(value.normalize())
    if isinstance(value, float):
        return str(Decimal(str(value)).normalize())
    if value is None:
        return "None"
    return str(value).strip('"\'')


def check(package_dir: Path, docs_dir: Path) -> list[dict]:
    pkg = load_package(package_dir)
    api = importlib.import_module("_checked_pkg.api")
    cli = importlib.import_module("_checked_pkg.cli")
    parser = cli.build_parser()
    flags = set()
    for action in parser._actions:
        choices = getattr(action, "choices", None)
        if isinstance(choices, dict):
            for sub in choices.values():
                for sub_action in sub._actions:
                    flags.update(opt.lstrip("-") for opt in sub_action.option_strings)
            continue
        flags.update(opt.lstrip("-") for opt in getattr(action, "option_strings", []))
    known_functions = {name: getattr(pkg, name) for name in getattr(pkg, "__all__", []) if callable(getattr(pkg, name, None))}

    findings: list[dict] = []
    for doc in sorted(Path(docs_dir).glob("*.md")):
        lines = doc.read_text(encoding="utf-8").splitlines()
        illustrative_next = False
        for number, line in enumerate(lines, start=1):
            if line.strip() == ILLUSTRATIVE:
                illustrative_next = True
                continue
            if illustrative_next:
                if line.strip() == "":
                    continue
                illustrative_next = False
                continue

            match = SIGNATURE.match(line.strip())
            if match and match.group("name") in known_functions:
                name = match.group("name")
                documented = parse_signature(match.group("params"))
                actual = [
                    (param.name, None if param.default is inspect.Parameter.empty else normalise(param.default))
                    for param in inspect.signature(known_functions[name]).parameters.values()
                ]
                if [p[0] for p in documented] != [p[0] for p in actual]:
                    findings.append({"file": doc.name, "line": number, "kind": "SIGNATURE", "symbol": name})
                else:
                    for (_, documented_default), (_, actual_default) in zip(documented, actual):
                        if documented_default is None:
                            continue
                        if resolve(documented_default, pkg, api) != normalise(actual_default):
                            findings.append({"file": doc.name, "line": number, "kind": "DEFAULT", "symbol": name})
                            break

            for flag_match in FLAG_DEFAULT.finditer(line):
                flag = flag_match.group("flag")
                documented = flag_match.group("value")
                actual = None
                for action in parser._actions:
                    choices = getattr(action, "choices", None)
                    if isinstance(choices, dict):
                        for sub in choices.values():
                            for sub_action in sub._actions:
                                if flag in [opt.lstrip("-") for opt in sub_action.option_strings]:
                                    actual = sub_action.default
                        continue
                    for option in getattr(action, "option_strings", []):
                        if option.lstrip("-") == flag:
                            actual = action.default
                if actual is None:
                    findings.append({"file": doc.name, "line": number, "kind": "CLI_FLAG", "symbol": flag})
                elif normalise(documented) != normalise(actual):
                    findings.append({"file": doc.name, "line": number, "kind": "DEFAULT", "symbol": flag})

            for flag_match in FLAG_MENTION.finditer(line):
                flag = flag_match.group("flag")
                if flag in flags or "defaults to" in line:
                    continue
                findings.append({"file": doc.name, "line": number, "kind": "CLI_FLAG", "symbol": flag})

            exit_match = EXIT_STATUS.search(line)
            if exit_match:
                what = exit_match.group("what").strip().lower()
                documented = int(exit_match.group("code"))
                actual = 2 if "unknown command" in what else 1
                if documented != actual:
                    findings.append({"file": doc.name, "line": number, "kind": "EXIT_CODE",
                                     "symbol": "unknown command" if "unknown command" in what else "unhandled error"})

            limit_match = LIMIT.search(line)
            if limit_match and limit_match.group("name") in known_functions:
                name = limit_match.group("name")
                low, high = int(limit_match.group("low")), int(limit_match.group("high"))
                function = known_functions[name]
                allowed = [value for value in (low - 1, low, high, high + 1)]
                behaves = []
                for value in allowed:
                    try:
                        function(Decimal("100"), value)
                        behaves.append(True)
                    except (ValueError, TypeError):
                        behaves.append(False)
                actual_high = max(value for value, ok in zip(allowed, behaves) if ok)
                if actual_high != high:
                    findings.append({"file": doc.name, "line": number, "kind": "LIMIT", "symbol": name})

            for constant_match in CONSTANT.finditer(line):
                region = constant_match.group("region")
                documented = int(constant_match.group("value"))
                try:
                    actual = pkg.tax_for(Decimal("100"), region)
                except KeyError:
                    findings.append({"file": doc.name, "line": number, "kind": "VALUE", "symbol": region})
                    continue
                if normalise(actual) != normalise(Decimal(documented)):
                    findings.append({"file": doc.name, "line": number, "kind": "VALUE", "symbol": region})

    findings.sort(key=lambda item: (item["file"], item["line"], item["kind"], item["symbol"]))
    return findings


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("package_dir")
    parser.add_argument("docs_dir")
    args = parser.parse_args(argv)
    print(json.dumps(check(Path(args.package_dir), Path(args.docs_dir)), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
