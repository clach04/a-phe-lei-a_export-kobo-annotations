#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Kobo Annotations Exporter
========================
Automatically exports all your Kobo highlights and annotations to Markdown files, one per book.
"""

import sqlite3
import os
import re
import argparse
from datetime import datetime
from collections import defaultdict, Counter
import platform

from config import (
    DEFAULT_OUTPUT_DIR, DEV_MODE, MARKDOWN_FORMAT, DATABASE_PATHS, COLOR_NAMES,
    DEFAULT_STYLE, STYLE_ENV_VAR, MARKDOWN_STYLES,
    get_text_line, get_annotation_block, get_color_line, get_date_line,
    clean_author
)

def extract_book_name(content_id):
    """Extract and sanitize book name from ContentID."""
    book_path = content_id.split('!')[0]
    book_file = os.path.basename(book_path)
    book_file = re.sub(r'\.(kepub\.epub|epub|kepub)$', '', book_file, flags=re.IGNORECASE)
    book_file = re.sub(r'[\\/]+', '_', book_file)
    return book_file

def extract_location(content_id=None):
    """Extract a readable chapter/section label from ContentID.

    Handles both Kobo ContentID formats:
      kepub: /mnt/onboard/book.kepub.epub!EPUB!text/ch004.xhtml#frag
      epub:  file:///mnt/onboard/book.epub#(11)EPUB/text/ch004.xhtml#frag
    """
    if not content_id:
        return None

    try:
        if '!' in content_id:
            parts = content_id.split('!')
            if len(parts) <= 2:
                return None
            chapter_path = parts[2]
        else:
            # epub format: the chapter path follows the first '#(NN)' marker
            match = re.search(r'#\(\d+\)', content_id)
            if not match:
                return None
            chapter_path = content_id[match.end():]
            if not chapter_path:
                return None
        chapter_file = chapter_path.split('/')[-1].split('#')[0]
        clean_name = re.sub(r'\.(xhtml|html)$', '', chapter_file, flags=re.IGNORECASE)
        if not clean_name:
            return None

        # Filenames like "Alex-Johnston_C10_EBOOK" encode a chapter number;
        # pad with underscores so the pattern also matches at the edges.
        chapter_match = re.search(r'[_-][Cc](\d+)[_-]', f'_{clean_name}_')
        if chapter_match:
            return f'Chapter {int(chapter_match.group(1))}'

        # No chapter number found (cover, front/back matter, etc.) - fall
        # back to a lightly cleaned-up version of the filename.
        readable = re.sub(r'(?i)ebook', '', clean_name)
        readable = re.sub(r'[_-]+', ' ', readable)
        readable = re.sub(r'\s+', ' ', readable).strip()
        return readable.title() if readable else clean_name
    except Exception:
        pass
    return None

def debug_content_data(cursor):
    """Debug function to analyze database structure and content."""
    print("\n🔍 DEBUG: Database structure")
    print("=" * 60)

    # Get tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()
    print(f"📋 Available tables: {[table[0] for table in tables]}")

    # Find bookmark table
    bookmark_table = None
    for table in tables:
        table_name = table[0]
        if 'bookmark' in table_name.lower():
            bookmark_table = table_name
            break

    if not bookmark_table:
        print("❌ No bookmark table found")
        return

    print(f"📖 Bookmark table found: {bookmark_table}")

    # Show table structure
    cursor.execute(f"PRAGMA table_info({bookmark_table})")
    columns_info = cursor.fetchall()
    print(f"📋 Structure of {bookmark_table}:")
    for col_info in columns_info:
        print(f"  - {col_info[1]} ({col_info[2]})")

    # Show sample annotations
    cursor.execute(f"""
    SELECT * FROM {bookmark_table}
    WHERE (Type = 'highlight' OR Type = 'note')
    AND (Text IS NOT NULL AND Text != '' OR Annotation IS NOT NULL AND Annotation != '')
    ORDER BY DateCreated LIMIT 5
    """)

    columns = [description[0] for description in cursor.description]
    bookmarks = cursor.fetchall()
    print(f"\n📝 SAMPLE ANNOTATIONS ({len(bookmarks)} shown, limited to 5):")

    for i, row in enumerate(bookmarks, 1):
        print(f"\n📝 Annotation #{i}:")
        print("-" * 40)
        for col, value in zip(columns, row):
            # Show all columns and their values (including NULL/empty ones)
            if value is not None:
                print(f"  {col}: {value}")
            else:
                print(f"  {col}: [NULL]")
        print("-" * 40)

def sanitize_filename(name):
    """Remove invalid characters from filename."""
    return re.sub(r'[\\/:*?"<>|]', '_', name)

def find_kobo_database():
    """Find the Kobo database by checking OS-specific and common paths."""
    paths_to_check = []
    os_type = platform.system().lower()

    # Add OS-specific paths
    if os_type in DATABASE_PATHS:
        paths_to_check.extend(DATABASE_PATHS[os_type])

    # Add common/fallback paths
    paths_to_check.extend(DATABASE_PATHS['common'])

    # Expand paths and handle username substitution
    expanded_paths = []
    current_username = None

    for path in paths_to_check:
        if '{username}' in path:
            if current_username is None:
                try:
                    current_username = os.getlogin()
                except OSError:
                    current_username = ""
            if current_username:
                path = path.replace('{username}', current_username)
            else:
                continue  # Skip paths requiring username if unavailable

        expanded_path = os.path.expanduser(path)
        if expanded_path not in expanded_paths:
            expanded_paths.append(expanded_path)

    # Check for existing database
    for path in expanded_paths:
        if os.path.exists(path):
            return path, expanded_paths

    return None, expanded_paths

def create_output_directory(output_dir):
    """Create output directory and test write permissions."""
    try:
        os.makedirs(output_dir, exist_ok=True)
        test_file = os.path.join(output_dir, '.test_write')
        with open(test_file, 'w') as f:
            f.write('test')
        os.remove(test_file)
        return True
    except (OSError, PermissionError) as e:
        print(f"❌ Cannot create or write to directory: {output_dir}")
        print(f"   Error: {e}")
        return False

def backup_file_if_exists(filepath):
    """Create backup of existing file with incremental counter."""
    if not os.path.exists(filepath):
        return

    backup_counter = 1
    base = os.path.splitext(filepath)[0]
    ext = os.path.splitext(filepath)[1]
    backup_filepath = f"{base}_backup_{backup_counter}{ext}"

    while os.path.exists(backup_filepath):
        backup_counter += 1
        backup_filepath = f"{base}_backup_{backup_counter}{ext}"

    try:
        os.rename(filepath, backup_filepath)
        print(f"💾 Existing file backed up: {os.path.basename(backup_filepath)}")
    except OSError as e:
        print(f"⚠️  Could not backup {os.path.basename(filepath)}: {e}")

def export_book_to_markdown(book, annotations, output_dir, style=DEFAULT_STYLE,
                            title_counts=None, verbose=False):
    """Export a single book's annotations to markdown file, grouped by chapter."""
    safe_book = sanitize_filename(book)
    # Disambiguate duplicate titles: when several books share a title
    # (e.g. multiple versions of the same handbook), each export would
    # otherwise overwrite the same <title>.md. Only then append the
    # source filename, which is unique per book.
    if (title_counts or {}).get(book, 1) > 1 and annotations and annotations[0].get('filename'):
        filename = annotations[0]['filename']
        safe_file = sanitize_filename(os.path.splitext(filename)[0])
        safe_book = f"{safe_book} ({safe_file})"
    filepath = os.path.join(output_dir, f"{safe_book}.md")
    backup_file_if_exists(filepath)
    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(MARKDOWN_FORMAT['header'].format(book=book))
            first = annotations[0]
            author = first.get('author')
            filename = first.get('filename')
            if author:
                f.write(MARKDOWN_FORMAT['book_info_author'].format(author=author))
            if filename:
                f.write(MARKDOWN_FORMAT['book_info_filename'].format(filename=filename))
            f.write('\n')
            f.write(MARKDOWN_FORMAT['exported_on'].format(date=datetime.now().strftime('%d/%m/%Y at %H:%M')))
            current_location = None
            for ann in annotations:
                location = ann.get('location') or 'Unknown location'
                if location != current_location:
                    f.write(MARKDOWN_FORMAT['chapter_heading'].format(location=location))
                    current_location = location
                text = ann.get('text', '').strip()
                annotation = ann.get('annotation', '').strip()
                color = ann.get('color')
                date_created = ann.get('date_created')
                text_line = get_text_line(text) if text else ''
                annotation_block = get_annotation_block(annotation, style)
                color_line = get_color_line(color)
                date_line = get_date_line(date_created)
                quote_header = MARKDOWN_STYLES[style]['quote_header']
                if text_line and quote_header:
                    f.write(color_line)
                    f.write(date_line)
                    f.write(quote_header)
                    color_line = ''
                    date_line = ''
                f.write(MARKDOWN_FORMAT['annotation_block'].format(
                    quote_header='',
                    text_line=text_line,
                    annotation_block=annotation_block,
                    color_line=color_line,
                    date_line=date_line
                ))
        print(f"✅ Exported: {safe_book}.md ({len(annotations)} annotations)")
        if verbose:
            print(f"   File: {filepath}")
        return True
    except Exception as e:
        print(f"❌ Error writing file {safe_book}.md: {e}")
        return False

def get_database_connection(db_path):
    """Establish connection to the Kobo database."""
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        return conn, cursor
    except sqlite3.Error as e:
        print(f"❌ Database connection error: {e}")
        return None, None

def find_bookmark_table(cursor):
    """Find the bookmark table in the database."""
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [table[0] for table in cursor.fetchall()]
    bookmark_table = next((table for table in tables if 'bookmark' in table.lower()), None)
    if not bookmark_table:
        print("❌ No bookmark table found in database")
        print(f"📋 Available tables: {tables}")
    return bookmark_table

def get_total_books_count(cursor):
    """Get total number of books in the library."""
    try:
        cursor.execute("SELECT COUNT(DISTINCT ContentID) FROM content WHERE ContentType = 6")
        return cursor.fetchone()[0]
    except sqlite3.Error:
        return 0

def get_book_titles(cursor):
    """Map VolumeID to book title, read from content table's book-level rows."""
    cursor.execute("SELECT ContentID, Title FROM content WHERE ContentType = 6")
    return {content_id: title for content_id, title in cursor.fetchall() if title}

def get_book_info(cursor):
    """Map VolumeID to (author, filename) from the content table.

    Attribution holds the author (may be None); the filename is taken
    from the ContentID's last path segment. Used for the per-book
    header line - especially to disambiguate duplicate titles.
    """
    cursor.execute("SELECT ContentID, Attribution FROM content WHERE ContentType = 6")
    info = {}
    for content_id, attribution in cursor.fetchall():
        if content_id in info:
            continue
        filename = os.path.basename(content_id.split('!')[0])
        info[content_id] = (clean_author(attribution), filename)
    return info

def get_chapter_order(cursor):
    """Map chapter ContentID to VolumeIndex, the epub's true spine order."""
    cursor.execute("SELECT ContentID, VolumeIndex FROM content WHERE ContentType = 9")
    return dict(cursor.fetchall())

def _is_filename_title(title):
    """True for content rows whose 'title' is really a file path.

    kepub content rows carry values like 'text/ch010.xhtml' instead of
    real titles: they contain a '/' and no spaces. Real titles with a
    slash (e.g. 'Gunship/Scout Helicopter') are kept.
    """
    if not title:
        return True
    if title.lower().endswith(('.xhtml', '.html')):
        return True
    return '/' in title and ' ' not in title

def get_chapter_titles(cursor):
    """Map chapter ContentID to its human-readable title from the content table."""
    cursor.execute("SELECT ContentID, Title FROM content WHERE ContentType = 9")
    return {content_id: title for content_id, title in cursor.fetchall()
            if not _is_filename_title(title)}

def get_chapter_tail(content_id):
    """Extract the book-independent chapter path from a ContentID.

    Kobo stores two ContentID formats for the same chapter:
      kepub: /mnt/onboard/book.kepub.epub!EPUB!text/ch010.xhtml#frag
      epub:  file:///mnt/onboard/book.epub#(5)EPUB/text/ch010.xhtml#frag
    The tail after the book path is identical apart from '!' vs '/' as
    the separator, so normalizing on it lets a kepub annotation pick up
    the chapter title recorded for the epub twin of the same book.
    """
    if '!' in content_id:
        return content_id.split('!', 1)[1].replace('!', '/')
    match = re.search(r'#\(\d+\)', content_id)
    if match:
        return content_id[match.end():]
    return None

def get_chapter_titles_by_tail(cursor):
    """Map normalized chapter tail to title, keeping only unambiguous tails.

    If two different books record different titles for the same tail,
    the tail is dropped from the index (it would be a guess).
    """
    cursor.execute("SELECT ContentID, Title FROM content WHERE ContentType = 9")
    tails = {}
    for content_id, title in cursor.fetchall():
        if _is_filename_title(title):
            continue
        tail = get_chapter_tail(content_id)
        if tail:
            tails.setdefault(tail, set()).add(title)
    return {tail: next(iter(titles)) for tail, titles in tails.items()
            if len(titles) == 1}

def process_annotations(cursor, bookmark_table):
    """Process and group annotations by book, in reading order."""
    book_titles = get_book_titles(cursor)
    book_info = get_book_info(cursor)
    chapter_order = get_chapter_order(cursor)
    chapter_titles = get_chapter_titles(cursor)
    chapter_titles_by_tail = get_chapter_titles_by_tail(cursor)
    cursor.execute(f"""
    SELECT VolumeID, ContentID, Text, Annotation, DateCreated, Color
    FROM {bookmark_table}
    WHERE (Type = 'highlight' OR Type = 'note')
    AND (Text IS NOT NULL AND Text != '' OR Annotation IS NOT NULL AND Annotation != '')
    """)
    rows = cursor.fetchall()
    rows.sort(key=lambda row: (chapter_order.get(row[1], float('inf')), row[4] or ''))
    grouped = defaultdict(list)
    for volume_id, content_id, text, annotation, date_created, color in rows:
        book = book_titles.get(volume_id) or extract_book_name(content_id)
        author, filename = book_info.get(volume_id, (None, None))
        # Chapter label: prefer the real chapter title from the content
        # table (exact ContentID match, then normalized tail match for
        # kepub↔epub twins), fall back to the filename heuristic for
        # databases without chapter rows.
        location = (chapter_titles.get(content_id)
                    or chapter_titles_by_tail.get(get_chapter_tail(content_id))
                    or extract_location(content_id))
        # Key by (title, volume_id): different books can share a title,
        # and grouping by title alone would merge their annotations
        # into one file.
        grouped[(book, volume_id)].append({
            'text': text.strip() if text else '',
            'annotation': annotation.strip() if annotation else '',
            'location': location,
            'date_created': date_created,
            'color': COLOR_NAMES.get(color) if color is not None else None,
            'author': author,
            'filename': filename,
        })
    return grouped, len(rows)

def display_statistics(total_books, books_with_annotations, total_annotations, grouped):
    """Display library statistics and annotation summary."""
    print(f"📊 Analysis results:")
    print(f"   📚 Total library: {total_books} book(s)")
    print(f"   ✨ Books with annotations: {books_with_annotations} book(s)")
    print(f"   📝 Total annotations: {total_annotations}")
    if total_books > 0:
        percentage = (books_with_annotations / total_books) * 100
        print(f"   📈 Annotation rate: {percentage:.1f}% of your library")
    if books_with_annotations > 0:
        print(f"\n📖 Details by book:")
        for (book, _volume_id), annotations in grouped.items():
            print(f"   • {book} : {len(annotations)} annotation(s)")

def export_all_books(grouped, output_dir, style=DEFAULT_STYLE, verbose=False):
    """Export all books with annotations to markdown files."""
    print(f"\n📤 Export in progress...")
    # Count distinct books sharing a title, to detect collisions
    title_counts = Counter(book for (book, _volume_id) in grouped)
    success_count = 0
    for (book, _volume_id), annotations in grouped.items():
        if export_book_to_markdown(book, annotations, output_dir, style,
                                   title_counts, verbose):
            success_count += 1
    return success_count

def main():
    """Main function to export Kobo annotations."""
    parser = argparse.ArgumentParser(
        description='Export Kobo annotations to Markdown files',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        '--output',
        type=str,
        default=DEFAULT_OUTPUT_DIR,
        help=f'Output folder (default: {DEFAULT_OUTPUT_DIR})'
    )
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Verbose output'
    )
    parser.add_argument(
        '--db',
        type=str,
        default=None,
        help='Full path to the Kobo database (e.g. ~/KoboReader.sqlite). '
             'Overrides automatic database discovery.'
    )
    parser.add_argument(
        '--style',
        type=str,
        default=None,
        choices=sorted(MARKDOWN_STYLES),
        help='Markdown output style: obsidian (Obsidian callouts, default), '
             'plain (portable Markdown blockquotes), or gfm (GitHub alert '
             'for notes). Falls back to the {} env var, then obsidian.'
             .format(STYLE_ENV_VAR)
    )
    args = parser.parse_args()

    # Resolve output style: CLI flag > env var > default (obsidian)
    style = args.style or os.environ.get(STYLE_ENV_VAR, '').strip().lower() or DEFAULT_STYLE
    if style not in MARKDOWN_STYLES:
        print(f"❌ Unknown style: {style!r} (from {STYLE_ENV_VAR})")
        print(f"   Valid styles: {', '.join(sorted(MARKDOWN_STYLES))}")
        return False
    if args.verbose:
        print(f"🎨 Markdown style: {style}")

    # Locate database: explicit --db path takes precedence over auto-discovery
    if args.db:
        db_path = os.path.expanduser(args.db)
        if not os.path.exists(db_path):
            print(f"❌ Database not found at the specified path: {db_path}")
            print("💡 Check the path and try again, or omit --db to use automatic discovery.")
            return False
        if args.verbose:
            print(f"📁 Using database from --db argument: {db_path}")
    else:
        db_path, checked_paths_for_db = find_kobo_database()
        if not db_path:
            print("❌ Kobo database not found.")
            print("💡 Suggestions:")
            print("   - Make sure your Kobo eReader is connected via USB")
            print("   - Copy KoboReader.sqlite to your home directory (~/KoboReader.sqlite)")
            print("   - Add custom paths to DATABASE_PATHS['common'] in config.py")
            print("   - Or pass the full path explicitly with --db")
            print("\n🔍 Searched locations:")
            for path in checked_paths_for_db:
                print(f"   - {path}")
            return False

    # Setup output directory
    output_dir = os.path.expanduser(args.output)
    if not create_output_directory(output_dir):
        return False

    if args.verbose:
        print(f"📁 Database: {db_path}")
        print(f"📁 Output folder: {output_dir}")

    # Connect to database
    print("🔍 Connecting to Kobo database...")
    print(f"   ➡️ Using database at: {db_path}")
    conn, cursor = get_database_connection(db_path)
    if not conn:
        return False

    try:
        bookmark_table = find_bookmark_table(cursor)
        if not bookmark_table:
            return False

        # Debug mode check
        if DEV_MODE:
            debug_content_data(cursor)
            return True

        # Process annotations
        print("📚 Extracting annotations...")
        grouped, total_annotations = process_annotations(cursor, bookmark_table)
        total_books = get_total_books_count(cursor)
        books_with_annotations = len(grouped)

        # Display statistics
        display_statistics(total_books, books_with_annotations, total_annotations, grouped)

        # Export files
        if books_with_annotations > 0:
            success_count = export_all_books(grouped, output_dir, style, args.verbose)
            print(f"\n🎉 Export complete! {success_count}/{books_with_annotations} files exported")
            print(f"📁 Files saved in: {output_dir}")
        else:
            print("ℹ️  No annotations found in your library")
            print("💡 Tip: Make sure you have created highlights or notes on your Kobo")

        return True

    except sqlite3.Error as e:
        print(f"❌ Database access error: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False
    finally:
        if conn:
            try:
                conn.close()
            except sqlite3.Error as e:
                print(f"⚠️  Error closing database: {e}")

if __name__ == "__main__":
    print("=" * 50)
    print("📖 KOBO ANNOTATIONS EXPORTER")
    print("=" * 50)
    success = main()
    if not success:
        exit(1)