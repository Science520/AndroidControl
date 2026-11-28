# GUIOdyssey acquisition report

27 November 2026. **Acquisition complete and verified for everything that may be used.** Location: `experiments/data_engine/second_dataset/gui_odyssey/`.

## Source

| | |
|---|---|
| Official sources checked | `github.com/OpenGVLab/GUI-Odyssey`; Hub dataset `hflqf88888/GUIOdyssey` |
| Version | Hub revision `61632d0f3f4d51d7e9561ce4f84347dd06b2019d`, last modified 4 August 2025. Its card calls it the latest version and recommends it over the earlier `OpenGVLab/GUI-Odyssey` |
| Licence | CC BY 4.0; not gated. The card adds that it is intended primarily for research |
| Declared size | 8,334 episodes, 127,893 screenshots, 6 devices, 212 apps |

Inspected before downloading: the card, the licence, the file listing with sizes and checksums, the field definitions, the four split files, and one sample episode.

## What was downloaded

| Item | Amount | Verified against | Result |
|---|---|---|---|
| Card, index (`all_annot.json`), four split files | small | – | stored unchanged in `raw/` |
| Screenshot archive, nine parts | 86.3 GiB (92,639,510,437 bytes) | SHA-256 and size of each part, as published by the official Hub API | 9 of 9 match (`raw/screenshots_manifest.txt`) |
| Annotations of eligible episodes | 4,102 files | git blob hash of each file, from the official Hub API | 4,102 of 4,102 match (`raw/annotations_manifest.json`) |
| Annotations of sealed episodes | 4,232 files | – | **not kept**: they arrived in a repository clone and were deleted before anything read them |

Routes: the archive parts came from a public mirror of the Hub, which was about 15 times faster from this host than the official host through the proxy; the expected checksums came from the official host, so the mirror did not have to be trusted. Annotations came from a shallow clone of the official repository at the pinned revision. Downloads were resumable (`wget -c`) and ran in tmux.

## Extraction

The archive is not split by episode, so sealed screenshots are inside it. Only the eligible ones were extracted.

| Check (`audit/extraction_audit.json`) | Result |
|---|---|
| Files in the archive | 127,893, as the card states |
| Eligible screenshots expected / extracted | 62,079 / 62,079 (44.4 GB) |
| Missing | 0 |
| Extracted files belonging to a sealed episode | 0 |
| Unexpected files | 0 |
| Images opened and verified (sample of 3,000) | 3,000; none unreadable |
| Image size differs from the device record (same sample) | 16, all a rotated screen (15 on the foldable, 1 landscape phone). Coordinates are normalised, so this does not affect targets |

## Usable data

| | Episodes | Steps |
|---|---|---|
| Whole dataset | 8,334 | 127,893 |
| Sealed (test set of any official split) | 4,232 | 65,814 |
| Eligible | 4,102 | 62,079 |
| of which development split `dev-v1` | 200 | 2,905 (1,000 scored) |
| of which training pool | 3,901 | 59,163 |

Apps in the eligible pool: 147. Devices: 5 (the tablet is entirely sealed). Missing fields in the eligible pool: none.

Built and hashed for a matched run (`train/data/manifest.json`): 4,000 training steps from 2,461 episodes; 1,000 development steps from 200 episodes; 200 held-out training-pool steps. No episode is shared between them.

## Problems met

- The mirror refuses bursts of small-file requests (HTTP 429), which stalled the first annotation download at 400 files. Fixed by cloning the repository instead.
- The host has no tool for split zip archives. `zip` and `7z` were unpacked from distribution packages into `tools/` without installing anything system-wide.
- A process-kill command I ran matched my own shell and stopped the download session; it resumed without loss.

## Not done

- No GUIOdyssey model has been trained or evaluated.
- The older `OpenGVLab/GUI-Odyssey` version was not downloaded.
- No sealed annotation or screenshot was read.
