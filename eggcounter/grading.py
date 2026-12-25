"""Looks at the shell of each egg: how much of it is marked, and whether it is cracked."""
from dataclasses import dataclass, field

import cv2
import numpy as np

GRADES = ("AAA", "AA", "A", "B")
CONDITIONS = ("clean", "dirty", "cracked")

# Largest marked share of the visible shell for each grade. Anything above the last one is B.
# 1/32 is the limit the USDA uses for a single stained area; the other two are our own.
LIMITS = {"AAA": 0.002, "AA": 0.008, "A": 1 / 32}

RADIUS = 36  # every egg is scaled to this half-width before it is measured
HALF = 68  # half the side of the square cut out around it
RIM = 7  # width of the edge that is not judged
EDGE = 5  # marks that stay this close to the edge of the judged part are ignored
SHORTEST = 0.55  # shortest crack that counts, in half-widths
THICK = 7  # a dark area this wide is a stain, not a crack
ANGLES = 64  # number of directions in which the edge of an egg is looked for
SMALLEST = 14  # eggs with a smaller half-width in the frame show too little detail
SHADE = 16  # how much darker than the shell around it a mark is, in lightness steps (0-255)
TINT = 9  # or how much its colour differs
LINE_SHADE = 9  # the same for the thin line of a crack


@dataclass(frozen=True)
class Shell:
    """One look at one egg."""
    marked: float  # share of the visible shell that is stained
    crack: float  # length of the longest crack, in egg half-widths; 0 when there is none
    picture: np.ndarray = field(default=None, repr=False, compare=False)


@dataclass(frozen=True)
class Verdict:
    grade: str
    condition: str
    marked: float
    picture: np.ndarray = field(default=None, repr=False, compare=False)  # the look that shows it best


def judge(looks):
    """Combine several looks at one egg. Returns None when there were none."""
    if not looks:
        return None
    # Eggs roll, so a mark may show in only some of the looks. The second worst look decides: the
    # worst one alone could be a single bad frame.
    marked = sorted(look.marked for look in looks)[-min(2, len(looks))]
    cracked = sum(look.crack > 0 for look in looks)
    if cracked >= max(1, 0.3 * len(looks)):
        return Verdict("B", "cracked", marked, max(looks, key=lambda look: look.crack).picture)
    grade = next((name for name, limit in LIMITS.items() if marked <= limit), "B")
    return Verdict(grade, "clean" if grade in ("AAA", "AA") else "dirty", marked,
                   min(looks, key=lambda look: abs(look.marked - marked)).picture)


def inspect(frame, centres, radius, scale):
    """
    frame: the full-size picture; centres and radius are in working pixels and `scale` is the size
    of a working pixel in the frame. Returns a Shell per centre, or None where the egg is cut off
    by the edge of the picture or too small to judge.
    """
    if not radius or radius * scale < SMALLEST:
        return [None] * len(centres)
    return [_look(frame, x * scale, y * scale, radius * scale) for x, y in centres]


def _look(frame, x, y, radius):
    patch = _cut_out(frame, x, y, radius)
    outline = _outline(patch)
    on_frame = (outline - HALF) * radius / RADIUS + (x, y)
    if on_frame.min() < 1 or (on_frame.max(axis=0) > (frame.shape[1] - 2, frame.shape[0] - 2)).any():
        return None
    shell = np.zeros(patch.shape[:2], np.uint8)
    cv2.fillPoly(shell, [np.round(outline).astype(np.int32)], 255)
    # Where the edge was hard to see the outline may bulge; an egg does not.
    oval = np.zeros_like(shell)
    cv2.ellipse(oval, cv2.fitEllipse(outline.astype(np.float32)), 255, -1)
    shell &= oval
    # The rim is in shadow and next to other eggs, so it is left out.
    shell = cv2.erode(shell, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * RIM + 1, 2 * RIM + 1))) > 0
    if shell.sum() < RADIUS ** 2:
        return None
    return measure(patch, shell)


def _cut_out(frame, x, y, radius):
    """A square picture around one egg, scaled so that the egg's half-width is RADIUS."""
    reach = HALF * radius / RADIUS
    left, top = int(np.floor(x - reach)), int(np.floor(y - reach))
    right, bottom = int(np.ceil(x + reach)), int(np.ceil(y + reach))
    inside = frame[max(0, top):bottom, max(0, left):right]
    piece = cv2.copyMakeBorder(inside, max(0, -top), max(0, bottom - frame.shape[0]), max(0, -left),
                               max(0, right - frame.shape[1]), cv2.BORDER_REPLICATE)
    shrinking = piece.shape[0] > 2 * HALF
    return cv2.resize(piece, (2 * HALF, 2 * HALF), interpolation=cv2.INTER_AREA if shrinking else cv2.INTER_CUBIC)


def _outline(patch):
    """
    The edge of the egg in the middle, as points. Seen from the centre, the edge is the closed line
    with the strongest step from shell to something darker or differently coloured. It may only
    move a little from one angle to the next, so gaps between touching eggs are followed too.
    """
    lab = cv2.cvtColor(cv2.GaussianBlur(patch, (5, 5), 0), cv2.COLOR_BGR2LAB).astype(np.float32)
    polar = cv2.warpPolar(lab, (HALF, ANGLES), (HALF, HALF), HALF, cv2.WARP_POLAR_LINEAR)
    inner, outer = polar[:, :-6], polar[:, 6:]
    step = np.clip(inner[:, :, 0] - outer[:, :, 0], 0, 60)
    step += np.clip(np.hypot(*np.moveaxis(inner[:, :, 1:] - outer[:, :, 1:], 2, 0)), 0, 40)
    first, last = int(0.7 * RADIUS) - 3, int(1.75 * RADIUS) - 3
    step = step[:, first:last]

    # Best path over all angles; going round one and a half times makes the ends meet.
    score, origin = step[0].copy(), []
    for row in np.concatenate([step, step[:ANGLES // 2]])[1:]:
        padded = np.pad(score, 1, constant_values=-1e9)
        choices = np.stack([padded[:-2] - 4, padded[1:-1], padded[2:] - 4])
        best = choices.argmax(axis=0)
        origin.append(best - 1)
        score = choices.max(axis=0) + row
    at, path = int(score.argmax()), []
    for back in reversed(origin):
        path.append(at)
        at += back[at]
    path.append(at)
    distance = np.array(path[::-1][ANGLES // 4: ANGLES // 4 + ANGLES], np.float32) + first + 3
    angle = 2 * np.pi * ((np.arange(ANGLES) + ANGLES // 4) % ANGLES) / ANGLES
    return np.column_stack([HALF + distance * np.cos(angle), HALF + distance * np.sin(angle)])


def measure(patch, shell):
    """patch: BGR picture of one egg, half-width RADIUS; shell: mask of the part to judge."""
    lab = cv2.cvtColor(cv2.GaussianBlur(patch, (3, 3), 0), cv2.COLOR_BGR2LAB).astype(np.float32)
    area = int(shell.sum())
    depth = cv2.distanceTransform(shell.astype(np.uint8), cv2.DIST_L2, 5)

    darker, tint = _against_clean_shell(lab, shell)
    noise = 1.48 * float(np.median(np.abs(darker[shell])))
    marks = ((darker > max(SHADE, 5 * noise)) | (tint > TINT)) & shell

    lines = cv2.morphologyEx(lab[:, :, 0], cv2.MORPH_BLACKHAT,
                             cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    line_noise = float(np.median(lines[shell]))
    crack, crack_mask = _longest_line(lines, (lines > max(LINE_SHADE, 4 * line_noise)) & shell, darker, depth)

    marks &= ~crack_mask
    strength = np.hypot(darker, tint)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(marks.astype(np.uint8), connectivity=8)
    stained = 0
    for i in range(1, count):
        size = int(stats[i, cv2.CC_STAT_AREA])
        # A few pixels are noise. A mark along the edge is nearly always the shadow of the next
        # egg; real dirt there is seen when the egg has rolled on.
        if size < 4:
            continue
        spot = labels == i
        if depth[spot].mean() > EDGE:
            # Blur widens a mark, so it is measured where it is at least half as strong as at its core.
            stained += int((strength[spot] > 0.5 * strength[spot].max()).sum())
    return Shell(stained / area, crack, patch)


def _against_clean_shell(lab, shell):
    """
    An egg is round, so its clean shell shades smoothly. Fit that shading, ignoring what does
    not follow it, and return how much darker and how differently coloured each pixel is.
    """
    size = lab.shape[0]
    y, x = np.mgrid[-1:1:size * 1j, -1:1:size * 1j]
    terms = np.stack([np.ones_like(x), x, y, x * x, x * y, y * y], axis=-1)
    known, colours = terms[::3, ::3][shell[::3, ::3]], lab[::3, ::3][shell[::3, ::3]]
    used = np.ones(len(known), bool)
    for _ in range(5):
        weights, *_ = np.linalg.lstsq(known[used], colours[used], rcond=None)
        off = np.abs(colours - known @ weights).max(axis=1)
        kept = off < max(4.0, 2.5 * float(np.median(off)))
        if kept.sum() < 0.3 * len(known):
            break
        used = kept
    difference = lab - (terms @ weights).astype(np.float32)
    return -difference[:, :, 0], np.hypot(difference[:, :, 1], difference[:, :, 2])


def _longest_line(lines, mask, darker, depth):
    """A crack is long and thin; a stain is not. Returns (length in half-widths, its pixels)."""
    joined = cv2.morphologyEx(mask.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    count, labels, stats, _ = cv2.connectedComponentsWithStats(joined, connectivity=8)
    longest, found = 0.0, np.zeros(mask.shape, bool)
    for i in range(1, count):
        if np.hypot(stats[i, cv2.CC_STAT_WIDTH], stats[i, cv2.CC_STAT_HEIGHT]) < SHORTEST * RADIUS:
            continue
        whole = labels == i
        # A dark line blurs into its surroundings, so only its core is measured. The core has to
        # be one long piece: the edge of a shadow falls apart into short ones.
        core = (whole & (lines > 0.4 * lines[whole].max())).astype(np.uint8)
        _, parts, sizes, _ = cv2.connectedComponentsWithStats(core, connectivity=8)
        main = 1 + int(sizes[1:, cv2.CC_STAT_AREA].argmax())
        piece, area = parts == main, sizes[main, cv2.CC_STAT_AREA]
        length = float(np.hypot(sizes[main, cv2.CC_STAT_WIDTH], sizes[main, cv2.CC_STAT_HEIGHT]))
        if length < SHORTEST * RADIUS or area > 0.13 * RADIUS * length or depth[piece].mean() <= EDGE:
            continue
        # The outline of a stain is thin as well, but what it surrounds is just as dark.
        dark = cv2.morphologyEx((darker > 0.5 * np.median(darker[piece])).astype(np.uint8), cv2.MORPH_OPEN,
                                cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (THICK, THICK)))
        if (cv2.dilate(dark, np.ones((3, 3), np.uint8))[piece] > 0).mean() > 0.2:
            continue
        found |= whole
        longest = max(longest, length / RADIUS)
    if longest:
        found = cv2.dilate(found.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    return longest, found
