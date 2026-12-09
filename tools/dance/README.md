# Custom dance tooling (Father Stretch My Hands, from 0:34) - work in progress

* `dance_engine.py` - beat grid + key poses -> spring-follower timeline (the thr_dance2 dynamics, hits requested a little before their beat, a groove nod layer) -> the thriller solver at 60 Hz ->
  key frames with a per-channel tolerance (pac interpolates linearly, each key frame carries its own FrameRate) -> custom_animation JSON. Uses `STYLE['smooth_palm']` (see below).
* `dance_moves.py` - arm shape presets and 8-count phrases (stretch, step, pray_pop, wave, point, pound, lean); a phrase is `f(start_beat, flip) -> keys`.
* `dance_test.py` - placeholder-tempo run: JSON size, replay error, fastest joint, stick-figure sheets per phrase (`DANCE_BPM` env var). `dance_diag.py` lists angle jumps.

`tools/thriller/thr_core.py` got an opt-in `smooth_palm` style flag: the palm reference blends continuously from 'towards the body' to 'up' when the hand points sideways (the old hard switch flips the hand's
roll by ~120 degrees within a frame whenever an arm swings through "straight out to the side"). Off by default, so the Thriller outputs are unchanged.

Waiting on the audio (the YouTube video cannot be fetched from here): the real beat grid and section boundaries replace the placeholder tempo, then the phrases are arranged to the song.
