"""Check that golden traces differ from an older revision only by "body_scales".

    python tests/check_body_scales_only.py REV

Milestone 10b re-recorded every golden trace of a scaled person to add
the trace's new "body_scales" key.  This compares each golden trace in
tests/golden/ with the same file at git revision REV (for 10b: 8520312,
the main branch before it), after removing "body_scales" from the new
one: they must be equal, value for value.  Prints one line per trace
and exits 1 if any differs in anything else.  Kept as review evidence;
it is not part of the test suite (REV must exist in your clone).
"""
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    rev = argv[1]
    bad = 0
    for path in sorted((REPO / "tests" / "golden").glob("*.trace.json")):
        rel = path.relative_to(REPO).as_posix()
        old = subprocess.run(["git", "show", f"{rev}:{rel}"], cwd=REPO,
                             capture_output=True, text=True)
        if old.returncode:
            print(f"new      {rel} (not in {rev})")
            continue
        new = json.loads(path.read_text())
        rows = new.pop("body_scales", None)
        same = json.loads(old.stdout) == new
        bad += not same
        tag = "SAME+BS " if rows and same else "same    " if same else "DIFFERS "
        print(f"{tag} {rel}" + (f"  body_scales: {sorted(rows)}" if rows
                                else ""))
    print("all equal apart from body_scales" if not bad
          else f"{bad} trace(s) differ in more than body_scales")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
