#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
**Note**

This program is an application of the main module 'audio_and_video_manipulation',
and it relies on the method 'merge_media_files'.
YOU MAY REDISTRIBUTE this program along any other directory,
but keep in mind that the module is designed to work with absolute paths.
"""

#------------------------#
# Import project modules #
#------------------------#

from pygenutils.audio_and_video.audio_and_video_manipulation import merge_media_files

#-------------------#
# Define parameters #
#-------------------#

# Simple data #
#-------------#

# File type delimiters #
AUDIO_DELIMITER = "audio"
VIDEO_DELIMITER = "video"

# File extensions and globstrings #
AUDIO_EXTENSION = "mp3"
AUDIO_FILE_PATTERN = f"_{AUDIO_DELIMITER}.{AUDIO_EXTENSION}"

VIDEO_EXTENSION = "mp4"
VIDEO_FILE_PATTERN = f"_{VIDEO_DELIMITER}.{VIDEO_EXTENSION}"

# Path to walk into for file searching #
SEARCH_PATH = "(default_search_path)"

# Input media #
#-------------#

# Set common keyword arguments #
COMMON_KWARGS = dict(search_path=SEARCH_PATH, match_type="glob_left")

# Zero-padding and bitrate fractions #
#-------------------------------------#

ZERO_PADDING = None

# Audio bitrate fraction (multiplied by 32 to get kbps)
# Common ranges: 2-16 for 64-512kbps (speech to high-quality music)
# None omits -b:a, so a re-encode uses the encoder default.
# Re-encoding itself follows AUDIO_CODEC: None or "copy"
# stream-copies the audio and ignores this value.
AUDIO_BITRATE_FRACTION = 4

# Video bitrate fraction (multiplied by 32 to get kbps)
# Common ranges: 31-3125+ for 1-100+Mbps (360p to 4K+)
# None omits -b:v, so a re-encode uses the encoder default.
# Re-encoding itself follows VIDEO_CODEC: None or "copy"
# stream-copies the video and ignores this value.
VIDEO_BITRATE_FRACTION = 4

# Codec settings #
#----------------#

# Video codec to use (None = no re-encoding, "copy" = stream copy, "libx264" = H.264, etc.)
VIDEO_CODEC = None

# Audio codec to use (None = no re-encoding, "copy" = stream copy, "aac" = AAC, etc.)
AUDIO_CODEC = None

# Encoding preset for video codec (only used if video_codec is not None and not "copy")
PRESET = "medium"

# Overwrite existing files #
# If True, uses '-y' flag; if False, uses '-n' flag (will not overwrite)
OVERWRITE = True

# Command execution parameters #
CAPTURE_OUTPUT = True
RETURN_OUTPUT_NAME = False
ENCODING = "utf-8"
SHELL = True

#-------------------#
# Program operation #
#-------------------#

def main():
    from filewise.file_operations.path_utils import find_files

    input_audio_file_list = find_files(AUDIO_FILE_PATTERN, **COMMON_KWARGS)
    input_video_file_list = find_files(VIDEO_FILE_PATTERN, **COMMON_KWARGS)
    output_file_name_list = [
        f"{input_audio_file.split(AUDIO_DELIMITER)[0][:-1]}.{VIDEO_EXTENSION}"
        for input_audio_file in input_audio_file_list
    ]
    merge_media_files(
        input_audio_file_list,
        input_video_file_list,
        output_file_list=output_file_name_list,
        zero_padding=ZERO_PADDING,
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


if __name__ == "__main__":
    main()