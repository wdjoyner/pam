# Voices for the films

A version of a film with spoken lines and no speech bubbles. The film with
bubbles is not changed: the voiced version is made from a copy, in which each
line lasts as long as its clip.

    VOICES=1 library/blender/review-12i/render_films.sh balak-balaam ~/Movies/balaam-voices

The film gets its sound, and a caption file beside it (`.srt`, which most
players can turn on or off). Add `SCENES=1` in front for one scene.

| File | What it does |
|---|---|
| `speak.py` | speaks each line with free voices (Kokoro) and writes `projects/FILM/voices/s1.l01.wav`, ... |
| `lines.py` | copies the project and makes each line as long as its clip |
| `add_sound.py` | puts the clips into the finished film and writes the captions |

A sentence that was cut to fit two speech bubbles is spoken as one line. In a
timed block, what starts partway through a line still does when the line is
longer. In a gag with phases, what is done during a line starts later or
earlier with it, a long walk or wait goes on for as long as the line, and
nothing gets less time than it had.

**Sounds.** `voices.json` gives each sound word on the screen (`THUD!`) its
sound, and a voice can have a sound `before` it: Shepard barks before he
talks, once each time he starts. Under `"at"`, a scene's
other sounds start some frames after a block or a beat (`"start"`), at the
next change of shot (`"cut"`), or go on until then (`"until_cut"`). Sounds
change no timing, so running the render again in the same folder adds new ones
to a finished film in a minute or two; a new `before` needs a new folder.
They are in `sounds/`, and all may be used
freely; `sounds/CREDITS.md` says where they are from.

Who sounds like what is in `projects/FILM/voices.json`. Rendering needs only
the clips, not Kokoro; changing a voice needs `speak.py`.

**Better voices, or your own.** Save the clip over the line's file (16-bit
mono WAV at 24000 Hz; `ffmpeg -i YOURS -ac 1 -ar 24000 s1.l01.wav` converts
one) and give the line `"own": true` in `voices/lines.json`, so that
`speak.py` leaves it alone. The timing follows the new clip on the next render
into a new folder.
