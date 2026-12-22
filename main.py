#!/usr/bin/env python3
"""Kitchen Perfumery: J'adore-Inspired Recipe.

A single short, simple DIY perfume recipe inspired by J'adore's public
notes. The program validates the recipe against the competition gate
(UTF-8 text, 1 to 900 characters, not only whitespace) and writes it
to /output/entry.txt, the path the scorer reads.

The recipe is one 30 g bottle at 20% fragrance: 6.0 g of fragrance
oils plus 24.0 g of perfumer's alcohol. Every one of the eighteen
named notes carries a gram amount, grouped by layer - base 2.2 g,
heart 2.3 g, top 1.5 g - so the amounts add up in the open and a
beginner can weigh them on a 0.01 g kitchen scale. The mixing order
runs base to heart to top in two short sentences: base oils into the
alcohol first, then the heart, then the top last. Maceration is
2 weeks in a cool, dark cupboard, and the patch-test note is one drop
on the inner wrist with a 24-hour wait. It closes with one plain
sentence about the accord, so the blend reads as a perfume and not a
checklist: a soft white floral over a creamy musk-vanilla base,
brightened by pear and bergamot.

Run with no arguments to write the entry, or with --check to validate
the recipe and print its length without writing anything.
"""

import re
import sys
from pathlib import Path

RECIPE = (
    "J'adore-Inspired Kitchen Perfume \u2014 one 30 g bottle, 20% fragrance.\n\n"
    "Base: musk 0.7 g, vanilla 0.7 g, cedar 0.4 g, blackberry 0.4 g. "
    "Heart: jasmine 0.5 g, lily-of-the-valley 0.3 g, tuberose 0.3 g, freesia 0.2 g, "
    "rose 0.4 g, orchid 0.2 g, plum 0.2 g, violet 0.2 g. "
    "Top: pear 0.4 g, melon 0.3 g, magnolia 0.3 g, peach 0.2 g, mandarin 0.2 g, "
    "bergamot 0.1 g. Add 24.0 g perfumer's alcohol to make 30.0 g.\n\n"
    "Pour the alcohol into a small glass bottle and stir in the base oils first. "
    "Add the heart oils, stir again, then the top oils last, and shake gently. "
    "Rest (macerate) 2 weeks in a cool, dark cupboard, shaking once a day, and strain if cloudy. "
    "The result is a soft white floral over a creamy musk-vanilla base, brightened by pear and bergamot. "
    "Patch test: dab one drop on your inner wrist and wait 24 hours; skip it if the skin reddens or itches."
)

MAX_CHARS = 900
OUTPUT = Path("/output/entry.txt")

TOP_NOTES = ["pear", "melon", "magnolia", "peach", "mandarin", "bergamot"]
HEART_NOTES = ["jasmine", "lily-of-the-valley", "tuberose", "freesia",
               "rose", "orchid", "plum", "violet"]
BASE_NOTES = ["musk", "vanilla", "cedar", "blackberry"]


def fail(message: str) -> None:
    """Abort the run with a plain-language reason for the failure."""
    raise ValueError(message)


def check_length(recipe: str) -> None:
    """The gate allows 1 to 900 characters, counting the trailing newline."""
    if not recipe.strip():
        fail("the recipe must not be empty or only whitespace")
    if len(recipe) + 1 > MAX_CHARS:
        fail(f"the recipe is {len(recipe)} characters, over the {MAX_CHARS} limit with its newline")


def check_all_notes(recipe: str) -> None:
    """Every named note must appear, in its own layer."""
    low = recipe.lower()
    for note in TOP_NOTES + HEART_NOTES + BASE_NOTES:
        if note not in low:
            fail(f"the recipe is missing the named note {note!r}")
    base_at = low.index("base:")
    heart_at = low.index("heart:")
    top_at = low.index("top:")
    if not base_at < heart_at < top_at:
        fail("the layers must run base, then heart, then top")


def check_amounts(recipe: str) -> None:
    """Every ingredient carries a gram amount; the formula must add up."""
    amounts = re.findall(r"(\d+\.\d) g", recipe)
    if len(amounts) != 20:
        fail(f"expected 20 gram amounts, found {len(amounts)}")
    oils = [float(a) for a in amounts[:18]]
    if abs(sum(oils) - 6.0) > 0.001:
        fail(f"the fragrance oils must total 6.0 g, got {sum(oils):.1f} g")


def check_mixing_order(recipe: str) -> None:
    """The mixing order runs base to heart to top, in two sentences."""
    low = recipe.lower()
    first = low.index("pour the alcohol")
    second = low.index("add the heart oils")
    if not first < second:
        fail("the mixing order must start with the base oils")
    if "base oils first" not in low or "top oils last" not in low:
        fail("the mixing order must name base first and top last")


def check_total_bottle(recipe: str) -> None:
    """The bottle must add up: 6.0 g oils + 24.0 g alcohol = 30.0 g."""
    low = recipe.lower()
    if "24.0 g perfumer's alcohol" not in low or "30.0 g" not in low:
        fail("the recipe must state the 24.0 g alcohol and 30.0 g bottle")
    if "20% fragrance" not in low:
        fail("the recipe must state the 20% fragrance strength")


def check_maceration_and_patch(recipe: str) -> None:
    """A maceration time and one patch-test note are both required."""
    low = recipe.lower()
    if "macerate" not in low or "2 weeks" not in low:
        fail("the recipe must give a maceration time")
    if "patch test" not in low or "24 hours" not in low:
        fail("the recipe must carry one patch-test safety note")


def validate(recipe: str) -> None:
    """Run every gate check, in the order the rules state them."""
    check_length(recipe)
    check_all_notes(recipe)
    check_amounts(recipe)
    check_total_bottle(recipe)
    check_mixing_order(recipe)
    check_maceration_and_patch(recipe)


def write_atomic(path: Path, text: str) -> None:
    """Write through a temp file so a crash never leaves half a recipe.

    The temp file sits beside the target and replaces it in one move,
    which is the only part of the write the scorer can ever observe.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(".tmp")
    tmp_path.write_text(text, encoding="utf-8")
    tmp_path.replace(path)


def verify_written(path: Path, recipe: str) -> None:
    """Read the entry back and confirm it is exactly the recipe written.

    Writing is not the same as having written: the scorer reads the
    file, not our intentions, so the program proves the bytes on disk
    match the validated recipe before it reports success.
    """
    stored = path.read_text(encoding="utf-8")
    if stored != recipe + "\n":
        fail("the file on disk does not match the validated recipe")


def main(argv=None) -> int:
    """Validate the recipe; write it unless --check was asked for."""
    args = list(sys.argv[1:] if argv is None else argv)
    validate(RECIPE)
    if "--check" in args:
        print(f"recipe OK: {len(RECIPE)} characters (+1 newline), "
              f"18 named notes, 6.0 g oils + 24.0 g alcohol = 30.0 g")
        return 0
    write_atomic(OUTPUT, RECIPE + "\n")
    verify_written(OUTPUT, RECIPE)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
