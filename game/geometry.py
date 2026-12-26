import math


def SegmentIntersection(a, b, c, d):
    """Where segment ab crosses cd, or None."""
    rx, ry = b[0] - a[0], b[1] - a[1]
    sx, sy = d[0] - c[0], d[1] - c[1]
    cross = rx * sy - ry * sx
    if abs(cross) < 1e-9:
        return None
    qx, qy = c[0] - a[0], c[1] - a[1]
    t = (qx * sy - qy * sx) / cross
    u = (qx * ry - qy * rx) / cross
    if 0 <= t <= 1 and 0 <= u <= 1:
        return a[0] + rx * t, a[1] + ry * t
    return None


def PolygonArea(points):
    total = 0
    for i, (x, y) in enumerate(points):
        nx, ny = points[(i + 1) % len(points)]
        total += x * ny - nx * y
    return abs(total) / 2


def PolygonCenter(points):
    return sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points)


def PointInPolygon(point, points):
    x, y = point
    inside = False
    px, py = points[-1]
    for cx, cy in points:
        if (cy > y) != (py > y) and x < (px - cx) * (y - cy) / (py - cy) + cx:
            inside = not inside
        px, py = cx, cy
    return inside


def DistanceToSegment(point, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    lengthSquared = dx * dx + dy * dy
    if lengthSquared == 0:
        return math.dist(point, a)
    t = max(0, min(1, ((point[0] - a[0]) * dx + (point[1] - a[1]) * dy) / lengthSquared))
    return math.dist(point, (a[0] + dx * t, a[1] + dy * t))


def DistanceToPolygon(point, points):
    """Distance to the outline."""
    return min(DistanceToSegment(point, points[i - 1], points[i]) for i in range(len(points)))


def DirectionTo(a, b):
    """Unit vector from a to b, and the distance."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    distance = math.hypot(dx, dy)
    if distance < 1e-6:
        return 0.0, 0.0, 0.0
    return dx / distance, dy / distance, distance


def Lerp(a, b, t):
    return a + (b - a) * t


def LerpColor(a, b, t):
    return tuple(int(Lerp(a[i], b[i], t)) for i in range(3))
