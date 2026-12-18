#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#----------------#
# Import modules #
#----------------#

import inspect
import os
import shlex
import tempfile

#------------------------#
# Import project modules #
#------------------------#

from pygenutils.arrays_and_lists.data_manipulation import flatten_list
from pygenutils.operative_systems.os_operations import run_system_command, exit_info
from pygenutils.strings.text_formatters import format_string, string_underliner
from pygenutils.time_handling.time_formatters import parse_dt_string

#--------------------------#
# Parameters and constants #
#--------------------------#

# Time format strings accepted by datetime.strptime. '%T' is not one of them.
TIME_FMT_STR_LIST = ['%H:%M:%S', '%H:%M:%S.%f']

# Common audio and video formats #
COMMON_AUDIO_FORMATS = ('.mp3', '.aac', '.wav')
COMMON_VIDEO_FORMATS = ('.mp4', '.avi', '.mkv')
COMMON_MEDIA_FORMATS = COMMON_AUDIO_FORMATS + COMMON_VIDEO_FORMATS

VALID_PRESETS = [
    "ultrafast", "superfast", "veryfast", "faster", "fast",
    "medium", "slow", "slower", "veryslow",
]

#------------------#
# Define functions #
#------------------#

# Internal helpers #
#------------------#

def _load_file_list(files):
    """
    Load files from a path, a list of paths, or a text file of paths.

    Parameters
    ----------
    files : str | list[str]
        A media path, a text file listing paths, or a list of either.

    Returns
    -------
    list[str]
        A flattened list of file paths.

    Raises
    ------
    ValueError
        If a text file cannot be read.
    TypeError
        If the input is neither a string nor a list.
    """
    if isinstance(files, list):
        if any(isinstance(item, list) for item in files):
            files = flatten_list(files)
        return files

    if isinstance(files, str):
        if os.path.exists(files) and files.endswith(COMMON_MEDIA_FORMATS):
            return [files]
        try:
            with open(files) as file_obj:
                return file_obj.read().splitlines()
        except OSError as exc:
            raise ValueError(f"Error reading file {files!r}: {exc}") from exc

    raise TypeError(f"Expected list or string, got {type(files)}")


def _validate_files(file_list, list_name):
    """
    Raise FileNotFoundError if any path in ``file_list`` is missing.
    """
    for file_path in file_list:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"{list_name}: {file_path!r} not found.")


def _is_audio_file(file_path):
    """Return True when ``file_path`` ends with a known audio extension."""
    return file_path.endswith(COMMON_AUDIO_FORMATS)


def _is_video_file(file_path):
    """Return True when ``file_path`` ends with a known video extension."""
    return file_path.endswith(COMMON_VIDEO_FORMATS)


def _escape_path(file_path):
    """Quote a path for a shell command."""
    return shlex.quote(file_path)


def _validate_positive_int_or_none(name, value):
    if value is not None and (not isinstance(value, int) or value < 1):
        raise ValueError(f"{name!r} must be a positive integer or None.")


def _validate_zero_padding(zero_padding):
    if zero_padding is not None and (not isinstance(zero_padding, int) or zero_padding < 1):
        caller_args = inspect.getargvalues(inspect.currentframe().f_back).args
        zero_pad_pos = caller_args.index("zero_padding")
        raise ValueError(
            f"'zero_padding' (number {zero_pad_pos}) "
            f"must be an integer >= 1 or None, got {zero_padding}."
        )


def _validate_codec_options(audio_bitrate_fraction, video_bitrate_fraction,
                            video_codec, audio_codec, preset, overwrite):
    """
    Validate the shared bitrate, codec, preset, and overwrite arguments.
    """
    _validate_positive_int_or_none("audio_bitrate_fraction", audio_bitrate_fraction)
    _validate_positive_int_or_none("video_bitrate_fraction", video_bitrate_fraction)
    if not isinstance(video_codec, str) or not video_codec:
        raise ValueError(
            "'video_codec' must be a string. Use 'copy' to stream-copy the video."
        )
    if not isinstance(audio_codec, str) or not audio_codec:
        raise ValueError(
            "'audio_codec' must be a string. Use 'copy' to stream-copy the audio."
        )
    if preset not in VALID_PRESETS:
        raise ValueError(f"'preset' must be one of {VALID_PRESETS}, got {preset!r}.")
    if not isinstance(overwrite, bool):
        raise ValueError("'overwrite' must be a boolean value.")


def _bitrate_kbps(fraction):
    """Convert a bitrate fraction to kbps. ``None`` stays ``None``."""
    if fraction is None:
        return None
    return fraction * 32


def _uses_stream_copy(codec):
    """``"copy"`` stream-copies the stream. Any other name re-encodes it."""
    return codec == "copy"


def _stream_codec_args(stream, codec, bitrate_kbps, preset=None):
    """
    Build the codec flags for one stream.

    A bitrate and, for video, a preset are added only when the stream is
    re-encoded. ``stream`` is ``"v"`` or ``"a"``.
    """
    if _uses_stream_copy(codec):
        return f" -c:{stream} copy"
    args = f" -c:{stream} {codec}"
    if stream == "v" and preset is not None:
        args += f" -preset {preset}"
    if bitrate_kbps is not None:
        args += f" -b:{stream} {bitrate_kbps}k"
    return args


def _overwrite_flag(overwrite):
    return "-y" if overwrite else "-n"


def _resolved_output_path(output_file_name, default_extension=".mp4"):
    """
    Keep a name that already has a media extension.

    A bare name, including the default ``out_file``, gains ``default_extension``.
    """
    if not output_file_name:
        output_file_name = "out_file"
    extension = os.path.splitext(output_file_name)[1].lower()
    if extension in COMMON_MEDIA_FORMATS:
        return output_file_name
    return f"{output_file_name}{default_extension}"


def _build_pair_merge_command(audio_file, video_file, output_file, overwrite,
                              video_codec, audio_codec,
                              audio_bitrate_fraction, video_bitrate_fraction,
                              preset):
    """
    Build one ffmpeg command that copies or encodes a separated pair.

    Input 0 is the audio file and input 1 is the video file. The maps take
    the video stream from input 1 and the audio stream from input 0, which
    is what separate yt-dlp tracks need when both containers are ``.mp4``.
    """
    video_args = _stream_codec_args(
        "v", video_codec, _bitrate_kbps(video_bitrate_fraction), preset
    )
    audio_args = _stream_codec_args(
        "a", audio_codec, _bitrate_kbps(audio_bitrate_fraction)
    )
    return (
        f"ffmpeg {_overwrite_flag(overwrite)} "
        f"-i {_escape_path(audio_file)} -i {_escape_path(video_file)} "
        f"-map 1:v:0 -map 0:a:0{video_args}{audio_args} "
        f"{_escape_path(output_file)}"
    )


def _build_concat_command(list_path, output_path, overwrite, has_video,
                          video_codec, audio_codec,
                          audio_bitrate_fraction, video_bitrate_fraction,
                          preset):
    """
    Build a concat-demuxer command for files of one kind.

    ``-safe 0`` is required: this module is used with absolute paths and
    with names that contain spaces, both of which ffmpeg's concat demuxer
    rejects when ``-safe`` is 1.
    """
    command = (
        f"ffmpeg {_overwrite_flag(overwrite)} -f concat -safe 0 "
        f"-i {_escape_path(list_path)}"
    )
    if has_video:
        command += _stream_codec_args(
            "v", video_codec, _bitrate_kbps(video_bitrate_fraction), preset
        )
    command += _stream_codec_args(
        "a", audio_codec, _bitrate_kbps(audio_bitrate_fraction)
    )
    command += f" {_escape_path(output_path)}"
    return command


def _build_cut_command(input_file, output_file, start_time, end_time, overwrite,
                       video_codec, audio_codec,
                       audio_bitrate_fraction, video_bitrate_fraction, preset):
    """Build one ffmpeg cut command for a single media file."""
    start_arg = f" -ss {start_time}" if start_time != "start" else ""
    end_arg = f" -to {end_time}" if end_time != "end" else ""
    command = (
        f"ffmpeg {_overwrite_flag(overwrite)} "
        f"-i {_escape_path(input_file)}{start_arg}{end_arg}"
    )
    if _is_video_file(input_file):
        command += _stream_codec_args(
            "v", video_codec, _bitrate_kbps(video_bitrate_fraction), preset
        )
    command += _stream_codec_args(
        "a", audio_codec, _bitrate_kbps(audio_bitrate_fraction)
    )
    command += f" {_escape_path(output_file)}"
    return command


def _run_ffmpeg(command, capture_output, return_output_name, encoding, shell):
    """
    Run one ffmpeg command and raise RuntimeError when the exit code is not 0.

    Captured stdout and stderr are not printed on success. ffmpeg writes its
    banner to stderr even when the exit code is 0.
    """
    process_exit_info = run_system_command(
        command,
        capture_output=capture_output,
        return_output_name=return_output_name,
        encoding=encoding,
        shell=shell,
    )
    exit_info(
        process_exit_info,
        check_stdout=False,
        check_stderr=False,
        check_return_code=True,
    )
    return process_exit_info


def _write_concat_list(file_list):
    """
    Write an ffmpeg concat list and return its path.

    The caller deletes the file. Quotes and backslashes in a path are
    escaped so the demuxer reads the path literally.
    """
    handle = tempfile.NamedTemporaryFile(
        "w", suffix=".txt", delete=False, encoding="utf-8"
    )
    try:
        for file_path in file_list:
            escaped = file_path.replace("\\", "\\\\").replace("'", r"\'")
            handle.write(f"file '{escaped}'\n")
    except Exception:
        handle.close()
        os.remove(handle.name)
        raise
    handle.close()
    return handle.name


def _validate_time_format(time_str):
    """Accept the first format in TIME_FMT_STR_LIST that matches."""
    last_error = None
    for time_fmt in TIME_FMT_STR_LIST:
        try:
            parse_dt_string(time_str, time_fmt)
            return
        except ValueError as exc:
            last_error = exc
    raise ValueError(
        f"Invalid time format: {time_str}. Expected one from {TIME_FMT_STR_LIST}."
    ) from last_error


def _numbered_names(count, prefix, zero_padding, extension):
    names = []
    for index in range(1, count + 1):
        number = str(index) if zero_padding is None else str(index).zfill(zero_padding)
        names.append(f"{prefix}_{number}{extension}")
    return names


def _raise_if_failures(action, failures):
    if failures:
        details = "\n".join(failures)
        raise RuntimeError(f"Failed to {action}:\n{details}")


def _pass_stem(file_path, delimiter):
    """Return the stem of a ``name_<delimiter>.<ext>`` file, or None."""
    base_name = os.path.basename(file_path)
    marker = f"_{delimiter}."
    if marker not in base_name:
        return None
    return base_name.split(marker)[0]


def _require_delimiter(name, delimiter):
    """A delimiter is the label between the stem and the extension."""
    if not isinstance(delimiter, str) or delimiter == "":
        raise ValueError(f"{name!r} must be a non-empty string, got {delimiter!r}.")


def _print_media_progress(output_file, counter_template, counter_args, detail_template, detail_args):
    """
    Print one operation as its own card.

    A blank line comes first, then a row of ``=`` above ``OUTPUT FILE`` and
    the same row below it. The counter stays underlined. The detail lines
    are whatever the caller passed.
    """
    output_line = format_string("OUTPUT FILE = {}", output_file)
    output_rule = "=" * len(output_line)
    counter_line = format_string(counter_template, counter_args)
    detail = format_string(detail_template, detail_args)
    print(
        "",
        output_rule,
        output_line,
        output_rule,
        string_underliner(counter_line, "="),
        detail,
        sep="\n",
    )


# Main functions #
#----------------#

def pair_media_passes(audio_files,
                      video_files,
                      audio_delimiter="audio",
                      video_delimiter="video"):
    """
    Match audio and video paths that share a stem.

    A stem is the file name before ``_<delimiter>.``. The first video for a
    stem is kept. Each audio stem is paired at most once. The output path
    sits beside the audio file and keeps the video extension:
    ``Tema_02/name_audio.m4a`` plus ``name_video.mp4`` becomes
    ``Tema_02/name.mp4``. This function does not search a directory.

    Parameters
    ----------
    audio_files : list[str]
        Paths whose names use ``_<audio_delimiter>.``.
    video_files : list[str]
        Paths whose names use ``_<video_delimiter>.``.
    audio_delimiter : str, optional
        Label between the stem and the extension. Defaults to ``"audio"``.
    video_delimiter : str, optional
        Label between the stem and the extension. Defaults to ``"video"``.

    Returns
    -------
    tuple[list[str], list[str], list[str], list[str], list[str]]
        Paired audio, paired video, output paths, unpaired audio, and
        unpaired video.

    Raises
    ------
    TypeError
        If either path argument is not a list.
    ValueError
        If a delimiter is empty or not a string.
    """
    if not isinstance(audio_files, list) or not isinstance(video_files, list):
        raise TypeError("audio_files and video_files must be lists of paths.")
    _require_delimiter("audio_delimiter", audio_delimiter)
    _require_delimiter("video_delimiter", video_delimiter)

    video_by_stem = {}
    for video_file in video_files:
        stem = _pass_stem(video_file, video_delimiter)
        if stem is not None and stem not in video_by_stem:
            video_by_stem[stem] = video_file

    audio_list = []
    video_list = []
    output_list = []
    used_stems = set()
    for audio_file in audio_files:
        stem = _pass_stem(audio_file, audio_delimiter)
        if stem is None or stem in used_stems:
            continue
        video_file = video_by_stem.get(stem)
        if video_file is None:
            continue
        used_stems.add(stem)
        video_extension = os.path.splitext(video_file)[1].lstrip(".") or "mp4"
        audio_list.append(audio_file)
        video_list.append(video_file)
        output_list.append(os.path.join(
            os.path.dirname(audio_file),
            f"{stem}.{video_extension}",
        ))

    unpaired_audio = [
        path for path in audio_files
        if _pass_stem(path, audio_delimiter) not in used_stems
    ]
    unpaired_video = [
        path for path in video_files
        if _pass_stem(path, video_delimiter) not in used_stems
    ]
    return audio_list, video_list, output_list, unpaired_audio, unpaired_video


def merge_media_files(audio_files,
                      video_files,
                      output_file_list=None,
                      zero_padding=1,
                      audio_bitrate_fraction=5,
                      video_bitrate_fraction=5,
                      video_codec="copy",
                      audio_codec="copy",
                      preset="medium",
                      overwrite=True,
                      capture_output=False,
                      return_output_name=False,
                      encoding="utf-8",
                      shell=True):
    """
    Merge each audio file with the video file at the same position.

    Parameters
    ----------
    audio_files : str | list[str]
        Audio paths, or a text file containing them. Argument 0.
    video_files : str | list[str]
        Video paths, or a text file containing them. Argument 1.
    output_file_list : list[str] | None, optional
        Output paths. Generated, with a ``.mp4`` suffix, when omitted.
    zero_padding : int | None, optional
        Width of the generated output numbers. ``None`` disables padding.
        Used only when ``output_file_list`` is omitted.
    audio_bitrate_fraction : int | None, optional
        Multiplied by 32 to give kbps. Applied only when the audio stream
        is re-encoded. ``None`` omits the bitrate.
    video_bitrate_fraction : int | None, optional
        Multiplied by 32 to give kbps. Applied only when the video stream
        is re-encoded. ``None`` omits the bitrate.
    video_codec : str, optional
        ``"copy"`` stream-copies the video. Any other string, such as
        ``"libx264"``, re-encodes it.
    audio_codec : str, optional
        ``"copy"`` stream-copies the audio. Any other string, such as
        ``"aac"``, re-encodes it.
    preset : str, optional
        Video encoding preset. Used only when the video stream is re-encoded.
    overwrite : bool, optional
        ``True`` passes ``-y``. ``False`` passes ``-n``.
    capture_output : bool, optional
        Capture ffmpeg stdout and stderr. They are not printed on success.
    return_output_name : bool, optional
        Passed through to the command runner.
    encoding : str, optional
        Decoding used for captured output.
    shell : bool, optional
        Run the command through the shell.

    Raises
    ------
    ValueError
        If the lists differ in length or an argument is invalid.
    FileNotFoundError
        If an input path does not exist.
    RuntimeError
        If ffmpeg fails for one or more pairs. Every pair is still attempted.

    Returns
    -------
    None
    """
    try:
        audio_file_list = _load_file_list(audio_files)
        video_file_list = _load_file_list(video_files)
    except ValueError as exc:
        raise ValueError(f"Error loading files: {exc}") from exc

    if len(video_file_list) != len(audio_file_list):
        raise ValueError("Input audio and video file lists must have the same length.")

    if output_file_list is not None and len(output_file_list) != len(video_file_list):
        raise ValueError("Output file name list must match the length of input lists.")

    _validate_zero_padding(zero_padding)
    _validate_codec_options(
        audio_bitrate_fraction, video_bitrate_fraction,
        video_codec, audio_codec, preset, overwrite,
    )
    _validate_files(audio_file_list, "Audio file list (argument 0)")
    _validate_files(video_file_list, "Video file list (argument 1)")

    if output_file_list is None:
        output_file_list = _numbered_names(
            len(video_file_list), "merged_video", zero_padding, ".mp4"
        )

    failures = []
    pair_count = len(audio_file_list)
    for index, (audio_file, video_file, output_file) in enumerate(
        zip(audio_file_list, video_file_list, output_file_list), start=1
    ):
        _print_media_progress(
            output_file,
            "Merging file {} out of {}...",
            [index, pair_count],
            "\nAUDIO FILE = {}\nVIDEO FILE = {}",
            [audio_file, video_file],
        )
        command = _build_pair_merge_command(
            audio_file, video_file, output_file, overwrite,
            video_codec, audio_codec,
            audio_bitrate_fraction, video_bitrate_fraction, preset,
        )
        try:
            _run_ffmpeg(command, capture_output, return_output_name, encoding, shell)
        except RuntimeError as exc:
            failures.append(f"{audio_file} + {video_file}: {exc}")

    _raise_if_failures("merge media files", failures)


def merge_individual_media_files(media_inputs,
                                 safe=True,
                                 output_file_name=None,
                                 audio_bitrate_fraction=5,
                                 video_bitrate_fraction=5,
                                 video_codec="copy",
                                 audio_codec="copy",
                                 preset="medium",
                                 overwrite=True,
                                 capture_output=False,
                                 return_output_name=False,
                                 encoding="utf-8",
                                 shell=True):
    """
    Concatenate files that are all audio or all video.

    Parameters
    ----------
    media_inputs : str | list[str]
        Media paths, or a text file containing them.
    safe : bool, optional
        Accepted for existing callers. The concat list is always read with
        ``-safe 0``, because absolute paths and spaces are normal here.
    output_file_name : str | None, optional
        Output path. An existing media extension is kept. A bare name
        receives ``.mp4``.
    audio_bitrate_fraction : int | None, optional
        Multiplied by 32 to give kbps. Applied only when audio is re-encoded.
    video_bitrate_fraction : int | None, optional
        Multiplied by 32 to give kbps. Applied only when video is re-encoded.
    video_codec : str, optional
        ``"copy"`` stream-copies the video. Any other string re-encodes it.
    audio_codec : str, optional
        ``"copy"`` stream-copies the audio. Any other string re-encodes it.
    preset : str, optional
        Video encoding preset. Used only when the video stream is re-encoded.
    overwrite : bool, optional
        ``True`` passes ``-y``. ``False`` passes ``-n``.
    capture_output : bool, optional
        Capture ffmpeg stdout and stderr. They are not printed on success.
    return_output_name : bool, optional
        Passed through to the command runner.
    encoding : str, optional
        Decoding used for captured output.
    shell : bool, optional
        Run the command through the shell.

    Raises
    ------
    ValueError
        If the inputs mix audio and video, or an argument is invalid.
    RuntimeError
        If ffmpeg fails. The temporary concat list is still removed.

    Returns
    -------
    None
    """
    if not isinstance(safe, bool):
        raise ValueError("'safe' must be a boolean value.")
    _validate_codec_options(
        audio_bitrate_fraction, video_bitrate_fraction,
        video_codec, audio_codec, preset, overwrite,
    )

    try:
        file_list = _load_file_list(media_inputs)
    except ValueError as exc:
        raise ValueError(f"Error loading files: {exc}") from exc

    audio_files = [file_path for file_path in file_list if _is_audio_file(file_path)]
    video_files = [file_path for file_path in file_list if _is_video_file(file_path)]
    if audio_files and video_files:
        raise ValueError(
            "Input list contains both audio and video files. Only one type is allowed."
        )

    output_path = _resolved_output_path(output_file_name)
    file_type = "audio" if audio_files else "video"
    source = (
        f"{len(file_list)} {file_type} files"
        if isinstance(media_inputs, list)
        else f"files listed in {media_inputs!r}"
    )
    _print_media_progress(
        output_path,
        "Merging {} {} files...",
        [len(file_list), file_type],
        "\nSOURCE = {}",
        source,
    )

    list_path = _write_concat_list(file_list)
    try:
        command = _build_concat_command(
            list_path, output_path, overwrite, bool(video_files),
            video_codec, audio_codec,
            audio_bitrate_fraction, video_bitrate_fraction, preset,
        )
        try:
            _run_ffmpeg(command, capture_output, return_output_name, encoding, shell)
        except RuntimeError as exc:
            raise RuntimeError(f"Failed to merge files into {output_path}: {exc}") from exc
    finally:
        if os.path.exists(list_path):
            os.remove(list_path)


def cut_media_files(media_inputs,
                    start_time_list,
                    end_time_list,
                    output_file_list=None,
                    zero_padding=1,
                    audio_bitrate_fraction=5,
                    video_bitrate_fraction=5,
                    video_codec="copy",
                    audio_codec="copy",
                    preset="medium",
                    overwrite=True,
                    capture_output=False,
                    return_output_name=False,
                    encoding="utf-8",
                    shell=True):
    """
    Cut each media file from a start time to an end time.

    Parameters
    ----------
    media_inputs : str | list[str]
        Media paths, or a text file containing them.
        A single path must be a one-item list, or a real media file.
        A plain string that is not a media file is read as a list of paths.
    start_time_list : list[str]
        Start times as ``%H:%M:%S`` or ``%H:%M:%S.%f``. ``"start"`` means
        the beginning of the file.
    end_time_list : list[str]
        End times in the same formats. ``"end"`` means the end of the file.
    output_file_list : list[str] | None, optional
        Output paths. Generated when omitted.
    zero_padding : int | None, optional
        Width of the generated output numbers. ``None`` disables padding.
    audio_bitrate_fraction : int | None, optional
        Multiplied by 32 to give kbps. Applied only when audio is re-encoded.
    video_bitrate_fraction : int | None, optional
        Multiplied by 32 to give kbps. Applied only when video is re-encoded.
    video_codec : str, optional
        ``"copy"`` stream-copies the video. Any other string re-encodes it.
    audio_codec : str, optional
        ``"copy"`` stream-copies the audio. Any other string re-encodes it.
    preset : str, optional
        Video encoding preset. Used only when the video stream is re-encoded.
    overwrite : bool, optional
        ``True`` passes ``-y``. ``False`` passes ``-n``.
    capture_output : bool, optional
        Capture ffmpeg stdout and stderr. They are not printed on success.
    return_output_name : bool, optional
        Passed through to the command runner.
    encoding : str, optional
        Decoding used for captured output.
    shell : bool, optional
        Run the command through the shell.

    Raises
    ------
    RuntimeError
        If a path list cannot be read, or if ffmpeg fails for one or more files.
        Every file is still attempted before the ffmpeg error is raised.
    ValueError
        If a time is invalid, the lists differ in length, or both ends of a
        cut are the default ``"start"`` and ``"end"``.

    Returns
    -------
    None
    """
    try:
        file_list = _load_file_list(media_inputs)
    except ValueError as exc:
        raise RuntimeError(f"Error loading files: {exc}") from exc

    if len(file_list) != len(start_time_list) or len(start_time_list) != len(end_time_list):
        raise ValueError("Media, start time, and end time lists must have the same length.")

    for start_time, end_time in zip(start_time_list, end_time_list):
        if (start_time, end_time) == ("start", "end"):
            raise ValueError("Both start and end cannot be default values.")
        if start_time != "start":
            _validate_time_format(start_time)
        if end_time != "end":
            _validate_time_format(end_time)

    _validate_zero_padding(zero_padding)
    _validate_codec_options(
        audio_bitrate_fraction, video_bitrate_fraction,
        video_codec, audio_codec, preset, overwrite,
    )

    if output_file_list is None:
        output_file_list = _numbered_names(len(file_list), "cut_file", zero_padding, ".mp4")

    failures = []
    file_count = len(file_list)
    for index, (input_file, output_file, start_time, end_time) in enumerate(
        zip(file_list, output_file_list, start_time_list, end_time_list), start=1
    ):
        start_desc = start_time if start_time != "start" else "the beginning"
        end_desc = end_time if end_time != "end" else "the end"
        _print_media_progress(
            output_file,
            "Cutting file {} out of {}...",
            [index, file_count],
            "\nINPUT FILE = {}\nSTART = {}\nEND = {}",
            [input_file, start_desc, end_desc],
        )
        command = _build_cut_command(
            input_file, output_file, start_time, end_time, overwrite,
            video_codec, audio_codec,
            audio_bitrate_fraction, video_bitrate_fraction, preset,
        )
        try:
            _run_ffmpeg(command, capture_output, return_output_name, encoding, shell)
        except RuntimeError as exc:
            failures.append(f"{input_file}: {exc}")

    _raise_if_failures("cut media files", failures)
