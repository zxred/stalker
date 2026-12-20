"""Produce the recorder's sound effects from deterministic excitation and resonances."""
from pathlib import Path
import wave
import numpy as np
from scipy import signal

OUT = Path(__file__).resolve().parents[2] / ".flax-stage/bake/Media"
RATE = 44100
rng = np.random.default_rng(19700126)


def time(seconds):
    return np.arange(round(seconds * RATE)) / RATE


def noise(t, low, high):
    filt = signal.butter(3, (low, high), btype="bandpass", fs=RATE, output="sos")
    out = signal.sosfilt(filt, rng.standard_normal(len(t)))
    return out / (np.std(out) + 1e-10)


def save(name, pcm, peak=.86):
    out = np.asarray(pcm, np.float64)
    out -= out.mean(axis=0)
    out *= peak / max(1e-8, np.abs(out).max())
    with wave.open(str(OUT / (name + ".wav")), "wb") as w:
        w.setparams((1 if out.ndim == 1 else out.shape[1], 2, RATE, 0, "NONE", "NONE"))
        w.writeframes((out * 32767).astype("<i2").tobytes())


def switch():
    t = time(.265)
    y = np.zeros_like(t)
    for start, freq, gain in ((.002, 3060, .39), (.013, 1540, 1), (.036, 2270, .49), (.042, 780, .29)):
        x = np.maximum(0, t-start)
        p = x * np.pi * 2 * freq
        ring = .78*np.sin(p) + .36*np.sin(1.63*p) + .36*np.sin(.243*p)
        y += gain * (x > 0) * (noise(t, 480, 10500) * np.exp(-x*770) + ring * np.exp(-x*166))
    save("Switch", y, .68)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    switch()
