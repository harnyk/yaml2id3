# yaml2id3

Write ID3 tags to MP3 files using a multi-target YAML configuration file.

## Features

- **Makefile-style rules**: Multiple patterns can match the same file, with later rules overriding earlier ones
- **Glob pattern support**: Use wildcards to apply metadata to multiple files at once
- **Flexible metadata**: Support for all common ID3 tags including cover art
- **ID3 version control**: Save as v2.3 (UTF-16, maximum compatibility) or v2.4 (UTF-8)
- **Dry-run mode**: Preview changes before applying them

## Installation

### Using uvx (recommended)

Run directly without installation:
```bash
uvx --from git+https://github.com/harnyk/yaml2id3.git yaml2id3 --help
```

### Install as a persistent tool

```bash
uv tool install git+https://github.com/harnyk/yaml2id3.git
yaml2id3 --help
```

### Install from source

```bash
git clone https://github.com/harnyk/yaml2id3.git
cd yaml2id3
uv sync
```

## Usage

Create an `id3file.yaml` or `id3file.yml` file in your working directory:

```yaml
defaults:
  artist: "Artist Name"
  albumartist: "Album Artist"
  album: "Album Title"
  year: 2024

targets:
  "out/track1.mp3":
    title: "Track 1"
    track: 1
    cover: "art/cover.jpg"

  "out/track2.mp3":
    title: "Track 2"
    track: 2

  "out/*.mp3":
    genre: ["Electronic", "Dance"]
    bpm: 128
```

Then run:

```bash
yaml2id3                  # Apply tags to MP3 files
yaml2id3 --dry-run        # Preview changes without modifying files
yaml2id3 --v24            # Save as ID3 v2.4 (UTF-8) instead of v2.3 (UTF-16)
```

## Configuration Format

### Supported Metadata Fields

- **Basic**: `title`, `artist`, `album`, `albumartist`, `genre`
- **Track info**: `track`, `disc` (supports `"3/12"` or `{no: 3, of: 12}` format)
- **Dates**: `date` (YYYY-MM-DD), `year`
- **Technical**: `bpm`, `isrc`
- **Credits**: `publisher`, `copyright`
- **Text**: `comment`/`comments`, `lyrics`
- **URLs**: `artist_url`/`url`, `urls` (dict of description: url)
- **Custom**: `custom` (dict of key: value pairs for TXXX frames)
- **Cover art**: `cover` (path to image file)

### Pattern Matching

Glob patterns are expanded relative to the YAML file location. Later rules override earlier ones:

```yaml
defaults:
  artist: "Default Artist"

targets:
  "album/*.mp3":        # Applies to all MP3s in album/
    album: "My Album"

  "album/bonus*.mp3":   # Overrides album for bonus tracks
    album: "My Album (Bonus Edition)"
```

### Cover Art

Supports JPEG, PNG, GIF, and WebP formats:

```yaml
targets:
  "out/*.mp3":
    cover: "artwork/cover.jpg"  # Relative to YAML file location
```

## Requirements

- Python 3.10+
- Dependencies: `mutagen`, `pyyaml`

## License

MIT