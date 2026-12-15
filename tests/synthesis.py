"""Deterministic, phase-continuous test signals, with control functions in seconds."""

import numpy as np

from vox_picta.measurements import SAMPLE_RATE


def voice(seconds=1, hz=220, level=0.2, rough=0, rate=SAMPLE_RATE, sine=False):
    t = np.arange(round(rate * seconds)) / rate

    def sample(control):
        return control(t) if callable(control) else np.full_like(t, control)

    phase = np.cumsum(sample(hz)) * (2 * np.pi / rate)
    tone = np.sin(phase)
    if not sine:
        tone += .42 * np.sin(2 * phase) + .27 * np.sin(4 * phase) + .18 * np.sin(7 * phase)
    noise = np.random.default_rng(9).standard_normal(len(t))
    envelope = np.minimum(1, np.minimum(t / .008, (seconds - t) / .018))
    return (envelope * sample(level) * (tone + noise * sample(rough))).astype('f')


def vibrato(speed, depth, base=220):
    return lambda t: base * 2**(depth * np.sin(2 * np.pi * speed * t) / 1200)


def separated(gap=.18, **kwargs):
    sound = voice(**kwargs)
    pause = np.zeros(round(gap * SAMPLE_RATE), 'f')
    return np.concatenate([sound, pause, sound, pause, sound])


def timbre(breath=0., *, seconds=3., hz=220., rms=.045, attack=.012, release=.1):
    """Harmonic voice with a controlled energy fraction of filtered aspiration."""
    t = np.arange(round(seconds*SAMPLE_RATE)) / SAMPLE_RATE
    phase = 2*np.pi*hz*t
    tone = np.sin(phase) + .42*np.sin(2*phase) + .27*np.sin(4*phase) + .18*np.sin(7*phase)
    noise = np.random.default_rng(741).standard_normal(len(t))
    air = np.convolve(noise, [1, 2, 1, -1, -2, -1], mode="same")
    fraction = breath(t) if callable(breath) else breath
    signal = (tone*np.sqrt((1-fraction)/np.mean(tone**2))
              + air*np.sqrt(fraction/np.mean(air**2)))
    envelope = np.minimum(1, np.minimum(t/attack, (seconds-t)/release))
    return (rms*signal*envelope).astype('f')


def aspirated_vowel(seconds=2., hz=190, f1=570, f2=1650, breath=.42, seed=2026):
    """Harmonic source + shaped noise with two known, broad resonances."""
    n = round(seconds * SAMPLE_RATE)
    t = np.arange(n) / SAMPLE_RATE
    f = np.fft.rfftfreq(n, 1/SAMPLE_RATE)

    def envelope(x):
        return (.012 + np.exp(-.5*((x-f1)/100)**2) + .67*np.exp(-.5*((x-f2)/140)**2))

    white = np.random.default_rng(seed).standard_normal(n)
    air = np.fft.irfft(np.fft.rfft(white)*envelope(f), n)
    tone = sum((.7/k + envelope(k*hz)) * np.sin(2*np.pi*k*hz*t) for k in range(1, 18))
    ratio = breath(t) if callable(breath) else breath
    return (.005*(tone*np.sqrt(1-ratio)/tone.std() + air*np.sqrt(ratio)/air.std())).astype('f')


def whisper(seconds=1.2, seed=13, level=.008, reverse=False):
    """Articulated, aperiodic surrogate. No oscillators or hidden F0."""
    n = round(seconds * SAMPLE_RATE)
    t = np.arange(n) / n
    f = np.fft.rfftfreq(n, 1/SAMPLE_RATE)
    rng = np.random.default_rng(seed)

    def air(center, width):
        spectrum = np.fft.rfft(rng.standard_normal(n))
        signal = np.fft.irfft(spectrum*np.exp(-.5*((f-center)/width)**2), n)
        return signal/signal.std()

    m = t if not reverse else 1-t
    noise = ((1-m)*air(420, 115) + m*air(710, 125)
             + .72*((1-m)*air(2030, 170) + m*air(1610, 160)))
    return (level * np.sin(np.pi*t)**.7 * noise).astype('f')
