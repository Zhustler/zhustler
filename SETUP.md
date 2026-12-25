# Publishing and preview

Publish this directory as the public **zhustler/zhustler** repository, with `README.md` on its default branch. Enable Actions and allow the workflow to write repository contents. **Actions → Update profile README → Run workflow** refreshes the data immediately; the schedule runs daily at 05:17 UTC. No personal token is required.

## Local build

Use Python 3.11+ with a Pillow wheel that includes FreeType:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/update_stats.py       # optional network refresh
python scripts/generate_banner.py    # offline with the saved snapshot
python -m http.server 8000 --bind 127.0.0.1
```

Open `README.md` in a Markdown preview with HTML enabled. Inspect the animation at `http://127.0.0.1:8000/assets/hero-living-identity.gif` and the cards under `/assets/`. Keep the 1200 × 402 GIF below **1 MiB** (12 frames by default), the reduced-motion PNG below **200 KiB**, and each SVG below **64 KiB**. Use `--frames 8` for a smaller animation. Commit the generated assets with the README.

## Portrait

The included `source/portrait.png` is a small grayscale crop of [Zouhair’s public GitHub avatar](https://avatars.githubusercontent.com/u/186004857?s=460&v=4). Replace it with a square, high-contrast headshot, or run `python scripts/generate_banner.py --portrait /path/to/photo.jpg` to keep the original outside Git. The generator center-crops and samples 96 × 96 dots. Only commit images you want public. Scheduled updates use `--stats-only` and leave the portrait untouched.

## Data

Public repositories, followers and stars across owned public repositories come from GitHub REST. Actions supplies `GITHUB_TOKEN` for GraphQL; without it, the updater reads GitHub’s public contribution calendar. Failed sources keep their last complete values in `assets/stats.json`. Missing values display as dashes, not invented activity.

Contributions and both streaks use the 365 days ending on the date shown. Today can still be in progress; an active yesterday counts toward the current streak. **This year** starts January 1. The workflow updates only the snapshot, desktop and mobile data cards and marked image captions. Keep both pairs of README markers intact.
