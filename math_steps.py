r"""
math_steps.py - "The math" page: the signal chain explained one small step at a time.

(Not called math.py, because that name would hide Python's own math module.)

Every number and chart comes from dsp.py, so this page always matches the Simulator.
It always uses the same example: granite, intact wall, 3-cycle Hann ping.
Used Claude to help build this page.

How the file is organised:
    1. the worked example (the maths, done once)
    2. one small function per step, which draws that step
    3. LESSON, the list of steps in order
    4. the page itself: Back / Next buttons and the current step
"""

from pathlib import Path

import numpy as np
import plotly.graph_objects as go
import streamlit as st

import dsp

BLUE = "#2a6fdb"
RED = "#d9534f"
GREY = "#b0b0b0"
GREEN = "#2e9d5b"
ORANGE = "#e08a1e"

# --------------------------------------------------------------------------
# 1. The worked example
# --------------------------------------------------------------------------
ROCK = "Granite"
BAND = (0.6e6, 1.8e6)          # filter pass band (Hz)
GATE = (50, 90)                # echo gate (microseconds)
NOISE = 0.3                    # the Simulator's "High" noise
N_TAPS = 101

pulse = dsp.make_pulse()                                   # 3 cycles, Hann
N = len(pulse)                                             # 50 samples
n = np.arange(N)
sine = np.sin(2 * np.pi * dsp.F0 * n / dsp.FS)             # the ping before its window
hann = dsp.make_window("Hann", N)

h, truth = dsp.wall_response(ROCK, "Intact wall")
D = truth["index"]                                         # the echo's sample number
R = truth["R"]
clean = dsp.convolve(pulse, h)[:len(h)]
received = dsp.add_noise(clean, NOISE)

taps = dsp.design_bandpass(*BAND, "Hann", N_TAPS)
taps_rect = dsp.design_bandpass(*BAND, "Rectangular", N_TAPS)   # no smoothing
filtered = dsp.apply_filter(received, taps)
pick_raw = dsp.pick_echo(received, GATE, pulse)
pick = dsp.pick_echo(filtered, GATE, pulse)
noise_gain = np.sqrt(np.sum(taps ** 2))    # how much the filter shrinks random noise

t_us = np.arange(len(h)) / dsp.FS * 1e6


def chart(traces, title, x_title, y_title="", height=340, **layout):
    """Draw one chart. All the charts on this page share this look."""
    fig = go.Figure(traces)
    fig.update_layout(title=title, xaxis_title=x_title, yaxis_title=y_title, height=height,
                      margin=dict(l=10, r=10, t=60, b=10), showlegend=len(traces) > 1,
                      legend=dict(orientation="h", y=1.0, yanchor="bottom",
                                  x=1, xanchor="right"), **layout)
    return fig


def stems(x, y, name, colour):
    """Bars for a signal with only a few samples, so each sample is visible."""
    return go.Bar(x=x, y=y, name=name, marker_color=colour)


def two_columns():
    return st.columns([2, 3], gap="large")     # explanation on the left, chart on the right


# --------------------------------------------------------------------------
# 2. The steps
# --------------------------------------------------------------------------
# ---------------- Sound ----------------
def step_travel_time():
    left, right = two_columns()
    with left:
        st.markdown("The sound goes **out and back**, so it travels twice the distance.")
        st.latex(r"t = \frac{2d}{c}")
        st.markdown(f"- $d$ = distance to the wall = {dsp.RADIUS_MM} mm\n"
                    f"- $c$ = speed of sound in water = {dsp.C_FLUID:.0f} m/s")
        st.latex(rf"t = \frac{{2 \times {dsp.RADIUS_MM / 1000}}}{{{dsp.C_FLUID:.0f}}}"
                 rf" = {truth['arrival_us']:.0f}\ \mu s")
    with right:
        distance = np.linspace(30, 70, 50)
        fig = chart([go.Scatter(x=distance, y=dsp.travel_time(distance / 1000) * 1e6,
                                line=dict(color=BLUE))],
                    "Further wall = later echo", "distance to the wall (mm)",
                    "echo time (µs)")
        fig.add_trace(go.Scatter(x=[dsp.RADIUS_MM], y=[truth["arrival_us"]], mode="markers",
                                 marker=dict(color=RED, size=12)))
        st.plotly_chart(fig, width="stretch")


def step_reflection():
    left, right = two_columns()
    z_water = dsp.RHO_FLUID * dsp.C_FLUID / 1e6
    v, rho = dsp.ROCKS[ROCK]
    z_rock = rho * v / 1e6
    with left:
        st.markdown("**Impedance** $Z$ is density × speed of sound. The bigger the jump in "
                    "$Z$ from water to rock, the stronger the echo.")
        st.latex(r"Z = \rho c \qquad R = \frac{Z_2 - Z_1}{Z_2 + Z_1}")
        st.markdown("Density (kg/m³) × speed (m/s) gives **kg/(m²·s)**, also called **rayl**. "
                    "1 MRayl = 1 million rayl.\n\n"
                    f"- Water: $Z_1$ = {dsp.RHO_FLUID:.0f} × {dsp.C_FLUID:.0f} = "
                    f"{z_water:.3f} MRayl\n"
                    f"- {ROCK}: $Z_2$ = {rho} × {v} = {z_rock:.3f} MRayl")
        st.latex(rf"R = \frac{{{z_rock:.3f} - {z_water:.3f}}}{{{z_rock:.3f} + {z_water:.3f}}}"
                 rf" = {R:.2f}")
        st.markdown("The units cancel, so **R has no units**.")
    with right:
        rocks = list(dsp.ROCKS)
        values = [dsp.reflection_coefficient(rock) for rock in rocks]
        fig = chart([go.Bar(x=rocks, y=values, marker_color=BLUE,
                            text=[f"{value:.2f}" for value in values])],
                    "Echo strength R for each rock", "", "R", yaxis_range=[0, 1])
        st.plotly_chart(fig, width="stretch")


def step_sampling():
    left, right = two_columns()
    with left:
        st.markdown("A computer can't store a smooth wave. It stores **samples**: "
                    f"{dsp.FS / 1e6:.0f} million per second, so one every "
                    f"{1e6 / dsp.FS:.2f} µs.")
        st.latex(r"n = t \times f_s")
        st.latex(rf"n = {truth['arrival_us']:.0f}\ \mu s \times {dsp.FS / 1e6:.0f}\ "
                 rf"\text{{MHz}} = \text{{sample }} {D}")
        st.markdown(f"**Nyquist:** sample at more than twice the highest frequency. At "
                    f"{dsp.FS / 1e6:.0f} MHz we can capture anything below "
                    f"**{dsp.FS / 2e6:.0f} MHz**. Our ping is centred on "
                    f"{dsp.F0 / 1e6:.1f} MHz, so there is plenty of room, with about "
                    f"{dsp.FS / dsp.F0:.0f} samples per cycle.")
    with right:
        fine = np.linspace(0, N - 1, 1000)
        st.plotly_chart(chart([
            go.Scatter(x=fine, y=np.sin(2 * np.pi * dsp.F0 * fine / dsp.FS),
                       name="real wave", line=dict(color=GREY)),
            go.Scatter(x=n, y=sine, name="samples", mode="markers",
                       marker=dict(color=BLUE, size=6)),
        ], "3 cycles, stored as 50 samples", "sample number n"), width="stretch")


# ---------------- Pulse ----------------
def step_raw_sine():
    left, right = two_columns()
    with left:
        st.markdown("Start with 3 cycles of a sine wave.")
        st.latex(r"s[n] = \sin\left(\frac{2\pi f_0 n}{f_s}\right)")
        st.markdown(f"- $f_0$ = {dsp.F0 / 1e6:.1f} MHz, the ping's frequency\n"
                    f"- $f_s$ = {dsp.FS / 1e6:.0f} MHz, the sample rate\n"
                    f"- $n$ = sample number, 0 to {N - 1}\n\n"
                    "**The problem:** it switches on and off suddenly. Building a sudden "
                    "change takes lots of extra frequencies.")
    with right:
        before, after = np.zeros(15), np.zeros(15)      # silence either side of the burst
        st.plotly_chart(chart([
            go.Scatter(x=np.arange(-15, N + 15), y=np.concatenate([before, sine, after]),
                       line=dict(color=BLUE))],
            "No window: sudden start and stop", "sample number n",
            yaxis_range=[-1.1, 1.1]), width="stretch")


def step_apply_window():
    left, right = two_columns()
    with left:
        st.markdown("A **window** is a smooth bump: near 0 at the ends and 1 in the middle. "
                    "Multiply the sine by it, **sample by sample**.")
        st.latex(r"w[n] = 0.5 - 0.5\cos\left(\frac{2\pi n}{N-1}\right)")
        st.latex(r"x[n] = s[n] \times w[n]")
        k = st.slider("Pick a sample", 0, N - 1, key="math_sample")
        st.latex(rf"x[{k}] = {sine[k]:.2f} \times {hann[k]:.2f} = {sine[k] * hann[k]:.2f}")
        st.caption("The app then scales the ping so its highest peak is exactly 1.")
    with right:
        fig = chart([
            go.Scatter(x=n, y=sine, name="sine s[n]", line=dict(color=GREY)),
            go.Scatter(x=n, y=hann, name="window w[n]", line=dict(color=ORANGE, dash="dash")),
            go.Scatter(x=n, y=sine * hann, name="ping x[n]", line=dict(color=BLUE, width=3)),
        ], "Sine × window = ping", "sample number n", yaxis_range=[-1.1, 1.1])
        fig.add_vline(x=k, line=dict(color=RED, dash="dot"))
        st.plotly_chart(fig, width="stretch")


# ---------------- DFT ----------------
def step_similarity():
    left, right = two_columns()
    with left:
        st.markdown("The DFT asks one question again and again: **how similar is my signal "
                    "to a wave of this frequency?** Multiply the two sample by sample, "
                    "then add everything up.")
        st.latex(r"S = \sum_{n=0}^{N-1} x[n]\, y[n]")
        m = st.slider("Test wave m (whole cycles in 50 samples)", 1, 8, key="math_m")
        y = np.sin(2 * np.pi * m * n / N)
        score = np.sum(pulse * y)
        st.latex(rf"f_m = m\frac{{f_s}}{{N}} = {m} \times {dsp.FS / N / 1e6:.1f}"
                 rf" = {m * dsp.FS / N / 1e6:.1f}\ \text{{MHz}}")
        st.metric("Similarity S", f"{score:.1f}")
        st.caption("This step uses sine test waves because our ping is built from a sine. "
                   "The next step handles any phase.")
    with right:
        st.plotly_chart(chart([
            go.Scatter(x=n, y=pulse, name="ping", line=dict(color=BLUE)),
            go.Scatter(x=n, y=y, name="test wave", line=dict(color=GREY, dash="dash")),
        ], "The ping and a test wave", "", height=240, yaxis_range=[-1.1, 1.1]),
            width="stretch")
        product = pulse * y
        st.plotly_chart(chart([
            go.Bar(x=n, y=product,
                   marker_color=[GREEN if value >= 0 else RED for value in product]),
        ], "Multiplied together: add up the bars to get S", "sample number n", height=240,
            yaxis_range=[-1.1, 1.1]), width="stretch")


def step_dft():
    left, right = two_columns()
    X = np.fft.fft(pulse)
    with left:
        st.markdown("If the signal is shifted, a sine can miss it. So test with a **cosine "
                    "and a sine** and keep both scores as one **complex number**. "
                    "That is the DFT:")
        st.latex(r"X[m] = \sum_{n=0}^{N-1} x[n]\, e^{-j 2\pi mn/N}")
        st.markdown("- **Real part:** the cosine score\n"
                    "- **Imaginary part:** the (negative) sine score\n"
                    "- **Magnitude:** how much of that frequency there is")
        st.latex(r"|X[m]| = \sqrt{\text{real}^2 + \text{imag}^2}")
        st.markdown(f"The tallest bar is **m = 3**, which is 3 × {dsp.FS / N / 1e6:.1f} = "
                    f"**{dsp.F0 / 1e6:.1f} MHz**: our ping.")
    with right:
        m = np.arange(9)
        st.plotly_chart(chart([stems(m * dsp.FS / N / 1e6, np.abs(X[m]), "|X[m]|", BLUE)],
                              "DFT of the 50-sample ping", "frequency (MHz)", "magnitude"),
                        width="stretch")


def step_side_lobes():
    left, right = two_columns()
    rect = dsp.make_pulse(window="Rectangular")
    freqs, rect_db = dsp.spectrum_db(rect)
    _, hann_db = dsp.spectrum_db(pulse)
    with left:
        st.markdown("Spectra are drawn in **decibels**, so big and small values both show up.")
        st.latex(r"\text{dB} = 20\log_{10}\left(\frac{|X|}{|X|_{max}}\right)")
        st.markdown("- 0 dB = the peak\n- −20 dB = 1/10 of the peak\n"
                    "- −40 dB = 1/100 of the peak\n\n"
                    "The bumps beside the main peak are **side lobes**. First side lobe above "
                    "the main peak:")
        a, b = st.columns(2)
        a.metric("Rectangular", f"{dsp.peak_sidelobe_db(rect_db):.0f} dB")
        b.metric("Hann", f"{dsp.peak_sidelobe_db(hann_db):.0f} dB")
        st.markdown("**The trade-off:** Hann has lower side lobes but a **wider** main peak.")
    with right:
        st.plotly_chart(chart([
            go.Scatter(x=freqs / 1e6, y=rect_db, name="Rectangular", line=dict(color=GREY)),
            go.Scatter(x=freqs / 1e6, y=hann_db, name="Hann", line=dict(color=BLUE)),
        ], "Same ping, two windows", "frequency (MHz)", "dB", height=400,
            xaxis_range=[0, 4], yaxis_range=[-70, 3]), width="stretch")
        st.caption("These curves pad the ping with zeros to 8192 samples. That adds no new "
                   "information; it only fills in the curve between the bars of the last step.")


# ---------------- Convolution ----------------
def step_toy_convolution():
    left, right = two_columns()
    x, taps3 = np.array([1, 2, 3]), np.array([1, 1, 1])
    with left:
        st.markdown("**Convolution = delay, gain, mix.** For each value in $h$: delay a copy "
                    "of $x$, multiply it by that value (the gain), then add up the copies.")
        st.latex(r"y[n] = \sum_{k=0}^{K-1} h[k]\, x[n-k]")
        st.markdown("The Lecture 05 example: x = [1, 2, 3] and h = [1, 1, 1]")
        shown = st.slider("How many copies to add", 1, 3, key="math_copies")
        rows = []
        for k in range(shown):
            copy = np.zeros(5, dtype=int)
            copy[k:k + 3] = taps3[k] * x
            rows.append(copy)
        total = np.sum(rows, axis=0)
        table = "| | n=0 | n=1 | n=2 | n=3 | n=4 |\n|---|---|---|---|---|---|\n"
        for k, copy in enumerate(rows):
            table += f"| delay {k}, gain {taps3[k]} | " + " | ".join(map(str, copy)) + " |\n"
        table += "| **sum** | " + " | ".join(f"**{value}**" for value in total) + " |"
        st.markdown(table)
    with right:
        colours = [BLUE, ORANGE, GREEN]
        fig = chart([stems(np.arange(5), copy, f"copy {k}", colours[k])
                     for k, copy in enumerate(rows)],
                    "The copies stacked up", "n", "y[n]", barmode="stack",
                    yaxis_range=[0, 7])
        st.plotly_chart(fig, width="stretch")


def step_echo():
    left, right = two_columns()
    with left:
        st.markdown("The wall's **impulse response** $h[n]$ is what a single click would "
                    f"bring back. In this model that's one spike: height **{R:.2f}** (from R) "
                    f"at sample **{D}** (from the travel time).")
        st.markdown("Only one value isn't zero, so there is only one copy to add:")
        st.latex(rf"y[n] = {R:.2f} \times x[n - {D}]")
        st.markdown(f"That's the ping, **delayed** by {D} samples "
                    f"({truth['arrival_us']:.0f} µs) with a **gain** of {R:.2f}.")
    with right:
        st.plotly_chart(chart([
            go.Scatter(x=t_us, y=clean, name="echo = x ∗ h", line=dict(color=BLUE)),
            go.Scatter(x=t_us, y=h, name="wall spike h[n]", line=dict(color=RED)),
        ], "One spike in, one copy of the ping out (zoomed in)", "time after the ping (µs)",
            xaxis_range=[60, 70], yaxis_range=[-1.1, 1.1]), width="stretch")


def step_noise():
    left, right = two_columns()
    with left:
        st.markdown("A real receiver also picks up random noise.")
        st.latex(r"\text{received}[n] = (x * h)[n] + \text{noise}[n]")
        st.markdown("This is the Simulator's **High** setting. Searching the gate "
                    f"({GATE[0]} to {GATE[1]} µs) for the tallest peak **without filtering** "
                    "gives:")
        a, b = st.columns(2)
        a.metric("Picked time", f"{pick_raw['travel_us']:.1f} µs")
        b.metric("True time", f"{truth['arrival_us']:.1f} µs")
        st.error("A noise spike is taller than the echo, so the pick is wrong.")
    with right:
        fig = chart([
            go.Scatter(x=t_us, y=received, name="received", line=dict(color=GREY, width=1)),
            go.Scatter(x=t_us, y=clean, name="hidden echo", line=dict(color=BLUE)),
        ], "The echo is buried in noise", "time after the ping (µs)",
            yaxis_range=[-1.3, 1.3])
        st.plotly_chart(fig, width="stretch")


# ---------------- Filter ----------------
def step_why_filter():
    left, right = two_columns()
    nyquist = dsp.FS / 2
    share = (BAND[1] - BAND[0]) / nyquist
    with left:
        st.markdown("The ping and the noise overlap in **time**, but look different in "
                    "**frequency**:\n\n"
                    f"- the **ping** is mostly near {dsp.F0 / 1e6:.1f} MHz\n"
                    f"- the **noise** is spread evenly from 0 to {nyquist / 1e6:.0f} MHz\n\n"
                    f"So keep only {BAND[0] / 1e6:.1f} to {BAND[1] / 1e6:.1f} MHz:")
        st.latex(rf"\frac{{{BAND[1] / 1e6:.1f} - {BAND[0] / 1e6:.1f}}}{{{nyquist / 1e6:.0f}}}"
                 rf" = {share * 100:.0f}\%")
        st.markdown(f"An ideal filter would keep only **{share * 100:.0f}%** of the noise "
                    "power, and most of the ping.")
    with right:
        freqs = np.fft.rfftfreq(len(h), 1 / dsp.FS)
        noise_only = received - clean
        fig = chart([
            go.Scatter(x=freqs / 1e6, y=np.abs(np.fft.rfft(noise_only)), name="noise",
                       line=dict(color=GREY, width=1)),
            go.Scatter(x=freqs / 1e6, y=np.abs(np.fft.rfft(clean)), name="echo",
                       line=dict(color=BLUE, width=3)),
        ], "Where the echo and the noise are", "frequency (MHz)", "DFT magnitude")
        fig.add_vrect(x0=BAND[0] / 1e6, x1=BAND[1] / 1e6, fillcolor=GREEN, opacity=0.15,
                      line_width=0)
        st.plotly_chart(fig, width="stretch")
        st.caption("Green = the band we keep.")


def step_brick_wall():
    left, right = two_columns()
    freqs = np.fft.fftfreq(N_TAPS, 1 / dsp.FS)
    ideal = (np.abs(freqs) >= BAND[0]) & (np.abs(freqs) <= BAND[1])
    with left:
        st.markdown("**1. Draw the ideal filter** in the frequency domain: a *brick wall*.")
        st.latex(r"H[m] = \begin{cases}1 & \text{inside the pass band}\\"
                 r"0 & \text{outside}\end{cases}")
        st.markdown("**2. Take the inverse DFT** to get its impulse response: the "
                    f"{N_TAPS} numbers, called **taps**, that we convolve with.")
        st.latex(r"h[n] = \text{IDFT}(H[m])")
        st.markdown("**The problem:** the taps are still wiggling at both ends, where the "
                    "filter suddenly stops. Sharp edges in frequency make ripples in time, "
                    "called **ringing**.")
    with right:
        positive = freqs >= 0
        st.plotly_chart(chart([stems(freqs[positive] / 1e6, ideal[positive].astype(int),
                                     "H[m]", RED)],
                              "Step 1: the brick wall", "frequency (MHz)", height=220,
                              xaxis_range=[0, 5]), width="stretch")
        st.plotly_chart(chart([go.Scatter(x=np.arange(N_TAPS), y=taps_rect,
                                          line=dict(color=RED))],
                              "Step 2: its taps, still rippling at the ends", "tap number n",
                              height=260), width="stretch")
        st.caption("The filter also needs the matching negative frequencies (not drawn) so "
                   "its taps are real numbers. The app also moves the main bump to the middle.")


def step_window_method():
    left, right = two_columns()
    with left:
        st.markdown("**3. Multiply the taps by a window.** This is the **window method**. "
                    "It's the same trick we used on the ping.")
        st.latex(r"h_w[n] = h[n] \times w[n]")
        st.markdown("The taps now fade smoothly to zero at both ends.\n\n"
                    "**Why 101 taps?** An odd number gives the filter an exact middle, so its "
                    "delay is a whole number of samples. More taps would give sharper edges "
                    "in frequency, but need more calculation.\n\n"
                    "**Why symmetric?** Every frequency is delayed by the same amount, so "
                    "the echo's timing is easy to correct.")
    with right:
        scale = np.abs(taps_rect).max()
        st.plotly_chart(chart([
            go.Scatter(x=np.arange(N_TAPS), y=taps_rect, name="before h[n]",
                       line=dict(color=RED, width=1)),
            go.Scatter(x=np.arange(N_TAPS), y=dsp.make_window("Hann", N_TAPS) * scale,
                       name="Hann w[n] (scaled to fit)", line=dict(color=ORANGE, dash="dash")),
            go.Scatter(x=np.arange(N_TAPS), y=taps, name="after", line=dict(color=BLUE, width=3)),
        ], "Taps × window", "tap number n", height=380), width="stretch")


def step_filter_response():
    left, right = two_columns()
    freqs = np.fft.rfftfreq(8192, 1 / dsp.FS)
    gain_db = {}
    for name, filter_taps in [("Rectangular", taps_rect), ("Hann", taps)]:
        gain_db[name] = 20 * np.log10(np.abs(np.fft.rfft(filter_taps, 8192)) + 1e-12)
    stop = freqs >= 2.4e6                       # well above the pass band
    with left:
        st.markdown("Lecture 07 gives three tests of a good filter:\n\n"
                    "1. **High stop-band attenuation:** blocks what it should\n"
                    "2. **Small pass-band ripple:** treats what it keeps evenly\n"
                    "3. **Narrow transition band:** switches quickly from keep to block")
        st.markdown("The highest leak above 2.4 MHz:")
        a, b = st.columns(2)
        a.metric("Rectangular", f"{gain_db['Rectangular'][stop].max():.0f} dB")
        b.metric("Hann", f"{gain_db['Hann'][stop].max():.0f} dB")
        st.markdown("**The trade-off again:** Hann blocks much better, but its transition "
                    "band is **wider**. The gain also isn't perfectly flat across our narrow "
                    "pass band.")
    with right:
        fig = chart([
            go.Scatter(x=freqs / 1e6, y=gain_db["Rectangular"], name="Rectangular",
                       line=dict(color=GREY)),
            go.Scatter(x=freqs / 1e6, y=gain_db["Hann"], name="Hann", line=dict(color=BLUE)),
        ], "What each filter lets through", "frequency (MHz)", "gain (dB)", height=400,
            xaxis_range=[0, 5], yaxis_range=[-90, 5])
        fig.add_vrect(x0=BAND[0] / 1e6, x1=BAND[1] / 1e6, fillcolor=GREEN, opacity=0.12,
                      line_width=0)
        st.plotly_chart(fig, width="stretch")


def step_fast_convolution():
    left, right = two_columns()
    x, taps3 = np.array([1, 2, 3]), np.array([1, 1, 1])
    X, H = np.fft.fft(x, 5), np.fft.fft(taps3, 5)
    Y = X * H
    y = np.real(np.fft.ifft(Y))
    with left:
        st.markdown("Filtering **is** convolution: signal ∗ taps. The **convolution theorem** "
                    "gives us another way to do it:")
        st.latex(r"y = x * h \quad\Longleftrightarrow\quad Y[m] = X[m] \times H[m]")
        st.markdown("1. **Pad** both with zeros to the full output length\n"
                    "2. Take both **DFTs** (using the FFT, a fast way to compute them)\n"
                    "3. **Multiply** them, one frequency at a time\n"
                    "4. Take the **inverse DFT**\n\n"
                    "**Why pad?** The DFT treats signals as endless loops, so without padding "
                    "the end would wrap around and mix into the start (circular convolution).")
    with right:
        st.markdown("**Same example as before:** x = [1, 2, 3], h = [1, 1, 1]. "
                    "Full length = 3 + 3 − 1 = **5**")

        def show(values):
            return " | ".join(f"{v.real:.1f} {'+' if v.imag >= 0 else '−'} {abs(v.imag):.1f}j"
                              for v in np.round(values, 1) + 0.0)

        st.markdown("| | m=0 | m=1 | m=2 | m=3 | m=4 |\n|---|---|---|---|---|---|\n"
                    f"| X[m] | {show(X)} |\n| H[m] | {show(H)} |\n| Y[m] = X × H | {show(Y)} |")
        st.success("Inverse DFT of Y = [" + ", ".join(f"{value:.0f}" for value in y)
                   + "], the same answer as delay, gain, mix.")
        st.caption("Rounded to 1 decimal place. For two signals of similar length N, this takes "
                   "about N log N steps instead of N². When one is much shorter, direct "
                   "convolution can be just as good (Lecture 06).")


def step_filter_result():
    left, right = two_columns()
    delay = N_TAPS // 2
    with left:
        st.markdown("Now filter the noisy signal.")
        st.latex(rf"\text{{noise gain}} = \sqrt{{\sum h_w[n]^2}} = {noise_gain:.2f}")
        st.markdown(f"Random noise shrinks to about **{noise_gain * 100:.0f}%** of its size, "
                    "but the echo keeps most of its height.")
        st.markdown(f"**Fixing the delay:** a symmetric filter delays everything by half its "
                    f"length: ({N_TAPS} − 1) ÷ 2 = **{delay} samples** "
                    f"({delay / dsp.FS * 1e6:.1f} µs). The app removes that delay. Otherwise "
                    f"the wall would look {dsp.C_FLUID * delay / dsp.FS / 2 * 1000:.1f} mm "
                    "too far away.")
    with right:
        st.plotly_chart(chart([
            go.Scatter(x=t_us, y=received, name="before", line=dict(color=GREY, width=1)),
            go.Scatter(x=t_us, y=filtered, name="after", line=dict(color=BLUE, width=2)),
        ], "Before and after the filter", "time after the ping (µs)",
            yaxis_range=[-1.3, 1.3]), width="stretch")


# ---------------- Echo gate ----------------
def step_gate():
    left, right = two_columns()
    g0, g1 = (round(g * 1e-6 * dsp.FS) for g in GATE)
    with left:
        st.markdown("Only search where an echo could be. The **echo gate** is a "
                    "window in **time**: keep what's inside and ignore the rest.")
        st.latex(r"g[n] = \begin{cases}1 & \text{inside the gate}\\"
                 r"0 & \text{outside}\end{cases}")
        st.markdown(f"{GATE[0]} to {GATE[1]} µs = about samples **{g0} to {g1}**\n\n"
                    "This acts like a **rectangular** window. Its sharp edges are fine here, "
                    "because we only look for the tallest peak and don't take a DFT "
                    "of the result.")
    with right:
        fig = chart([go.Scatter(x=t_us, y=filtered, line=dict(color=BLUE, width=1))],
                    "Search only inside the gate", "time after the ping (µs)",
                    yaxis_range=[-1.1, 1.1])
        fig.add_vrect(x0=GATE[0], x1=GATE[1], fillcolor=GREEN, opacity=0.15, line_width=0)
        st.plotly_chart(fig, width="stretch")


def step_pick():
    left, right = two_columns()
    i_peak = int(round(pick["peak_us"] * 1e-6 * dsp.FS))
    offset = int(np.argmax(np.abs(pulse)))
    wall_mm = dsp.C_FLUID * pick["travel_us"] * 1e-6 / 2 * 1000
    clean_strength = np.abs(dsp.apply_filter(clean, taps)).max()
    with left:
        offset_us = offset / dsp.FS * 1e6
        st.markdown("We **find the peak**, but use the time the **echo starts**. The ping's "
                    f"own peak comes {offset} samples after it starts, so the echo's does too.")
        st.markdown("| | Sample | Time |\n|---|---|---|\n"
                    f"| Echo peak (green) | {i_peak} | {pick['peak_us']:.2f} µs |\n"
                    f"| − Ping start to peak | − {offset} | − {offset_us:.2f} µs |\n"
                    f"| **= Echo start (red)** | **{i_peak - offset}** | "
                    f"**{pick['travel_us']:.2f} µs** |")
        st.markdown("Use the **echo start** time to find the distance:")
        st.latex(rf"d = \frac{{c\,t}}{{2}} = \frac{{{dsp.C_FLUID:.0f} \times "
                 rf"{pick['travel_us']:.2f}\ \mu s}}{{2}} = {wall_mm:.1f}\ \text{{mm}}")
        st.success(f"Two numbers for one pixel: travel time {pick['travel_us']:.2f} µs (echo "
                   f"start) and echo strength {pick['strength']:.2f} (peak height).")
        st.caption(f"**Why isn't the strength {R:.2f}?** The ping's peak is 1 and R for "
                   f"{ROCK.lower()} is {R:.2f}, so the echo's peak should be 1 × {R:.2f} = "
                   f"**{R:.2f}** (the true strength). The filter changes it to "
                   f"**{clean_strength:.2f}**, then the noise left after filtering changes it "
                   f"to **{pick['strength']:.2f}**.")
    with right:
        fig = chart([
            go.Scatter(x=t_us, y=filtered, name="filtered signal", line=dict(color=BLUE)),
            go.Scatter(x=[pick["peak_us"]], y=[filtered[i_peak]], name="picked peak",
                       mode="markers", marker=dict(color=GREEN, size=14, symbol="x")),
        ], "The pick (zoomed in)", "time after the ping (µs)",
            height=420, xaxis_range=[61, 69], yaxis_range=[-1.2, 1.2])
        # One line for each time, with an arrow showing the gap between them
        for x, colour, text, side in [
                (pick["travel_us"], RED, "echo starts", "right"),
                (pick["peak_us"], GREEN, "peak", "left")]:
            fig.add_shape(type="line", x0=x, x1=x, y0=-1.2, y1=1.2,
                          line=dict(color=colour, dash="dot", width=2))
            fig.add_annotation(x=x, y=1.05, text=f"<b>{text}: {x:.2f} µs</b>", showarrow=False,
                               xanchor=side, xshift=-6 if side == "right" else 6,
                               font=dict(color=colour, size=14))
        fig.add_annotation(x=pick["peak_us"], y=-0.8, ax=pick["travel_us"], ay=-0.8,
                           xref="x", yref="y", axref="x", ayref="y", text="",
                           showarrow=True, arrowhead=2, arrowside="end+start", arrowwidth=2)
        fig.add_annotation(x=pick["peak_us"], y=-0.8, text=f"{offset_us:.2f} µs ({offset} samples)",
                           showarrow=False, xanchor="left", xshift=8)
        st.plotly_chart(fig, width="stretch")
        st.caption(f"The calculated start matches the true time ({truth['arrival_us']:.2f} µs). "
                   "Using the peak time by mistake would put the wall at "
                   f"{dsp.C_FLUID * pick['peak_us'] * 1e-6 / 2 * 1000:.1f} mm "
                   f"instead of {wall_mm:.1f} mm.")


# ---------------- Recap ----------------
def step_recap():
    st.markdown("**The whole chain**")
    st.latex(r"\text{sine} \times \text{window} \;\to\; \text{ping} \;\to\; "
             r"\text{ping} * h + \text{noise} \;\to\; \text{filter} \;\to\; "
             r"\text{gate} \;\to\; \text{time and strength}")
    st.markdown("**\"Window\" means three different things in this project**")
    st.markdown(
        "| Window | What it's applied to | Why |\n|---|---|---|\n"
        "| **Pulse window** (Hann) | the sine wave | lowers the ping's side lobes |\n"
        "| **Filter window** (Hann) | the filter's taps | blocks unwanted frequencies better |\n"
        "| **Echo gate** (rectangular) | the filtered signal | searches only where the echo "
        "could be |"
    )
    st.markdown("**The big ideas**")
    st.markdown(
        "- **Multiply in time:** windows (pulse, filter taps, echo gate)\n"
        "- **Convolve in time:** the wall's echo, and the filter\n"
        "- **Convolving in time = multiplying in frequency:** why the FFT can do the filtering\n"
        "- **Sharp edges cost you:** in the ping they cause side lobes; in the ideal filter "
        "they cause ringing"
    )


# --------------------------------------------------------------------------
# 3. The lesson: (chapter, title, function)
# --------------------------------------------------------------------------
LESSON = [
    ("Sound", "When does the echo come back?", step_travel_time),
    ("Sound", "How strong is the echo?", step_reflection),
    ("Sound", "Turning sound into numbers", step_sampling),

    ("Pulse", "Start with a sine wave", step_raw_sine),
    ("Pulse", "Multiply by a window", step_apply_window),

    ("DFT", "Compare the ping with test waves", step_similarity),
    ("DFT", "From similarity to the DFT", step_dft),
    ("DFT", "Side lobes: why the window matters", step_side_lobes),

    ("Convolution", "Delay, gain, mix", step_toy_convolution),
    ("Convolution", "The echo is a convolution", step_echo),
    ("Convolution", "Then add noise", step_noise),

    ("Filter", "Why filtering works", step_why_filter),
    ("Filter", "Start with a brick wall", step_brick_wall),
    ("Filter", "Smooth it: the window method", step_window_method),
    ("Filter", "Is it a good filter?", step_filter_response),
    ("Filter", "Fast convolution with the FFT", step_fast_convolution),
    ("Filter", "The result", step_filter_result),

    ("Echo gate", "Look only where the echo could be", step_gate),
    ("Echo gate", "Pick the peak: one pixel", step_pick),

    ("Recap", "The whole story on one page", step_recap),
]

# The short version for a 5-minute talk: only these steps are shown
TALK_STEPS = [step_apply_window, step_echo, step_window_method, step_filter_result, step_pick]

# --------------------------------------------------------------------------
# 4. The page
# --------------------------------------------------------------------------
# Remember the controls, even when a step or the whole page is hidden (see simulator.py)
DEFAULTS = {"math_step": 0, "math_short": False,
            "math_sample": 15, "math_m": 3, "math_copies": 1}
for key, value in DEFAULTS.items():
    st.session_state[key] = st.session_state.get(key, value)
S = st.session_state

# Show every step, or only the ones for the talk
steps = [step for step in LESSON if step[2] in TALK_STEPS] if S.math_short else LESSON
chapters = list(dict.fromkeys(step[0] for step in steps))      # chapter names, in order


def move(change):
    """Back and Next buttons."""
    S.math_step += change


def jump():
    """Chapter buttons: go to that chapter's first step."""
    S.math_step = [step[0] for step in steps].index(S.math_chapter)


def restart():
    """Switching between the full and short versions starts again at step 1."""
    S.math_step = 0


chapter, title, draw = steps[S.math_step]
S.math_chapter = chapter               # keep the chapter buttons in step with Back / Next

st.title("The math, one step at a time")
c1, c2 = st.columns([5, 1])
c1.radio("Chapter", chapters, key="math_chapter", horizontal=True, on_change=jump,
         label_visibility="collapsed")
c2.toggle("Talk version", key="math_short", on_change=restart,
          help="Only the 5 key steps, for a 5-minute talk")

c1, c2, c3 = st.columns([1, 6, 1])
c1.button("← Back", on_click=move, args=(-1,), disabled=S.math_step == 0, width="stretch")
c2.progress((S.math_step + 1) / len(steps), text=f"Step {S.math_step + 1} of {len(steps)}")
c3.button("Next →", on_click=move, args=(1,), disabled=S.math_step == len(steps) - 1,
          type="primary", width="stretch")

st.subheader(f"{chapter}: {title}")
draw()

# --------------------------------------------------------------------------
# References (edit references.md to add more)
# --------------------------------------------------------------------------
st.divider()
with st.expander("References"):
    st.markdown(Path(__file__).with_name("references.md").read_text(encoding="utf-8"))
