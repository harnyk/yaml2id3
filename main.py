#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
yaml2id3 — write ID3 tags to MP3 files from a multi-target YAML, Makefile-style.

Usage:
  yaml2id3                  # looks for id3file.yaml or id3file.yml in CWD
  yaml2id3 --v24            # save as ID3 v2.4 (UTF-8)
  yaml2id3 --dry-run        # show planned writes without modifying files

YAML format:
  defaults: { ...common fields... }
  targets:
    "out/track1.mp3":
      title: "Track 1"
      cover: "art/cover1.jpg"
    "out/*.mp3":
      genre: ["Electronic"]
      bpm: 96

Notes:
  - Requires: pyyaml, mutagen
      pip install pyyaml mutagen
  - By default saves ID3 v2.3 (UTF-16) for maximum player compatibility.
    Use --v24 to save ID3 v2.4 (UTF-8).
  - Keys you can use: title, artist, album, albumartist, genre, track, disc,
    date (YYYY[-MM[-DD]]), year, bpm, isrc, publisher, copyright,
    comment/comments, lyrics, artist_url/url, urls:{desc:url}, custom:{k:v},
    cover (path to image).
"""

import argparse
import mimetypes
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, OrderedDict
import yaml
from mutagen.id3 import ID3
from mutagen.id3._util import ID3NoHeaderError
from mutagen.id3._frames import (
    TIT2, TPE1, TALB, TPE2, TCON, TRCK, TPOS, TDRC, TYER,
    COMM, USLT, TCOM, TPUB, TBPM, TSRC, WOAR, WXXX, TXXX, APIC
)

# ----------------------------- Helpers --------------------------------- #

def ensure_list(v: Any) -> list[str]:
    """Normalize scalar or list to a list of strings."""
    if v is None:
        return []
    if isinstance(v, (list, tuple)):
        return [str(x) for x in v if x is not None]
    return [str(v)]

def pick_date_strings(meta: Dict[str, Any]) -> list[str]:
    """Build possible date strings for TDRC/TYER."""
    date = str(meta.get("date", "")).strip()
    year = meta.get("year", None)
    if date:
        return [date]
    if year is not None:
        try:
            return [str(int(year))]
        except Exception:
            pass
    return []

def parse_fractional(value: Any) -> str | None:
    """
    Normalize track/disc to 'n/total' string if possible.
    Accepts int, 'n', 'n/total', or {'no': n, 'of': total}.
    """
    if value is None:
        return None
    if isinstance(value, int):
        return f"{value}"
    if isinstance(value, str):
        v = value.strip()
        return v or None
    if isinstance(value, dict):
        n = value.get("no", None)
        total = value.get("of", None)
        if n is None and total is None:
            return None
        if n is None:
            return f"0/{total}"
        if total is None:
            return f"{n}"
        return f"{n}/{total}"
    return None

def guess_mime(path: Path) -> str:
    """Guess MIME type for cover art; default to image/jpeg if unknown."""
    mime, _ = mimetypes.guess_type(str(path))
    if mime:
        return mime
    ext = path.suffix.lower()
    if ext in (".jpg", ".jpeg"):
        return "image/jpeg"
    if ext == ".png":
        return "image/png"
    if ext == ".gif":
        return "image/gif"
    if ext == ".webp":
        return "image/webp"  # Many players don't show WebP; avoid if possible.
    return "image/jpeg"

def set_text_frame(tags: ID3, frame_id: str, values: Iterable[str]):
    """Set a text frame (UTF-8 content), overwriting existing values."""
    values = [v for v in (s.strip() for s in values) if v]
    if not values:
        return
    frame_cls = {
        "TIT2": TIT2, "TPE1": TPE1, "TALB": TALB, "TPE2": TPE2,
        "TCON": TCON, "TRCK": TRCK, "TPOS": TPOS, "TDRC": TDRC,
        "TYER": TYER, "TCOM": TCOM, "TPUB": TPUB, "TBPM": TBPM,
        "TSRC": TSRC,
    }.get(frame_id)
    if not frame_cls:
        return
    tags.setall(frame_id, [frame_cls(encoding=3, text=values)])

def write_from_meta(mp3_path: Path, meta: Dict[str, Any], *, v24: bool, base_dir: Path, dry_run: bool):
    """Write ID3 tags to an MP3 according to merged metadata."""
    rel = mp3_path.relative_to(Path.cwd()) if mp3_path.is_absolute() else mp3_path
    try:
        tags = ID3(str(mp3_path))
    except ID3NoHeaderError:
        tags = ID3()

    # Basic text fields
    set_text_frame(tags, "TIT2", ensure_list(meta.get("title")))
    set_text_frame(tags, "TALB", ensure_list(meta.get("album")))
    set_text_frame(tags, "TPE1", ensure_list(meta.get("artist")))
    set_text_frame(tags, "TPE2", ensure_list(meta.get("albumartist")))
    set_text_frame(tags, "TCON", ensure_list(meta.get("genre")))

    trk = parse_fractional(meta.get("track"))
    if trk:
        set_text_frame(tags, "TRCK", [trk])
    dsc = parse_fractional(meta.get("disc"))
    if dsc:
        set_text_frame(tags, "TPOS", [dsc])

    date_values = pick_date_strings(meta)
    if date_values:
        set_text_frame(tags, "TDRC", date_values)

    if meta.get("bpm") is not None:
        set_text_frame(tags, "TBPM", [str(meta["bpm"])])
    if meta.get("isrc"):
        set_text_frame(tags, "TSRC", [str(meta["isrc"])])
    if meta.get("publisher"):
        set_text_frame(tags, "TPUB", ensure_list(meta["publisher"]))

    comment = meta.get("comment") or meta.get("comments")
    if comment:
        tags.setall("COMM", [COMM(encoding=3, lang="eng", desc="", text=str(comment))])

    lyrics = meta.get("lyrics")
    if lyrics:
        tags.setall("USLT", [USLT(encoding=3, lang="eng", desc="", text=str(lyrics))])

    if meta.get("url") or meta.get("artist_url"):
        url_val = str(meta.get("artist_url") or meta.get("url"))
        if url_val.strip():
            tags.setall("WOAR", [WOAR(url=url_val)])

    urls = meta.get("urls", {})
    if isinstance(urls, dict):
        for desc, url in urls.items():
            if url:
                tags.setall("WXXX:" + str(desc), [WXXX(encoding=3, desc=str(desc), url=str(url))])

    custom = meta.get("custom", {})
    if isinstance(custom, dict):
        for key, value in custom.items():
            if value is None:
                continue
            tags.setall("TXXX:" + str(key), [TXXX(encoding=3, desc=str(key), text=str(value))])

    cover = meta.get("cover")
    if cover:
        cover_path = (base_dir / cover).resolve() if not Path(cover).is_absolute() else Path(cover)
        if not cover_path.is_file():
            print(f"[WARN] {rel}: cover not found: {cover_path}", file=sys.stderr)
        else:
            mime = guess_mime(cover_path)
            try:
                data = cover_path.read_bytes()
                tags.setall("APIC", [APIC(encoding=3, mime=mime, type=3, desc="Cover", data=data)])
            except Exception as e:
                print(f"[WARN] {rel}: failed to embed cover: {e}", file=sys.stderr)

    if dry_run:
        print(f"[PLAN] {rel}  (ID3 v2.{4 if v24 else 3})")
        return

    v2 = 4 if v24 else 3
    tags.save(str(mp3_path), v2_version=v2)
    print(f"[OK] {rel}: saved ID3 v2.{v2}")

def load_yaml_config() -> tuple[Path, Dict[str, Any]]:
    """Find and load id3file.yaml/yml from CWD."""
    for name in ("id3file.yaml", "id3file.yml"):
        p = Path(name)
        if p.exists():
            with open(p, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f) or {}
            if not isinstance(data, dict):
                print("ERROR: YAML root must be a mapping (key: value).", file=sys.stderr)
                sys.exit(1)
            return p.resolve(), data
    print("ERROR: id3file.yaml or id3file.yml not found in current directory.", file=sys.stderr)
    sys.exit(1)

def merge_dict(a: Dict[str, Any], b: Dict[str, Any]) -> Dict[str, Any]:
    """
    Shallow merge two dicts: keys from b overwrite a.
    This is enough for our flat metadata structure.
    """
    out = dict(a)
    out.update({k: v for k, v in b.items() if v is not None})
    return out

def main():
    ap = argparse.ArgumentParser(description="Write ID3 to MP3s using a multi-target YAML file.")
    ap.add_argument("--v24", action="store_true", help="Save as ID3 v2.4 (UTF-8). Default is v2.3 (UTF-16).")
    ap.add_argument("--dry-run", action="store_true", help="Show planned writes without modifying files.")
    args = ap.parse_args()

    yaml_path, cfg = load_yaml_config()
    base_dir = yaml_path.parent

    defaults = cfg.get("defaults", {}) or {}
    targets = cfg.get("targets", {}) or {}
    if not isinstance(targets, dict):
        print("ERROR: 'targets' must be a mapping of 'pattern -> metadata'.", file=sys.stderr)
        sys.exit(1)

    # Build plan: for each target pattern (in YAML order), expand glob and merge metadata.
    # Later rules override earlier rules for the same file (Makefile-ish).
    plan: Dict[Path, Dict[str, Any]] = {}

    # Python 3.7+ preserves YAML mapping order via dict; PyYAML also preserves.
    for pattern, meta in targets.items():
        if not isinstance(meta, dict):
            print(f"ERROR: target '{pattern}' value must be a mapping.", file=sys.stderr)
            sys.exit(1)

        # Expand glob relative to YAML location
        pattern_path = base_dir / pattern
        matched = list(pattern_path.parent.glob(pattern_path.name))
        if not matched:
            print(f"[WARN] no files matched: {pattern}", file=sys.stderr)
            continue

        for mp3 in matched:
            if mp3.suffix.lower() != ".mp3" or not mp3.exists():
                print(f"[WARN] skip non-mp3 or missing: {mp3}", file=sys.stderr)
                continue
            current = plan.get(mp3, merge_dict(defaults, {}))
            plan[mp3] = merge_dict(current, meta)

    if not plan:
        print("Nothing to do (no targets matched).", file=sys.stderr)
        sys.exit(2)

    # Apply
    for mp3, meta in plan.items():
        write_from_meta(mp3, meta, v24=args.v24, base_dir=base_dir, dry_run=args.dry_run)

if __name__ == "__main__":
    main()
