#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#----------------#
# Import modules #
#----------------#

import inspect
import os
import time
import timeit

from numpy import round as np_round

#------------------------#
# Import project modules #
#------------------------#

from pygenutils.strings.text_formatters import format_string, print_format_string
from pygenutils.time_handling.time_formatters import parse_float_dt

#------------------#
# Define functions #
#------------------#

# Input validation streamliners #
#-------------------------------#

def _validate_option(explanation, option, allowed_options):
    """
    Validate if the given option is within the list of allowed options.

    Parameters
    ----------
    explanation : str
        A brief description or context of the validation.
    option : object
        The option to be validated.
    allowed_options : list/iterable
        A list or iterable of valid options.

    Raises
    ------
    ValueError: 
        If the option is not in the list of allowed options, with a detailed explanation.
    """
    if option not in allowed_options:
        raise ValueError(f"{explanation} '{option}' not supported for this operation. "
                         f"Choose one from {allowed_options}.")

def _validate_precision(frac_precision, min_prec=0, max_prec=9):
    """
    Validate the precision level for a floating-point number and ensure it is within a valid range.
    
    Parameters
    ----------
    frac_precision : int | None
        The desired fractional precision to validate.
    min_prec : int, optional
        The minimum allowed precision. Default is 0.
    max_prec : int, optional
        The maximum allowed precision. Default is 9.
    
    Raises
    ------
    ValueError
        If `frac_precision` is outside the range [min_prec, max_prec] or
        `frac_precision` is greater than or equal to 7 but `option` is not "pandas".
    """
    if ((frac_precision is not None) and not (min_prec <= frac_precision <= max_prec)):
        raise ValueError(f"Fractional precision must be between {min_prec} and {max_prec}.")

# Timers #
#--------#

def program_exec_timer(mode, module="time", frac_precision=3):
    """
    Measure a block of the running program.

    Call it with ``mode="start"`` before the block and ``mode="stop"`` after
    the block. This does not time a source string. Use
    :func:`snippet_exec_timer` for that.

    Parameters
    ----------
    mode : {"start", "stop"}
        Start the clock, or stop it and return the elapsed time.
    module : {"os", "time", "timeit"}, optional
        Clock to use. Default is ``"time"``.
    frac_precision : int or None, optional
        Digits after the decimal point, from 0 to 6. ``None`` keeps the
        value returned by the clock. Default is 3.

    Returns
    -------
    str or None
        The elapsed time when ``mode`` is ``"stop"``. ``"start"`` returns
        ``None``.

    Raises
    ------
    ValueError
        If ``module`` or ``mode`` is not supported, or the precision is
        out of range.
    RuntimeError
        If ``mode`` is ``"stop"`` before a matching ``"start"``.
    """

    global ti

    _validate_option("Module", module, MODULE_LIST)
    _validate_precision(frac_precision, max_prec=6)

    if mode == "start":
        ti = MODULE_OPERATION_DICT[module]()
        return None

    if mode == "stop":
        if ti is None:
            raise RuntimeError(
                "Timer has not been started. Call program_exec_timer('start') first."
            )
        elapsed_time = abs(ti - MODULE_OPERATION_DICT[module]())
        return parse_float_dt(
            elapsed_time,
            module="str",
            origin="arbitrary",
            frac_precision=frac_precision,
        )

    raise ValueError("Invalid mode. Choose 'start' or 'stop'.")


def _duration_scale(seconds):
    """
    Choose a scale and a unit so a short duration stays readable.

    The units are display labels. They are not pandas timestamp aliases.
    """
    magnitude = abs(float(seconds))
    if magnitude >= 1 or magnitude == 0:
        return 1, "s"
    if magnitude >= 1e-3:
        return 1e3, "ms"
    if magnitude >= 1e-6:
        return 1e6, "µs"
    return 1e9, "ns"


def _show_duration(seconds, decimal_places, scale=None, unit=None):
    """Return a duration and its unit, rounded when ``decimal_places`` is set."""
    if scale is None:
        scale, unit = (1, SEC_TIME_UNIT_STR)
    shown = float(seconds) * scale
    if decimal_places is not None:
        shown = float(np_round(shown, decimal_places))
    return shown, unit


def _caller_globals():
    """Global namespace of the function that called the timer."""
    frame = inspect.currentframe()
    caller = frame.f_back.f_back if frame is not None and frame.f_back is not None else None
    return caller.f_globals if caller is not None else {}


def snippet_exec_timer(snippet_str,
                       repeats=None,
                       trials=int(1e4),
                       decimal_places=6,
                       format_time_str=False,
                       return_best_time=False):
    """
    Time a Python statement given as source text.

    ``program_exec_timer`` brackets a block of the running program between
    ``"start"`` and ``"stop"``. This function compiles ``snippet_str`` and
    measures that statement with :mod:`timeit`.

    Parameters
    ----------
    snippet_str : str
        Statement to time. Names in the statement are resolved in the
        caller's global namespace.
    repeats : int or None, optional
        Number of repetitions. ``None`` runs the trial set once.
    trials : int, optional
        Executions of the statement inside each repetition. Default is 10000.
    decimal_places : int or None, optional
        Digits after the decimal point. ``None`` leaves the full precision.
        Default is 6.
    format_time_str : bool, optional
        When ``True``, scale the result to s, ms, µs, or ns. When ``False``,
        report seconds. Default is ``False``.
    return_best_time : bool, optional
        When ``repeats`` is set, also print the fastest repetition.
        Default is ``False``.

    Returns
    -------
    None
        The timings are printed.

    Raises
    ------
    TypeError
        If ``decimal_places`` is neither an integer nor ``None``.
    """
    if decimal_places is not None and not isinstance(decimal_places, int):
        raise TypeError(format_string(TYPE_ERROR_TEMPLATE, "decimal_places"))

    caller_globals = _caller_globals()

    def present(seconds, scale=None, unit=None):
        if format_time_str and scale is None:
            scale, unit = _duration_scale(seconds)
        elif not format_time_str:
            scale, unit = 1, SEC_TIME_UNIT_STR
        return _show_duration(seconds, decimal_places, scale, unit)

    if repeats is None:
        elapsed = timeit.timeit(stmt=snippet_str, number=trials, globals=caller_globals)
        shown, unit = present(elapsed)
        print_format_string(NOREP_EXEC_TIME_INFO_TEMPLATE, (unit, trials, shown))
        return

    samples = list(timeit.repeat(
        stmt=snippet_str,
        repeat=repeats,
        number=trials,
        globals=caller_globals,
    ))
    if format_time_str:
        scale, unit = _duration_scale(min(samples, key=abs))
    else:
        scale, unit = 1, SEC_TIME_UNIT_STR
    shown_samples = [present(sample, scale, unit)[0] for sample in samples]
    report = format_string(
        REP_EXEC_TIME_INFO_TEMPLATE,
        (unit, repeats, trials, shown_samples),
    )
    if not return_best_time:
        print(report)
        return
    best_shown, _unit = present(min(samples), scale, unit)
    print_format_string(REP_EXEC_TIME_INFO_BEST_TEMPLATE, (report, best_shown))
    
#%%

#--------------------------#
# Parameters and constants #
#--------------------------#

# List of libraries containing methods for code execution timing #
MODULE_LIST = ["os", "time", "timeit"]

# None until program_exec_timer("start") records a clock reading.
ti = None

# Time units #
SEC_TIME_UNIT_STR = 's'

# Template strings #
#------------------#

# Informative #
NOREP_EXEC_TIME_INFO_TEMPLATE = \
"""Snippet execution time ({}), for {} trials with no repeats: {}"""

REP_EXEC_TIME_INFO_TEMPLATE = \
"""Snippet execution time ({}), for {} repeats of {} trials:\n{}"""

REP_EXEC_TIME_INFO_BEST_TEMPLATE = \
"""{}\nBest: {}"""

# Error messages #
TYPE_ERROR_TEMPLATE = """Argument '{}' must be of type 'int'."""
UNSUPPORTED_MODULE_CHOICE_TEMPLATE = """Unsupported module option, choose one from {}."""

# Switch case dictionaries #
#--------------------------#

# Methods for code execution timing #
MODULE_OPERATION_DICT = {
    MODULE_LIST[0]: lambda: os.times()[-1],
    MODULE_LIST[1]: lambda: time.time(),
    MODULE_LIST[2]: lambda: timeit.default_timer(),
}
