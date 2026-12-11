# Field proof at the table: runbook

The field-test videos and photos stay on the founder's device. They are never committed to this repository. Media files (`*.MOV`, `*.mp4`, `*.m4a`, `*.HEIC`, `*.wav`) and the `field_media/` and `field_preview/` folders are git-ignored. The index lives in [FIELD_TEST_LOG.md](FIELD_TEST_LOG.md).

## Folders on the device

| Folder | Date | Testers | Log rows | Files |
|---|---|---|---|---|
| `Dadar_West_Kabutar_Khana` | 5 Dec 2026 | 4 | 1–4 | IMG_2443 2.MOV |
| `Kalyan_Shivaji_Park` | 5 Dec 2026 | 2 | 5–6 | IMG_2445 2.MOV, IMG_2446 2.MOV |
| `Karjat_Universal_University` | 8 Dec 2026 | 2 | 7–8 | IMG_2466–IMG_2469.MOV, IMG_2470–IMG_2471.JPG |

The testers are contract workers under contractors and domestic staff from the college, not students. Consent was taken verbally. Names and payout amounts are not in the log.

Build the list of files, and optionally copy them into these folders (into the git-ignored `field_media/`):

```bash
python3 scripts/prepare_field_demo_manifest.py --src ~/path/to/field/videos
```

```bash
python3 scripts/prepare_field_demo_manifest.py --src ~/path/to/field/videos --sort
```

Optional: cut a 30-second, 480p preview per site into `field_preview/` (also git-ignored). This needs `ffmpeg`; without it, the script skips the step:

```bash
python3 scripts/prepare_field_demo_manifest.py --src ~/path/to/field/videos --previews
```

If the folder is missing or empty, the script prints what it expected and exits cleanly.

## The 30-second sequence at the table

1. **0–10 s, site and consent.** Open the site's video or preview on the phone. Show the place and the moment the worker agrees to be recorded.
2. **10–20 s, the worker using the app.** Skip to the worker speaking to PagarSaathi and the reply on screen.
3. **20–30 s, the index.** Open `docs/FIELD_TEST_LOG.md` on the laptop at the same site's rows. Point at the site, date and file name, so the judge sees that the video and the log match.

One site is enough. Dadar West is the strongest because it had four testers.

## What not to do

- Do not copy any video, audio or photo into the repo, or `git add` the `field_media/` or `field_preview/` folders.
- Do not show a worker's face or name on the projector. Show it on the phone, at the table, only.
- Do not say a payout amount from a field test. The log does not record them.
