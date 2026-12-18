"""Module 08's name for `dpir.spectrum`, where this code lives since it moved to the plan's package (TASKS 422): the same module
object, so module 08's code, its frozen scripts and its tests read and patch the one implementation."""
import sys

from dpir import spectrum

sys.modules[__name__] = spectrum
