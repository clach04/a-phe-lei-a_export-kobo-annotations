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

# === MARKDOWN FORMAT CONFIGURATION ===

MARKDOWN_FORMAT = {
    "header": "# Annotations - {book}\n\n",
    "exported_on": "*Exported on {date}*\n\n",
    "chapter_heading": "## {location}\n\n",
    "annotation_block": (
        "> [!quote]\n"
        "{text_line}"
        "{annotation_block}"
        "{color_line}"
    )
}

def get_text_line(text):
    """Format highlighted text for markdown output.

    Normalizes \r\n, \r and \n line endings, then prefixes every line with
    '> ' so multi-line highlighted text stays inside the [!quote] callout.
    Blank lines become '>' to keep the callout unbroken.
    """
    if not text:
        return ""
    lines = text.replace('\r\n', '\n').replace('\r', '\n').rstrip('\n').split('\n')
    return '\n'.join(f"> {line}" if line else ">" for line in lines) + '\n'

def get_annotation_block(annotation):
    """Format annotation note for markdown output."""
    return f"> \n> > [!note]\n> > {annotation}\n" if annotation else ""

def get_color_line(color):
    """Format annotation color as a standalone line after the block."""
    return f"Color: {color}\n\n" if color else ""
    """Format annotation note for markdown output.

    Same callout-safe handling as get_text_line, but nested one level
    deeper ('> > ') inside the [!note] callout.
    """
    if not annotation:
        return ""
    lines = annotation.replace('\r\n', '\n').replace('\r', '\n').rstrip('\n').split('\n')
    body = '\n'.join(f"> > {line}" if line else "> >" for line in lines)
    return f"> \n> > [!note]\n{body}\n"
