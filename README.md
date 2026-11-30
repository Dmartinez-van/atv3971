# Seeing Inside Rock with Sound: ATV Simulator

COMP 3931 project. A pulse-echo signal processing simulator of an acoustic televiewer (ATV), built as a Streamlit web app in Python.

## Run it

From this folder, in PowerShell:

```
.venv\Scripts\streamlit run app.py      # opens the app in your browser
.venv\Scripts\python check_dsp.py       # checks the maths against NumPy
```

If `.venv` is missing (for example on a new computer):

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

## Files

| File | What it does |
|---|---|
| `app.py` | Starting point: sets up the four pages and the top navigation. |
| `simulator.py` | **Simulator** page: controls, borehole cross-section, the four signal steps. |
| `instrument.py` | **The instrument** page: what an ATV is, its components, deployment, example logs. |
| `math_steps.py` | **The math** page: the signal chain in 20 small steps, with a 5-step talk version. |
| `why_atv.py` | **Why use it?** page: the problems an ATV helps with, how it compares with other methods, and a real example. |
| `images/` | A cropped real log from the EGS Collab dataset (CC BY 4.0, see `references.md`). |
| `dsp.py` | All the signal maths. No UI code. |
| `model.py` | A made-up stretch of borehole (layers, fractures, a vug) and its ideal image log. |
| `presentation_script.md` | A spoken demo script, under 5 minutes, with click cues. |
| `references.md` | All sources. Shown in the app's References section. |
| `check_dsp.py` | Checks my convolution and DFT against NumPy, plus the echo timing and the window side lobes. |

## Progress (Week 2 prototype)

The app follows one ping through four steps, shown one at a time:

| Step | Status | Course concept |
|---|---|---|
| ① Pulse: 1.2 MHz Hann-windowed tone burst + spectrum | ✅ done | Windows (L07), DFT (L03–04) |
| ② Echo: wall spike h[n], pulse ∗ h, noise | ✅ done | Sound, impedance, t = 2d/c (L01–02), convolution (L05) |
| ③ Filter: band-pass FIR by the window method, applied with FFT fast convolution | ✅ done | Convolution theorem (L06), window method (L07) |
| ④ Window: echo gate, then pick the peak (strength + travel time) | ✅ done | Windowing a signal in time; this is what a real ATV does |
| Depth scan → unrolled image log (2D) | later | All of the above, repeated |
| 3D view, echo playback, predictive-coding compression, window comparison | stretch | Sampling, L07–09 |

## Simplifications (so far)

- Fixed settings from a real tool (QL40-ABI): 1.2 MHz, 3-cycle pulse, 96 mm hole.
- The transducer sits at the borehole centre, so the distance to the wall equals the radius.
- Fractures and vugs are modelled as a weaker, later echo, and the wall as a single reflector.
- No attenuation in the water and no beam spreading yet.

## Sources

All references are in [`references.md`](references.md). The app shows them in a collapsible **References** section at the bottom of the page, so add new sources there.
