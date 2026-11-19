r"""
simulator.py - the Simulator page of the ATV web app (Week 2 prototype).

Run the whole app with:  .venv\Scripts\streamlit run app.py
Used Claude to help build this interface.

Streamlit reruns this whole file from top to bottom every time a control changes.
So the code reads like a recipe: read the controls, do the maths, draw the charts.

Layout:   left  = the borehole (main controls + picture + what the ATV measured)
          right = the signal, one step at a time, each step with its own controls
"""

from pathlib import Path

import numpy as np
import plotly.graph_objects as go
import streamlit as st

import dsp


ROCK_COLOURS = {
    "Granite": "#b9a7a0", "Limestone": "#d8d2b8", "Sandstone": "#e0c08a",
    "Shale": "#7d7f86", "Coal": "#3a3a3a",
}
FLUID = "#bfe3f2"
BLUE = "#2a6fdb"
RED = "#d9534f"
GREY = "#b0b0b0"
GREEN = "#2e9d5b"

NOISE_LEVELS = {"None": 0.0, "Low": 0.02, "Medium": 0.1, "High": 0.3}
STEPS = ["① Pulse", "② Echo", "③ Filter", "④ Window"]

# --------------------------------------------------------------------------
# Remember every control's value, even while its step is hidden.
# (Streamlit forgets a widget's value when it isn't drawn; re-saving it here
#  at the top of each run stops that.)
# --------------------------------------------------------------------------
DEFAULTS = {
    "rock": "Granite", "feature": "Intact wall", "noise": "Low",
    "cycles": 3, "pulse_window": "Hann",
    "band": (0.6, 1.8), "filter_window": "Hann",
    "gate": (50, 90), "use_filter": True,
}
for key, value in DEFAULTS.items():
    st.session_state[key] = st.session_state.get(key, value)
S = st.session_state

# --------------------------------------------------------------------------
# The maths: the whole chain runs every time, so every chart is always current
# --------------------------------------------------------------------------
pulse = dsp.make_pulse(cycles=S.cycles, window=S.pulse_window)                  # step 1
h, truth = dsp.wall_response(S.rock, S.feature)                                 # step 2
clean = dsp.convolve(pulse, h)[:len(h)]
received = dsp.add_noise(clean, NOISE_LEVELS[S.noise])
taps = dsp.design_bandpass(S.band[0] * 1e6, S.band[1] * 1e6, S.filter_window)   # step 3
filtered = dsp.apply_filter(received, taps)
gated = filtered if S.use_filter else received                                  # step 4
pick = dsp.pick_echo(gated, S.gate, pulse)

t_us = np.arange(len(h)) / dsp.FS * 1e6        # time axis in microseconds
Y_RANGE = [-1.1, 1.1]                          # fixed, so stronger echoes LOOK bigger


def tidy(fig, height=360, legend=False):
    """Same look for every chart."""
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=40, b=10),
                      showlegend=legend,     # legend top-right, so it never covers the title
                      legend=dict(orientation="h", y=1.02, yanchor="bottom",
                                  x=1, xanchor="right"))
    return fig


def signal_chart(title, traces, height=380):
    """A time chart with a fixed y-axis and the true echo time marked."""
    fig = go.Figure(traces)
    fig.add_vline(x=truth["arrival_us"], line=dict(color=RED, dash="dot", width=1))
    fig.update_layout(title=title, xaxis_title="time after the ping (µs)",
                      xaxis_range=[0, dsp.RECORD_US], yaxis_range=Y_RANGE)
    return tidy(fig, height, legend=len(traces) > 1)


# --------------------------------------------------------------------------
# Page
# --------------------------------------------------------------------------
st.title("Seeing Inside Rock with Sound")
st.caption("An acoustic televiewer fires an ultrasonic ping at the borehole wall "
           "and listens for the echo. Follow one ping through the signal chain.")

# Main controls in one row, so everything important fits on one screen
c1, c2, c3 = st.columns(3, gap="large")
c1.selectbox("Rock", list(dsp.ROCKS), key="rock")
c2.selectbox("Where the beam lands", list(dsp.FEATURES), key="feature")
c3.select_slider("Noise", list(NOISE_LEVELS), key="noise")

left, right = st.columns([2, 3], gap="large")

# ---------------- Left: the borehole ----------------
with left:
    r = dsp.RADIUS_MM
    edge = r + 40
    fig = go.Figure()
    fig.add_shape(type="circle", x0=-r, y0=-r, x1=r, y1=r,            # the water-filled hole
                  fillcolor=FLUID, line=dict(color="#555", width=2))
    if S.feature == "Open fracture":                                   # a crack running into the rock
        fig.add_shape(type="line", x0=r - 2, y0=0, x1=edge, y1=0,
                      line=dict(color="#111", width=4))
    elif S.feature == "Vug (cavity)":                                  # a pocket in the wall
        fig.add_shape(type="circle", x0=r - 15, y0=-15, x1=r + 15, y1=15,
                      fillcolor=FLUID, line=dict(color="#555", width=2))
    fig.add_shape(type="line", x0=0, y0=0, x1=truth["distance_mm"], y1=0,   # the beam
                  line=dict(color=RED, width=2, dash="dot"))
    fig.add_shape(type="circle", x0=-8, y0=-8, x1=8, y1=8,             # the probe
                  fillcolor="#444", line=dict(color="#222"))
    fig.add_annotation(x=0, y=-16, text="probe", showarrow=False, font=dict(color="#222"))
    fig.update_xaxes(range=[-edge, edge], visible=False)
    fig.update_yaxes(range=[-edge, edge], visible=False, scaleanchor="x")
    fig.update_layout(plot_bgcolor=ROCK_COLOURS[S.rock], title="Looking down the borehole")
    st.plotly_chart(tidy(fig, 260), width="stretch")

    # What the ATV measured (from step 4) against the truth
    st.markdown("**What the televiewer measured**")
    wrong = abs(pick["travel_us"] - truth["arrival_us"]) > 1.0
    a, b = st.columns(2)
    a.metric("Echo strength", f"{pick['strength']:.2f}",
             f"true {truth['echo_amplitude']:.2f}", delta_color="off", delta_arrow="off")
    b.metric("Travel time", f"{pick['travel_us']:.1f} µs",
             f"true {truth['arrival_us']:.1f} µs", delta_color="off", delta_arrow="off")
    wall_mm = dsp.C_FLUID * pick["travel_us"] * 1e-6 / 2 * 1000
    if wrong:
        st.error(f"Wrong pick: the televiewer locked onto noise and would put the wall "
                 f"at {wall_mm:.0f} mm. Try steps ③ and ④.")
    else:
        st.success(f"Echo found: wall at d = c·t/2 = {wall_mm:.1f} mm.")

# ---------------- Right: the signal chain ----------------
with right:
    step = st.radio("Step", STEPS, horizontal=True, label_visibility="collapsed")

    if step == STEPS[0]:
        st.markdown(f"**The ping.** A short burst at {dsp.F0 / 1e6:.1f} MHz. "
                    "The **window** smooths its edges; the **DFT** shows its frequencies. "
                    "Fewer cycles → shorter ping → wider spread of frequencies.")
        c1, c2 = st.columns(2)
        c1.slider("Cycles", 1, 8, key="cycles")
        c2.selectbox("Pulse window", dsp.WINDOWS, key="pulse_window")

        c1, c2 = st.columns(2)
        t_pulse = np.arange(len(pulse)) / dsp.FS * 1e6
        fig = go.Figure(go.Scatter(x=t_pulse, y=pulse, line=dict(color=BLUE)))
        fig.update_layout(title="Pulse", xaxis_title="time (µs)",
                          xaxis_range=[0, 8 / dsp.F0 * 1e6], yaxis_range=Y_RANGE)
        c1.plotly_chart(tidy(fig, 320), width="stretch")

        freqs, mag_db = dsp.spectrum_db(pulse)
        sidelobe = dsp.peak_sidelobe_db(mag_db)
        fig = go.Figure(go.Scatter(x=freqs / 1e6, y=mag_db, line=dict(color=BLUE)))
        fig.add_hline(y=sidelobe, line=dict(color=RED, dash="dash"),
                      annotation_text=f"side lobes {sidelobe:.0f} dB")
        fig.update_layout(title="Spectrum (DFT)", xaxis_title="frequency (MHz)",
                          yaxis_title="dB", xaxis_range=[0, 4], yaxis_range=[-70, 3])
        c2.plotly_chart(tidy(fig, 320), width="stretch")

    elif step == STEPS[1]:
        st.markdown("**The echo.** The wall acts like a single spike, h[n]. "
                    "**Convolving** the pulse with that spike puts a copy of the pulse at "
                    "the echo time, scaled by the echo strength. Then noise is added. "
                    "Change the rock, the feature or the noise above.")
        fig = signal_chart("Received signal = pulse ∗ h[n] + noise", [
            go.Scatter(x=t_us, y=received, name="what the probe hears",
                       line=dict(color=BLUE, width=1)),
            go.Scatter(x=t_us, y=h, name="wall spike h[n]", line=dict(color=RED, width=2)),
        ], height=360)
        st.plotly_chart(fig, width="stretch")

    elif step == STEPS[2]:
        st.markdown("**The filter.** Keep only frequencies near the ping and throw the rest "
                    "of the noise away. Start from an ideal *brick-wall* filter, then multiply "
                    "it by a **window** (Lecture 07). Filtering is **convolution**, done fast "
                    "with the FFT (Lecture 06). Try *Rectangular* to see the ringing.")
        c1, c2 = st.columns(2)
        c1.slider("Pass band (MHz)", 0.2, 4.0, step=0.1, key="band")
        c2.selectbox("Filter window", dsp.WINDOWS, key="filter_window")

        freqs, pulse_db = dsp.spectrum_db(pulse)
        _, filt_db = dsp.spectrum_db(taps)
        ideal_db = np.where((freqs >= S.band[0] * 1e6) & (freqs <= S.band[1] * 1e6), 0, -70)
        left3, right3 = st.columns(2)       # two charts side by side, so it fits on screen
        fig = go.Figure([
            go.Scatter(x=freqs / 1e6, y=pulse_db, name="ping",
                       line=dict(color=GREY), fill="tozeroy", fillcolor="rgba(176,176,176,0.25)"),
            go.Scatter(x=freqs / 1e6, y=ideal_db, name="ideal",
                       line=dict(color=RED, dash="dash", shape="hv")),
            go.Scatter(x=freqs / 1e6, y=filt_db, name="windowed",
                       line=dict(color=BLUE, width=2)),
        ])
        fig.update_layout(title="Frequency response", xaxis_title="frequency (MHz)",
                          yaxis_title="dB", xaxis_range=[0, 5], yaxis_range=[-70, 5])
        left3.plotly_chart(tidy(fig, 340, legend=True), width="stretch")

        fig = signal_chart("Before / after", [
            go.Scatter(x=t_us, y=received, name="received", line=dict(color=GREY, width=1)),
            go.Scatter(x=t_us, y=filtered, name="filtered", line=dict(color=BLUE, width=1.5)),
        ], height=340)
        right3.plotly_chart(fig, width="stretch")

    else:
        st.markdown("**The window (echo gate).** A real televiewer only searches for the echo "
                    "inside a time window, the *echo gate*. It takes the strongest peak there: "
                    "the height is the echo strength, the time is the travel time. "
                    "Move the gate, or turn the filter off, and watch the result on the left.")
        c1, c2 = st.columns([3, 1])
        c1.slider("Echo gate (µs)", 0, dsp.RECORD_US, key="gate")
        c2.toggle("Use filter", key="use_filter")

        fig = signal_chart("Echo gate and picked peak", [
            go.Scatter(x=t_us, y=gated, name="filtered signal" if S.use_filter else "raw signal",
                       line=dict(color=BLUE, width=1)),
            go.Scatter(x=[pick["peak_us"]], y=[gated[int(pick["peak_us"] * 1e-6 * dsp.FS)]],
                       name="picked peak", mode="markers",
                       marker=dict(color=RED if wrong else GREEN, size=12, symbol="x")),
        ], height=360)
        fig.add_vrect(x0=S.gate[0], x1=S.gate[1], fillcolor=GREEN, opacity=0.12,
                      line_width=0, annotation_text="echo gate", annotation_position="top left")
        st.plotly_chart(fig, width="stretch")

    if step != STEPS[0]:
        st.caption("Red dotted line = the true echo time (the simulator knows the answer).")

# --------------------------------------------------------------------------
# References (edit references.md to add more)
# --------------------------------------------------------------------------
st.divider()
with st.expander("References"):
    st.markdown(Path(__file__).with_name("references.md").read_text(encoding="utf-8"))
