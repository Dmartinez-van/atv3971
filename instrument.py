r"""
instrument.py - "The instrument" page: a short visual introduction to acoustic televiewers.

Four slide-like tabs: what it is, its components, how it is deployed, what its logs look like.
Facts are from the QL40-ABI user guide, the EPA ATV page and USGS (see References).
Used Claude to help build this page and draw the diagrams.
"""

from pathlib import Path

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

import dsp
import model

# Real images, all U.S. Geological Survey, public domain. Loaded from USGS when the page opens.
USGS_IMG = "https://d9-wret.s3.us-west-2.amazonaws.com/assets/palladium/production/s3fs-public/thumbnails/image/"
PHOTO_TOOL = USGS_IMG + "IMG_2103crop_0.jpg"
PHOTO_TOOL_PAGE = "https://www.usgs.gov/media/images/borehole-geophysics"
LOG_NH = USGS_IMG + "Acoustic-televiewe%20logs.jpg"
LOG_NH_PAGE = "https://www.usgs.gov/media/images/geophysical-logs-acoustic-televiewer-logs"
LOG_MULTI = USGS_IMG + "atv-c-v2.jpg"
LOG_MULTI_PAGE = "https://www.usgs.gov/media/images/multi-echo-atv-360"

ROCK_COLOURS = {
    "Granite": "#b9a7a0", "Limestone": "#d8d2b8", "Sandstone": "#e0c08a",
    "Shale": "#7d7f86", "Coal": "#3a3a3a",
}


def svg(markup):
    """Draw an SVG diagram. Lines are joined first, because Markdown would treat
    indented lines as a code block."""
    st.markdown("".join(line.strip() for line in markup.splitlines()),
                unsafe_allow_html=True)


st.title("The instrument")
st.caption("What an acoustic televiewer is, what's inside it, how it goes down a hole, "
           "and what comes back.")

tab1, tab2, tab3, tab4 = st.tabs(["1 · What it is", "2 · Components",
                                  "3 · Deployment", "4 · The logs"])

# --------------------------------------------------------------------------
# 1. What it is
# --------------------------------------------------------------------------
with tab1:
    left, right = st.columns([3, 2], gap="large")
    with left:
        st.markdown(
            "An **acoustic televiewer (ATV)** is a slim probe lowered down a borehole on a "
            "cable. It spins an ultrasonic beam around the hole and records the echo from the "
            "wall, hundreds of times per turn, to build a 360° picture of the rock.\n\n"
            "- It works in **water- or mud-filled** holes. Unlike a camera, it can see through "
            "cloudy water and in dark rock.\n"
            "- Every ping gives **two numbers**: echo **amplitude** (how reflective the wall is) "
            "and **travel time** (how far away the wall is).\n"
            "- Geologists use the images to map **fractures, bedding, vugs and breakouts**, and "
            "to measure their **dip and dip direction**.\n"
            "- Used in mineral exploration, geotechnical work, groundwater and oil and gas wells."
        )
        st.image(PHOTO_TOOL, width=520)
        st.caption("A USGS hydrologist prepares an acoustic televiewer for logging in Monroe "
                   "County, West Virginia (2020). The long silver tube on the sawhorses is the "
                   "probe. Photo: U.S. Geological Survey, Virginia and West Virginia Water "
                   f"Science Center, public domain. [Source]({PHOTO_TOOL_PAGE})")
    with right:
        st.markdown("**A typical tool (Mount Sopris / ALT QL40-ABI)**")
        st.markdown(
            "| Feature | Value |\n|---|---|\n"
            "| Frequency | 1.2 MHz (ultrasound) |\n"
            "| Probe diameter | about 40 mm |\n"
            "| Measurements per turn | 72 to 360 |\n"
            "| Beam spot on the wall | about 3 mm (focused) |\n"
            "| Hole sizes | about 5 to 51 cm |\n"
            "| Records | amplitude, travel time, full waveform |"
        )
        st.link_button("Close-up photos of the QL40-ABI-2G (manufacturer's site)",
                       "https://geomatrix.co.uk/land-products/borehole-logging/borehole-probes/"
                       "quick-link-probes/ql40-abi-2g")

# --------------------------------------------------------------------------
# 2. Components
# --------------------------------------------------------------------------
PROBE_SVG = """
<svg viewBox="0 0 1000 260" width="100%" style="max-width:900px" role="img" aria-label="Labelled schematic of an acoustic televiewer probe">
<style>
.lbl{font:600 15px sans-serif;fill:currentColor}
.sub{font:13px sans-serif;fill:currentColor;opacity:.75}
.lead{stroke:currentColor;stroke-width:1;opacity:.5}
</style>
<line x1="20" y1="70" x2="980" y2="70" stroke="#8a7a70" stroke-width="2" stroke-dasharray="6 5"/>
<line x1="20" y1="190" x2="980" y2="190" stroke="#8a7a70" stroke-width="2" stroke-dasharray="6 5"/>
<text x="975" y="64" text-anchor="end" class="sub">borehole wall</text>
<line x1="0" y1="130" x2="45" y2="130" stroke="#444" stroke-width="4"/>
<rect x="45" y="112" width="70" height="36" rx="6" fill="#555"/>
<rect x="115" y="112" width="300" height="36" fill="#6f7d8c"/>
<rect x="415" y="112" width="140" height="36" fill="#5c8a72"/>
<rect x="555" y="112" width="120" height="36" fill="#8c7a5c"/>
<rect x="675" y="112" width="230" height="36" fill="#9fb8c8"/>
<rect x="820" y="112" width="60" height="36" fill="#bfe3f2" stroke="#2a6fdb" stroke-width="2" stroke-dasharray="4 3"/>
<path d="M905 112 h25 a18 18 0 0 1 0 36 h-25 z" fill="#555"/>
<rect x="700" y="116" width="14" height="28" fill="#d9534f"/>
<line x1="716" y1="130" x2="842" y2="130" stroke="#d9534f" stroke-width="2" marker-end="url(#arr)"/>
<line x1="836" y1="146" x2="866" y2="114" stroke="#222" stroke-width="5"/>
<line x1="851" y1="130" x2="851" y2="188" stroke="#d9534f" stroke-width="2" marker-end="url(#arr)"/>
<path d="M150 112 Q200 66 250 112 M150 148 Q200 194 250 148" fill="none" stroke="#999" stroke-width="3"/>
<path d="M560 112 Q610 66 660 112 M560 148 Q610 194 660 148" fill="none" stroke="#999" stroke-width="3"/>
<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0 L10 5 L0 10 z" fill="#d9534f"/></marker></defs>
<line x1="80" y1="112" x2="80" y2="32" class="lead"/><text x="80" y="24" text-anchor="middle" class="lbl">① Cable head</text>
<line x1="265" y1="148" x2="265" y2="222" class="lead"/><text x="265" y="240" text-anchor="middle" class="lbl">② Electronics + DSP</text>
<line x1="485" y1="112" x2="485" y2="32" class="lead"/><text x="485" y="24" text-anchor="middle" class="lbl">③ Orientation sensors</text>
<line x1="615" y1="148" x2="615" y2="222" class="lead"/><text x="615" y="240" text-anchor="middle" class="lbl">④ Motor</text>
<line x1="707" y1="112" x2="707" y2="32" class="lead"/><text x="707" y="24" text-anchor="middle" class="lbl">⑤ Transducer</text>
<line x1="866" y1="112" x2="900" y2="32" class="lead"/><text x="905" y="24" text-anchor="middle" class="lbl">⑥ Mirror + window</text>
<line x1="200" y1="80" x2="200" y2="52" class="lead"/><text x="200" y="46" text-anchor="middle" class="sub">⑦ centraliser</text>
</svg>
"""

with tab2:
    svg(PROBE_SVG)
    st.caption("Schematic, not to scale. Red = the ultrasonic pulse: from the transducer, "
               "along the tool, off the spinning mirror and out to the wall.")
    c1, c2 = st.columns(2, gap="large")
    c1.markdown(
        "1. **Cable head**: connects to the wireline cable, which carries power down and "
        "data up.\n"
        "2. **Electronics + DSP**: digitises the full echo waveform, applies the echo gate, "
        "and picks amplitude and travel time, which is what the Simulator page does.\n"
        "3. **Orientation sensors**: a magnetometer and accelerometers, so the image can be "
        "turned to face north and the tool's tilt is known."
    )
    c2.markdown(
        "4. **Motor**: spins the mirror at a steady speed.\n"
        "5. **Transducer**: a piezoelectric crystal that sends the 1.2 MHz ping *and* "
        "listens for the echo.\n"
        "6. **Mirror + acoustic window**: the mirror turns the beam 90° and focuses it on the "
        "wall; the window lets sound out while keeping fluid away from the mirror's motor.\n"
        "7. **Centralisers**: spring bows that keep the probe in the middle of the hole."
    )

# --------------------------------------------------------------------------
# 3. Deployment
# --------------------------------------------------------------------------
DEPLOY_SVG = """
<svg viewBox="0 0 1000 560" width="100%" role="img" aria-label="Diagram of a televiewer deployed down a borehole from a logging truck">
<style>
.lbl{font:600 15px sans-serif;fill:currentColor}
.sub{font:13px sans-serif;fill:currentColor;opacity:.75}
.rock{font:600 14px sans-serif;fill:#111}
.lead{stroke:currentColor;stroke-width:1;opacity:.5}
</style>
<rect x="0" y="110" width="720" height="50" fill="#a98b6b"/>
<rect x="0" y="160" width="720" height="130" fill="#e0c08a"/>
<rect x="0" y="290" width="720" height="100" fill="#7d7f86"/>
<rect x="0" y="390" width="720" height="160" fill="#b9a7a0"/>
<text x="12" y="140" class="rock">Overburden</text>
<text x="12" y="230" class="rock">Sandstone</text>
<text x="12" y="345" class="rock">Shale</text>
<text x="12" y="475" class="rock">Granite</text>
<line x1="0" y1="110" x2="720" y2="110" stroke="#5a4632" stroke-width="3"/>
<line x1="380" y1="455" x2="680" y2="520" stroke="#111" stroke-width="5"/>
<rect x="515" y="110" width="30" height="440" fill="#d9d9d9"/>
<rect x="515" y="205" width="30" height="345" fill="#bfe3f2"/>
<line x1="515" y1="205" x2="545" y2="205" stroke="#2a6fdb" stroke-width="2"/>
<rect x="511" y="104" width="5" height="70" fill="#333"/>
<rect x="544" y="104" width="5" height="70" fill="#333"/>
<rect x="60" y="45" width="170" height="65" rx="4" fill="#4a6fa5"/>
<rect x="230" y="65" width="60" height="45" rx="6" fill="#3b5a88"/>
<rect x="244" y="72" width="34" height="18" fill="#bfe3f2"/>
<circle cx="135" cy="78" r="20" fill="#2c3e50" stroke="#ddd" stroke-width="2"/>
<rect x="175" y="62" width="40" height="28" fill="#222" stroke="#ddd"/>
<circle cx="90" cy="112" r="12" fill="#222"/><circle cx="200" cy="112" r="12" fill="#222"/><circle cx="262" cy="112" r="12" fill="#222"/>
<line x1="495" y1="110" x2="525" y2="28" stroke="#888" stroke-width="3"/>
<line x1="565" y1="110" x2="535" y2="28" stroke="#888" stroke-width="3"/>
<circle cx="530" cy="30" r="11" fill="none" stroke="#ccc" stroke-width="3"/>
<line x1="135" y1="58" x2="526" y2="19" stroke="#444" stroke-width="2"/>
<line x1="530" y1="30" x2="530" y2="300" stroke="#444" stroke-width="2"/>
<rect x="524" y="300" width="12" height="105" rx="3" fill="#333"/>
<path d="M524 312 Q512 322 524 332 M536 312 Q548 322 536 332 M524 375 Q512 385 524 395 M536 375 Q548 385 536 395" fill="none" stroke="#999" stroke-width="2"/>
<ellipse cx="530" cy="365" rx="15" ry="5" fill="none" stroke="#d9534f" stroke-width="2" stroke-dasharray="3 2"/>
<line x1="590" y1="420" x2="590" y2="330" stroke="currentColor" stroke-width="2" marker-end="url(#up)"/>
<defs><marker id="up" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0 L10 5 L0 10 z" fill="currentColor"/></marker></defs>
<text x="60" y="34" class="lbl">Logging truck</text>
<text x="190" y="34" class="sub">winch + logging computer</text>
<line x1="541" y1="30" x2="735" y2="40" class="lead"/><text x="740" y="38" class="lbl">Sheave + depth encoder</text><text x="740" y="56" class="sub">measures how much cable is out</text>
<line x1="549" y1="140" x2="735" y2="130" class="lead"/><text x="740" y="128" class="lbl">Steel casing</text><text x="740" y="146" class="sub">no image here; it blocks the rock</text>
<line x1="545" y1="205" x2="735" y2="205" class="lead"/><text x="740" y="203" class="lbl">Water level</text><text x="740" y="221" class="sub">sound needs fluid, so log below this</text>
<line x1="536" y1="350" x2="735" y2="300" class="lead"/><text x="740" y="298" class="lbl">Televiewer probe</text><text x="740" y="316" class="sub">centralised, beam spinning (red)</text>
<line x1="590" y1="375" x2="735" y2="380" class="lead"/><text x="740" y="378" class="lbl">Logged going up</text><text x="740" y="396" class="sub">slow, steady speed</text>
<line x1="660" y1="515" x2="735" y2="480" class="lead"/><text x="740" y="478" class="lbl">Fracture</text><text x="740" y="496" class="sub">cuts the hole at an angle</text>
</svg>
"""

with tab3:
    left, right = st.columns([3, 2], gap="large")
    with left:
        svg(DEPLOY_SVG)
        st.caption("Schematic, not to scale.")
    with right:
        st.markdown(
            "1. The probe hangs from a **wireline cable** on a winch. The cable carries "
            "power down and data up to the logging computer.\n"
            "2. A **depth encoder** on the sheave counts how much cable is out, so every "
            "row of the image gets a depth.\n"
            "3. The probe is lowered to the bottom, then **logged on the way up** at a "
            "slow, steady speed while the beam spins.\n"
            "4. It only images where the hole is **open and fluid-filled**: not above the "
            "water level, and not behind steel casing.\n"
            "5. **Centralisers** keep the probe in the middle, so travel time maps to "
            "distance (d = c·t/2).\n"
            "6. Orientation sensors tag each turn with **north**, so features get a true "
            "dip direction."
        )

# --------------------------------------------------------------------------
# 4. The logs
# --------------------------------------------------------------------------
@st.cache_data
def example_log():
    return model.ideal_image()


with tab4:
    depth, azimuth, amp, travel, litho = example_log()

    fig = make_subplots(rows=1, cols=3, shared_yaxes=True, horizontal_spacing=0.03,
                        column_widths=[0.08, 0.46, 0.46],
                        subplot_titles=("Rock", "Amplitude", "Travel time"))
    # lithology column: one coloured block per layer
    names = list(dict.fromkeys(litho))
    for name in names:
        rows = depth[litho == name]
        fig.add_shape(type="rect", x0=0, x1=1, y0=rows[0], y1=rows[-1] + model.DZ_M,
                      fillcolor=ROCK_COLOURS[name], line_width=0, row=1, col=1)
        fig.add_annotation(x=0.5, y=(rows[0] + rows[-1]) / 2, text=name, showarrow=False,
                           textangle=-90, font=dict(color="#111", size=12), row=1, col=1)
    fig.add_trace(go.Heatmap(z=amp, x=azimuth, y=depth, colorscale="YlOrBr_r",
                             zmin=0.3, zmax=0.9, showscale=False,
                             hovertemplate="%{y:.2f} m, %{x:.0f}°<br>amplitude %{z:.2f}"
                                           "<extra></extra>"), row=1, col=2)
    fig.add_trace(go.Heatmap(z=travel, x=azimuth, y=depth, colorscale="Blues",
                             zmin=63.5, zmax=66, showscale=False,
                             hovertemplate="%{y:.2f} m, %{x:.0f}°<br>%{z:.1f} µs"
                                           "<extra></extra>"), row=1, col=3)
    # labels for the features
    r_m = dsp.RADIUS_MM / 1000
    notes = [(model.plane_depth(300, *model.FRACTURES[0], r_m), 300, "fracture"),
             (model.plane_depth(120, *model.FRACTURES[1], r_m), 120, "fracture"),
             (model.plane_depth(40, *model.LAYERS[1][1], r_m), 40, "bedding contact"),
             (model.VUG[0], model.VUG[1] + 30, "vug")]
    for y, x, text in notes:
        fig.add_annotation(x=x, y=y, text=text, showarrow=True, arrowhead=2, ax=40, ay=-25,
                           font=dict(size=12, color="#111"), bgcolor="rgba(255,255,255,0.85)",
                           arrowcolor="#222", row=1, col=2)
    fig.update_xaxes(visible=False, row=1, col=1, range=[0, 1])
    for col in (2, 3):
        fig.update_xaxes(tickvals=[0, 90, 180, 270, 360], ticktext=["N", "E", "S", "W", "N"],
                         range=[0, 360], row=1, col=col)
    fig.update_yaxes(autorange="reversed", title_text="depth (m)", row=1, col=1)
    fig.update_layout(height=600, margin=dict(l=10, r=10, t=40, b=10))

    left, right = st.columns([3, 2], gap="large")
    left.plotly_chart(fig, width="stretch")
    with right:
        st.markdown(
            "The wall is **unrolled** like a label peeled off a can: left to right goes "
            "N → E → S → W → N around the hole, and down the page is depth.\n\n"
            "- **Amplitude** (left image): bright = hard, reflective rock; dark = soft rock or "
            "places that scatter the beam. Granite is brighter than shale.\n"
            "- **Travel time** (right image): dark = the wall is further away. Fractures and "
            "the vug show up here too.\n"
            "- A **flat-lying** surface is a horizontal line. A **tilted** one is a "
            "**sine wave**: the steeper it dips, the taller the wave.\n"
            "- **Dip** = arctan(wave height ÷ hole diameter). The wave's **lowest point** "
            "is the dip direction.\n"
            "- A **vug** is a dark blob: weak echo, long travel time."
        )
        z0, dip, ddir = model.FRACTURES[0]
        height = 2 * dsp.RADIUS_MM / 1000 * np.tan(np.radians(dip))
        st.info(f"**Try it:** the upper fracture's wave is {height * 100:.0f} cm tall in a "
                f"{2 * dsp.RADIUS_MM / 10:.1f} cm hole, so its dip = arctan({height * 100:.1f} ÷ "
                f"{2 * dsp.RADIUS_MM / 10:.1f}) = **{dip}°**. Its lowest point is at "
                f"**{ddir}°** (SE).")
        st.caption("Illustration computed from the simulator's rock model (ideal, no pulses "
                   "or noise). The full depth scan through the real signal chain comes next.")

    # ---- Real logs, for comparison ----
    st.divider()
    st.subheader("Real televiewer logs")
    real1, real2, notes = st.columns([3, 2, 3], gap="large")
    with real1:
        st.image(LOG_NH, width="stretch")
        st.caption("Caliper, transit-time and amplitude logs from a fractured-bedrock research "
                   "site in central New Hampshire. Image: U.S. Geological Survey, New York Water "
                   f"Science Center (2000), public domain. [Source]({LOG_NH_PAGE})")
    with real2:
        st.image(LOG_MULTI, width="stretch")
        st.caption("Multi-echo televiewer arrival-time images through plastic casing: (1) a "
                   "casing centraliser, (2) a fracture behind the casing. Image: U.S. Geological "
                   f"Survey, Water Resources Mission Area, public domain. [Source]({LOG_MULTI_PAGE})")
    with notes:
        st.markdown(
            "**Compare with the simulated log above:**\n\n"
            "- The New Hampshire log shows the same **two images**: *transit time* (travel "
            "time) and *amplitude*, unrolled N → E → S → W → N.\n"
            "- Where both **caliper** curves bulge, the hole is wider. Both images go dark "
            "there: a weak, late echo, just like the simulator's fractures and vug. USGS notes "
            "the fracture at 29.4 m produced most of the well's water.\n"
            "- Real rock is messier than the model: texture, partial fractures, and noise.\n"
            "- The multi-echo tool records **several echoes per ping**, so it can see the "
            "casing *and* the rock behind it."
        )

# --------------------------------------------------------------------------
# References (edit references.md to add more)
# --------------------------------------------------------------------------
st.divider()
with st.expander("References"):
    st.markdown(Path(__file__).with_name("references.md").read_text(encoding="utf-8"))
