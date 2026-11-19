"""
dsp.py - the signal maths for the acoustic televiewer (ATV) simulator.

No user-interface code lives here, only the DSP. app.py calls these functions.
Used Claude to help structure and comment this file.

The signal chain, in the order the app shows it:
    1. make_pulse()       -> the "ping" the transducer fires          (Lecture 07 windows)
       spectrum_db()      -> which frequencies the ping holds         (Lectures 03-04 DFT)
    2. wall_response()    -> h[n], what the borehole wall does         (Lectures 01-02 sound)
       convolve()         -> received = pulse * h                      (Lecture 05 convolution)
       add_noise()        -> a real receiver is never silent
    3. design_bandpass()  -> ideal filter, then windowed               (Lectures 06-07)
       apply_filter()     -> filtering by fast FFT convolution         (Lecture 06)
    4. pick_echo()        -> echo gate: look only inside a time window and
                             take the strongest peak (what a real ATV does)
"""

import numpy as np

# --------------------------------------------------------------------------
# Fixed settings, based on a real tool (Mount Sopris / ALT QL40-ABI televiewer)
# --------------------------------------------------------------------------
F0 = 1.2e6           # transducer frequency: 1.2 MHz (ultrasound)
CYCLES = 3           # cycles in each ping
FS = 20e6            # sample rate: 20 MHz, i.e. 20 samples every microsecond
RADIUS_MM = 48       # borehole radius (a 96 mm HQ-size hole)
C_FLUID = 1500.0     # speed of sound in the borehole water (m/s)
RHO_FLUID = 1000.0   # density of water (kg/m^3)
RECORD_US = 100      # how long the receiver listens after each ping (microseconds)

# Rock properties: (P-wave velocity in m/s, density in kg/m^3).
# Typical textbook values. The bigger rho*c is, the "harder" the wall sounds.
ROCKS = {
    "Granite":   (5500, 2650),
    "Limestone": (5000, 2700),
    "Sandstone": (3500, 2400),
    "Shale":     (2800, 2500),
    "Coal":      (2200, 1400),
}

# What the beam hits at the wall:
#   (extra distance to the reflector in metres, fraction of the echo that comes back)
# - Open fracture: the beam lands on a fluid-filled crack, so most energy scatters
#   into it. The echo comes back weak and slightly late.
# - Vug: a cavity in the wall. The reflector is further away and its rough floor
#   scatters the sound, so the echo is late and very weak.
FEATURES = {
    "Intact wall":   (0.000, 1.00),
    "Open fracture": (0.002, 0.30),
    "Vug (cavity)":  (0.015, 0.15),
}

WINDOWS = ["Rectangular", "Hann", "Hamming", "Blackman"]


# --------------------------------------------------------------------------
# 1. The pulse
# --------------------------------------------------------------------------
def make_window(name, n):
    """Return a window of length n. The formulas are written out so you can see them.

    A window is a smooth bump that starts and ends near zero. Multiplying a
    signal by it removes the sudden on/off edges, and sudden edges are what
    spread energy into unwanted frequencies (side lobes).
    """
    k = np.arange(n)
    if name == "Rectangular":
        return np.ones(n)                       # no taper at all
    if name == "Hann":
        return 0.5 - 0.5 * np.cos(2 * np.pi * k / (n - 1))
    if name == "Hamming":
        return 0.54 - 0.46 * np.cos(2 * np.pi * k / (n - 1))
    if name == "Blackman":
        return (0.42 - 0.5 * np.cos(2 * np.pi * k / (n - 1))
                + 0.08 * np.cos(4 * np.pi * k / (n - 1)))
    raise ValueError(f"Unknown window: {name}")


def make_pulse(f0=F0, cycles=CYCLES, window="Hann"):
    """A short tone burst: a few cycles of a sine at f0 (Hz), shaped by a window.

    This is what the ATV transducer "shouts" at the wall.
    """
    n = max(3, int(round(cycles * FS / f0)))    # number of samples in the burst
    t = np.arange(n) / FS                       # time of each sample (s)
    pulse = np.sin(2 * np.pi * f0 * t) * make_window(window, n)
    return pulse / np.abs(pulse).max()          # scale so the peak is 1


# --------------------------------------------------------------------------
# 2. The wall response h[n]
# --------------------------------------------------------------------------
def reflection_coefficient(rock):
    """R = (Z2 - Z1) / (Z2 + Z1), where Z = density * speed (acoustic impedance).

    Z1 is the water, Z2 is the rock. R near 1 means a strong echo (hard rock).
    """
    v, rho = ROCKS[rock]
    z_fluid = RHO_FLUID * C_FLUID
    z_rock = rho * v
    return (z_rock - z_fluid) / (z_rock + z_fluid)


def travel_time(distance_m):
    """Two-way travel time: the sound goes out AND back, so t = 2d / c."""
    return 2 * distance_m / C_FLUID


def wall_response(rock, feature, radius_mm=RADIUS_MM):
    """Build h[n], the impulse response of the borehole wall.

    If the transducer fired a perfect impulse (a single click), this is what it
    would hear back: silence, then one spike at the echo time with height R.

    Simplification: the transducer sits at the centre of the borehole, so the
    distance to the wall is the radius. A real tool's rotating head is close to
    the centre.
    """
    n = int(RECORD_US * 1e-6 * FS)
    h = np.zeros(n)

    extra_m, fraction = FEATURES[feature]
    distance = radius_mm / 1000 + extra_m
    t_echo = travel_time(distance)
    index = int(round(t_echo * FS))             # which sample the echo lands on

    r = reflection_coefficient(rock)
    h[index] = r * fraction

    info = {
        "R": r,
        "echo_amplitude": r * fraction,
        "distance_mm": distance * 1000,
        "arrival_us": t_echo * 1e6,
        "index": index,
    }
    return h, info


# --------------------------------------------------------------------------
# 3. Convolution: what the receiver actually hears
# --------------------------------------------------------------------------
def convolve(x, h):
    """y[n] = sum over k of h[k] * x[n - k]          (Lecture 05)

    Written the way Lecture 05 describes it. For every tap h[k]:
        1. DELAY x by k samples,
        2. apply GAIN h[k],
        3. MIX (add) it into the output.
    Our h is almost all zeros, so we skip those taps. That is why the received
    signal is just a delayed, scaled copy of the pulse.
    """
    y = np.zeros(len(x) + len(h) - 1)
    for k in range(len(h)):
        if h[k] != 0:
            y[k:k + len(x)] += h[k] * x
    return y


def add_noise(signal, level, seed=0):
    """Add random (Gaussian) noise. `level` is the noise size compared with the ping.

    The noise does NOT depend on the echo. That matches a real receiver: a weak
    echo (soft rock, a vug) sinks into the noise, and a strong one stands out.
    """
    rng = np.random.default_rng(seed)           # fixed seed: same noise every rerun
    return signal + level * rng.standard_normal(len(signal))


# --------------------------------------------------------------------------
# 3. Band-pass filter, built by the window method
# --------------------------------------------------------------------------
def design_bandpass(f_lo, f_hi, window="Hann", n_taps=101):
    """Build a band-pass FIR filter that keeps f_lo..f_hi (Hz).

    Exactly the Lecture 06-07 recipe:
      1. Draw the IDEAL "brick-wall" filter in the frequency domain:
         1 inside the pass band, 0 outside.
      2. Inverse DFT -> its impulse response (the filter taps).
         On its own this rings, because the brick wall has sharp edges.
      3. Multiply by a window to smooth the ringing away.
    n_taps is odd so the filter is symmetric and has a clear middle.
    """
    freqs = np.fft.fftfreq(n_taps, 1 / FS)                 # frequency of each DFT bin
    ideal = ((np.abs(freqs) >= f_lo) & (np.abs(freqs) <= f_hi)).astype(float)
    taps = np.real(np.fft.ifft(ideal))                     # step 2
    taps = np.roll(taps, n_taps // 2)                      # move the main bump to the middle
    return taps * make_window(window, n_taps)              # step 3


def fft_convolve(x, h):
    """Fast convolution with the DFT (Lecture 06 recipe):
    pad both to the same length, take DFTs, multiply, inverse DFT.
    Same answer as convolve(), far fewer calculations for long signals.
    """
    n = len(x) + len(h) - 1
    return np.real(np.fft.ifft(np.fft.fft(x, n) * np.fft.fft(h, n)))


def apply_filter(x, taps):
    """Filter x and remove the filter's delay, so echoes stay at their true time.

    A symmetric filter delays everything by half its length, so we skip that many
    samples at the start.
    """
    delay = len(taps) // 2
    return fft_convolve(x, taps)[delay:delay + len(x)]


# --------------------------------------------------------------------------
# 4. Echo gate: pick the echo
# --------------------------------------------------------------------------
def pick_echo(signal, gate_us, pulse):
    """Find the echo the way a real ATV does it.

    Only look inside the echo gate (a time window from gate_us[0] to gate_us[1]
    microseconds). Take the strongest peak there:
      - its height  -> echo strength
      - its time    -> travel time (minus where the peak sits inside the pulse
                       itself, because the pulse's own peak is not at its start)
    """
    i0 = int(gate_us[0] * 1e-6 * FS)
    i1 = int(gate_us[1] * 1e-6 * FS)
    i_peak = i0 + int(np.argmax(np.abs(signal[i0:i1])))
    pulse_peak_offset = int(np.argmax(np.abs(pulse)))
    return {
        "strength": float(np.abs(signal[i_peak])),
        "peak_us": i_peak / FS * 1e6,
        "travel_us": (i_peak - pulse_peak_offset) / FS * 1e6,
    }


# --------------------------------------------------------------------------
# 5. Spectrum: which frequencies are in the pulse
# --------------------------------------------------------------------------
def spectrum_db(x, n_fft=8192):
    """Magnitude of the DFT in decibels, with 0 dB at the strongest frequency.

    np.fft.rfft is a fast way to compute the DFT from Lecture 04 (check_dsp.py
    proves it gives the same answer). Padding with zeros up to n_fft samples
    doesn't add information; it only draws the spectrum curve more smoothly.
    """
    X = np.fft.rfft(x, n_fft)
    freqs = np.fft.rfftfreq(n_fft, 1 / FS)
    mag = np.abs(X)
    return freqs, 20 * np.log10(mag / mag.max() + 1e-12)


def peak_sidelobe_db(mag_db):
    """Height of the tallest side lobe, in dB below the main peak.

    Start at the main peak, walk right while the curve keeps falling (that is
    the main lobe), then return the highest point after it.
    """
    i = int(np.argmax(mag_db))
    while i + 1 < len(mag_db) and mag_db[i + 1] <= mag_db[i]:
        i += 1
    return float(mag_db[i:].max())
