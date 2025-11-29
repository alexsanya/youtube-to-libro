#!/usr/bin/env python3
"""
Concatenate all formatted markdown files into a single book.md file.
Files are ordered by their numeric prefix and separated by --- delimiters.
"""

import os
from pathlib import Path


def concatenate_book():
    """Concatenate all files from formatted/ folder into book.md"""
    formatted_dir = Path("formatted")
    output_file = Path("book.md")

    # Get all markdown files and sort by numeric prefix
    md_files = sorted(
        [f for f in formatted_dir.glob("*.md")],
        key=lambda x: int(x.stem.split("-")[0])
    )

    if not md_files:
        print("No markdown files found in formatted/ directory")
        return

    print(f"Found {len(md_files)} files to concatenate:")
    for f in md_files:
        print(f"  - {f.name}")

    # Concatenate files with delimiter
    with output_file.open("w", encoding="utf-8") as outf:
        for i, md_file in enumerate(md_files):
            print(f"Processing: {md_file.name}")

            # Read and write content
            content = md_file.read_text(encoding="utf-8")
            outf.write(content)

            # Add delimiter between files (but not after the last one)
            if i < len(md_files) - 1:
                outf.write("\n\n---\n\n")

    print(f"\nSuccessfully created {output_file}")
    print(f"Total size: {output_file.stat().st_size:,} bytes")


if __name__ == "__main__":
    concatenate_book()
