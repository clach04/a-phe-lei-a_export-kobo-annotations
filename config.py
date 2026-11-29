"""Configuration file for Kobo Annotations Exporter."""

import os
import re
from datetime import datetime

# === DEFAULT SETTINGS ===
DEFAULT_OUTPUT_DIR = os.path.expanduser('~/KoboAnnotations/exports')
DEV_MODE = False  # Set to True to enable debug mode

# === DATABASE PATHS CONFIGURATION ===

# OS-specific database paths
DATABASE_PATHS = {
    'darwin': [  # macOS
        '/Volumes/KOBOeReader/.kobo/KoboReader.sqlite'
    ],
    'linux': [  # Linux
        '/media/{username}/KOBOeReader/.kobo/KoboReader.sqlite',
        '/media/KOBOeReader/.kobo/KoboReader.sqlite'
    ],
    'common': [  # Cross-platform fallback paths
        '~/KoboReader.sqlite',
        # Add your custom paths here:
        # 'E:\\.kobo\\KoboReader.sqlite',  # Example for Windows
    ]
}

# === ANNOTATION COLOR CONFIGURATION ===

# Mapping of the Bookmark.Color integer to color names.
# NOTE: This mapping is an ASSUMPTION based on a Kobo colour device
# (0=Yellow, 1=Pink, 2=Blue, 3=Green). Verify on the device by creating
# one highlight in each colour and re-exporting, then adjust here.
COLOR_NAMES = {
    0: 'Yellow',
    1: 'Pink',
    2: 'Blue',
    3: 'Green',
}

# Emoji shown before the colour name so the colour is visible in HTML
# renderings too. There is no pink square emoji (the square set only
# goes up to purple), so the cherry blossom (U+1F338, Unicode 6.0) is
# used - widely supported and reads as pink. Swap to another glyph here
# if it does not render for you.
COLOR_EMOJI = {
    0: '🟨',
    1: '🌸',
    2: '🟦',
    3: '🟩',
}

# === MARKDOWN STYLE CONFIGURATION ===

# Output styles. The only Obsidian-specific syntax in the output is the
# callout markers ([!quote] / [!note]); the other styles replace them
# with portable Markdown/GFM.
#
#   obsidian - Obsidian callouts (default, kept for upstream compat).
#              Degrades to a plain blockquote elsewhere, with the
#              [!quote]/[!note] text visible.
#   plain    - Pure Markdown: highlights as ordinary blockquotes, notes
#              as a nested blockquote labelled "*Note:*". Renders the
#              same everywhere.
#   gfm      - GitHub Flavored Markdown: highlights as plain blockquotes,
#              notes as a GFM alert ([!NOTE], uppercase). Renders as a
#              blue alert box on GitHub/GitLab, plain blockquote elsewhere.
DEFAULT_STYLE = 'obsidian'
STYLE_ENV_VAR = 'KOBO_EXPORT_STYLE'

MARKDOWN_STYLES = {
    'obsidian': {
        'quote_header': '> [!quote]\n',
        'note_header': '> \n> > [!note]\n',
    },
    'plain': {
        'quote_header': '',
        'note_header': None,  # plain uses an inline "*Note:*" label instead
    },
    'gfm': {
        'quote_header': '',
        'note_header': '> \n> > [!NOTE]\n',
    },
}

# === MARKDOWN FORMAT CONFIGURATION ===

MARKDOWN_FORMAT = {
    "header": "# Annotations - {book}\n\n",
    "book_info_author": "- *Author*: {author}\n",
    "book_info_filename": "- *File*: {filename}\n",
    "exported_on": "*Exported on {date}*\n\n",
    "chapter_heading": "\n## {location}\n\n",
    "annotation_block": (
        "{color_line}"
        "{date_line}"
        "{quote_header}"
        "{text_line}"
        "{annotation_block}"
    )
}

def get_text_line(text):
    """Format highlighted text for markdown output.

    Normalizes \r\n, \r and \n line endings, then prefixes every line with
    '> ' so multi-line highlighted text stays inside the blockquote.
    Blank lines become '>' to keep the quote unbroken.
    """
    if not text:
        return ""
    lines = text.replace('\r\n', '\n').replace('\r', '\n').rstrip('\n').split('\n')
    return '\n'.join(f"> {line}" if line else ">" for line in lines) + '\n'

def get_annotation_block(annotation, style=DEFAULT_STYLE):
    """Format annotation note for markdown output.

    Nested one level deeper ('> > ') inside the note block. Same
    callout-safe handling as get_text_line: line endings are normalized
    and every line is prefixed so multi-line notes stay in the block.
    """
    if not annotation:
        return ""
    lines = annotation.replace('\r\n', '\n').replace('\r', '\n').rstrip('\n').split('\n')
    if style == 'plain':
        # Inline "*Note:*" label on the first line instead of a header.
        first = f"> > *Note:* {lines[0]}" if lines[0] else "> > *Note:*"
        rest = [f"> > {line}" if line else "> >" for line in lines[1:]]
        return "> \n" + '\n'.join([first] + rest) + '\n'
    header = MARKDOWN_STYLES[style]['note_header']
    body = '\n'.join(f"> > {line}" if line else "> >" for line in lines)
    return f"{header}{body}\n"

def get_date_line(date_created):
    """Format an annotation's creation date as a bullet line.

    Emitted right after the colour line, before the quote block. The
    date is stored ISO 8601 (e.g. '2026-05-15T04:13:42.447') and
    rendered as 'YYYY-MM-DD HH:MM'. Returns '' if there is no date or
    it cannot be parsed (raw string kept as fallback).
    """
    if not date_created:
        return ""
    try:
        dt = datetime.fromisoformat(date_created)
        formatted = dt.strftime('%Y-%m-%d %H:%M')
    except ValueError:
        formatted = date_created
    return f"- {formatted}\n"

def clean_author(attribution):
    """Clean an author string from the content table's Attribution.

    Some Kobo metadata literally prefixes 'Author ' (e.g. 'Author Bob
    Guerra', 'Author Rygar') - strip it so the labelled bullet line
    doesn't read '- *Author*: Author Bob Guerra'.
    """
    if not attribution:
        return attribution
    return re.sub(r'(?i)^author\s+', '', attribution).strip() or attribution


def get_color_line(color):
    """Format annotation color as a standalone paragraph.

    Emitted BEFORE the quote block (see MARKDOWN_FORMAT). A leading
    blank line separates it from the previous annotation's blockquote
    (without it the line would be absorbed into the quote as lazy
    continuation when rendered to HTML). No trailing blank line: a
    blockquote can interrupt a paragraph, so the quote still starts a
    new block - this keeps each annotation visually compact.
    """
    if not color:
        return ""
    key = next((k for k, v in COLOR_NAMES.items() if v == color), None)
    emoji = COLOR_EMOJI.get(key, '')
    return f"\n{emoji} Color: {color}\n" if color else ""
