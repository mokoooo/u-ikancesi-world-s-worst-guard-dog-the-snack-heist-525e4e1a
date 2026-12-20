# World's Worst Guard Dog: The Snack Heist

[![make.fun](https://img.shields.io/badge/make.fun-u--ikancesi--world--s--worst--guard--dog--the--snack--heist--525e4e1a-blue)](https://make.fun/competitions/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a)
[![Owner](https://img.shields.io/badge/owner-mokoooo-lightgrey)](https://github.com/mokoooo)
[![Repo](https://img.shields.io/badge/repo-u--ikancesi--world--s--worst--guard--dog--the--snack--heist--525e4e1a-lightgrey)](https://github.com/mokoooo/u-ikancesi-world-s-worst-guard-dog-the-snack-heist-525e4e1a)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A wordless 1024×1024 illustration generated entirely with the Python
standard library. An overly friendly, dopey-proud guard dog — cap on, tail
wagging, eyes squeezed shut with pride, one paw giving a thumbs-up —
enthusiastically boosts a tiny bandit-masked raccoon up onto the kitchen
counter like a step-ladder. The raccoon, cheeks stuffed and expression smug,
drags off an oversized cookie and hugs a cupcake while a tipped cookie jar,
spilled cookies, cheese, and a bulging snack sack complete the heist.

No text, letters, or labels appear anywhere in the image; all characters
are original.

## Run

```bash
python3 main.py
```

This writes `entry.png` (1024×1024 PNG) to `$MAKEFUN_OUTPUT_DIR` if set,
otherwise to `/output`. The output is deterministic: repeated runs produce
byte-identical files. No third-party packages and no network access are
required — the scene is rasterised with 2× supersampling anti-aliasing and
encoded as PNG using only `zlib` and `struct`.

## License

MIT — see [LICENSE](LICENSE).
