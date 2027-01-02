# HL-13 wider search in the browser

The default worker uses the [1 ms survey profile](../../training/hl-1ms/freeze.json), including the two bonus forecast settings. The 23.54% win rate and 876 µs per move refer to native runs. Browser timing depends on the device. The browser uses the same search parameters without a per-move time limit.

With Emscripten 7.0.5 activated, run `python3 scripts/hl12/build.py --wide` from the repository root to build HL-13. It reuses the HL-12 bundle after checking all 16 files. Run `node --test tests/*.test.mjs` to check both versions, including all 2,155 moves of the first winning game in the wider search A0 archive.

# HL-12 in the browser

[Play](https://theonefkguy.github.io/threes-meadow-ai/) · [Native experiment](../../RL-HL-12.md) · [Frozen parameters](../../training/hl-12/selection.json)

The site runs the HL-12 C++ decision function inside a WebAssembly worker. It passes a row-major board, the visible preview window, remaining counts for 1, 2 and 3, and the public bonus-cycle counters. The worker receives no random seed, hidden bonus slot or deck order. The demo uses the same stages and search parameters as the native experiment. The browser displays the time for each decision, excluding downloads, initialization and animation. Short moves can fall below the browser timer's resolution.

Analysis mode reports the final comparison depth. It shows **Pruned** for a legal move that did not reach that comparison and a dash for an illegal move. The bars compare estimates from a single pass. Their gaps are relative search scores, not win probabilities. The menu switches to V31 and shows a notice if HL-12 cannot start during automatic play.

## Check the shipped build

Run these commands from the repository root with Node.js 22. The tests validate the table bytes, an entire win and an entire loss. The second command checks the first eight games of each of the 16 archived blocks.

~~~sh
node --test tests/*.test.mjs
node scripts/hl12/replay.mjs
~~~

The [128-game check](replay-results.json) found 231,066 matching decisions across 231,071 positions. All decisions matched in 123 games. Each comparison continued using the recorded move so that the next board stayed identical. These comparisons measure move agreement. The 17.55% success rate and 89.86 µs per move were measured with the native executable.

The five differing decisions were reproduced by compiling the native search on Apple Silicon with floating-point contraction disabled. The native release allows fused multiply-add with `-ffp-contract=fast`. The web build uses `-ffp-contract=off`. Different rounding can tip close decisions.

## Rebuild

The compiled assets are included in `dist/`. To rebuild them, activate Emscripten 7.0.5 and run the following commands with Python 3 from the repository root.

~~~sh
python3 scripts/hl12/build.py
node --test tests/*.test.mjs
~~~

The build checks the [frozen hashes](../../training/hl-12/formal/freeze.json) before extracting the search and native argument parser. It adds read-only diagnostics in a scratch copy under `work/hl12-web/`. It bundles 16 tables into one gzip download of 6,608,649 bytes by sharing identical byte ranges. The worker verifies the decompressed payload using SHA-256 when Web Crypto is available, then loads each table at its original precision. The model and WebAssembly load on the first request for automatic play or analysis.
