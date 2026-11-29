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
    """Format highlighted text for markdown output."""
    return f"> {text}\n" if text else ""

def get_annotation_block(annotation):
    """Format annotation note for markdown output."""
    return f"> \n> > [!note]\n> > {annotation}\n" if annotation else ""

def get_color_line(color):
    """Format annotation color as a standalone line after the block."""
    return f"Color: {color}\n\n" if color else ""
