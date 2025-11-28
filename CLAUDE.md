# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

`yaml2id3` is a Python tool that writes ID3 tags to MP3 files using a YAML configuration file. It supports Makefile-style multi-target rules where multiple patterns can match the same file, with later rules overriding earlier ones.

## Dependencies & Package Management

- **Python**: 3.10+ (managed via `.python-version`)
- **Package Manager**: `uv` (lockfile: `uv.lock`)
- **Key Dependencies**:
  - `mutagen` (1.47.0+): ID3 tag manipulation
  - `pyflp` (2.2.1+): FL Studio project file parsing
  - `pyyaml` (6.0.2+): YAML configuration parsing

Install dependencies:
```bash
uv sync
```

## Running the Tool

The entry point is `main.py`. Run it directly or via the package script:

```bash
python main.py                    # Default: looks for id3file.yaml/yml in CWD
python main.py --v24              # Save as ID3 v2.4 (UTF-8)
python main.py --dry-run          # Show planned writes without modifying files

# Or using the installed script:
yaml2id3
yaml2id3 --v24
yaml2id3 --dry-run
```

## YAML Configuration Format

The tool expects `id3file.yaml` or `id3file.yml` in the current working directory:

```yaml
defaults:
  # Common fields applied to all targets
  artist: "Artist Name"
  albumartist: "Album Artist"

targets:
  "out/track1.mp3":
    title: "Track 1"
    cover: "art/cover1.jpg"

  "out/*.mp3":
    genre: ["Electronic"]
    bpm: 96
```

**Supported metadata keys**: `title`, `artist`, `album`, `albumartist`, `genre`, `track`, `disc`, `date`, `year`, `bpm`, `isrc`, `publisher`, `copyright`, `comment`/`comments`, `lyrics`, `artist_url`/`url`, `urls` (dict), `custom` (dict), `cover` (image path)

## Architecture

### Core Components

1. **Configuration Loading** (`load_yaml_config()` in main.py:203-215):
   - Searches for `id3file.yaml` or `id3file.yml` in CWD
   - Validates YAML structure
   - Returns config path and parsed data

2. **Metadata Merging** (main.py:241-263):
   - Processes targets in YAML order (dict preserves order in Python 3.7+)
   - For each target pattern:
     - Expands glob relative to YAML location
     - Merges metadata with defaults using `merge_dict()`
     - Later targets override earlier ones for the same file (Makefile-style)
   - Final plan maps each MP3 file to its merged metadata

3. **Tag Writing** (`write_from_meta()` in main.py:123-201):
   - Loads existing ID3 tags or creates new header
   - Uses `set_text_frame()` helper for standard text fields
   - Handles special fields:
     - Track/disc: fractional format (e.g., "3/12") via `parse_fractional()`
     - Dates: TDRC/TYER frames from `date` or `year` keys
     - Cover: embeds image with MIME type detection
     - Custom/URL fields: TXXX/WXXX frames
   - Saves as ID3 v2.3 (UTF-16) by default, v2.4 (UTF-8) with `--v24`

### Helper Functions

- `ensure_list()` (main.py:47-53): Normalizes scalar/list to string list
- `pick_date_strings()` (main.py:55-66): Extracts date/year values
- `parse_fractional()` (main.py:68-90): Handles track/disc formats (int, string, or `{no: N, of: Total}`)
- `guess_mime()` (main.py:92-106): MIME type detection for cover art
- `set_text_frame()` (main.py:108-121): Writes ID3 text frames with UTF-8 encoding

## ID3 Version Compatibility

- **Default (v2.3)**: Uses UTF-16 encoding for maximum player compatibility
- **v2.4 mode** (`--v24`): Uses UTF-8 encoding, better for modern players
- Always saves with encoding=3 (UTF-8) for frame text content internally

## Testing

Use `--dry-run` flag to preview all changes without modifying files:
```bash
python main.py --dry-run
```

Output shows planned operations with resolved file paths and ID3 version.
