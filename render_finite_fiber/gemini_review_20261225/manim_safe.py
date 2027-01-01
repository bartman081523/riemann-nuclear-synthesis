#!/usr/bin/env python3
"""Safe-area layout helpers for Manim CE scenes (The Finite Fiber).

Manim's default frame is 14.222 x 8.0 scene units (16:9).  The helpers below
keep every graphic, axes label, formula and caption inside a fixed safe area
so that nothing is clipped at the frame edge regardless of render resolution
(480p15 QA, 720p30, 1080p30, 4K60).
"""

from manim import UP, DOWN, LEFT, RIGHT, ORIGIN, VGroup, config

FRAME_W = float(config.frame_width)    # 14.222...
FRAME_H = float(config.frame_height)   # 8.0

# 5 % left/right margin, ~10 % top/bottom reserved for title / timecode / subtitles
SAFE_W = FRAME_W * 0.88                # 12.515 units
SAFE_H = FRAME_H * 0.80                # 6.400 units


def fit_in_safe(mobj, max_w=SAFE_W, max_h=SAFE_H, center=None):
    """Scale mobj proportionally into max_w x max_h, optionally recenter."""
    if mobj.width > max_w + 1e-6:
        mobj.scale_to_fit_width(max_w)
    if mobj.height > max_h + 1e-6:
        mobj.scale_to_fit_height(max_h)
    if center is not None:
        mobj.move_to(center)
    return mobj


def fit_width(mobj, max_w=SAFE_W):
    """Shrink mobj horizontally only if wider than max_w."""
    if mobj.width > max_w + 1e-6:
        mobj.scale_to_fit_width(max_w)
    return mobj


def fit_height(mobj, max_h=SAFE_H):
    """Shrink mobj vertically only if taller than max_h."""
    if mobj.height > max_h + 1e-6:
        mobj.scale_to_fit_height(max_h)
    return mobj


def keep_inside(mobj, margin=0.5, max_w=None, max_h=None):
    """Ensure mobj lies inside [-(W/2), W/2] x [-(H/2), H/2] minus margin.

    Scales down if necessary, then shifts back inside the bordered box.
    """
    if max_w is None:
        max_w = FRAME_W - 2 * margin
    if max_h is None:
        max_h = FRAME_H - 2 * margin
    half_w, half_h = max_w / 2.0, max_h / 2.0
    if mobj.width > 2 * half_w + 1e-6:
        mobj.scale_to_fit_width(2 * half_w)
    if mobj.height > 2 * half_h + 1e-6:
        mobj.scale_to_fit_height(2 * half_h)

    left, right = mobj.get_left()[0], mobj.get_right()[0]
    bottom, top = mobj.get_bottom()[1], mobj.get_top()[1]
    dx = 0.0
    if left < -half_w:
        dx = -half_w - left
    elif right > half_w:
        dx = half_w - right
    dy = 0.0
    if bottom < -half_h:
        dy = -half_h - bottom
    elif top > half_h:
        dy = half_h - top
    if abs(dx) > 1e-6 or abs(dy) > 1e-6:
        mobj.shift(RIGHT * dx + UP * dy)
    return mobj


def safe_area_guide(margin=0.5):
    """Return a red dashed rectangle marking the safe area for QA renders."""
    from manim import DashedVMobject, Rectangle, RED
    w = FRAME_W - 2 * margin
    h = FRAME_H - 2 * margin
    rect = Rectangle(width=w, height=h, stroke_color=RED, stroke_width=2.0)
    return DashedVMobject(rect, num_dashes=60)
