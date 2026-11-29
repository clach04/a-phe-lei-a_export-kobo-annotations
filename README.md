# Kobo Annotations Exporter

This Python script automatically exports all your annotations (highlights and notes) from your Kobo eReader to Markdown files, with one file per book.

## Features

- Extracts highlights and notes from the Kobo database
- Creates individual Markdown files for each book
- Formats annotations in readable Markdown format
- Automatically detects Kobo database on macOS, Linux, and Windows
- Backs up existing export files before creating new ones
- Cross-platform support with intelligent path detection
- Debug mode for troubleshooting database issues

## Requirements

- Python 3.6 or higher
- Your Kobo eReader must have been connected to your computer so that the `KoboReader.sqlite` database is accessible
- No additional dependencies required (uses only Python standard library)

## Installation

1. Clone this repository or download the files `export_kobo_annotations.py` and `config.py`:
   ```bash
   git clone https://github.com/YOUR_USERNAME/export_kobo_annotations.git
   cd export_kobo_annotations
   ```
2. No additional dependency installation required - uses Python standard library only.

## Usage

Run the script from your terminal:

```bash
python3 export_kobo_annotations.py
```

The script automatically detects your operating system (macOS, Linux, Windows) and searches for the `KoboReader.sqlite` database in the most common locations.

Exported Markdown files are saved by default to `~/KoboAnnotations/exports`.

### Command Line Options

- `--output`: Specify a custom output directory for the Markdown files
  ```bash
  python3 export_kobo_annotations.py --output /path/to/your/export/folder
  ```
- `--style`: Markdown output style — `obsidian` (default), `plain`, or `gfm`
  ```bash
  python3 export_kobo_annotations.py --style plain
  # or via environment variable when the flag is not given:
  export KOBO_EXPORT_STYLE=plain
  python3 export_kobo_annotations.py
  ```
  The CLI flag takes precedence over the `KOBO_EXPORT_STYLE` environment variable, which in turn takes precedence over the default (`obsidian`).
- `--verbose`: Display detailed information during export
  ```bash
  python3 export_kobo_annotations.py --verbose
  ```

### Configuration

You can customize the default output path, database search paths, and Markdown format directly in the `config.py` file.

## Database Location (`KoboReader.sqlite`)

The script attempts to automatically locate `KoboReader.sqlite` in the following order:

1. **OS-specific paths**:
   - **macOS**: `/Volumes/KOBOeReader/.kobo/KoboReader.sqlite` (when eReader is connected)
   - **Linux**: `/media/USERNAME/KOBOeReader/.kobo/KoboReader.sqlite` or `/media/KOBOeReader/.kobo/KoboReader.sqlite` (when eReader is connected)
   - **Windows**: Detection varies by system configuration

2. **Common fallback paths**:
   - `~/KoboReader.sqlite` (useful if you copy the database to your home directory)
   - Custom paths defined in `config.py`

**If the database is not found:**

- **Easiest solution**: Copy `KoboReader.sqlite` from your Kobo eReader (located in the `.kobo` folder) to your home directory (`~/KoboReader.sqlite`). The script will find it automatically.
- **Alternative**: Add the correct path to your database in the `DATABASE_PATHS['common']` list in `config.py`.

## Output Format

The script creates one Markdown file per book with the following structure (shown in the default `obsidian` style):

```markdown
# Annotations - Book Title

*Exported on DD/MM/YYYY at HH:MM*

> [!quote] Chapter Location
> Highlighted text from the book
> 
> > [!note]
> > Your personal annotation/note

> [!quote] Another Location
> Another highlighted passage
```

### Output Styles

The only Obsidian-specific syntax in the output is the callout markers
(`[!quote]` / `[!note]`). Two alternative styles replace them with portable
Markdown; everything else (headings, blockquotes) is standard Markdown in all
styles. Select with `--style` or the `KOBO_EXPORT_STYLE` environment variable
(see Command Line Options above).

| Style | Highlight | Annotation note | Renders nicely in |
|---|---|---|---|
| `obsidian` (default) | `> [!quote]` callout | `> > [!note]` callout | Obsidian only — elsewhere a plain blockquote with the marker text visible |
| `plain` | plain blockquote | nested blockquote labelled `> > *Note:*` | any Markdown viewer, identical everywhere |
| `gfm` | plain blockquote | `> > [!NOTE]` GFM alert (uppercase) | GitHub/GitLab (blue alert box); plain blockquote elsewhere |

## Configuration File (`config.py`)

The configuration is organized into clear sections:

### Database Paths
```python
DATABASE_PATHS = {
    'darwin': ['/Volumes/KOBOeReader/.kobo/KoboReader.sqlite'],  # macOS
    'linux': ['/media/{username}/KOBOeReader/.kobo/KoboReader.sqlite'],  # Linux
    'common': ['~/KoboReader.sqlite']  # Cross-platform fallback
}
```

### Settings
- `DEFAULT_OUTPUT_DIR`: Default export directory
- `DEV_MODE`: Enable debug mode to analyze database structure
- `MARKDOWN_FORMAT`: Customize the output format

## Troubleshooting

### Database Not Found
1. **Check connection**: Ensure your Kobo is properly connected and recognized by your OS
2. **Copy database**: Copy `KoboReader.sqlite` to your home directory
3. **Custom path**: Add your database path to `config.py`
4. **Debug mode**: Set `DEV_MODE = True` in `config.py` to analyze database structure

### No Annotations Found
- Verify you have created highlights or notes on your Kobo
- Check that annotations are properly saved in the database
- Use debug mode to inspect database content



## License

This project is licensed under the MIT License.
