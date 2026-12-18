"""Module 08's name for `dpir.prices`, where this code lives since it moved to the plan's package (TASKS 422): the same module
object, so module 08's code, its frozen scripts and its tests read and patch the one implementation."""
import sys

from dpir import prices

sys.modules[__name__] = prices
