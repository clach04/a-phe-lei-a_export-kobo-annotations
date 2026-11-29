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
        'quote_header': '> [!quote] {location}\n',
        'note_header': '> \n> > [!note]\n',
    },
    'plain': {
        'quote_header': '> {location}\n',
        'note_header': None,  # plain uses an inline "*Note:*" label instead
    },
    'gfm': {
        'quote_header': '> {location}\n',
        'note_header': '> \n> > [!NOTE]\n',
    },
}

# === MARKDOWN FORMAT CONFIGURATION ===

MARKDOWN_FORMAT = {
    "header": "# Annotations - {book}\n\n",
    "exported_on": "*Exported on {date}*\n\n",
    "annotation_block": (
        "{quote_header}"
        "{text_line}"
        "{annotation_block}\n"
    )
}

def get_text_line(text):
    """Format highlighted text for markdown output."""
    return f"> {text}\n" if text else ""

def get_annotation_block(annotation, style=DEFAULT_STYLE):
    """Format annotation note for markdown output."""
    if not annotation:
        return ""
    if style == 'plain':
        return f"> \n> > *Note:* {annotation}\n"
    header = MARKDOWN_STYLES[style]['note_header']
    return f"{header}> > {annotation}\n"
