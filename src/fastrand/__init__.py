"""Fast random number generators in an interval."""

# A star import: xorshift128plusbounded and xorshift128plusrandint exist only
# on some 64-bit platforms (see SIXTYFOUR).
from ._fastrand import *  # noqa: F401,F403
