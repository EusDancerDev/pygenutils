#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#----------------#
# Import modules #
#----------------#

from datetime import timedelta as td
from time import sleep

#------------------------#
# Import project modules #
#------------------------#

from pygenutils.strings.text_formatters import format_string
from pygenutils.time_handling.time_formatters import parse_dt_string

#------------------#
# Define functions #
#------------------#

def return_dt_string_parts(datetime_str, dt_fmt_str):
    
    """
    Parses a time string and returns the day component (if any) and a datetime object.

    Parameters
    ----------
    datetime_str : str
        The time string that needs to be parsed (e.g., "01:12:38").
        
    dt_fmt_str : str
        The format string that identifies the components in the time string 
        (e.g., '%d %H:%M:%S' for days, hours, minutes, and seconds).

    Returns
    -------
    tuple
        A tuple containing the day part (int) and a datetime object with the time components.
        If no day part is identified, the default value for days is 0.
    
    Raises:
    ------
    ValueError
        If non-numeric values are encountered in the datetime string when days are expected.
    """
    
    day_index = dt_fmt_str.find("%d")
    if day_index != -1:
        try:
            days, time_str, dt_fmt_str = (
                int(datetime_str[:day_index]),
                datetime_str[day_index:].strip(),
                dt_fmt_str[day_index:].strip()
                )
        except ValueError:
            raise ValueError("Non-numeric values encountered in the datetime string.")
        else:
            dt_obj = parse_dt_string(time_str, dt_fmt_str)
            return days, dt_obj
    else:
        dt_obj = parse_dt_string(datetime_str, dt_fmt_str)
        return 0, dt_obj # No days component, default to 0.

        
def __countdown(time_str, dt_fmt_str):
    """
    Runs a countdown from the provided time until it reaches zero,
    updating every second.

    Parameters
    ----------
    time_str : str
        The time string to countdown from (e.g., "01:12:38").
    
    time_fmt_str : str
        The format string identifying the time components in the time string 
        (e.g., '%d %H:%M:%S' or '%H:%M:%S').

    Functionality
    -------------
    - Displays the remaining time in the format "D days H:M:S" or "H:M:S".
    - Updates every second using `time.sleep(1)`.
    - Decrements the time until it reaches zero, at which point it prints "Time up!".
    
    Raises:
    ------
    KeyboardInterrupt
        If the user manually interrupts the countdown (Ctrl+C).
    """
    days, dt_obj = return_dt_string_parts(time_str, dt_fmt_str)
    
    # Calculate maximum width to prevent leftover characters
    max_width = 20  # Sufficient for most countdown formats
    
    while days > 0 or (dt_obj.hour, dt_obj.minute, dt_obj.second) != (0, 0, 0):
        # Calculate the time components
        hours, minutes, seconds = dt_obj.hour, dt_obj.minute, dt_obj.second
        
        if days > 0:
            dt_args_day = {
                "days": days,
                "hours": hours,
                "minutes": minutes,
                "seconds": seconds,
            }
            time_display = format_string(TIME_STR_PARTS_FMTS[0], dt_args_day)
        else:
            dt_args_noday = {
                "hours": hours,
                "minutes": minutes,
                "seconds": seconds,
            }
            time_display = format_string(TIME_STR_PARTS_FMTS[1], dt_args_noday)
        
        # Rellenar la cadena de visualización para limpiar caracteres sobrantes
        # Pad the display string to clear any leftover characters
        padded_display = time_display.ljust(max_width)
        print(padded_display, end="\r", flush=True)
            
        # Simulate time passing
        sleep(1)
        
        # Decrement time by one second
        dt_obj -= td(seconds=1)
        
        # Check if time is up, then decrement days if necessary
        if ((hours, minutes, seconds) == (0,0,0) and days > 0):
            days -= 1
        
    print("\nTime up!")
    
#---------------------------------#
# Define parameters and templates #
#---------------------------------#

# Named fields for format_string(..., dict); see pygenutils.strings.text_formatters.format_string.
TIME_STR_PARTS_FMTS = [
    "{days} days {hours:02d}:{minutes:02d}:{seconds:02d}",
    "{hours:02d}:{minutes:02d}:{seconds:02d}",
]

#---------------------#
# Program progression #
#---------------------#

def main():
    datetime_str = input("Introduce any time: ")
    dt_fmt_str = input("Introduce the formatting string without quotes: ")
    try:
        __countdown(datetime_str, dt_fmt_str)
    except KeyboardInterrupt:
        print("\nCountdown stopped.")


if __name__ == "__main__":
    main()
