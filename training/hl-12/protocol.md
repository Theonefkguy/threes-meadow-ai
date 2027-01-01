# HL-12 evaluation

Same ordinary Meadow start and stopping rule as HL-11. Only public observations, no external TD or neural policy. Train on archived self-play, screen on separate old or dedicated development starts. Freeze a single version before sampling. No further selection or replacements after the first formal game.

Measure the win rate in 16,384 new full games, panels A and B of 8,192 each. Run independent single-thread engines in parallel with 1,024 games per block. The frozen HL-11 control is evaluated on the identical seeds, with separate clocks. All these trials use one game thread per worker. Exclude previous HL training, tuning and evaluation seeds including both HL-11 tests and all new calibration seeds.

Isolated single-core CPU time: replay the full games from the first 32 starts of each formal block, concatenated in block order (512 games), alone after the parallel runs finish. Use identical production executable, arguments, tables and logging, require byte-for-byte identical actions. This is a subset for timing only. Include setup, cache reset, decisions, mechanics and in-memory recording; exclude one warm-up, static initialization, disk I/O, compilation, offline training and verification. Report aggregate CPU per legal swipe, separately from simultaneous worker timing. The primary targets are at least 2786 first 12288s out of 16384 and no more than 100 isolated CPU microseconds per legal swipe.

Report the Wilson 95% interval, whether the one-sided exact 95% lower bound exceeds 17%, and paired differences against HL-11 with no increase to the sample size. Use an independent native replay for all games and the original Python game for a subsample.
