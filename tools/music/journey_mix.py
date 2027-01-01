"""The music of the world map: the recording as it is, only louder and made to
run on without an end.

    python3 -I tools/music/journey_mix.py IN.wav OUT.wav

IN.wav: 48 kHz stereo, 16 bit. It runs at exactly 128 bpm in 4/4. What is played
from 32.8 s on comes back 21 bars later; there, before the break that follows, the
game jumps back (loop_offset in the .import file of the finished .ogg, printed at
the end). Until then the piece plays once from the beginning.
"""
import sys
import wave

import numpy as np

SR = 48000
BEAT = 60 / 128
FROM, TO = 70 * BEAT, 154 * BEAT          # back to FROM as soon as TO is reached
GLIDE = 0.030                             # the end glides into what comes before FROM
GAIN = 10 ** (5.3 / 20)                   # as loud as the music of the stages

with wave.open(sys.argv[1]) as w:
    assert w.getframerate() == SR and w.getnchannels() == 2 and w.getsampwidth() == 2
    x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2) / 32768

# the two places sample by sample on top of each other, just ahead of the beat
early = int(0.008 * SR)
a, b = int(round(FROM * SR)) - early, int(round(TO * SR)) - early
m, n = x.mean(1), 2 * SR
part = m[a:a + n] / np.linalg.norm(m[a:a + n])
fits = [part @ m[b + k:b + k + n] / np.linalg.norm(m[b + k:b + k + n]) for k in range(-480, 481)]
b += int(np.argmax(fits)) - 480

g = int(GLIDE * SR)
t = np.linspace(0, 1, g)[:, None]
y = x[:b].copy()
y[-g:] = y[-g:] * np.cos(t * np.pi / 2) + x[a - g:a] * np.sin(t * np.pi / 2)
y *= GAIN
assert np.abs(y).max() < 0.98
with wave.open(sys.argv[2], "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((y * 32767).round().astype(np.int16).tobytes())
print("%.3f s, loop from %.6f s, fit %.2f, peak %.2f" % (len(y) / SR, a / SR, max(fits), np.abs(y).max()))
