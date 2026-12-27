"""A tiny ray marcher that turns signed distance shapes into pixel art, using the game's isometric camera."""
import numpy as np

UNIT = 45.2548      # Pixels per tile unit across the screen, so a tile is 64 pixels wide
RIGHT = np.array([0.70711, -0.70711, 0.0])
UP = np.array([-0.35355, -0.35355, 0.86603])
VIEW = np.array([0.61237, 0.61237, 0.5])    # Towards the camera
LIGHT = UP * 0.75 - RIGHT * 0.55 + VIEW * 0.6
LIGHT = LIGHT / np.linalg.norm(LIGHT)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - 0.47


def Color(text):
    return np.array([int(text[i:i + 2], 16) for i in (1, 3, 5)], float) / 255


def RotZ(angle):
    c, s = np.cos(angle), np.sin(angle)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def RotY(angle):
    c, s = np.cos(angle), np.sin(angle)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def RotX(angle):
    c, s = np.cos(angle), np.sin(angle)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


# ---- Shapes. Each returns a function from points (N, 3) to distances ----
def Ellipsoid(centre, radii):
    centre, radii = np.array(centre, float), np.array(radii, float) * np.ones(3)
    def Distance(p):
        q = p - centre
        k0 = np.linalg.norm(q / radii, axis=1)
        k1 = np.linalg.norm(q / (radii * radii), axis=1)
        return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
    return Distance


def Capsule(a, b, r1, r2=None):
    a, b = np.array(a, float), np.array(b, float)
    r2 = r1 if r2 is None else r2
    def Distance(p):
        ab = b - a
        t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
        return np.linalg.norm(p - a - t[:, None] * ab, axis=1) - (r1 + (r2 - r1) * t)
    return Distance


def Torus(centre, major, minor, axis=2):
    centre = np.array(centre, float)
    others = [i for i in range(3) if i != axis]
    def Distance(p):
        q = p - centre
        ring = np.hypot(q[:, others[0]], q[:, others[1]]) - major
        return np.hypot(ring, q[:, axis]) - minor
    return Distance


def Box(centre, half, rounding=0.02):
    centre, half = np.array(centre, float), np.array(half, float)
    def Distance(p):
        q = np.abs(p - centre) - half + rounding
        return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(axis=1), 0) - rounding
    return Distance


def Cylinder(centre, radius, halfHeight, rounding=0.02):
    centre = np.array(centre, float)
    def Distance(p):
        q = p - centre
        d = np.stack([np.hypot(q[:, 0], q[:, 1]) - radius + rounding, np.abs(q[:, 2]) - halfHeight + rounding], 1)
        return np.linalg.norm(np.maximum(d, 0), axis=1) + np.minimum(d.max(axis=1), 0) - rounding
    return Distance


def Cut(shape, cutter):
    return lambda p: np.maximum(shape(p), -cutter(p))


def Both(a, b):
    return lambda p: np.maximum(a(p), b(p))


def Above(height):
    return lambda p: height - p[:, 2]


def Turned(shape, matrix, pivot=(0, 0, 0)):
    pivot = np.array(pivot, float)
    return lambda p: shape((p - pivot) @ matrix + pivot)


class Part:
    def __init__(self, shape, color, gloss=0.35, glow=0.0):
        self.shape, self.gloss, self.glow = shape, gloss, glow
        self.color = Color(color) if isinstance(color, str) else color


def Shade(base, normal, gloss, glow, dither):
    """Four steps of light, with cool shadows and warm highlights."""
    light = normal @ LIGHT
    tone = 0.5 + 0.5 * light + dither * 0.1
    rim = np.clip(1 - normal @ VIEW, 0, 1) ** 3
    level = np.select([tone > 0.86, tone > 0.62, tone > 0.4], [1.0, 0.8, 0.5], 0.2)[:, None]
    shadow = base * np.array([0.42, 0.36, 0.58]) + np.array([0.03, 0.0, 0.07])
    highlight = base * 0.72 + np.array([0.28, 0.27, 0.22])
    color = np.where(level > 0.8, highlight, np.where(level > 0.5, base, np.where(level > 0.3, base * 0.55 + shadow * 0.45, shadow)))
    color = color + (rim * (tone < 0.5))[:, None] * np.array([0.12, 0.16, 0.26])
    half = LIGHT + VIEW
    half = half / np.linalg.norm(half)
    shine = np.clip(normal @ half, 0, 1) ** 42 * gloss
    color = color + (shine > 0.18)[:, None] * 0.45
    glow = np.asarray(glow)[:, None] if np.ndim(glow) else glow
    return np.clip(color * (1 - glow) + (base * 1.05 + 0.05) * glow, 0, 1)


def Render(parts, size, origin, scale=1.0, matrix=None, samples=3, outline=True, outlineColor=None):
    """origin is the pixel where (0, 0, 0) ends up. Returns an RGBA uint8 array."""
    w, h = size
    n = samples
    ys, xs = np.mgrid[0:h * n, 0:w * n]
    u = ((xs.ravel() + 0.5) / n - origin[0]) / (UNIT * scale)
    v = -((ys.ravel() + 0.5) / n - origin[1]) / (UNIT * scale)
    start = u[:, None] * RIGHT + v[:, None] * UP + VIEW * 3
    distance = np.zeros(len(u))
    alive = np.ones(len(u), bool)
    hit = np.zeros(len(u), bool)

    def Field(p):
        q = p if matrix is None else p @ matrix
        return np.stack([part.shape(q) for part in parts], 1)

    for _ in range(70):
        index = np.nonzero(alive)[0]
        if len(index) == 0:
            break
        d = Field(start[index] - VIEW * distance[index, None]).min(1)
        hit[index[d < 0.0015]] = True
        distance[index] += np.maximum(d * 0.85, 0.001)
        alive[index[(d < 0.0015) | (distance[index] > 6)]] = False

    image = np.zeros((h * n * w * n, 4))
    index = np.nonzero(hit)[0]
    if len(index):
        p = start[index] - VIEW * distance[index, None]
        which = Field(p).argmin(1)
        e = 0.004
        normal = np.stack([Field(p + np.eye(3)[i] * e).min(1) - Field(p - np.eye(3)[i] * e).min(1) for i in range(3)], 1)
        normal /= np.maximum(np.linalg.norm(normal, axis=1), 1e-6)[:, None]
        q = p if matrix is None else p @ matrix
        base = np.zeros((len(index), 3))
        gloss, glow = np.zeros(len(index)), np.zeros(len(index))
        for i, part in enumerate(parts):
            mine = which == i
            if mine.any():
                base[mine] = part.color(q[mine]) if callable(part.color) else part.color
                gloss[mine], glow[mine] = part.gloss, part.glow
        px, py = xs.ravel()[index] // n, ys.ravel()[index] // n
        image[index, :3] = Shade(base, normal, gloss, glow, BAYER[py % 4, px % 4])
        image[index, 3] = 1
    return Finish(image.reshape(h * n, w * n, 4), n, outline, outlineColor)


def Finish(image, n, outline=True, outlineColor=None):
    """Shrinks a supersampled image to hard edged pixels and adds a dark outline."""
    h, w = image.shape[0] // n, image.shape[1] // n
    blocks = image.reshape(h, n, w, n, 4)
    alpha = blocks[..., 3].mean((1, 3))
    color = (blocks[..., :3] * blocks[..., 3:]).sum((1, 3)) / np.maximum(blocks[..., 3].sum((1, 3)), 1e-6)[..., None]
    solid = alpha >= 0.45
    color = np.round(color * 20) / 20
    out = np.zeros((h, w, 4))
    out[solid, :3], out[solid, 3] = color[solid], 1
    if outline:
        padded = np.pad(solid, 1)
        near = padded[:-2, 1:-1] | padded[2:, 1:-1] | padded[1:-1, :-2] | padded[1:-1, 2:]
        edge = near & ~solid
        total, count = np.zeros((h, w, 3)), np.zeros((h, w))
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            rolled, rolledSolid = np.roll(color, (dy, dx), (0, 1)), np.roll(solid, (dy, dx), (0, 1))
            total += rolled * rolledSolid[..., None]
            count += rolledSolid
        average = total / np.maximum(count, 1)[..., None]
        dark = average * np.array([0.3, 0.24, 0.42]) + np.array([0.02, 0.01, 0.07])
        if outlineColor is not None:
            dark = np.ones_like(dark) * Color(outlineColor)
        out[edge, :3], out[edge, 3] = dark[edge], 1
    return (np.clip(out, 0, 1) * 255).astype(np.uint8)
