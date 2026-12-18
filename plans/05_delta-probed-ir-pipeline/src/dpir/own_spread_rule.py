"""The presentations the own-spread check tries (aromir's rule, `own_spread.py` at aromir commit bb8eb62) and how a value is stated
against its line: the numbers the licence's rule names and the rounding its errors are shown with. The measurement itself is module
08's `m08/own_spread.py`, which takes these from here."""
from __future__ import annotations

from typing import Final

SEED: Final = 7
N_ROTATIONS: Final = 8
"""A linear angle is measured against a fixed axis of space, so how far a molecule with a
linear group moves depends on where that axis falls: three rotations gave benzonitrile
1.75 cm⁻¹ on v1.4, eight and twenty-four both 2.78."""
N_LISTINGS: Final = 4
N_SWAPS: Final = 12
N_HYDROGEN_SWAPS: Final = 6
DECIMALS: Final = 2
"""The decimals a spread is stated with (``stated``); the licence reads it unrounded."""


def stated(spread_cm: float, line_cm: float, decimals_shown: int = DECIMALS) -> str:
    """Return a value as it is printed: to ``decimals_shown``, or to as many as show its side.

    A value just beyond its line is not printed as the line itself: 3.004 against
    a line of 3 is "3.004", not "3.00". The licence's errors are shown this way too
    (``accuracy``), so the line judges the unrounded value (decision 65, 10 Dec 2026).
    """
    for decimals in range(decimals_shown, 12):
        text = f"{spread_cm:.{decimals}f}"
        if (float(text) > line_cm) == (spread_cm > line_cm):
            return text
    return repr(spread_cm)
