#!/usr/bin/env python3
"""food_music v1 (2 Dec 2026): soft, warm, ORIGINAL "food / cafe" background track (numpy synthesis, copyright-free).
Made after Ashu said the calm drone music "is not present" under the voice. This one sits in the 200 Hz - 4 kHz range
so it is clearly heard on phone speakers: plucked acoustic-guitar/santoor arpeggio (Karplus-Strong), soft chord pad,
light shaker and a gentle heartbeat thump with an upper click. Key D major, ~92 bpm, I-vi-IV-V loop. Stereo 48 kHz.
Usage: python3 food_music.py out.wav seconds"""
import numpy as np, wave, sys
SR = 48000
out = sys.argv[1]; dur = float(sys.argv[2]) if len(sys.argv) > 2 else 12.0
N = int(SR * dur); L = np.zeros(N); R = np.zeros(N); rng = np.random.default_rng(11)

def add(sig, st, gl=1.0, gr=1.0):
    s = int(st * SR); e = min(N, s + len(sig))
    if e <= s or s < 0: return
    L[s:e] += gl * sig[:e - s]; R[s:e] += gr * sig[:e - s]

def pluck(f, ln=1.6, bright=0.5):
    n = int(ln * SR); p = max(2, int(SR / f)); buf = rng.uniform(-1, 1, p)
    buf = np.convolve(buf, [bright, 1 - bright], 'same'); y = np.zeros(n)
    for i in range(n):
        y[i] = buf[i % p]; buf[i % p] = 0.996 * 0.5 * (buf[i % p] + buf[(i + 1) % p])
    return y * np.exp(-np.arange(n) / SR * 1.2)

def hz(m): return 440 * 2 ** ((m - 69) / 12)
bpm = 92; beat = 60 / bpm; e8 = beat / 2
# chords (MIDI): D, Bm, G, A
chords = [[62, 66, 69, 74], [59, 62, 66, 71], [55, 62, 67, 71], [57, 61, 64, 69]]
bar = 4 * beat; t0 = 0.15; k = 0
patt = [0, 2, 1, 3, 2, 1, 3, 2]
while t0 < dur - 0.2:
    ch = chords[k % 4]
    # pad
    n = int(bar * SR); tt = np.arange(n) / SR
    pad = sum(np.sin(2 * np.pi * hz(m) * tt) + 0.3 * np.sin(4 * np.pi * hz(m) * tt) for m in ch)
    env = np.clip(np.minimum(tt / 0.6, (bar - tt) / 0.6), 0, 1)
    add(0.018 * pad * env, t0, 0.9, 1.0)
    # arpeggio, one octave up
    for j, idx in enumerate(patt):
        st = t0 + j * e8
        if st < dur - 0.1:
            pan = 0.35 + 0.3 * (j % 2)
            add(0.30 * pluck(hz(ch[idx] + 12), 1.4, 0.45), st, 1 - pan + 0.3, pan + 0.3)
    # bass note
    add(0.20 * pluck(hz(ch[0] - 12), 2.0, 0.7), t0)
    t0 += bar; k += 1
# shaker on 8ths, heartbeat thump on 1 and 3
b = 0.15; j = 0
while b < dur - 0.05:
    n = int(0.09 * SR); w = rng.normal(0, 1, n); w = w - np.convolve(w, np.ones(8) / 8, 'same')
    add(w * np.exp(-np.arange(n) / SR * 45) * (0.05 if j % 2 else 0.035), b, 0.8, 1.0)
    if j % 4 == 0:
        m = int(0.25 * SR); t2 = np.arange(m) / SR
        th = np.sin(2 * np.pi * (110 * np.exp(-t2 * 8) + 55) * t2) * np.exp(-t2 * 9) + 0.3 * np.sin(2 * np.pi * 900 * t2) * np.exp(-t2 * 60)
        add(0.16 * th, b)
    b += e8; j += 1
fade = np.ones(N); fi = int(.3 * SR); fo = int(1.2 * SR); fade[:fi] = np.linspace(0, 1, fi); fade[-fo:] = np.linspace(1, 0, fo)
L *= fade; R *= fade; pk = max(np.abs(L).max(), np.abs(R).max()) + 1e-9; L *= 0.85 / pk; R *= 0.85 / pk
d = (np.stack([L, R], 1) * 32767).astype(np.int16)
with wave.open(out, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d.tobytes())
print('ok', out, dur)
