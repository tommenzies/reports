# Notes for Claude

## Rendering (apartments/)

Render on the owner's M4 MacBook Pro, not in a cloud container. Its Metal GPU is about six times faster: roughly 4 s per walkthrough frame at 1280×720 and 16 samples, against 25–30 s on a cloud session's four CPU cores.

- **From a cloud session:** attach the Mac through Remote Control (computer `Thomass-MacBook-Pro`, folder `reports`, at `~/Code/reports`). If `list_computer_folders` asks for repository trust, confirm it, then list again.
- **Python:** `~/.cache/aptrender/bvenv` (Python 3.13, bpy 5.3.1, numpy, pillow, opencv-python-headless, shapely, matplotlib). To recreate it: `uv venv --python 3.13 ~/.cache/aptrender/bvenv && uv pip install --python ~/.cache/aptrender/bvenv/bin/python bpy==5.3.1 numpy pillow opencv-python-headless shapely matplotlib`.
- **GPU:** `walkthrough.py` and `enhance/still.py` choose it themselves and log `device METAL`. Pass `--cpu` to force the CPU.
- **Scenes:** `.blend` files are gitignored. Rebuild them on the Mac with `scripts/build.py <spec> renders/faves --samples 64 --views none` (or `--views top` for the cutaway).
- **30-minute limit:** background jobs on the Mac stop after 30 minutes, so split walkthroughs with `walkthrough.py --frames a-b` (about 225 frames per job) and wrap each in `caffeinate -i`. A stage script lives at `~/.cache/aptrender/run_mac.sh`, outside the repo.
- **Getting results back:** commit and push renders from the Mac to the working branch; the owner approved this in December 2026. Then fetch and merge in the cloud copy. Do not push from the cloud while the Mac holds unpushed work.
- **Plans:** generate plan PNGs (`plan.py`, `make_faves.py`) in the cloud. Matplotlib's fonts differ on the Mac, so restore any plan PNGs it rewrites there (`git checkout -- alt plans`) before committing.
