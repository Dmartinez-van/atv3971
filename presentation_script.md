# Presentation script (under 5 minutes)

About 620 words of speaking, roughly 4½ minutes at a calm pace. **[DEMO]** lines are what to click.

Before you start: open the app, step ①, Granite, Intact wall, Noise = Low.

---

## 1. Hook (0:00, about 30 s)

When geologists drill a borehole, they want to know where the rock is cracked: fractures control groundwater flow, slope stability and mine safety. But you can't see down a 100-metre hole, and the water is often too cloudy for a camera.

So we listen instead. An **acoustic televiewer** is a probe that fires ultrasonic pings at the borehole wall and listens for the echoes. My project, *Seeing Inside Rock with Sound*, simulates that signal chain using the DSP from this course.

## 2. How a televiewer works (0:30, about 40 s)

**[DEMO]** Open **The instrument** page: show tab 3 (Deployment), then tab 2 (Components). Then go back to the **Simulator** page.

The probe hangs from a cable in the water-filled hole. A transducer fires a short 1.2 MHz ping, which is what real tools like the Mount Sopris QL40 use. The ping crosses the water, bounces off the wall, and comes back.

The tool records just **two numbers** per ping:
- **echo strength**: hard rock reflects strongly, while fractures and cavities scatter the sound and look dark;
- **travel time**: distance = speed × time ÷ 2, because the sound goes out and back.

A rotating mirror repeats this hundreds of times per turn, and stacking those turns builds an image of the wall.

## 3. The signal chain (1:10, about 2 min 30 s)

### ① Pulse: windowing and the DFT
**[DEMO]** Step ①. Drag Cycles from 3 down to 1, then switch the window to Rectangular.

The ping is a few cycles of a sine wave, shaped by a **window**. A shorter ping spreads over more frequencies; that's the DFT at work. Switch the window to rectangular, and the sharp edges throw energy into side lobes: −15 dB, compared with −32 dB for Hann.

**[DEMO]** Put it back to 3 cycles and Hann.

### ② Echo: convolution
**[DEMO]** Step ②. Change Granite → Coal, then Intact wall → Vug.

The wall acts like a single spike: its impulse response. **Convolving** the pulse with that spike places a copy of the ping at the echo time. Coal is softer than granite, so the echo shrinks. A vug pushes the wall further away, so the echo arrives later and weaker.

**[DEMO]** Set Granite, Intact wall, then Noise = High.

Real receivers are noisy. At high noise the echo starts to disappear.

### ③ Filter: the window method and fast convolution
**[DEMO]** Step ③. Switch the filter window to Rectangular, then back to Hann.

We know the ping lives near 1.2 MHz, so we keep only that band. Following Lecture 07, I start with an ideal brick-wall filter. On its own it rings: look at the ripples with the rectangular window. Multiplying by a Hann window smooths them out. Filtering is convolution again, and I compute it fast with the FFT, using the convolution theorem.

### ④ Window: the echo gate
**[DEMO]** Step ④. Turn "Use filter" off, then on again, and watch the left panel.

A real televiewer only searches for the echo inside a time window called the echo gate, and takes the strongest peak. Without the filter, it locks onto noise: the wrong pick shows red. With the filter, it finds the wall.

**[DEMO]** Change to a Vug. The pick goes wrong. Narrow the gate to about 79–92 µs and it recovers.

Narrowing the gate is how operators deal with weak echoes. But some echoes are simply too weak (**[DEMO]** try Coal), and that's exactly why vugs look dark on real televiewer logs.

## 4. Testing and next steps (3:40, about 40 s)

Because it's a simulator, I always know the true answer, which is the red dotted line, so I can measure the error. A test script checks my hand-written convolution against Lecture 05's worked example and NumPy, my DFT against NumPy's FFT, and my filter's gain in and out of the pass band. Everything passes.

Next: scan the probe around the hole and down the depth to build the full unrolled **image log**, where a fracture appears as a sine wave. **[DEMO]** Show The instrument page, tab 4: this is the target, drawn here straight from the rock model. After that come the stretch goals: echo playback shifted down into the audible range, and compressing the image with predictive coding.

## 5. Close (4:20, about 15 s)

So one ultrasonic ping, run through windowing, convolution, filtering and the DFT, becomes one pixel of an image of rock that nobody can see. Thank you. I'm happy to take questions.
