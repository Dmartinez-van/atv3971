r"""
check_dsp.py - prove the hand-written maths in dsp.py is correct.

Run:  .venv\Scripts\python check_dsp.py
Used Claude to help write these checks.

The proposal says each part is checked against NumPy. This is the start of that.
"""

import numpy as np
import dsp


def dft(x):
    """The DFT straight from Lecture 04:  X[m] = sum over n of x[n] * e^(-2*pi*i*m*n/N).

    Slow (N*N multiplications), so only used here on short signals.
    """
    N = len(x)
    n = np.arange(N)
    m = n.reshape(-1, 1)
    return (x * np.exp(-2j * np.pi * m * n / N)).sum(axis=1)


def report(name, error, tolerance=1e-9):
    status = "PASS" if error < tolerance else "FAIL"
    print(f"[{status}] {name:<45} max error = {error:.2e}")


rng = np.random.default_rng(1)

# 1. Lecture 05 hand example: [1,2,3] * [1,1,1] = [1,3,6,5,3]
y = dsp.convolve(np.array([1.0, 2, 3]), np.array([1.0, 1, 1]))
report("convolve([1,2,3],[1,1,1]) == [1,3,6,5,3]", np.abs(y - [1, 3, 6, 5, 3]).max())

# 2. My convolution vs NumPy on random signals
x, h = rng.standard_normal(60), rng.standard_normal(500)
report("convolve() vs np.convolve()", np.abs(dsp.convolve(x, h) - np.convolve(x, h)).max())

# 2b. Fast (FFT) convolution vs NumPy
report("fft_convolve() vs np.convolve()", np.abs(dsp.fft_convolve(x, h) - np.convolve(x, h)).max())

# 3. Lecture 04 DFT vs NumPy's FFT
x = rng.standard_normal(256)
report("Lecture 04 DFT vs np.fft.fft()", np.abs(dft(x) - np.fft.fft(x)).max())

# 4. The echo lands where d = c*t/2 says it should
h, info = dsp.wall_response("Granite", "Intact wall", radius_mm=50)
expected_us = 2 * 0.050 / dsp.C_FLUID * 1e6          # 66.67 microseconds
found_us = np.argmax(h) / dsp.FS * 1e6
report("echo arrival time (us)", abs(found_us - expected_us), tolerance=0.1)

# 4b. The band-pass filter passes 1.2 MHz and blocks 4 MHz
taps = dsp.design_bandpass(0.6e6, 1.8e6)
t = np.arange(4000) / dsp.FS
for f, want in [(1.2e6, 1.0), (4.0e6, 0.0)]:
    out = dsp.apply_filter(np.sin(2 * np.pi * f * t), taps)
    gain = np.abs(out[500:3500]).max()                  # ignore the warm-up at the edges
    report(f"filter gain at {f / 1e6:.1f} MHz (want {want:.0f})", abs(gain - want), tolerance=0.05)

# 4c. With no noise, the echo gate finds the true echo
pulse = dsp.make_pulse()
h, info = dsp.wall_response("Granite", "Intact wall")
clean = dsp.convolve(pulse, h)[:len(h)]
pick = dsp.pick_echo(clean, (50, 90), pulse)
report("picked travel time (us)", abs(pick["travel_us"] - info["arrival_us"]), tolerance=0.1)
report("picked strength", abs(pick["strength"] - info["echo_amplitude"]), tolerance=0.01)

# 5. Side lobes for each pulse window (lower = cleaner spectrum)
print("\nPeak side lobe of a 3-cycle, 1.2 MHz pulse:")
for w in dsp.WINDOWS:
    _, mag_db = dsp.spectrum_db(dsp.make_pulse(window=w))
    print(f"   {w:<12} {dsp.peak_sidelobe_db(mag_db):6.1f} dB")
