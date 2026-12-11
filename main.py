#!/usr/bin/env python3
"""One-line dog Yelp review entry for the make.fun $2 bounty.

Writes the review to /output/entry.txt (or $MAKEFUN_OUTPUT_DIR/entry.txt),
deterministically, then validates it against the scorer's gate (one
non-blank line, 1 to 199 characters, carrying a star rating out of five).
Python 3.13, standard library only.

Exit codes: 0 ok, 2 write/read failure, 3 gate failure.
"""

import argparse
import hashlib
import os
import sys

REVIEW = "★★★★☆ — Docked one star because he still hasn't learned the treat tax is non-negotiable, but the couch is warm, my half-eaten slipper is still mine, and I'd re-sign the lease tomorrow."

DEFAULT_OUTPUT_DIR = "/output"

EXIT_WRITE_ERROR = 2
EXIT_GATE_FAILURE = 3


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Write the one-line dog Yelp review entry."
    )
    parser.add_argument(
        "--output",
        default=None,
        help="where to write entry.txt (default: $MAKEFUN_OUTPUT_DIR/entry.txt, or /output/entry.txt)",
    )
    return parser.parse_args(argv)


def resolve_output(args):
    """Return the entry.txt path: --output wins, else $MAKEFUN_OUTPUT_DIR."""
    if args.output:
        return args.output
    return os.path.join(
        os.environ.get("MAKEFUN_OUTPUT_DIR", DEFAULT_OUTPUT_DIR), "entry.txt"
    )


def check_gate(body):
    """Return an error string if body fails the scorer's gate, else None."""
    if not body or "\n" in body or not 1 <= len(body) <= 199:
        return "failed the 1-line, 1-199 char gate"
    if "★" not in body or "☆" not in body:
        return "is missing its star rating out of five"
    return None


def main(argv=None) -> None:
    args = parse_args(argv)
    output = resolve_output(args)
    review = REVIEW

    # Fail fast on a bad review line: never write an entry that cannot
    # pass the gate.
    problem = check_gate(review)
    if problem is not None:
        print(f"review {problem}", file=sys.stderr)
        raise SystemExit(EXIT_GATE_FAILURE)

    # Write, then verify the file we actually wrote: re-read it and
    # compare its sha256 against the hash of the expected bytes, so a
    # truncated or mangled write is caught instead of shipped.
    # The grader reads /output as another user, so the file must end up
    # mode 0644: a file left 0600 fails as "not readable".
    # Never chmod the output directory itself: /output is a mount point
    # owned by root, and chmod on it fails with EPERM under the grader.
    expected = (review + "\n").encode("utf-8")
    try:
        parent = os.path.dirname(output)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(output, "w", encoding="utf-8", newline="\n") as f:
            f.write(review + "\n")
        os.chmod(output, 0o644)
        with open(output, "rb") as f:
            written = f.read()
    except OSError as exc:
        print(f"cannot write {output}: {exc}", file=sys.stderr)
        raise SystemExit(EXIT_WRITE_ERROR)

    if written != expected or hashlib.sha256(written).hexdigest() != hashlib.sha256(expected).hexdigest():
        print(f"{output} failed write verification (sha256 mismatch)", file=sys.stderr)
        raise SystemExit(EXIT_WRITE_ERROR)

    # Self-check the bytes on disk against the scorer's gate: UTF-8, one
    # non-blank line, 1 to 199 characters, with a star rating out of
    # five. Fail loudly instead of shipping a bad entry.
    text = written.decode("utf-8")
    body = text.rstrip("\n")
    problem = check_gate(body)
    if problem is not None:
        print(f"{output} {problem}", file=sys.stderr)
        raise SystemExit(EXIT_GATE_FAILURE)
    print(f"wrote {output} ({len(body)} chars)")


if __name__ == "__main__":
    main()
