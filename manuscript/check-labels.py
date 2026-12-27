"""Check the label sensitivity calculation in section 6.2, using only paper counts."""

from fractions import Fraction
from math import ceil


def threshold(x):
    """Fewest changes required to bring the pair's share up to the complement's."""
    if x not in range(9):
        raise ValueError("the published counts permit X in 0..8")
    pair = 39 + x
    others = 96 - x
    # a joint passes on the pair become mitigation-only; b outside do the reverse.
    # Any flip in the other direction moves the shares farther apart.
    trials = (a + b for a in range(40) for b in range(73 - x)
              if (x + a) * others >= (72 - x - b) * pair)
    exact = min(trials)
    formula = ceil(Fraction(2808 - 63*x, 96 - x))
    if exact != formula:
        raise ValueError((x, exact, formula))
    return exact


if __name__ == "__main__":
    values = [threshold(x) for x in range(9)]
    if values != [30, 29, 29, 29, 28, 28, 27, 27, 27]:
        raise ValueError(values)
    print("Minimum changes by X (0 to 8):", *values)
