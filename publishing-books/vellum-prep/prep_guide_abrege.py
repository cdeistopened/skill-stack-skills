#!/usr/bin/env python3
"""
Guide Abrégé Vellum Prep
Custom preprocessing for Hébert's Natural Method translation.

Handles:
- Image reference remapping (Substack CDN → local)
- Subsection heading cleanup (remove redundant "CHAPTER I:" prefixes)
- Table preservation
- Title cleanup
"""

import re
from pathlib import Path

INPUT_FILE = "Full Book 1c4be9d00a428058bf07f740de40cb40.md"
OUTPUT_FILE = "Guide_Abrege_vellum.md"

# Image mapping: Substack URL → local filename
IMAGE_MAP = {
    "Full%20Book/image.png": "images/00-opener.png",  # Placeholder until user provides
    "a7723551-7ed9-4460-ac06-a5ab43c9fb85_2000x1285.png": "images/01-intensity-curve.png",
    "469b4ebc-c792-4cf6-8725-13b9befafcb2_587x975.png": "images/02-wave-pattern.png",
    "d62a09a1-ac26-4d5b-9a51-fb74f40e4315_1485x1115.png": "images/03-diagram.png",
    "1b8a5cb8-4bfa-4233-a237-21872066b9f7_1080x1080.png": "images/04-diagram.png",
    "2da63143-d79e-437f-b8fa-cb6d401eebc6_1080x557.png": "images/05-diagram.png",
    "c1cd4a0b-9470-4594-9ca8-f0eef520bfc8_1052x489.png": "images/06-diagram.png",
    "cf73200f-a26f-48b7-9261-e4206a0e0a4d_1080x654.png": "images/07-diagram.png",
    "2b74a2ef-205d-423d-b202-7f5a660e4357_1080x618.png": "images/08-diagram.png",
    "ad19377d-806d-4291-bb2a-1f826b0a196a_1080x678.png": "images/09-diagram.png",
    "cc18ec1b-4503-42fd-ae04-886e7e625175_1028x250.png": "images/10-diagram.png",
    "1a528ca8-6cad-4cfc-b2c5-d7dbb30f1cd8_1392x478.png": "images/11-diagram.png",
    "8b478a99-e397-4bc2-8cd2-10e341929704_1071x479.png": "images/12-diagram.png",
}

def remap_images(text: str) -> str:
    """Replace Substack CDN URLs and Notion paths with local image paths."""
    for old_ref, new_ref in IMAGE_MAP.items():
        # Handle full Substack URLs
        pattern = rf'!\[\]\(https://substackcdn\.com/[^)]*{re.escape(old_ref)}[^)]*\)'
        text = re.sub(pattern, f'![]({new_ref})', text)
        # Handle Notion local paths
        text = text.replace(f'({old_ref})', f'({new_ref})')

    # Also fix any remaining Substack URLs we might have missed
    text = re.sub(
        r'!\[\]\(https://substackcdn\.com/image/fetch/[^)]+/([^)]+)\)',
        lambda m: f'![](images/{m.group(1).split("/")[-1].split("_")[0]}.png)',
        text
    )
    return text

def remove_book_title(text: str) -> str:
    """Remove the '# Full Book' title line."""
    return re.sub(r'^# Full Book\s*\n+', '', text)

def clean_subsection_headings(text: str) -> str:
    """
    Remove 'CHAPTER I:', 'CHAPTER II:', etc. from subsection headings
    within movement families. These become just descriptive titles.

    Before: ## CHAPTER I: WALKING STYLES AND PACES
    After:  ## Walking Styles and Paces
    """
    def clean_heading(match):
        hashes = match.group(1)  # ## or ###
        title = match.group(2).strip()
        # Title case if ALL CAPS
        if title.isupper():
            title = title.title()
        return f'{hashes} {title}'

    # Match ## CHAPTER I: Title or ## CHAPTER II: Title etc.
    pattern = r'^(#{2,3})\s*CHAPTER\s+[IVXLC]+[:\.]?\s*(.+)$'
    text = re.sub(pattern, clean_heading, text, flags=re.MULTILINE | re.IGNORECASE)
    return text

def normalize_main_chapters(text: str) -> str:
    """
    Keep main chapters (I, II, III) but clean up formatting.
    These stay as # CHAPTER I - TITLE format for Vellum.
    """
    def format_main_chapter(match):
        num = match.group(1)  # Roman numeral
        title = match.group(2).strip()
        if title.isupper():
            title = title.title()
        # Convert common Roman numerals
        roman_to_name = {
            'I': 'One', 'II': 'Two', 'III': 'Three',
            'ONE': 'One', 'TWO': 'Two', 'THREE': 'Three'
        }
        # Keep as "Chapter I" style for Vellum
        return f'# Chapter {num}: {title}'

    # Match # CHAPTER I - PRINCIPLES... (main chapters only at H1 level)
    pattern = r'^#\s+CHAPTER\s+([IVXLC]+|ONE|TWO|THREE)\s*[-:]\s*(.+)$'
    text = re.sub(pattern, format_main_chapter, text, flags=re.MULTILINE | re.IGNORECASE)
    return text

def convert_section_breaks(text: str) -> str:
    """Convert --- to *** for Vellum ornamental breaks."""
    return re.sub(r'^---\s*$', '***', text, flags=re.MULTILINE)

def convert_type_labels_to_headings(text: str) -> str:
    """
    Convert **FIRST TYPE:** and **SECOND TYPE:** bold labels to H4 headings.
    Before: **FIRST TYPE: Object Pushing**
    After:  #### First Type: Object Pushing

    Also handles: **FIRST TYPE: Title** (extra text)
    """
    def format_type_heading(match):
        type_label = match.group(1)  # FIRST, SECOND, etc.
        title = match.group(2).strip()
        extra = match.group(3).strip() if match.group(3) else ''
        if extra:
            return f'#### {type_label.title()} Type: {title} {extra}\n'
        return f'#### {type_label.title()} Type: {title}\n'

    # Match **FIRST TYPE: Title** optionally followed by (extra text) and blank line
    pattern = r'^\*\*(FIRST|SECOND|THIRD) TYPE:\s*(.+?)\*\*\s*(.*)\n\n'
    text = re.sub(pattern, format_type_heading, text, flags=re.MULTILINE | re.IGNORECASE)
    return text

def convert_table_to_list(text: str) -> str:
    """
    Convert the problematic multi-line table to a formatted list.
    Pandoc doesn't handle multi-line cells in pipe tables well.
    """
    # Find and replace the specific "Composition of a Complete Training Session" table
    table_pattern = r'\| \*\*FUNDAMENTAL MOVEMENT.*?Group rhythmic walking\s*with song or call \|'

    replacement = """**Session Components:**

**CORE COMPONENT**

1. **Running & Walking** (Warm-up) — Exercise 1, Exercise 2...
2. **Quadrupedal Movement** — Exercise 1, Exercise 2...
3. **Climbing** — Exercise 1, Exercise 2...
4. **Jumping** — Exercise 1, Exercise 2...
5. **Balancing** — Exercise 1, Exercise 2...
6. **Lifting** — Exercise 1, Exercise 2...
7. **Throwing** — Exercise 1, Exercise 2...
8. **Self-Defense** — Exercise 1, Exercise 2...
9. **Running & Walking** (Timed Courses) — Run of... meters (Minimum time...), Walk of... meters (Minimum time...)
10. **Final Walk** (Cooldown) — Slow, free walking for minimum of... meters; Group rhythmic walking with song or call"""

    text = re.sub(table_pattern, replacement, text, flags=re.DOTALL)
    return text

def clean_excessive_whitespace(text: str) -> str:
    """Collapse multiple blank lines to max 2."""
    return re.sub(r'\n{4,}', '\n\n\n', text)

def format_movement_family_titles(text: str) -> str:
    """
    Ensure movement family chapters are title case, not ALL CAPS.
    Before: # WALKING
    After:  # Walking
    """
    movement_families = [
        'WALKING', 'RUNNING', 'JUMPING', 'QUADRUPEDAL MOVEMENT',
        'CLIMBING', 'BALANCE TRAINING', 'LIFTING', 'THROWING', 'SELF-DEFENSE',
        'REPERTOIRE'
    ]
    for family in movement_families:
        # Match H1 or H2/3, force to H1
        pattern = rf'^#+\s+{family}\s*$'
        replacement = f'# {family.title()}'
        text = re.sub(pattern, replacement, text, flags=re.MULTILINE | re.IGNORECASE)
    return text

def promote_numbered_sections(text: str) -> str:
    """
    Promote '### 1. Title' to '## 1. Title'.
    Also '### I. Title' to '## I. Title'.
    Vellum needs H2 for main sections under H1 Chapters.
    """
    # Match ### Number. Title (at start of line)
    pattern_digits = r'^###\s+(\d+\.)'
    text = re.sub(pattern_digits, r'## \1', text, flags=re.MULTILINE)
    
    # Match ### Roman Numeral. Title (I, II, III, IV, V... up to X typically)
    pattern_roman = r'^###\s+([IVX]+\.)'
    text = re.sub(pattern_roman, r'## \1', text, flags=re.MULTILINE)
    
    return text

def clean_redundant_headers(text: str) -> str:
    """
    Remove or demote specific redundant headers.
    """
    # Demote "THE WAVE PATTERN PRINCIPLE" to bold text if it appears as H2
    # This prevents it from cluttering the TOC if it's just a diagram caption
    text = re.sub(r'^##\s+THE WAVE PATTERN PRINCIPLE\s*$', r'**The Wave Pattern Principle**', text, flags=re.MULTILINE)
    
    # Clean up "Repertoire" sub-header if it exists as "# Repertoire" (already handled by main function, 
    # but ensure no "## of Primary Exercises..." follows awkwardly)
    text = re.sub(r'^##\s+of Primary Exercises', r'_Primary Exercises', text, flags=re.MULTILINE)
    
    return text

    return text

def convert_list_items_to_headings(text: str) -> str:
    """
    Convert '1. **Title**' list items to '### 1. Title' headings.
    Also unindents the text blocks following them to avoid code-block rendering.
    This fixes the 'weird bullet points' issue in Vellum.
    """
    lines = text.split('\n')
    new_lines = []
    in_list_block = False
    
    for line in lines:
        # Match 'Number. **Title**' at start of line
        match = re.match(r'^(\d+\.)\s+\*\*(.+?)\*\*$', line)
        if match:
            # Convert to H3 Heading
            new_lines.append(f"### {match.group(1)} {match.group(2)}")
            in_list_block = True
            continue
            
        if in_list_block:
            # Check for blank lines (keep them)
            if not line.strip():
                new_lines.append(line)
                continue
                
            # Check for indented text (4 spaces or tab)
            # We strip the indentation to make it normal body text
            if line.startswith("    ") or line.startswith("\t"):
                new_lines.append(line.lstrip())
                continue
            
            # If we hit a non-indented non-blank line, the block is over
            in_list_block = False
            
        new_lines.append(line)
        
    return '\n'.join(new_lines)


def process_guide_abrege():
    """Main processing pipeline."""
    script_dir = Path(__file__).parent
    input_path = script_dir / INPUT_FILE
    output_path = script_dir / OUTPUT_FILE

    print(f"Reading: {input_path.name}")
    text = input_path.read_text(encoding='utf-8')
    original_len = len(text)

    # Step 1: Remove "# Full Book" title
    text = remove_book_title(text)
    print("  [1] Removed '# Full Book' title")

    # Step 2: Remap image references
    text = remap_images(text)
    print("  [2] Remapped image references to local paths")

    # Step 3: Clean subsection headings (remove CHAPTER I/II/III prefixes)
    text = clean_subsection_headings(text)
    print("  [3] Cleaned subsection headings")

    # Step 4: Format main chapter headings
    text = normalize_main_chapters(text)
    print("  [4] Normalized main chapter headings")

    # Step 5: Format movement family titles
    text = format_movement_family_titles(text)
    print("  [5] Formatted movement family titles")

    # Step 6: Converted section breaks
    text = convert_section_breaks(text)
    print("  [6] Converted section breaks (--- → ***)")

    # Step 7: Convert FIRST/SECOND TYPE labels to H4 headings
    text = convert_type_labels_to_headings(text)
    print("  [7] Converted TYPE labels to H4 headings")

    # Step 8: Promote ### 1. to ## 1. for proper Chapter hierarchy
    text = promote_numbered_sections(text)
    print("  [8] Promoted '### 1.' sections to '## 1.'")

    # Step 9: Convert bold list items to H3 headings (Fix for weird bullets)
    # MUST run after Step 8 to avoid accidental promotion to H2
    text = convert_list_items_to_headings(text)
    print("  [9] Converted list items (1. **Title**) to H3 headings")

    # Step 10: Clean redundant Chapter II headers
    text = clean_redundant_headers(text)
    print("  [10] Cleaned redundant headers")

    # Step 11: Convert problematic table to list
    text = convert_table_to_list(text)
    print("  [11] Converted multi-line table to list format")

    # Step 11: Clean whitespace
    text = clean_excessive_whitespace(text)
    text = text.strip() + '\n'
    print("  [9] Cleaned excessive whitespace")

    # Write output
    output_path.write_text(text, encoding='utf-8')
    final_len = len(text)

    print(f"\nOutput: {output_path.name}")
    print(f"  Original: {original_len:,} chars")
    print(f"  Final:    {final_len:,} chars")
    print(f"  Removed:  {original_len - final_len:,} chars")

    return output_path

if __name__ == "__main__":
    output = process_guide_abrege()
    print(f"\nNext step: Run vellum_prep.py on {output} to generate .docx")
    print(f"  python3 vellum_prep.py {output}")
