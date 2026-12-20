"""Re-read every claims.json display value from its JSON pointer and check that the claim text shows it."""
import json
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def resolve(pointer):
    path, _, frag = pointer.partition("#")
    with open(os.path.join(PKG, path)) as f:
        obj = json.load(f)
    for part in [p for p in frag.split("/") if p]:
        part = part.replace("~1", "/").replace("~0", "~")
        obj = obj[int(part)] if isinstance(obj, list) else obj[part]
    return obj


def render(check, value):
    mode = check.get("mode", "int" if "decimals" not in check else "fixed")
    if mode == "fixed":
        text = f"{value:.{check['decimals']}f}"
        return "0.0000" if text == "-0.0000" else text
    if mode == "int":
        return str(int(value)) if float(value) == int(value) else None
    if mode == "comma":
        return f"{int(value):,}"
    if mode == "repr":
        return repr(value)
    if mode == "len":
        return str(len(value))
    if mode == "share_of":
        return f"{round(value * check['of']):,}"
    if mode == "substring":
        return check["display"] if check["display"] in str(value) else None
    raise ValueError(f"unknown mode {mode}")


def main():
    claims = json.load(open(os.path.join(PKG, "claims.json")))["claims"]
    problems, checked = [], 0
    for c in claims:
        if [k["display"] for k in c["checks"]] != c["display_values"]:
            problems.append(f"{c['id']}: display_values differ from checks")
        for k in c["checks"]:
            checked += 1
            if k["display"] not in c["text"]:
                problems.append(f"{c['id']}: '{k['display']}' not in the claim text")
            if "const" in k:
                continue
            if k["pointer"].split("#")[0] not in [e.split("#")[0] for e in c["evidence"]]:
                problems.append(f"{c['id']}: {k['pointer']} not in evidence")
            try:
                shown = render(k, resolve(k["pointer"]))
            except (KeyError, IndexError, ValueError, TypeError) as err:
                problems.append(f"{c['id']}: {k['pointer']}: {err!r}")
                continue
            if shown != k["display"]:
                problems.append(f"{c['id']}: {k['pointer']} renders {shown!r}, claim shows {k['display']!r}")
    consts = sum(1 for c in claims for k in c["checks"] if "const" in k)
    print(f"{len(claims)} claims, {checked} display values, {checked - consts} re-read from pointers, {consts} constants with a stated source")
    for p in problems:
        print("FAIL", p)
    print("PASS check_claims" if not problems else f"FAIL check_claims: {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
