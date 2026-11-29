"""Configuration file for Kobo Annotations Exporter."""

import os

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

# === MARKDOWN FORMAT CONFIGURATION ===

MARKDOWN_FORMAT = {
    "header": "# Annotations - {book}\n\n",
    "exported_on": "*Exported on {date}*\n\n",
    "annotation_block": (
        "{color_line}"
        "> [!quote] {location}\n"
        "{text_line}"
        "{annotation_block}"
    )
}

def get_text_line(text):
    """Format highlighted text for markdown output."""
    return f"> {text}\n" if text else ""

def get_annotation_block(annotation):
    """Format annotation note for markdown output."""
    return f"> \n> > [!note]\n> > {annotation}\n" if annotation else ""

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
