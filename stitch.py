#!/usr/bin/env python3
from __future__ import annotations

# -- IMPORTS

import argparse;
import csv;
import subprocess;
import sys;
import tempfile;
from dataclasses import dataclass;
from pathlib import Path;
import re;

# -- TYPES

@dataclass( frozen = True )
class ClipSpec:

    source_video_file_path: Path;
    clip_start_time_seconds: float;
    clip_end_time_seconds: float;
    clip_video_filter_string: str;

# ~~

@dataclass( frozen = True )
class OutputJob:

    output_video_file_path: Path;
    output_width_pixels: int;
    output_height_pixels: int;
    clip_spec_array: list[ ClipSpec ];

# ~~

@dataclass( frozen = True )
class VideoParams:
    width: int;
    height: int;
    fps: float;

# -- FUNCTIONS

def parse_time_to_seconds(
    time_value_text: str
    ) -> float:

    stripped_time_value_text = time_value_text.strip();

    if ( not stripped_time_value_text ):

        raise ValueError( "empty time value" );

    if ( ":" not in stripped_time_value_text ):

        return float( stripped_time_value_text );

    timestamp_part_array = stripped_time_value_text.split( ":" );

    try:

        if ( len( timestamp_part_array ) == 3 ):

            hour_text, minute_text, second_text = timestamp_part_array;

        elif ( len( timestamp_part_array ) == 2 ):

            hour_text = "0";
            minute_text, second_text = timestamp_part_array;

        elif ( len( timestamp_part_array ) == 1 ):

            hour_text = "0";
            minute_text = "0";
            ( second_text, ) = timestamp_part_array;

        else:

            raise ValueError();

        return (
            ( int( hour_text ) * 3600.0 )
            + ( int( minute_text ) * 60.0 )
            + float( second_text )
            );

    except Exception as error:  # noqa: BLE001

        raise ValueError( f"invalid timestamp: {time_value_text!r}" ) from error;

# ~~

def parse_video_file_path_and_clip_vf_string(
    video_file_path_and_clip_vf_text: str
    ) -> tuple[ str, str ]:

    stripped_text = video_file_path_and_clip_vf_text.strip();

    if ( "|" not in stripped_text ):

        return stripped_text, "";

    path_text, clip_vf_text = stripped_text.split( "|", 1 );
    path_text = path_text.strip();
    clip_vf_text = clip_vf_text.strip();

    if ( not path_text ):

        raise ValueError( f"empty video path before '|': {video_file_path_and_clip_vf_text!r}" );

    return path_text, clip_vf_text;

# ~~

def run_command(
    command_array: list[ str ]
    ) -> None:

    if ( sys.platform == "win32" ):
        printable_command_text = subprocess.list2cmdline( command_array );
    else:
        printable_command_text = " ".join( command_array );
    print( f"\n>>> {printable_command_text}\n", flush = True );

    completed_process = (
        subprocess.run(
            command_array,
            text = True
            )
        );

    if ( completed_process.returncode != 0 ):

        raise RuntimeError(
            f"Command failed ({completed_process.returncode}): {' '.join( command_array )}"
            );

# ~~

def load_csv_output_job_array(
    csv_file_path: Path
    ) -> list[ OutputJob ]:

    csv_folder_path = csv_file_path.parent;
    pending_clip_spec_array: list[ ClipSpec ] = [];
    output_job_array: list[ OutputJob ] = [];

    with csv_file_path.open( "r", encoding = "utf-8-sig", newline = "" ) as csv_file:

        csv_row_reader = csv.reader( csv_file );

        for csv_row_index, csv_row in enumerate( csv_row_reader, start = 1 ):

            if ( not csv_row ):
                continue;

            stripped_cell_array = [ cell.strip() for cell in csv_row ];

            if ( not any( stripped_cell_array ) ):

                continue;

            if ( len( stripped_cell_array ) < 3 ):

                raise ValueError(
                    f"Expected 3 columns on CSV line {csv_row_index}; got {len( stripped_cell_array )}: {stripped_cell_array!r}"
                    );

            source_video_file_path_text = stripped_cell_array[ 0 ];
            starting_time_text = stripped_cell_array[ 1 ];
            ending_time_text = stripped_cell_array[ 2 ];

            if ( source_video_file_path_text.startswith( ">>" ) ):

                if ( not pending_clip_spec_array ):

                    raise ValueError(
                        f"No clip rows before output marker on CSV line {csv_row_index}"
                        );

                output_video_file_path_text = source_video_file_path_text[ 2 : ].strip();

                if ( ( not output_video_file_path_text )
                     or ( not starting_time_text )
                     or ( not ending_time_text ) ):

                    raise ValueError( f"Missing value(s) on output marker line {csv_row_index}" );

                try:

                    output_width_pixels = int( starting_time_text );
                    output_height_pixels = int( ending_time_text );

                except ValueError as error:

                    raise ValueError(
                        f"Invalid output size on CSV line {csv_row_index}: {starting_time_text!r}, {ending_time_text!r}"
                        ) from error;

                if ( output_width_pixels <= 0 ) or ( output_height_pixels <= 0 ):

                    raise ValueError(
                        f"Output width/height must be positive on CSV line {csv_row_index}"
                        );

                output_video_file_path = ( csv_folder_path / output_video_file_path_text ).resolve();
                output_job_array.append(
                    OutputJob(
                        output_video_file_path = output_video_file_path,
                        output_width_pixels = output_width_pixels,
                        output_height_pixels = output_height_pixels,
                        clip_spec_array = pending_clip_spec_array
                        )
                    );
                pending_clip_spec_array = [];
                continue;

            if ( ( not source_video_file_path_text )
                 or ( not starting_time_text )
                 or ( not ending_time_text ) ):

                raise ValueError( f"Missing value(s) on CSV line {csv_row_index}" );

            path_text, clip_video_filter_string = parse_video_file_path_and_clip_vf_string(
                source_video_file_path_text
                );

            source_video_file_path = ( csv_folder_path / path_text ).resolve();
            clip_start_time_seconds = parse_time_to_seconds( starting_time_text );
            clip_end_time_seconds = parse_time_to_seconds( ending_time_text );

            if ( clip_end_time_seconds <= clip_start_time_seconds ):

                raise ValueError(
                    f"Invalid interval on CSV line {csv_row_index}: start={starting_time_text!r}, end={ending_time_text!r}"
                    );

            pending_clip_spec_array.append(
                ClipSpec(
                    source_video_file_path = source_video_file_path,
                    clip_start_time_seconds = clip_start_time_seconds,
                    clip_end_time_seconds = clip_end_time_seconds,
                    clip_video_filter_string = clip_video_filter_string
                    )
                );

    if ( pending_clip_spec_array ):

        raise ValueError(
            "CSV ends with clip row(s) but no trailing >>output,width,height marker row"
            );

    if ( not output_job_array ):

        raise ValueError( "CSV contains no output blocks (need clip rows followed by >>output,width,height)" );

    return output_job_array;

# ~~

def format_seconds_for_ffmpeg(
    time_value_seconds: float
    ) -> str:

    return f"{time_value_seconds:.9f}".rstrip( "0" ).rstrip( "." );

# ~~

def build_argument_parser(
    ) -> argparse.ArgumentParser:

    argument_parser = argparse.ArgumentParser(
        prog = "stitch.py",
        description = (
            "Create MP4 file(s) by stitching clips of one or more MP4s."
            )
        );

    argument_parser.add_argument(
        "--ffmpeg",
        default = "",
        help = (
            "Folder containing ffmpeg.exe and ffprobe.exe (Windows) or ffmpeg and ffprobe (Unix). "
            "If omitted, defaults to calling 'ffmpeg' and 'ffprobe' from PATH."
            )
        );

    argument_parser.add_argument(
        "--quality",
        type = int,
        default = 23,
        help = "Video encoding quality as x264 CRF (lower is better, default: 23)"
        );

    argument_parser.add_argument(
        "input_data_file_path",
        help = (
            "CSV path (no header row): each row is video path (optionally |filter), start time, end time; "
            "or >>output_path,width,height to flush clips to that output"
            )
        );

    return argument_parser;

# ~~

def resolve_tool_from_folder(
    folder_path_text: str,
    tool_base_name: str
    ) -> str:

    folder_path = Path( folder_path_text );
    if ( sys.platform == "win32" ):
        return str( folder_path / f"{tool_base_name}.exe" );
    return str( folder_path / tool_base_name );

# ~~

def has_audio_stream(
    ffprobe_executable_path_text: str,
    video_file_path: Path
    ) -> bool:

    completed_process = subprocess.run(
        [
            ffprobe_executable_path_text,
            "-v",
            "error",
            "-select_streams",
            "a",
            "-show_entries",
            "stream=index",
            "-of",
            "csv=p=0",
            str( video_file_path )
            ],
        stdout = subprocess.PIPE,
        stderr = subprocess.STDOUT,
        text = True
        );

    if ( completed_process.returncode != 0 ):
        raise RuntimeError(
            f"Command failed ({completed_process.returncode}): {ffprobe_executable_path_text}\n\n{completed_process.stdout}"
            );

    return bool( completed_process.stdout.strip() );

# ~~

def probe_video_params(
    ffprobe_executable_path_text: str,
    video_file_path: Path
    ) -> VideoParams:

    completed_process = subprocess.run(
        [
            ffprobe_executable_path_text,
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height,r_frame_rate",
            "-of",
            "default=nw=1:nk=1",
            str( video_file_path )
            ],
        stdout = subprocess.PIPE,
        stderr = subprocess.STDOUT,
        text = True
        );

    if ( completed_process.returncode != 0 ):
        raise RuntimeError(
            f"Command failed ({completed_process.returncode}): {ffprobe_executable_path_text}\n\n{completed_process.stdout}"
            );

    # Output is 3 lines: width\nheight\nr_frame_rate (e.g. 30000/1001)
    value_line_array = [ line.strip() for line in completed_process.stdout.splitlines() if line.strip() ];

    if ( len( value_line_array ) < 3 ):

        raise RuntimeError( f"ffprobe returned unexpected output for {video_file_path}: {completed_process.stdout!r}" );

    width_text, height_text, r_frame_rate_text = value_line_array[ 0 : 3 ];
    width = int( width_text );
    height = int( height_text );

    rate_match = re.fullmatch( r"(\d+)(?:/(\d+))?", r_frame_rate_text.strip() );

    if ( not rate_match ):

        raise RuntimeError( f"Unexpected r_frame_rate value: {r_frame_rate_text!r}" );

    numerator = float( rate_match.group( 1 ) );
    denominator = float( rate_match.group( 2 ) or "1" );
    fps = ( numerator / denominator ) if denominator else numerator;

    if ( width <= 0 ) or ( height <= 0 ) or ( fps <= 0 ):

        raise RuntimeError( f"Invalid probed params: {width}x{height} @ {fps}fps" );

    return VideoParams( width = width, height = height, fps = fps );

# ~~

def encode_clip(
    ffmpeg_executable_path_text: str,
    ffprobe_executable_path_text: str,
    clip_spec: ClipSpec,
    target_video_params: VideoParams,
    output_video_file_path: Path,
    quality_crf: int
    ) -> None:

    input_has_audio = has_audio_stream(
        ffprobe_executable_path_text = ffprobe_executable_path_text,
        video_file_path = clip_spec.source_video_file_path
        );

    start_seconds_text = format_seconds_for_ffmpeg( clip_spec.clip_start_time_seconds );
    clip_duration_seconds = ( clip_spec.clip_end_time_seconds - clip_spec.clip_start_time_seconds );
    duration_seconds_text = format_seconds_for_ffmpeg( clip_duration_seconds );

    print(
        f"Encoding segment: {clip_spec.source_video_file_path.name} "
        f"start={start_seconds_text}s duration={duration_seconds_text}s -> {output_video_file_path.name}",
        flush = True
        );

    # Use trim/atrim instead of -ss/-t to avoid odd PTS/DTS artifacts around cut points,
    # which can manifest as a "held" first frame after concatenation.
    fps_text = f"{target_video_params.fps:.6f}".rstrip( "0" ).rstrip( "." );
    scale_text = f"scale={target_video_params.width}:{target_video_params.height}:flags=lanczos";
    core_video_filter_string = ",".join(
        [
            f"trim=start={start_seconds_text}:duration={duration_seconds_text}",
            "setpts=PTS-STARTPTS",
            f"fps={fps_text}",
            scale_text,
            ]
        );
    user_video_filter_string = clip_spec.clip_video_filter_string.strip();
    if ( user_video_filter_string ):
        full_video_filter_string = f"{core_video_filter_string},{user_video_filter_string}";
    else:
        full_video_filter_string = core_video_filter_string;

    command_array = [
        ffmpeg_executable_path_text,
        "-hide_banner",
        "-loglevel",
        "info",
        "-stats",
        "-y",
        "-fflags",
        "+genpts",
        "-i",
        str( clip_spec.source_video_file_path ),
        "-vf",
        full_video_filter_string,
        ];

    if ( input_has_audio ):
        audio_filter_string = (
            f"atrim=start={start_seconds_text}:duration={duration_seconds_text},asetpts=PTS-STARTPTS"
            );
        command_array.extend(
            [
                "-af",
                audio_filter_string,
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                ]
            );

    command_array.extend(
        [
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            str( quality_crf ),
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            "-avoid_negative_ts",
            "make_zero",
            str( output_video_file_path ),
            ]
        );

    run_command( command_array );

# ~~

def concat_segments_reencode(
    ffmpeg_executable_path_text: str,
    concat_list_file_path: Path,
    output_video_file_path: Path,
    quality_crf: int
    ) -> None:

    command_array = [
        ffmpeg_executable_path_text,
        "-hide_banner",
        "-loglevel",
        "info",
        "-stats",
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str( concat_list_file_path ),
        "-fflags",
        "+genpts",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        str( quality_crf ),
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        str( output_video_file_path )
        ];

    run_command( command_array );

# ~~

def main(
    argument_array: list[ str ]
    ) -> int:

    parsed_argument_object = build_argument_parser().parse_args( argument_array );

    ffmpeg_folder_path_text = str( parsed_argument_object.ffmpeg or "" ).strip();

    if ( ffmpeg_folder_path_text ):
        ffmpeg_executable_path_text = resolve_tool_from_folder( ffmpeg_folder_path_text, "ffmpeg" );
        ffprobe_executable_path_text = resolve_tool_from_folder( ffmpeg_folder_path_text, "ffprobe" );
    else:
        ffmpeg_executable_path_text = "ffmpeg";
        ffprobe_executable_path_text = "ffprobe";
    quality_crf = int( parsed_argument_object.quality );

    if ( ( quality_crf < 0 )
         or ( quality_crf > 51 ) ):

        raise ValueError( "--quality must be between 0 and 51 (x264 CRF)" );

    input_csv_file_path = Path( parsed_argument_object.input_data_file_path ).resolve();

    output_job_array = load_csv_output_job_array( input_csv_file_path );

    for output_job in output_job_array:

        for clip_spec in output_job.clip_spec_array:

            if ( not clip_spec.source_video_file_path.exists() ):

                raise FileNotFoundError( f"Input video not found: {clip_spec.source_video_file_path}" );

    for output_job_index, output_job in enumerate( output_job_array ):

        output_video_file_path = output_job.output_video_file_path;
        output_video_file_path.parent.mkdir( parents = True, exist_ok = True );
        clip_spec_array = output_job.clip_spec_array;

        with tempfile.TemporaryDirectory( prefix = "stitch_" ) as temporary_folder_path_text:

            temporary_folder_path = Path( temporary_folder_path_text );
            segment_video_file_path_array: list[ Path ] = [];

            # Frame rate from the first clip in this block; size from the CSV >> marker.
            probed_video_params = probe_video_params(
                ffprobe_executable_path_text = ffprobe_executable_path_text,
                video_file_path = clip_spec_array[ 0 ].source_video_file_path
                );
            target_video_params = VideoParams(
                width = output_job.output_width_pixels,
                height = output_job.output_height_pixels,
                fps = probed_video_params.fps
                );
            print(
                (
                    f"Output job {output_job_index + 1}/{len( output_job_array )}: "
                    f"{output_video_file_path} -> {target_video_params.width}x{target_video_params.height} "
                    f"@ {target_video_params.fps:.3f}fps ({len( clip_spec_array )} clip(s))"
                    ),
                flush = True
                );

            for clip_spec_index, clip_spec in enumerate( clip_spec_array ):

                segment_video_file_path = (
                    temporary_folder_path
                    / f"segment_{clip_spec_index:05d}.mp4"
                    );

                encode_clip(
                    ffmpeg_executable_path_text = ffmpeg_executable_path_text,
                    ffprobe_executable_path_text = ffprobe_executable_path_text,
                    clip_spec = clip_spec,
                    target_video_params = target_video_params,
                    output_video_file_path = segment_video_file_path,
                    quality_crf = quality_crf
                    );

                segment_video_file_path_array.append( segment_video_file_path );

            concat_list_file_path = ( temporary_folder_path / "concat_list.txt" );

            # Concat demuxer list format: file '<path>'
            with concat_list_file_path.open( "w", encoding = "utf-8", newline = "\n" ) as concat_list_file:

                for segment_video_file_path in segment_video_file_path_array:

                    # Use POSIX style in list file; ffmpeg on Windows accepts forward slashes.
                    concat_list_file.write( f"file '{segment_video_file_path.as_posix()}'\n" );

            # Dump the concat list content for debugging (this file is otherwise ephemeral).
            concat_list_text = concat_list_file_path.read_text( encoding = "utf-8" );
            print(
                f"\n--- concat_list.txt ({concat_list_file_path}) ---\n{concat_list_text}--- end concat_list.txt ---\n",
                flush = True
                );

            # Always re-encode on concat (no stream-copy) for consistent, precise output.
            concat_segments_reencode(
                ffmpeg_executable_path_text = ffmpeg_executable_path_text,
                concat_list_file_path = concat_list_file_path,
                output_video_file_path = output_video_file_path,
                quality_crf = quality_crf
                );

    return 0;


if __name__ == "__main__":

    try:

        raise SystemExit( main( sys.argv[ 1 : ] ) );

    except Exception as error:  # noqa: BLE001

        print( f"ERROR: {error}", file = sys.stderr );
        raise SystemExit( 1 );
