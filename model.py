"""
model.py - a made-up 1.5 m stretch of borehole: rock layers, two fractures and a vug.

Used for the example log on the instrument page, and later for the full depth scan.
Used Claude to help write this file.

Every planar feature (a bedding contact or a fracture) is described like a geologist
would: depth where it crosses the hole centre, dip, and dip direction.
"""

import numpy as np

import dsp

TOP_M, BOTTOM_M = 45.0, 46.5     # depth interval shown (metres)
DZ_M = 0.005                     # one image row every 5 mm
N_AZ = 144                       # measurements per turn (a real QL40 offers 72 to 360)

# Rock layers from the top down. Each new layer starts at a contact plane:
#   (depth at the hole centre in m, dip in degrees, dip direction in degrees)
LAYERS = [
    ("Sandstone", None),
    ("Shale", (45.45, 15, 200)),
    ("Granite", (46.05, 10, 160)),
]
FRACTURES = [(45.75, 65, 120), (46.30, 50, 300)]   # open fractures, same format
VUG = (45.20, 210, 0.04)                            # depth m, azimuth deg, radius m
FRACTURE_THICKNESS_M = 0.012                        # how thick a fracture looks on the image


def plane_depth(azimuth_deg, z0, dip_deg, dip_dir_deg, radius_m):
    """Depth where a dipping plane cuts the borehole wall at a given azimuth.

    It is deepest on the dip-direction side and shallowest on the opposite side,
    so when the wall is unrolled flat, the plane traces one full sine wave.
    """
    swing = radius_m * np.tan(np.radians(dip_deg))
    return z0 + swing * np.cos(np.radians(azimuth_deg - dip_dir_deg))


def ideal_image(seed=0):
    """Amplitude and travel-time images of the wall, straight from the model.

    No pulses or noise here: this is the answer a perfect televiewer would give.
    Returns depth (m), azimuth (deg), amplitude, travel time (µs), lithology per row.
    """
    r = dsp.RADIUS_MM / 1000
    depth = np.arange(TOP_M, BOTTOM_M, DZ_M)
    azimuth = np.arange(N_AZ) * 360 / N_AZ
    Z, A = np.meshgrid(depth, azimuth, indexing="ij")     # one value per image pixel

    # 1. Which rock is at each pixel? Below each contact plane, the next layer starts.
    rock = np.full(Z.shape, LAYERS[0][0], dtype=object)
    for name, contact in LAYERS[1:]:
        rock[Z >= plane_depth(A, *contact, r)] = name
    amplitude = np.vectorize(dsp.reflection_coefficient)(rock).astype(float)
    extra_m = np.zeros(Z.shape)                           # extra distance to the reflector

    # 2. Fractures: weak, slightly late echoes along each sine wave
    frac_extra, frac_fraction = dsp.FEATURES["Open fracture"]
    for plane in FRACTURES:
        on_fracture = np.abs(Z - plane_depth(A, *plane, r)) < FRACTURE_THICKNESS_M / 2
        amplitude[on_fracture] *= frac_fraction
        extra_m[on_fracture] += frac_extra

    # 3. The vug: a round pocket on the wall, very weak and late
    vug_extra, vug_fraction = dsp.FEATURES["Vug (cavity)"]
    vz, vaz, vrad = VUG
    d_az = (A - vaz + 180) % 360 - 180                    # shortest way round, in degrees
    around_m = r * np.radians(d_az)                       # that angle as distance on the wall
    in_vug = np.hypot(Z - vz, around_m) < vrad
    amplitude[in_vug] *= vug_fraction
    extra_m[in_vug] += vug_extra

    # 4. A little natural texture, so it looks like rock and not a cartoon
    rng = np.random.default_rng(seed)
    amplitude *= 1 + 0.06 * rng.standard_normal(Z.shape)
    travel_us = dsp.travel_time(r + extra_m) * 1e6 + 0.03 * rng.standard_normal(Z.shape)

    # Lithology column: the rock at the hole centre for each depth
    lithology = np.full(depth.shape, LAYERS[0][0], dtype=object)
    for name, contact in LAYERS[1:]:
        lithology[depth >= contact[0]] = name
    return depth, azimuth, amplitude, travel_us, lithology
