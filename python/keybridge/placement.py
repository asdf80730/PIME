"""Where the candidate window of the key bridge goes.

The composition goes into the control the user types into, but the candidate
list has nowhere to go in a host that TSF never reaches: the bridge draws it
in a window of its own.  That window is only seen where the host is not
painting over it, and the shell's search flyout paints over everything: it
is a DirectComposition surface that the desktop window manager composites
above every ordinary window, including a topmost one.

The rule is here, without Windows, so that it can be tested.

Measured on Windows 11 24H2, with the taskbar at the bottom of the screen
and the search flyout open:

    the window of the flyout   643,203 - 2043,1600
    the acrylic it paints      666,228 - 2024,1477
    the search box             664,1530 - 1049,1586
    the taskbar                  0,1516 - 2560,1600
    the work area                0,0 - 2560,1516

The flyout reaches past the work area, into the row of the taskbar, and the
shell paints over everything around the search box.  The candidate window
therefore goes beside the flyout, on the bottom of the work area, where the
shell paints nothing: that is the only place left where it can be read.

Architecture and design by asdf80730.  Implementation generated with AI
assistance from omp (MiniMax-M3.1-Flash).
SPDX-License-Identifier: LGPL-2.1-or-later
"""

# The gap between the candidate window and the window it belongs to.
MARGIN = 8


def candidate_window_rect(foreground, work_area, size, margin=MARGIN):
    """The rectangle the candidate window takes.

    `foreground` and `work_area` are `(left, top, right, bottom)` rectangles:
    the window that has the focus, and the part of the screen a window may
    use.  `size` is the `(width, height)` the window needs.  The rectangle is
    returned as `(x, y, width, height)`.
    """
    width, height = size
    fg_left, fg_top, _fg_right, fg_bottom = foreground
    work_left, work_top, work_right, work_bottom = work_area

    if fg_bottom <= fg_top:
        # No window to sit next to: the bottom left of the work area is as
        # good a place as any.
        return (work_left + margin, work_bottom - margin - height,
                width, height)

    if fg_bottom > work_bottom:
        # The window that has the focus reaches past the work area, into the
        # row of the taskbar: it is one of the shell's own surfaces, and it
        # is painted over everything that the shell did not paint itself.
        # The candidate window goes beside it, where the shell paints
        # nothing.
        left = fg_left - margin - width
        if left < work_left:
            left = work_left
        top = work_bottom - margin - height
        if top < work_top:
            top = work_top
        return (left, top, width, height)

    # An ordinary window: the candidate window goes under it, the way a
    # candidate window does in any other host.
    x = fg_left
    y = fg_bottom + margin
    if y + height > work_bottom:
        y = work_bottom - height
    if y < work_top:
        y = work_top
    if x + width > work_right:
        x = work_right - width
    if x < work_left:
        x = work_left
    return (x, y, width, height)
