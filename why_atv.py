r"""
why_atv.py - "Why use it?" page: the geology and construction problems a televiewer
helps with, and when to choose it over something else.

Five slide-like tabs. Facts and numbers come from the papers listed in references.md.
Used Claude to help research and build this page.
"""

from pathlib import Path

import numpy as np
import plotly.graph_objects as go
import streamlit as st

import dsp
import model

BLUE = "#2a6fdb"
RED = "#d9534f"
GREEN = "#2e9d5b"
ROCK = "#b9a7a0"

REAL_LOG = Path(__file__).parent / "images" / "egs_collab_e1i_compare.jpg"

# A simple example slope for tab 2
FACE_DIP = 60          # how steep the slope face is (degrees)
FACE_DIRECTION = 90    # the face looks east
FRICTION = 30          # friction angle: a block on a gentler surface won't slide (degrees)
DIRECTION_LIMIT = 20   # the fracture must point within about 20 degrees of the face direction
SLOPE_HEIGHT = 20      # metres
BOREHOLE_X = -8        # the borehole is 8 m behind the top edge of the slope

# Remember the controls, even when the page is hidden (see simulator.py)
DEFAULTS = {"why_dip": 45, "why_direction": 90}
for key, value in DEFAULTS.items():
    st.session_state[key] = st.session_state.get(key, value)
S = st.session_state

st.title("Why use a televiewer?")
st.markdown("**Short answer:** use one when a decision depends on **where the fractures are and "
            "which way they tilt**, especially if the core is broken or missing, or the "
            "water is too cloudy for a camera.")

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "1 · The problem", "2 · Try it: could it slide?", "3 · Where it helps",
    "4 · Why not something else?", "5 · A real example"])

# --------------------------------------------------------------------------
# 1. The problem
# --------------------------------------------------------------------------
with tab1:
    c1, c2 = st.columns(2, gap="large")
    c1.markdown(
        "#### What makes rock difficult\n"
        "- **It's hidden.** A borehole is a narrow look into a large volume of rock.\n"
        "- **Existing fractures can control how it fails.** A block can slide along one even "
        "when the rock around it is strong.\n"
        "- **Direction matters.** The same fracture can be harmless in one slope and dangerous "
        "in another.\n"
        "- **Water follows openings.** Connected open fractures can carry water into a "
        "tunnel, under a dam or to a well."
    )
    c2.markdown(
        "#### Why core alone may not be enough\n"
        "**Core** is the cylinder of rock that a hollow drill bit brings up.\n\n"
        "- **Core can turn** as it's recovered. Without a reliable orientation mark, you lose "
        "a fracture's true direction.\n"
        "- **Broken ground is the hardest part.** Pieces get lost or won't fit back together, "
        "so there can be gaps in the data.\n"
        "- **Drilling makes new breaks**, which can be hard to tell from natural ones.\n\n"
        "Gaps mean more uncertainty, so the design may need to be more cautious "
        "(Thomas et al., 2015)."
    )

# --------------------------------------------------------------------------
# 2. Try it: could it slide?
# --------------------------------------------------------------------------
with tab2:
    c1, c2 = st.columns(2, gap="large")
    c1.slider("Fracture dip: how steeply it tilts (°)", 10, 75, step=5, key="why_dip")
    c2.slider("Dip direction: which way it tilts down (0 = N, 90 = E, 180 = S, 270 = W)",
              0, 355, step=5, key="why_direction")

    # The three checks. The angle difference goes the short way round the compass.
    difference = abs((S.why_direction - FACE_DIRECTION + 180) % 360 - 180)
    checks = [
        (difference <= DIRECTION_LIMIT,
         f"It tilts out of the slope (within {DIRECTION_LIMIT}° of the face direction)"),
        (S.why_dip < FACE_DIP,
         f"It's less steep than the {FACE_DIP}° face, so it can come out of the face"),
        (S.why_dip > FRICTION,
         f"It's steeper than the {FRICTION}° friction angle, so a block could overcome friction"),
    ]
    can_slide = all(passed for passed, _ in checks)
    colour = RED if can_slide else GREEN

    left, middle, right = st.columns([5, 4, 4], gap="medium")
    with left:
        # Side view of the slope, looking north: west on the left, east on the right
        toe_x = SLOPE_HEIGHT / np.tan(np.radians(FACE_DIP))
        fig = go.Figure(go.Scatter(
            x=[-25, 0, toe_x, 25, 25, -25], y=[0, 0, -SLOPE_HEIGHT, -SLOPE_HEIGHT, -28, -28],
            fill="toself", fillcolor=ROCK, line=dict(color="#555"), mode="lines"))
        # In this view a fracture looks tilted by its "apparent dip"
        slope_in_view = (np.tan(np.radians(S.why_dip))
                         * np.cos(np.radians(S.why_direction - FACE_DIRECTION)))
        x = np.linspace(-25, 25, 600)
        surface = np.interp(x, [-25, 0, toe_x, 25], [0, 0, -SLOPE_HEIGHT, -SLOPE_HEIGHT])
        for start in range(-160, 161, 8):              # a set of parallel fractures
            y = start - slope_in_view * x
            y = np.where((y <= surface) & (y >= -28), y, np.nan)      # only draw inside rock
            fig.add_trace(go.Scatter(x=x, y=y, mode="lines", line=dict(color=colour, width=2)))
        fig.add_shape(type="line", x0=BOREHOLE_X, x1=BOREHOLE_X, y0=2, y1=-25,
                      line=dict(color=BLUE, width=5))
        fig.add_annotation(x=BOREHOLE_X, y=3.5, text="borehole", showarrow=False)
        fig.update_xaxes(range=[-25, 25], title="west  ←  metres  →  east", constrain="domain")
        fig.update_yaxes(range=[-28, 6], visible=False, scaleanchor="x", constrain="domain")
        fig.update_layout(title="The slope from the side", height=380, showlegend=False,
                          margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(fig, width="stretch")

    with middle:
        # What one of these fractures looks like on the unrolled borehole wall
        azimuth = np.arange(0, 361, 5)
        depth_cm = model.plane_depth(azimuth, 0, S.why_dip, S.why_direction,
                                     dsp.RADIUS_MM / 1000) * 100
        lowest = np.argmax(depth_cm)
        fig = go.Figure(go.Scatter(x=azimuth, y=depth_cm, line=dict(color="#222", width=5)))
        fig.add_trace(go.Scatter(x=[azimuth[lowest]], y=[depth_cm[lowest]], mode="markers",
                                 marker=dict(color=RED, size=13)))
        fig.update_xaxes(range=[0, 360], tickvals=[0, 90, 180, 270, 360],
                         ticktext=["N", "E", "S", "W", "N"])
        fig.update_yaxes(range=[20, -20], title="depth from the middle (cm)")
        fig.update_layout(title="One fracture on the televiewer", height=380, showlegend=False,
                          plot_bgcolor="#e9c46a", margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(fig, width="stretch")

    with right:
        st.markdown("**Could a block slide out?** All three must be true:")
        for passed, text in checks:
            st.markdown(f"{'🔴 **True:**' if passed else '⚪ **False:**'} {text}")
        if can_slide:
            st.error("**Sliding is possible.** All three checks are true, so this needs a "
                     "proper stability analysis.")
        else:
            st.success("**This type of sliding isn't possible here**, because at least one "
                       "check is false. Other types of failure still need checking.")
        st.markdown(f"**The red dot** is the wave's lowest point, so the fracture tilts towards "
                    f"**{S.why_direction}°**. In this vertical hole, core without an "
                    f"orientation mark could show the **{S.why_dip}°** dip, but not the "
                    "direction.")
    st.caption("A simplified teaching example, not a design tool. It shows only three of the "
               "planar sliding conditions (Wyllie & Mah, 2004, in Eberhardt, 2017). A slide also "
               "needs gaps or weak surfaces at its sides and back so the block can break free. "
               "The 30° friction angle is just an example. The side view shows a set of "
               "parallel fractures.")

# --------------------------------------------------------------------------
# 3. Where it helps
# --------------------------------------------------------------------------
with tab3:
    st.markdown(
        "| Project | The question | What the ATV adds | What it can help decide | "
        "Real-world use |\n"
        "|---|---|---|---|---|\n"
        "| **Road cuts and open-pit mines** | Could blocks slide out? | Fracture dip and "
        "direction | How steep to cut the slope | Slope study for a proposed mine in northern Sweden, "
        "using ATV *and* oriented core ¹ |\n"
        "| **Tunnels and underground mines** | Which fractures will we cross? | Fracture "
        "positions, spacing and direction | Tunnel direction and rock support | Televiewers "
        "are becoming routine in underground design ¹ |\n"
        "| **Dams** | Are there fractures or weak layers underneath? | Fractures and "
        "bedding beneath the dam | Where to test or seal the rock | Bull Shoals Dam, 2021: 9 "
        "boreholes logged with ATV and OTV ² |\n"
        "| **Groundwater** | Where might water enter the well? | Fractures that look open | "
        "Where to run flow tests and take samples | New Hampshire: one fracture produced "
        "most of a well's water (see *The instrument*, tab 4) ³ |\n"
        "| **Rock stress** | Which way is the rock squeezed? | Breakouts: opposite sides "
        "of the hole where the rock has broken away | How to model the ground around a mine | "
        "Olympic Dam mine: 154 breakouts, found in 38 of 96 holes ⁴ |\n"
        "| **Geothermal research** | Did injecting fluid change the rock? | Scans from "
        "before and after | Where to look for new fractures | EGS Collab (tab 5) ⁵ |"
    )
    st.caption("¹ Gwynn et al., 2013. ² Payne & Pasley, 2021 (USGS). ³ USGS, 2000. "
               "⁴ Fowler & Weir, 2008. ⁵ Schwering, 2018. The \"can help decide\" column gives "
               "typical uses, not what each project decided. In a near-vertical hole, "
               "breakouts form in the direction of the *least* horizontal stress. They show "
               "direction, but stress size needs more information, such as rock strength.")

# --------------------------------------------------------------------------
# 4. Why not something else?
# --------------------------------------------------------------------------
with tab4:
    st.markdown(
        "| | **Acoustic televiewer (ATV)** | **Optical televiewer (OTV)** | "
        "**Oriented core** |\n"
        "|---|---|---|---|\n"
        "| Cloudy water | ✅ Usually (thick mud can be a problem) | ❌ Needs clear water | "
        "✅ Yes |\n"
        "| Dry hole | ❌ Must be filled with fluid | ✅ Yes | ✅ Yes |\n"
        "| Fracture direction | ✅ Measured in the hole | ✅ Measured in the hole | "
        "⚠️ Only with a good orientation mark |\n"
        "| Broken or missing core | ✅ Often, if the hole stays open | "
        "✅ Often, if the hole stays open and the view is clear | ❌ Difficult |\n"
        "| Open or filled fractures | ✅ Clues from strength *and* travel time | "
        "❌ Hard to tell apart | ⚠️ You can see the filling, but drilling can cause breaks |\n"
        "| Rock type and colour | ⚠️ Only indirect clues | ✅ You can see them | "
        "✅ You can see and test them |\n"
        "| Strength, roughness and minerals | ❌ No sample | ❌ No sample | "
        "✅ You can test them |\n"
        "| Works without drilling core | ✅ Yes | ✅ Yes | ❌ No |"
    )
    st.caption("Sources: Gwynn et al., 2013; Thomas et al., 2015; Williams & Johnson, 2004; "
               "U.S. EPA. Conditions vary from site to site.")

    c1, c2, c3 = st.columns(3, gap="large")
    c1.metric("Estimated direction error: televiewer vs core", "6° vs 9–16°")
    c1.caption("The televiewer figure is an average that includes picking and sensor error. "
               "The core range depends on core size and leaves out any core spin. These "
               "are estimates, not a test at every site (Gwynn et al., 2013).")
    c2.metric("Oriented-core data with a high-confidence mark", "26%")
    c2.caption("In the Swedish study, 1,937 of 7,458 oriented-core measurements had one. The "
               "ATV and core each covered sections the other couldn't. The ATV data was only "
               "rated medium confidence, because it was picked without checking the core "
               "(Gwynn et al., 2013).")
    c3.metric("Televiewer picks removed after checking core", "185 of 505")
    c3.caption("In one borehole, technicians picked 505 features from the images alone. "
               "Engineers who could also see the core kept 320. **That's why it's best to use "
               "both** (Gwynn et al., 2013).")

    c1, c2 = st.columns(2, gap="large")
    c1.success("**Choose an ATV when**\n"
               "- fracture direction affects the design\n"
               "- core is broken, missing or wasn't drilled\n"
               "- the hole is full of fluid, but too cloudy for a camera\n"
               "- you want to compare the same hole over time")
    c2.warning("**Choose or add something else when**\n"
               "- you need to test the rock's strength: **core**\n"
               "- the hole won't hold water, or rock colour matters: **OTV**\n"
               "- you need to know which fractures carry water: **flow tests**\n"
               "- the rock is magnetic: check the direction with a **gyro**\n"
               "- the hole might collapse (the probe could get stuck) or has steel casing: "
               "**an ATV may not work**")

# --------------------------------------------------------------------------
# 5. A real example
# --------------------------------------------------------------------------
with tab5:
    left, right = st.columns([3, 2], gap="large")
    with left:
        st.image(str(REAL_LOG), width=720)
        st.caption("Borehole E1-I, about 38.1 to 38.6 m along the hole. Data: Schwering, P. "
                   "(2018), *EGS Collab Experiment 1: Wireline Geophysical Well Logs*, "
                   "[doi:10.15121/2350797](https://doi.org/10.15121/2350797), "
                   "[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Cropped (some "
                   "tracks and the header removed) and resized.")
    with right:
        st.markdown(
            "**EGS Collab** is a geothermal research project at the Sanford Underground "
            "Research Facility in South Dakota. The team compared scans from before and after "
            "**stimulation** (injecting fluid to open fractures) to study the fractures it "
            "produced. The holes are **HQ size**, like the one in the Simulator.\n\n"
            "**From left to right:** optical image, then acoustic (ATV) scans from "
            "**January 2018**, **May 2018** and **February 2020**.\n\n"
            "**What to look for**\n"
            "- **The change:** irregular dark marks at about 38.15 to 38.5 m in **2020**. "
            "They don't appear in either 2018 scan.\n"
            "- **What dark means:** a weak echo. The wall may be cracked, rough or "
            "chipped there. On its own, this image can't tell you which, or what caused it.\n"
            "- **The wide vertical stripes:** these usually mean the probe was off-centre, "
            "so they're probably not part of the rock. That's why centralisers matter.\n"
            "- **The optical image:** it shows rock texture and pale lines that are hard to "
            "see in the acoustic scans. The two tools show different things.\n\n"
            "Compare the scans by **depth**. The 2020 scan is labelled differently "
            "(R-MN), so its left-to-right direction may not match the others. In this project, "
            "the team picked fracture directions from the **optical** images and used the "
            "ATV scans for this before-and-after comparison."
        )

# --------------------------------------------------------------------------
# References (edit references.md to add more)
# --------------------------------------------------------------------------
st.divider()
with st.expander("References"):
    st.markdown(Path(__file__).with_name("references.md").read_text(encoding="utf-8"))
