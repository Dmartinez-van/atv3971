r"""
app.py - the starting point of the web app. It only sets up the pages.

Run:  .venv\Scripts\streamlit run app.py
Used Claude to help build this app.

Pages:
    simulator.py   - follow one ultrasonic ping through the signal chain
    instrument.py  - what a televiewer looks like, how it's deployed, what its logs look like
    math_steps.py  - the maths behind the simulator, one small step at a time
    why_atv.py     - the geology and construction problems a televiewer helps with
"""

import streamlit as st

st.set_page_config(page_title="ATV Simulator", layout="wide")
# Less empty space above the title, so a whole step fits on a laptop screen
st.markdown("<style>.block-container {padding-top: 2rem;}</style>", unsafe_allow_html=True)

page = st.navigation(
    [
        st.Page("simulator.py", title="Simulator", icon=":material/graphic_eq:", default=True),
        st.Page("instrument.py", title="The instrument", icon=":material/info:"),
        st.Page("math_steps.py", title="The math", icon=":material/function:"),
        st.Page("why_atv.py", title="Why use it?", icon=":material/landslide:"),
    ],
    position="top",
)
page.run()
