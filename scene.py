"""Draws assets/scene.png, the pixel night scene on the homepage: python3 scene.py   (needs numpy and Pillow)"""
import numpy as np
from PIL import Image

W, H, MAST, MOON = 640, 80, 284, (352, 24)     # one art pixel is shown as 3x3 screen pixels
rng = np.random.default_rng(11)
PAL = ['0a0c0b', '0f1613', '15211b', '1d3127', '2a4738', '3f6950', '64a07b', '8fd6a5', 'eef6ef', 'ff5a4f', 'cfe3d5', 'f0b860']
B = np.array([[0]])
for _ in range(3):
    B = np.block([[4 * B, 4 * B + 2], [4 * B + 3, 4 * B + 1]])
bayer = np.tile((B + .5) / 64, (H // 8 + 1, W // 8 + 1))[:H, :W]
y, x = np.mgrid[:H, :W].astype(float)


def ridge(base, amp, scale):
    """A smooth random skyline."""
    line = np.zeros(W)
    for k in range(4):
        n = int(W / scale * 2 ** k) + 3
        line += np.interp(np.arange(W), np.linspace(0, W, n), rng.uniform(-1, 1, n)) / 1.9 ** k
    return base + amp * line


# sky: dark at the top, faint light at the horizon and round the moon
d = np.hypot(x - MOON[0], y - MOON[1])
light = .35 + 3.0 * (y / 58) ** 2.2 + 2.3 * np.exp(-d / 15) + .5 * np.sin(y / 5 + x / 70) * np.exp(-((y - 34) / 13) ** 2)
img = np.floor(np.clip(light, 0, 5.4) + bayer).astype(int)
for _ in range(120):
    sx, sy = rng.integers(W), rng.integers(40)
    if np.hypot(sx - MOON[0], sy - MOON[1]) > 20:
        img[sy, sx] = rng.choice([4, 5, 6, 8], p=[.4, .3, .2, .1])
img[d < 8.6] = 8
for cx, cy, r in [(-3, -3, 3.1), (-1, 0, 2.2), (4, 3, 2.1), (3, -5, 1.1)]:
    img[(np.hypot(x - MOON[0] - cx, y - MOON[1] - cy) < r) & (d < 8.6)] = 10

# three ranges of hills, darker as they come closer, with mist lying in between
for base, amp, scale, tone, mist in [(47, 5, 120, 2.6, 1.7), (56, 5, 90, 1.5, 1.5), (66, 4, 70, 0, 0)]:
    top = ridge(base, amp, scale)
    inside = y >= top
    shade = np.floor(np.clip(tone + mist * np.clip((y - top) / 16, 0, 1), 0, 5) + bayer * (tone > 0)).astype(int)
    img = np.where(inside, shade, img)
near = top

for tx in rng.choice(W, 105, replace=False):   # pines on the nearest hill
    foot, tall = int(near[tx]) + 2, int(rng.integers(4, 12))
    for k in range(tall):
        half = int((k % 4 + k * .45) / 2.2)
        yy = foot - tall + k
        img[yy, max(0, tx - half):tx + half + 1] = 0

foot, head = int(near[MAST]) + 1, 13            # the radio mast
for yy in range(head, foot):
    img[yy, MAST] = 0
    half = 1 if yy > head + 9 else 0
    if half:
        img[yy, [MAST - 1, MAST + 1]] = 0
        if yy % 4 < 2:
            img[yy, MAST] = 3
for yy, half in [(head + 12, 4), (head + 20, 5)]:
    img[yy, MAST - half:MAST + half + 1] = 0
for side in (-1, 1):
    for t in np.linspace(0, 1, 60):
        img[int(head + 10 + t * (foot - head - 9)), int(MAST + side * (1 + t * 21))] = 0
img[head - 1, MAST] = 9

cx = 318                                        # a cabin near the mast, one window still lit
floor = int(near[cx - 5:cx + 6].min()) + 1
img[floor - 5:floor + 3, cx - 5:cx + 6] = 0
for k in range(4):
    img[floor - 6 - k, cx - 6 + 2 * k:cx + 7 - 2 * k] = 0
img[floor - 11:floor - 6, cx + 3] = 0
img[floor - 4:floor - 2, cx - 2:cx] = 11
img[-1] = 0

out = Image.fromarray(img.astype('uint8'), 'P')
out.putpalette([int(c[i:i + 2], 16) for c in PAL for i in (0, 2, 4)])
out.save('assets/scene.png', optimize=True)
