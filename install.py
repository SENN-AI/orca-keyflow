#!/usr/bin/env python3
"""Install just this skill from a local directory. No network or package manager."""
import argparse
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parent
FILES = (
    "SKILL.md", "LICENSE", "agents/openai.yaml",
    "scripts/keyflow.py", "scripts/routing.py", "scripts/dispatch.py",
    "scripts/catalogue.py", "scripts/selection.py",
    "scripts/orca_native.py", "scripts/review_check.py", "scripts/intent.py", "scripts/workflow.py",
    "scripts/kimi.cjs", "scripts/deepseek.py", "scripts/accounting.py",
    "references/flow.md", "references/bot.md", "references/project.md", "references/commands.md",
    "references/checker.md", "templates/handoff.md", "examples/config.json",
    "references/selection.md", "examples/catalog.json", "examples/policy.json",
    "examples/room.txt", "examples/uncertain.txt", "examples/limit.txt",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skills-dir", type=Path, default=Path.home() / ".agents/skills",
                        help="Choose the skills parent directory for this host or Bot")
    parser.add_argument("--apply", action="store_true", help="Install into a new directory")
    args = parser.parse_args()
    dest = args.skills_dir.expanduser().resolve() / "orca-keyflow"
    for name in FILES:
        original = ROOT / name
        if not original.is_file() or original.resolve() != original:
            parser.error(f"Missing or linked source: {name}")
    if dest.is_symlink() or dest.exists():
        parser.error("Destination already exists. No files were replaced.")
    print(dest)
    if not args.apply:
        print("Preview only. Use --apply to install.")
        return 0
    dest.mkdir(mode=0o700, parents=True, exist_ok=False)
    # Publish the discovery entry only after all dependencies have arrived.
    for name in (*FILES[1:], FILES[0]):
        (dest / name).parent.mkdir(parents=True, exist_ok=True)
        with (ROOT / name).open("rb") as src, (dest / name).open("xb") as out:
            shutil.copyfileobj(src, out)
    print("Installed. Start a new conversation or open SKILL.md directly.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except OSError as exc:
        sys.exit(f"Install stopped ({exc.__class__.__name__}). Check the destination before retrying.")
