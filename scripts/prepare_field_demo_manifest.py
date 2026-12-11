"""Field-test media on the founder's device: sort, list, and (opt-in) cut 30-second previews.

Local only. Nothing it writes is tracked: `field_media/` and `field_preview/` are in .gitignore.
Raw videos and photos never go into the repository.

    python3 scripts/prepare_field_demo_manifest.py --src ~/Movies/fieldtest
        Prints which file belongs to which site (by the file names in docs/FIELD_TEST_LOG.md)
        and writes field_media/manifest.json. Copies nothing.

    python3 scripts/prepare_field_demo_manifest.py --src ~/Movies/fieldtest --sort
        Also copies each file into field_media/<site>/ (originals are left where they are).

    python3 scripts/prepare_field_demo_manifest.py --src ~/Movies/fieldtest --previews
        Also cuts a 30-second, low-resolution preview of each site's first video into
        field_preview/ with ffmpeg, if ffmpeg is installed. Without ffmpeg it says so and stops.

No files found is not an error: it prints what it expected and exits 0.
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "field_media"
PREVIEW = ROOT / "field_preview"

# From docs/FIELD_TEST_LOG.md. File names only: no names, faces or amounts.
SITES = {
    "Dadar_West_Kabutar_Khana": {
        "date": "2026-12-05", "testers": 4, "log_rows": "1-4",
        "files": ["IMG_2443 2.MOV"],
    },
    "Kalyan_Shivaji_Park": {
        "date": "2026-12-05", "testers": 2, "log_rows": "5-6",
        "files": ["IMG_2445 2.MOV", "IMG_2446 2.MOV"],
    },
    "Karjat_Universal_University": {
        "date": "2026-12-08", "testers": 2, "log_rows": "7-8",
        "files": ["IMG_2466.MOV", "IMG_2467.MOV", "IMG_2468.MOV", "IMG_2469.MOV",
                  "IMG_2470.JPG", "IMG_2471.JPG"],
    },
}


def find(src: Path, name: str):
    hits = [p for p in src.rglob("*") if p.is_file() and p.name.lower() == name.lower()]
    return hits[0] if hits else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, help="folder on this device holding the field videos/photos")
    ap.add_argument("--sort", action="store_true", help="copy files into field_media/<site>/")
    ap.add_argument("--previews", action="store_true", help="cut 30 s previews with ffmpeg (opt-in)")
    a = ap.parse_args()

    src = a.src.expanduser() if a.src else None
    if not src or not src.is_dir():
        print("No media folder given or found; nothing to do. Expected files per site:")
        for site, m in SITES.items():
            print(f"  {site} ({m['date']}, {m['testers']} testers): {', '.join(m['files'])}")
        return 0

    manifest = {}
    for site, m in SITES.items():
        found = {f: find(src, f) for f in m["files"]}
        manifest[site] = {k: v for k, v in m.items() if k != "files"}
        manifest[site]["files"] = {f: ("found" if p else "missing") for f, p in found.items()}
        print(f"{site}: " + ", ".join(f"{f} [{'ok' if p else 'missing'}]" for f, p in found.items()))
        if a.sort:
            d = OUT / site
            d.mkdir(parents=True, exist_ok=True)
            for f, p in found.items():
                if p and not (d / p.name).exists():
                    shutil.copy2(p, d / p.name)
        if a.previews:
            vid = next((p for f, p in found.items() if p and p.suffix.lower() == ".mov"), None)
            if not shutil.which("ffmpeg"):
                print("  ffmpeg not installed; skipping previews.")
            elif vid:
                PREVIEW.mkdir(exist_ok=True)
                out = PREVIEW / f"{site}_30s.mp4"
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(vid), "-t", "30",
                                "-vf", "scale=-2:480", "-c:v", "libx264", "-preset", "veryfast",
                                "-crf", "28", "-c:a", "aac", "-b:a", "96k", str(out)], check=False)
                print(f"  preview: {out.relative_to(ROOT)}")

    OUT.mkdir(exist_ok=True)
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(f"Wrote {(OUT / 'manifest.json').relative_to(ROOT)} (git-ignored).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
