# Astral Age Sprint: One Minute of Star Magic

[![Astral Age Sprint](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![Rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/fiqirealme52-max/AstralAgeSprint/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![Reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/fiqirealme52-max/AstralAgeSprint/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

The pilot for an 80s New Age space magic fantasy series: a 48-second
vertical video (1080x1920, H.264 + AAC) in eight six-second shots.

A hooded traveller crosses a chrome-and-nebula world, lights a sigil gate,
raises a glowing orb, and is remembered at the end — the same silhouette,
hood, cloak and gold sigil in the opening and the closing shot. Deep
indigo and violet nebula, teal and magenta glow, chrome silver, warm gold:
soft gradients, star sparkle, lens glow, geometric chrome shapes.

## How it is made

`make_video.py` renders every frame with PIL and numpy (nebula gradients,
stars, chrome geometry, glowing sigils, the hooded traveller), synthesizes
an original synth-pad soundtrack, and assembles `video.mp4` with ffmpeg.
Run it with `python3 make_video.py`. `main.py` copies `keyframes.jpg` to
the output directory as `entry.png`.

All characters, visuals and audio are original — no real people, no
borrowed footage, art, music, logos or characters.
