"""Scan the project's user-facing files for emoji / pictographic characters.

Prints file:line:character for each hit and exits with code 1 if anything is found.
The plain ASCII sequences "->" and "-" are fine (they are not matched).
"""
import pathlib
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

ROOT = pathlib.Path(__file__).resolve().parent
FILES = ["app.py", "theme.py", "data.py", "logic.py", "activity_log.py", "README.md"]
SKIP_DIRS = {"logs", "__pycache__", "food_for_thought-main"}

# Emoji / pictographic ranges:
#   U+1F300-1FAFF  Miscellaneous Symbols, Emoticons, Transport & Map, etc.
#   U+2600-27BF    Miscellaneous Symbols + Dingbats
#   U+2B00-2BFF    Miscellaneous Symbols and Arrows
#   U+2190-21FF    Arrows
#   U+FE0F         Variation Selector-16 (emoji presentation)
#   U+200D         Zero Width Joiner (emoji sequences)
EMOJI_RE = re.compile(
    r"[\U0001F300-\U0001FAFF"
    r"\u2600-\u27BF"
    r"\u2B00-\u2BFF"
    r"\u2190-\u21FF"
    r"\uFE0F\u200D]"
)

SKIP_FILES = {"scan_emoji.py"}


def walk_files():
    for name in FILES:
        path = ROOT / name
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.name in SKIP_FILES:
            continue
        yield path


def main():
    hits = []
    for path in walk_files():
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            continue
        for lineno, line in enumerate(text.splitlines(), start=1):
            for match in EMOJI_RE.finditer(line):
                char = match.group(0)
                hits.append(f"{path.name}:{lineno}:{match.start() + 1}:  {char!r} (U+{ord(char):04X})")
    if hits:
        for hit in hits:
            print(hit)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
