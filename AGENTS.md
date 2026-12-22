# For agents: one command, one entry, published

`tools/showcase.sh` works from any folder and is also in the game's project. It checks, makes the web pictures, builds the pages, commits and pushes. Several agents may use it at once. If it prints `STOPPED: ...`, nothing was changed; the sentence says why. Never edit HTML or `content/` by hand.
Add `--dry-run` to try without publishing. `showcase.sh list` shows all ids, `showcase.sh issue --help` all options.
