#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
**Note**

This program is an application of the main module 'audio_and_video_manipulation',
and it relies on the method 'merge_individual_media_files'.
YOU MAY REDISTRIBUTE this program along any other directory,
but keep in mind that the module is designed to work with absolute paths.
"""

#------------------------#
# Import project modules #
#------------------------#

from pygenutils.audio_and_video.audio_and_video_manipulation import merge_individual_media_files
from pygenutils.time_handling.program_snippet_exec_timers import program_exec_timer

#-------------------#
# Define parameters #
#-------------------#

# Simple data #
#-------------#

OUTPUT_EXT = "mp4"

# Input media #
#-------------#

# A list of paths, one existing media file, or a text file of paths.
MEDIA_INPUT = [
    "media_file_name_1.mp3",
    "media_file_name_2.mp4",
    "media_file_name_3.mp3"
]
# MEDIA_INPUT = "media_name_containing_file.txt"

# Output media #
#--------------#

# Merged media file #
# None writes out_file.mp4. A bare name gains .mp4.
# A name that already has a media extension is kept.
OUTPUT_FILE_NAME = f"merged_media_file.{OUTPUT_EXT}"
# OUTPUT_FILE_NAME = None

# Bitrate fractions #
#-------------------#

# Audio bitrate fraction (multiplied by 32 to get kbps)
# Common ranges: 2-16 for 64-512kbps (speech to high-quality music)
# None omits -b:a, so a re-encode uses the encoder default.
# Ignored when AUDIO_CODEC is "copy".
AUDIO_BITRATE_FRACTION = 4

# Video bitrate fraction (multiplied by 32 to get kbps)
# Common ranges: 31-3125+ for 1-100+Mbps (360p to 4K+)
# None omits -b:v, so a re-encode uses the encoder default.
# Ignored when VIDEO_CODEC is "copy".
VIDEO_BITRATE_FRACTION = 4

# Codec settings #
#----------------#

# "copy" stream-copies the video. A codec name such as "libx264" re-encodes it.
VIDEO_CODEC = "copy"

# "copy" stream-copies the audio. A codec name such as "aac" re-encodes it.
AUDIO_CODEC = "copy"

# Used only when the video stream is re-encoded.
PRESET = "medium"

# Accepted by the caller. The concat demuxer always uses -safe 0.
SAFE = True

# Overwrite existing files #
# If True, uses '-y' flag; if False, uses '-n' flag (will not overwrite)
OVERWRITE = True

# Command execution parameters #
CAPTURE_OUTPUT = False
RETURN_OUTPUT_NAME = False
ENCODING = "utf-8"
SHELL = True

# Digits after the decimal point in the elapsed-time report (0 to 6). #
FRAC_PRECISION = 2

#---------------------#
# Program progression #
#---------------------#

def main():
    program_exec_timer("start")
    merge_individual_media_files(
        MEDIA_INPUT,
        safe=SAFE,
        output_file_name=OUTPUT_FILE_NAME,
        audio_bitrate_fraction=AUDIO_BITRATE_FRACTION,
        video_bitrate_fraction=VIDEO_BITRATE_FRACTION,
        video_codec=VIDEO_CODEC,
        audio_codec=AUDIO_CODEC,
        preset=PRESET,
        overwrite=OVERWRITE,
        capture_output=CAPTURE_OUTPUT,
        return_output_name=RETURN_OUTPUT_NAME,
        encoding=ENCODING,
        shell=SHELL,
    )
    elapsed_time = program_exec_timer("stop", frac_precision=FRAC_PRECISION)
    print(f"Elapsed time: {elapsed_time}")


if __name__ == "__main__":
    main()