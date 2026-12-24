#!/usr/bin/env python3
"""
Turn a PDF of phone photos of book pages into a clean, linearized PDF:
white background, black text, red rubrics; deskewed, dewarped, cropped to the
text and set on pages of one size with the same text size throughout.

    python scripts/clean_photos.py photos.pdf clean.pdf
    python scripts/clean_photos.py photos.pdf clean.pdf --pages 1-20 --jobs 4

Each page is processed into WORK/pNNN.png (default WORK: next to the output,
"<output>.pages/"), then the pages are joined with img2pdf and linearized with
qpdf. The work folder makes a run resumable: pages already there are skipped,
so delete it (or single pages) to redo them. At the end a short report lists
pages worth a manual look.

Needs: numpy, opencv-python-headless, Pillow; pdfimages (poppler-utils),
img2pdf and qpdf on the PATH.

Settings used so far:
  PostnayaTriod1915  --no-paper-mask --side-notes --stack-wipe
  Pentecostarion1915 (defaults)
"""
import argparse
import re
import shutil
import subprocess
import sys
import tempfile
import time
from multiprocessing import Pool
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

# ---- tuning --------------------------------------------------------------- #
# Pixel sizes below are in "working" pixels: every photo is first resized to
# REF_W * SCALE pixels wide (the thresholds were tuned on ~1220 px wide photos
# upscaled 2x).
SCALE = 2
REF_W = 1220         # photo width the thresholds were tuned for
RED = (190, 30, 30)  # output color for rubrics
INK_C = 8            # how much darker than its surroundings a pixel must be
INK_MAX = 215        # never call a pixel brighter than this ink
RED_RATIO = 0.3      # upper bound of the per-page red cutoff (see classify)
RED_MIN = 0.14       # lower bound of the per-page red cutoff
UNSURE = 0.1         # letters this close to the cutoff take their word's color
RED_LO = 12          # redness of the faint edges of red strokes
RED_C = 8            # how much redder than its surroundings (x2 scale)
MEANG_RED = 150      # red letters are pale: mean green above this
RED_HI = 26          # redness of the core of red strokes
PAPER_T = 0.7        # paper is brighter than this x Otsu threshold
MEASURE = 1620       # standard width of a full text line (px, output)
CANVAS = (2300, 3500)  # output page size in px
DPI = 230            # -> 10.0 x 15.2 in, about the size of the printed folio
SIDE, TOP, BOTTOM = 150, 170, 150   # minimum margins
PALETTE = [255, 255, 255, 0, 0, 0, *RED]

# ---- per-book switches (set from the command line) ------------------------ #
PAPER_MASK = True    # keep only ink on the bright paper (drops cover, table, fingers)
SIDE_NOTES = False   # keep lettering beside the text block (marginal notes)
STACK_WIPE = False   # drop everything outside long vertical lines near the photo edges
ROTATE = cv2.ROTATE_90_COUNTERCLOCKWISE   # how to turn landscape photos upright
DEBUG = 0


def flatten(img):
    """Divide out uneven lighting and paper tone: background -> white."""
    small = cv2.resize(img, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)
    # closing removes the (dark) ink, leaving only the paper
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
    bg = cv2.morphologyEx(small, cv2.MORPH_CLOSE, k)
    bg = cv2.medianBlur(bg, 21)
    bg = cv2.resize(bg, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_CUBIC)
    out = img.astype(np.float32) / np.maximum(bg.astype(np.float32), 1) * 255
    return np.clip(out, 0, 255).astype(np.uint8)


def paper_mask(img):
    """Bright paper region: the largest bright blob, holes (text) filled.
    Removes the book cover, table and fingers around the page."""
    small = cv2.resize(img, None, fx=0.125, fy=0.125, interpolation=cv2.INTER_AREA)
    g = cv2.GaussianBlur(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY), (5, 5), 0)
    # close first so that text does not split the paper
    g = cv2.morphologyEx(g, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    t, _ = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    b = (g > t * PAPER_T).astype(np.uint8)
    b = cv2.morphologyEx(b, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, cc, st, _ = cv2.connectedComponentsWithStats(b)
    if n < 2:
        return np.ones(img.shape[:2], bool)
    big = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    m = (cc == big).astype(np.uint8)
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    m = np.zeros_like(m)
    # the page is convex: the hull fills in thumbs and shadows that bite into it
    cv2.fillConvexPoly(m, cv2.convexHull(np.vstack(cs)), 1)
    m = cv2.erode(m, np.ones((3, 3), np.uint8))
    m = cv2.resize(m, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_NEAREST)
    return m > 0


def classify(flat):
    """Return label image: 0 white, 1 black, 2 red."""
    # In the green channel red ink is as dark as black ink, so one threshold
    # finds both; color is decided afterwards, per connected component.
    g = cv2.GaussianBlur(flat[..., 1], (3, 3), 0)
    loc = cv2.adaptiveThreshold(g, 1, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                cv2.THRESH_BINARY_INV, 41 * SCALE + 1, INK_C)
    ink = ((loc > 0) & (g < INK_MAX)).astype(np.uint8)
    ink = cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    # Red ink is pale, so it is found separately, in a "redness" channel
    # R - (G+B)/2 where paper is ~0-10 and red letters are 30+. Hysteresis:
    # strokes > RED_LO are kept if they contain some pixels > RED_HI.
    fb = cv2.GaussianBlur(flat, (3, 3), 0).astype(np.int16)
    chroma = fb[..., 2] - (fb[..., 1] + fb[..., 0]) // 2
    c8 = np.clip(chroma * 2, 0, 255).astype(np.uint8)
    loc_r = cv2.adaptiveThreshold(c8, 1, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                  cv2.THRESH_BINARY, 41 * SCALE + 1, -RED_C)
    # red ink has G ~ B; the brown table and yellowed paper have G >> B
    hue_ok = (fb[..., 1] - fb[..., 0]) < 0.5 * chroma
    lo = ((loc_r > 0) & (chroma > RED_LO) & hue_ok).astype(np.uint8)
    n, cc = cv2.connectedComponents(lo, connectivity=8)
    seeded = np.zeros(n, bool)
    seeded[np.unique(cc[chroma > RED_HI])] = True
    seeded[0] = False
    red = seeded[cc]
    red = cv2.morphologyEx(red.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)) > 0
    ink = (ink.astype(bool) | red).astype(np.uint8)
    f = flat.astype(np.float32)
    R, G = f[..., 2], f[..., 1]
    n, cc, stats, _ = cv2.connectedComponentsWithStats(ink, connectivity=8)
    # Red ink keeps its red channel while green drops; black ink drops both.
    # redness = mean(R - G) / mean(255 - G) per component: ~0 black, ~0.5+ red
    num = np.bincount(cc.ravel(), weights=(R - G).ravel(), minlength=n)
    den = np.bincount(cc.ravel(), weights=(255 - G).ravel(), minlength=n)
    redness = num / np.maximum(den, 1)
    redfrac = np.bincount(cc.ravel(), weights=red.ravel(), minlength=n) \
        / np.maximum(stats[:, cv2.CC_STAT_AREA], 1)
    meang = np.bincount(cc.ravel(), weights=G.ravel(), minlength=n) \
        / np.maximum(stats[:, cv2.CC_STAT_AREA], 1)
    # per-page cutoff between black and red: Otsu on the components' redness
    # (weighted by size), kept within sensible bounds
    big = stats[:, cv2.CC_STAT_AREA] > 20 * SCALE * SCALE
    big[0] = False
    thr = RED_RATIO
    if big.sum() > 50:
        v = np.clip(redness[big], -0.2, 1.0)
        wts = stats[big, cv2.CC_STAT_AREA].astype(float)
        hist, edges = np.histogram(v, bins=60, range=(-0.2, 1.0), weights=wts)
        cen = (edges[:-1] + edges[1:]) / 2
        best = -1
        for k in range(1, 60):
            w0, w1 = hist[:k].sum(), hist[k:].sum()
            if w0 == 0 or w1 == 0:
                continue
            m0 = (hist[:k] * cen[:k]).sum() / w0
            m1 = (hist[k:] * cen[k:]).sum() / w1
            between = w0 * w1 * (m0 - m1) ** 2
            if between > best:
                best, thr = between, edges[k]
        thr = float(np.clip(thr, RED_MIN, RED_RATIO))
    # Borderline letters take the color of their word: average R-G and 255-G
    # over ink in a word-sized window around each letter.
    inkf = (cc > 0).astype(np.float32)
    k = (int(12 * SCALE) * 2 + 1, int(3 * SCALE) * 2 + 1)
    nb_num = cv2.blur((R - G) * inkf, k)
    nb_den = cv2.blur((255 - G) * inkf, k)
    wn = np.bincount(cc.ravel(), weights=nb_num.ravel(), minlength=n)
    wd = np.bincount(cc.ravel(), weights=nb_den.ravel(), minlength=n)
    word_red = wn / np.maximum(wd, 1e-3)
    unsure = np.abs(redness - thr) < UNSURE
    redness = np.where(unsure, word_red, redness)
    # red: above the cutoff, or mostly found by the redness channel and not dark
    color = np.where((redness > thr) | ((redfrac > 0.6) & (meang > MEANG_RED)), 2, 1).astype(np.uint8)
    color[0] = 0
    return color[cc]


def deskew_angle(ink):
    """Angle (deg) that makes text lines horizontal: max projection variance."""
    h, w = ink.shape
    core = ink[h // 8: -h // 8, w // 8: -w // 8].astype(np.uint8) * 255
    core = cv2.resize(core, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    c = (core.shape[1] / 2, core.shape[0] / 2)
    best, best_a = -1, 0.0
    for ang in np.arange(-4, 4.01, 0.1):
        m = cv2.getRotationMatrix2D(c, ang, 1)
        r = cv2.warpAffine(core, m, core.shape[::-1], flags=cv2.INTER_NEAREST)
        v = np.var(r.sum(axis=1, dtype=np.float64))
        if v > best:
            best, best_a = v, ang
    return best_a


def content_box(lbl):
    """Bounding box of the page content, ignoring junk at the photo edges
    (fingers, table, edges of the page stack)."""
    h, w = lbl.shape
    ink = (lbl > 0).astype(np.uint8)
    n, cc, stats, _ = cv2.connectedComponentsWithStats(ink, connectivity=8)
    edge = int(0.015 * min(h, w))
    keep = np.zeros(n, bool)
    for i in range(1, n):
        x, y, bw, bh, area = stats[i]
        if area < 6 * SCALE * SCALE:
            continue                                     # specks
        if x <= edge or y <= edge or x + bw >= w - edge or y + bh >= h - edge:
            continue                                     # touches the border
        if bh > 0.25 * h and bw < 0.02 * w:
            continue                                     # long vertical line (page-stack edge)
        if bh > 0.08 * h and bw < 0.1 * bh:
            continue                                     # page-edge shadow line, maybe slanted
        keep[i] = True
    mask = keep[cc]
    # Edges of the page stack: long vertical strokes in the outer 18% of the
    # photo. Everything outside the innermost such line is discarded.
    if STACK_WIPE:
        vert = cv2.morphologyEx(ink, cv2.MORPH_OPEN,
                                cv2.getStructuringElement(cv2.MORPH_RECT, (1, h // 12)))
        cols = np.flatnonzero(vert.sum(axis=0) > h // 10)
        left = cols[cols < 0.18 * w]
        right = cols[cols > 0.82 * w]
        if left.size:
            mask[:, : left.max() + 2 * SCALE] = False
        if right.size:
            mask[:, right.min() - 2 * SCALE:] = False

    # drop isolated outliers: the heaviest run of rows/columns, allowing gaps
    def span(profile, gap):
        idx = np.flatnonzero(profile > 0)
        if idx.size == 0:
            return 0, len(profile)
        runs, start, prev = [], idx[0], idx[0]
        for i in idx[1:]:
            if i - prev > gap:
                runs.append((start, prev))
                start = i
            prev = i
        runs.append((start, prev))
        weight = [profile[s:e + 1].sum() for s, e in runs]
        s, e = runs[int(np.argmax(weight))]
        return s, e + 1
    y0, y1 = span(mask.sum(axis=1), gap=int(0.35 * h))
    x0, x1 = span(mask[y0:y1].sum(axis=0), gap=int(0.06 * w))
    return x0, y0, x1, y1, mask


def refine_mask(lbl, mask):
    """Drop junk outside the main text block. The block is the area spanned
    by full text lines; marks outside it are kept only in groups that look
    like lettering (headers, page numbers, catchwords, marginal notes).
    Returns (mask, measure): measure is the width of a full line, or None."""
    ink = mask & (lbl > 0)
    n, cc, st, _ = cv2.connectedComponentsWithStats(ink.astype(np.uint8), connectivity=8)
    if n < 20:
        return ink, None
    hts, area = st[1:, 3], st[1:, 4]
    L = float(np.median(hts[area > 20 * SCALE * SCALE]))      # typical letter height
    # main block: smear into lines, take the long ones
    sm = cv2.morphologyEx(ink.astype(np.uint8), cv2.MORPH_CLOSE,
                          cv2.getStructuringElement(cv2.MORPH_RECT, (int(2 * L), 1)))
    m2, lc, ls, _ = cv2.connectedComponentsWithStats(sm, connectivity=8)
    # letter-like components (needed to tell text lines from junk bands)
    fill = st[:, 4] / np.maximum(st[:, 2] * st[:, 3], 1)
    letter = ((st[:, 3] > 0.35 * L) & (st[:, 3] < 2.2 * L) & (st[:, 2] < 3 * L)
              & (st[:, 2] > 0.08 * L) & (fill > 0.12))
    letter[0] = False
    # share of each smeared line's ink that is in letter-like components
    lt_ink = np.bincount(lc.ravel(), weights=(letter[cc] & ink).ravel(), minlength=m2)
    all_ink = np.bincount(lc.ravel(), weights=ink.ravel(), minlength=m2)
    # letters per line and their median height (junk bands: few, small marks)
    row_of = lc[st[:, 1] + st[:, 3] // 2, st[:, 0] + st[:, 2] // 2]
    nlet = np.bincount(row_of[letter], minlength=m2)
    medh = np.zeros(m2)
    for r in np.unique(row_of[letter]):
        medh[r] = np.median(st[letter & (row_of == r), 3])
    # lettered: mostly letters of normal size; textlike: also one line high
    lettered = ((lt_ink / np.maximum(all_ink, 1) > 0.7) & (nlet >= 3)
                & (medh > 0.65 * L) & (medh < 1.6 * L))
    textlike = lettered & (ls[:, 3] > 0.6 * L) & (ls[:, 3] < 3 * L)
    if DEBUG > 2:
        for r in np.flatnonzero(ls[:, 2] > 4 * L)[1:]:
            print(f"     row y={ls[r,1]} x={ls[r,0]} w={ls[r,2]} h={ls[r,3]} nlet={nlet[r]} "
                  f"medh={medh[r]/L:.2f}L frac={lt_ink[r]/max(all_ink[r],1):.2f} {'T' if textlike[r] else '-'}")
    textlike[0] = lettered[0] = False
    widths = np.where(textlike, ls[:, 2], 0)
    if widths.max() == 0:
        return ink, None
    long_ = np.flatnonzero(widths > 0.5 * widths.max())
    if len(long_) < 3:
        return ink, None                             # title pages etc.: leave alone
    # horizontal extent from the full lines; vertical extent from every row
    # of letters (short last lines, and rows merged by a drop cap or accents),
    # but not catchwords, which stick out to the right
    bx0 = ls[long_, 0].min()
    bx1 = (ls[long_, 0] + ls[long_, 2]).max()
    pad = 0.5 * L
    rows = np.flatnonzero((textlike | lettered & (ls[:, 0] + ls[:, 2] < bx1 + pad)) & (ls[:, 2] > 4 * L))
    by0 = ls[rows, 1].min()
    by1 = (ls[rows, 1] + ls[rows, 3]).max()
    if DEBUG > 1:
        print(f"    L={L:.0f} block x {bx0:.0f}-{bx1:.0f} y {by0}-{by1}, {len(long_)} lines")
    cx = st[:, 0] + st[:, 2] / 2
    cy = st[:, 1] + st[:, 3] / 2
    inside = (cx > bx0 - pad) & (cx < bx1 + pad) & (cy > by0 - pad) & (cy < by1 + pad)
    keep = inside.copy()
    keep[0] = False
    # outside marks: group them into words/rows, judge each group
    out_ids = np.flatnonzero(~inside[1:]) + 1
    if len(out_ids):
        om = np.isin(cc, out_ids).astype(np.uint8)
        grp = cv2.dilate(om, cv2.getStructuringElement(cv2.MORPH_RECT,
                                                       (int(1.5 * L), int(0.3 * L) | 1)))
        _, gc = cv2.connectedComponents(grp, connectivity=8)
        g_of = np.zeros(n, int)
        g_of[out_ids] = gc[st[out_ids, 1] + st[out_ids, 3] // 2,
                           st[out_ids, 0] + st[out_ids, 2] // 2]
        # a component's center may fall in a hole of the letter: fall back to any pixel
        for i in out_ids[g_of[out_ids] == 0]:
            ys, xs = np.nonzero(cc[st[i, 1]:st[i, 1] + st[i, 3], st[i, 0]:st[i, 0] + st[i, 2]] == i)
            g_of[i] = gc[st[i, 1] + ys[0], st[i, 0] + xs[0]]
        for g in np.unique(g_of[out_ids]):
            ids = out_ids[g_of[out_ids] == g]
            lt = ids[letter[ids]]
            gx0 = st[ids, 0].min()
            gx1 = (st[ids, 0] + st[ids, 2]).max()
            within = gx0 > bx0 - pad and gx1 < bx1 + pad   # horizontally under/over the block
            # a last line joined to a catchword sticks out a little: mostly within is enough
            ov = min(gx1, bx1) - max(gx0, bx0)
            within = within or (ov > 0.85 * (gx1 - gx0) and gx1 < bx1 + 4 * L and gx0 > bx0 - 4 * L)
            above = (cy[ids] < by0).all()
            below = (cy[ids] > by1).all()
            ink_all = st[ids, 4].sum()
            ink_lt = st[lt, 4].sum()
            wordy = ink_lt >= 0.6 * ink_all
            if above or below:
                # many letters: a text line (maybe with a big initial that is not letter-like)
                wordy = wordy or len(lt) >= 10
            ornament = within and ink_all > 30 * L * L and (gx1 - gx0) > 6 * L
            if above:          # running header (words) or headpiece, over the block
                ok = within and ((len(lt) >= 2 and wordy and ink_lt > 1.5 * L * L) or ornament)
            elif below:        # page number, catchword, tailpiece: under the block
                ok = within and ((len(lt) >= 1 and wordy and ink_lt > 0.15 * L * L) or ornament)
            else:              # marginal note: beside the text and close to it
                near = gx1 > bx0 - 5 * L and gx0 < bx1 + 5 * L
                ok = SIDE_NOTES and near and len(lt) >= 2 and wordy and ink_lt > 1.0 * L * L
            if DEBUG > 1 and (below or ink_all > 2 * L * L):
                gy0, gy1 = st[ids, 1].min(), (st[ids, 1] + st[ids, 3]).max()
                print(f"    group y={gy0}-{gy1} x={gx0}-{gx1} n={len(ids)} letters={len(lt)} "
                      f"ink={ink_all / L / L:.1f}L² lt={ink_lt / L / L:.1f}L² "
                      f"{'above' if above else 'below' if below else 'side'} {'keep' if ok else 'drop'}")
            if ok:
                keep[ids] = True
    full = np.flatnonzero(widths > 0.9 * widths.max())
    measure = float(np.median(widths[full])) if len(full) >= 3 else None
    return keep[cc], measure


def find_lines(ink, box):
    """Fit y = c0 + c1*u + c2*u^2 to each text line inside box, where
    u = (x - xc) / half-width of the box. Returns array of (c0, c1, c2, weight)."""
    x0, y0, x1, y1 = box
    sub = ink[y0:y1, x0:x1].astype(np.uint8)
    sub = cv2.resize(sub, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_NEAREST)
    # smear letters of a line together, but not neighboring lines
    blob = cv2.morphologyEx(sub, cv2.MORPH_CLOSE,
                            cv2.getStructuringElement(cv2.MORPH_RECT, (16 * SCALE, 1)))
    blob = cv2.morphologyEx(blob, cv2.MORPH_OPEN,
                            cv2.getStructuringElement(cv2.MORPH_RECT, (8 * SCALE, 2)))
    n, cc, stats, _ = cv2.connectedComponentsWithStats(blob, connectivity=8)
    bw = sub.shape[1]
    xc, half = (x0 + x1) / 2, (x1 - x0) / 2
    lines = []
    hts = stats[1:, cv2.CC_STAT_HEIGHT]
    if not len(hts):
        return np.zeros((0, 4))
    wide = stats[1:, cv2.CC_STAT_WIDTH] > 0.4 * bw
    med_h = np.median(hts[wide]) if wide.any() else np.median(hts)
    for i in range(1, n):
        x, y, w_, h_, _ = stats[i]
        if w_ < 0.4 * bw or h_ > 2.2 * med_h:
            continue                       # short fragments, ornaments, merged lines
        m = (cc[y:y + h_, x:x + w_] == i) & (sub[y:y + h_, x:x + w_] > 0)
        cnt = m.sum(axis=0)
        ok = cnt > 0
        if ok.sum() < 20:
            continue
        ys = (m * np.arange(h_)[:, None]).sum(axis=0)[ok] / cnt[ok]
        # accents above the letters make the center noisy: use a rolling median
        xs = np.flatnonzero(ok)
        k = 15
        ys = np.array([np.median(ys[max(0, t - k): t + k]) for t in range(len(ys))])
        X = (x0 + 2 * (x + xs) - xc) / half
        Y = y0 + 2 * (y + ys)
        c = np.polyfit(X, Y, 2)
        r = Y - np.polyval(c, X)
        good = np.abs(r) < 3 * max(r.std(), 1)
        c = np.polyfit(X[good], Y[good], 2)
        lines.append((c[2], c[1], c[0], w_ / bw))
    return np.array(lines).reshape(-1, 4)


def dewarp_fields(lines, shape):
    """Per-row coefficients c1(y), c2(y) from the fitted lines; None if too few."""
    if len(lines) < 4:
        return None
    c0, c1, c2, wt = lines.T
    deg = 2 if len(lines) >= 8 else 1
    p1 = np.polyfit(c0, c1, deg, w=wt)
    p2 = np.polyfit(c0, c2, deg, w=wt)
    ys = np.arange(shape[0], dtype=np.float64)
    ycl = np.clip(ys, c0.min(), c0.max())         # don't extrapolate wildly
    return np.polyval(p1, ycl), np.polyval(p2, ycl)


def process(src: Path, out: Path) -> dict:
    """Clean one photo into a 3-color PNG on the standard canvas."""
    img = cv2.imread(str(src))
    if img is None:
        raise ValueError("cannot read image")
    if img.shape[1] > img.shape[0]:       # landscape shot: page lies on its side
        img = cv2.rotate(img, ROTATE)
    f = SCALE * REF_W / img.shape[1]       # to the working resolution
    img = cv2.resize(img, None, fx=f, fy=f,
                     interpolation=cv2.INTER_AREA if f < 1 else cv2.INTER_CUBIC)
    flat = flatten(img)
    if PAPER_MASK:
        flat[~paper_mask(img)] = 255
    lbl = classify(flat)
    ang = deskew_angle(lbl > 0)
    h, w = lbl.shape
    m = cv2.getRotationMatrix2D((w / 2, h / 2), ang, 1)
    lbl_r = cv2.warpAffine(lbl, m, (w, h), flags=cv2.INTER_NEAREST, borderValue=0)
    x0, y0, x1, y1, mask = content_box(lbl_r)
    lines = find_lines(np.where(mask, lbl_r, 0) > 0, (x0, y0, x1, y1))
    fields = dewarp_fields(lines, (h, w))
    # one resampling of the flattened photo: rotation + line straightening
    gx, gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    if fields is not None:
        f1, f2 = fields
        u = (gx - (x0 + x1) / 2) / ((x1 - x0) / 2)
        u = np.clip(u, -1.3, 1.3)
        gy = gy + (f1[:, None] * u + f2[:, None] * u * u).astype(np.float32)
    minv = cv2.invertAffineTransform(m)
    sx = minv[0, 0] * gx + minv[0, 1] * gy + minv[0, 2]
    sy = minv[1, 0] * gx + minv[1, 1] * gy + minv[1, 2]
    flat_w = cv2.remap(flat, sx.astype(np.float32), sy.astype(np.float32),
                       cv2.INTER_CUBIC, borderValue=(255, 255, 255))
    lbl = classify(flat_w)
    bx0, by0, bx1, by1, mask = content_box(lbl)
    inbox = np.zeros_like(mask)
    inbox[by0:by1, bx0:bx1] = True
    mask, measure = refine_mask(lbl, mask & inbox)
    ys, xs = np.nonzero(mask)
    if len(ys):
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        page = np.where(mask, lbl, 0)[y0:y1, x0:x1]
    else:
        page = np.zeros((1, 1), np.uint8)          # blank page
    # same text size on every page: scale so full lines have the standard width
    s = 1.0
    if measure and 0.8 < MEASURE / measure < 1.35:
        s = MEASURE / measure
        page = cv2.resize(page, None, fx=s, fy=s, interpolation=cv2.INTER_NEAREST)
    # fixed canvas: content centered horizontally; short pages at the top
    ph, pw = page.shape
    fit = min(1.0, (CANVAS[0] - 2 * SIDE) / pw, (CANVAS[1] - TOP - BOTTOM) / ph)
    if fit < 1.0:
        page = cv2.resize(page, None, fx=fit, fy=fit, interpolation=cv2.INTER_NEAREST)
        ph, pw = page.shape
    canvas = np.zeros((CANVAS[1], CANVAS[0]), np.uint8)
    left = (CANVAS[0] - pw) // 2
    top = TOP if ph < 0.6 * (CANVAS[1] - TOP - BOTTOM) else TOP + (CANVAS[1] - TOP - BOTTOM - ph) // 2
    canvas[top:top + ph, left:left + pw] = page
    im = Image.fromarray(canvas, "P")
    im.putpalette(PALETTE)
    tmp = out.with_suffix(".tmp.png")
    im.save(tmp, optimize=True, dpi=(DPI, DPI))
    tmp.replace(out)                       # a page is either complete or absent
    if DEBUG:
        dbg = flat_w.copy()
        cv2.rectangle(dbg, (int(bx0), int(by0)), (int(bx1), int(by1)), (0, 200, 0), 6)
        cv2.imwrite(str(out.with_suffix(".box.jpg")),
                    cv2.resize(dbg, None, fx=0.25, fy=0.25), [cv2.IMWRITE_JPEG_QUALITY, 70])
    return dict(angle=ang, lines=len(lines), dewarp=fields is not None,
                measure=measure or 0, scale=s * fit, kb=out.stat().st_size // 1024)


# ---- driver ----------------------------------------------------------------- #

def parse_pages(spec: str, n: int):
    pages = set()
    for part in spec.split(","):
        a, _, b = part.strip().partition("-")
        pages.update(range(int(a), int(b or a) + 1))
    return sorted(p for p in pages if 1 <= p <= n)


def _init(opts):
    globals().update(opts)


def _one(job):
    pdf, page, work = job
    out = work / f"p{page:04d}.png"
    if out.exists():
        return page, None, "done before"
    with tempfile.TemporaryDirectory(dir=work, prefix="extract-") as td:
        subprocess.run(["pdfimages", "-j", "-f", str(page), "-l", str(page), str(pdf), f"{td}/img"],
                       check=True, capture_output=True)
        imgs = sorted(Path(td).iterdir())
        if not imgs:
            return page, None, "no image on this page"
        # several images on a page: take the largest (the photo)
        src = max(imgs, key=lambda p: p.stat().st_size)
        try:
            return page, process(src, out), None
        except Exception as e:  # keep going; the page is reported
            return page, None, f"failed: {e}"


def report(stats: dict):
    flags = {}

    def flag(k, p):
        flags.setdefault(k, []).append(p)
    for p, r in sorted(stats.items()):
        if not r["dewarp"]:
            flag("not dewarped (fewer than 4 text lines)", p)
        elif not r["measure"]:
            flag("text size not normalized (no full-width lines)", p)
        if r["scale"] < 0.9:
            flag("scaled below 0.9 (close-up photo, or wide content)", p)
        if abs(r["angle"]) >= 3:
            flag("rotated 3° or more", p)
        if r["kb"] < 15:
            flag("very little ink: blank page?", p)
    print("Pages worth a look (this run):" if flags else "No pages flagged.")
    for k, v in flags.items():
        print(f"  {k}: {len(v)}\n    " + ", ".join(map(str, v)))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0].strip(),
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", type=Path, help="PDF with one photo per page")
    ap.add_argument("output", type=Path, help="clean PDF to write")
    ap.add_argument("--work", type=Path, help="folder for the page PNGs (default: OUTPUT.pages/)")
    ap.add_argument("--pages", help="only these pages, e.g. 1-20,35 (for trying settings)")
    ap.add_argument("--jobs", type=int, default=3, help="pages processed in parallel (~1.5 GB RAM each)")
    ap.add_argument("--no-paper-mask", action="store_true",
                    help="don't limit ink to the bright paper (use for photos on a light background)")
    ap.add_argument("--side-notes", action="store_true",
                    help="keep lettering beside the text block (handwritten marginal notes)")
    ap.add_argument("--stack-wipe", action="store_true",
                    help="drop everything outside long vertical lines near the photo edges")
    ap.add_argument("--rotate", choices=["ccw", "cw"], default="ccw",
                    help="how to turn landscape photos upright (default: ccw)")
    ap.add_argument("--debug", type=int, default=0, help="1: write .box.jpg overlays; 2-3: print details")
    ap.add_argument("--no-pdf", action="store_true", help="only make the page PNGs")
    args = ap.parse_args()

    for tool in ["pdfimages", "pdfinfo"] + ([] if args.no_pdf else ["img2pdf", "qpdf"]):
        if not shutil.which(tool):
            sys.exit(f"{tool} not found on the PATH")
    info = subprocess.run(["pdfinfo", str(args.input)], check=True, capture_output=True, text=True).stdout
    n = int(re.search(r"^Pages:\s+(\d+)", info, re.M).group(1))
    pages = parse_pages(args.pages, n) if args.pages else list(range(1, n + 1))
    work = args.work or args.output.with_name(args.output.name + ".pages")
    work.mkdir(parents=True, exist_ok=True)
    # leftovers of an interrupted run
    for d in work.glob("extract-*"):
        shutil.rmtree(d, ignore_errors=True)
    for f in work.glob("*.tmp.png"):
        f.unlink()
    opts = dict(PAPER_MASK=not args.no_paper_mask, SIDE_NOTES=args.side_notes,
                STACK_WIPE=args.stack_wipe, DEBUG=args.debug,
                ROTATE=cv2.ROTATE_90_COUNTERCLOCKWISE if args.rotate == "ccw" else cv2.ROTATE_90_CLOCKWISE)

    print(f"{args.input}: {len(pages)} of {n} pages → {work}/")
    t0 = time.time()
    stats, problems = {}, {}
    with open(work / "log.txt", "a", encoding="utf-8") as log, \
            Pool(args.jobs, initializer=_init, initargs=(opts,)) as pool:
        jobs = [(args.input, p, work) for p in pages]
        for i, (p, r, err) in enumerate(pool.imap_unordered(_one, jobs), 1):
            if r:
                stats[p] = r
                line = (f"p{p:04d}: angle {r['angle']:+.1f}°, {r['lines']} lines, "
                        f"dewarp {'yes' if r['dewarp'] else 'no'}, measure {r['measure']:.0f}, "
                        f"scale {r['scale']:.2f}, {r['kb']} KB")
                log.write(line + "\n")
                log.flush()
            elif err != "done before":
                problems[p] = err
                log.write(f"p{p:04d}: {err}\n")
            if i % 25 == 0 or i == len(jobs):
                el = time.time() - t0
                print(f"  {i}/{len(jobs)} pages, {el / 60:.0f} min, "
                      f"~{el / i * (len(jobs) - i) / 60:.0f} min left", flush=True)

    for p, err in sorted(problems.items()):
        print(f"  page {p}: {err}")
    if stats:
        report(stats)
    if args.no_pdf:
        return
    pngs = [work / f"p{p:04d}.png" for p in pages if (work / f"p{p:04d}.png").exists()]
    if len(pngs) < len(pages):
        print(f"Warning: {len(pages) - len(pngs)} page(s) missing from the PDF")
    tmp = args.output.with_name(args.output.name + ".tmp")
    subprocess.run(["img2pdf", *map(str, pngs), "-o", str(tmp)], check=True)
    subprocess.run(["qpdf", "--linearize", str(tmp), str(args.output)], check=True)
    tmp.unlink()
    size = args.output.stat().st_size / 1e6
    print(f"Wrote {args.output}: {len(pngs)} pages, {size:.0f} MB, in {(time.time() - t0) / 60:.0f} min")
    print(f"The page PNGs stay in {work}/ (delete it when the PDF is fine).")


if __name__ == "__main__":
    main()
