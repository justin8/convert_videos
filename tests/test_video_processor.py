import os
import stat

import pytest
from mock import Mock, patch
from video_utils import Codec, Video

from convert_videos import video_processor
from convert_videos.settings import AudioSettings, VideoSettings
from convert_videos.video_processor import Status, VideoProcessor


def mock_temp_file(name):
    mock_file = Mock()
    mock_file.name = name
    mock_file.__enter__ = Mock(return_value=mock_file)
    mock_file.__exit__ = Mock(return_value=None)
    return mock_file


@pytest.fixture
def target():
    audio_settings = AudioSettings(codec=Codec("AAC"), channels=2, bitrate=120)

    video_settings = VideoSettings(
        codec=Codec("HEVC"), quality=25, preset="slow", encoder="software"
    )

    return VideoProcessor(
        video=Video("bar.mkv", "/asdf/foo"),
        video_settings=video_settings,
        audio_settings=audio_settings,
        container="asdf",
        in_place=False,
        dry_run=False,
    )


@patch("tempfile.NamedTemporaryFile", autospec=True)
def test_create_temp_file_default(mock_NamedTemporaryFile, target):
    target._create_temp_file()
    mock_NamedTemporaryFile.assert_called_with(dir=None, suffix=".asdf")


@patch("tempfile.NamedTemporaryFile", autospec=True)
def test_create_temp_file_new_dir(mock_NamedTemporaryFile, target):
    target.temp_directory = "/foo/bar"
    target._create_temp_file()
    mock_NamedTemporaryFile.assert_called_with(dir="/foo/bar", suffix=".asdf")


@patch.object(video_processor, "FFmpegConverter")
@patch.object(VideoProcessor, "_move_output_video")
@patch.object(VideoProcessor, "_create_temp_file")
def test_process(
    mock_create_temp_file, mock_move_output_video, mock_ffmpeg_converter, target
):
    mock_create_temp_file.return_value = mock_temp_file("/foo")
    target.process()
    mock_ffmpeg_converter.assert_called_with(
        source_file_path="/asdf/foo/bar.mkv",
        destination_file_path="/foo",
        extra_ffmpeg_input_args="",
        extra_ffmpeg_output_args="",
        dry_run=False,
        video_settings=target.video_settings,
        audio_settings=target.audio_settings,
        verbose=False,
    )
    mock_ffmpeg_converter().process.assert_called()
    mock_move_output_video.assert_called()


@patch.object(video_processor, "FFmpegConverter")
@patch.object(VideoProcessor, "_move_output_video")
@patch.object(VideoProcessor, "_create_temp_file")
def test_process_dry_run(
    mock_create_temp_file, mock_move_output_video, mock_ffmpeg_converter, target
):
    mock_create_temp_file.return_value = mock_temp_file("/foo")
    target.dry_run = True
    target.process()
    mock_ffmpeg_converter.assert_called_with(
        source_file_path="/asdf/foo/bar.mkv",
        destination_file_path="/foo",
        extra_ffmpeg_input_args="",
        extra_ffmpeg_output_args="",
        dry_run=True,
        video_settings=target.video_settings,
        audio_settings=target.audio_settings,
        verbose=False,
    )
    mock_ffmpeg_converter().process.assert_called()
    mock_move_output_video.assert_called()


@patch.object(VideoProcessor, "renamed_path")
@patch("os.path.exists", return_value=True)
def test_already_processed_renamed_file_exists(mock_exists, mock_renamed_path, target):
    result = target.already_processed()
    assert result is True


@patch.object(VideoProcessor, "renamed_path")
@patch("os.path.exists", return_value=False)
def test_already_processed_container_matches(mock_exists, mock_renamed_path, target):
    target.video.name = "bar - HEVC.mkv"
    result = target.already_processed()
    assert result is True


@patch.object(VideoProcessor, "renamed_path")
@patch("os.path.exists", return_value=False)
def test_already_processed_false(mock_exists, mock_renamed_path, target):
    result = target.already_processed()
    assert result is False


def test_renamed_path(target):
    result = target.renamed_path()
    assert result == "/asdf/foo/bar - HEVC.asdf"


def test_in_place_file_path(target):
    result = target.in_place_file_path()
    assert result == "/asdf/foo/bar.asdf"


@patch("os.chmod")
@patch("os.geteuid", return_value=2000)
@patch(
    "os.stat",
    return_value=os.stat_result(
        (stat.S_IFREG | 0o755, 0, 0, 1, 2000, 2000, 0, 0, 0, 0)
    ),
)
@patch("shutil.move")
@patch("os.remove")
def test_move_output_video(
    mock_remove, mock_move, mock_stat, mock_geteuid, mock_chmod, target
):
    target.temp_file = mock_temp_file("/foo/bar/baz")
    target._move_output_video()
    mock_stat.assert_called_with("/asdf/foo/bar.mkv")
    mock_move.assert_called_with("/foo/bar/baz", "/asdf/foo/bar - HEVC.asdf")
    mock_chmod.assert_called_with("/asdf/foo/bar - HEVC.asdf", 0o755)
    mock_remove.assert_not_called()


@patch("os.chmod")
@patch("os.geteuid", return_value=2000)
@patch(
    "os.stat",
    return_value=os.stat_result(
        (stat.S_IFREG | 0o755, 0, 0, 1, 1000, 1000, 0, 0, 0, 0)
    ),
)
@patch("shutil.move")
@patch("os.remove")
def test_move_output_video_not_owner(
    mock_remove, mock_move, mock_stat, mock_geteuid, mock_chmod, target
):
    target.temp_file = mock_temp_file("/foo/bar/baz")
    target._move_output_video()
    mock_move.assert_called_with("/foo/bar/baz", "/asdf/foo/bar - HEVC.asdf")
    mock_chmod.assert_not_called()
    mock_remove.assert_not_called()


@patch("os.chmod")
@patch("shutil.move")
@patch("os.remove")
def test_move_output_video_dry_run(mock_remove, mock_move, mock_chmod, target):
    target.dry_run = True
    target.temp_file = mock_temp_file("/foo/bar/baz")
    target._move_output_video()
    mock_move.assert_not_called()
    mock_chmod.assert_not_called()
    mock_remove.assert_not_called()


@patch("os.chmod")
@patch("os.geteuid", return_value=2000)
@patch(
    "os.stat",
    return_value=os.stat_result(
        (stat.S_IFREG | 0o755, 0, 0, 1, 2000, 2000, 0, 0, 0, 0)
    ),
)
@patch("shutil.move")
@patch("os.remove")
def test_move_output_video_in_place(
    mock_remove, mock_move, mock_stat, mock_geteuid, mock_chmod, target
):
    target.temp_file = mock_temp_file("/foo/bar/baz")
    target.in_place = True
    target._move_output_video()
    mock_stat.assert_called_with("/asdf/foo/bar.mkv")
    mock_move.assert_any_call("/foo/bar/baz", "/asdf/foo/bar - HEVC.asdf")
    mock_chmod.assert_called_with("/asdf/foo/bar - HEVC.asdf", 0o755)
    mock_remove.assert_called_with("/asdf/foo/bar.mkv")
    mock_move.assert_any_call("/asdf/foo/bar - HEVC.asdf", "/asdf/foo/bar.asdf")


@patch("shutil.move")
@patch("os.remove")
def test_move_output_video_in_place_dry_run(mock_remove, mock_move, target):
    target.dry_run = True
    target.temp_file = mock_temp_file("/foo/bar/baz")
    target.in_place = True
    target._move_output_video()
    mock_move.assert_not_called()
    mock_remove.assert_not_called()


def test_in_desired_format(target):
    target.video.codec = Codec("HEVC")
    target.video_settings.codec = Codec("HEVC")
    response = target.process()
    assert response["status"] == Status.IN_DESIRED_FORMAT


@patch.object(VideoProcessor, "already_processed", return_value=True)
def test_already_processed(mock_already_processed, target):
    response = target.process()
    assert response["status"] == Status.ALREADY_PROCESSED


@patch.object(VideoProcessor, "already_processed", return_value=False)
@patch.object(VideoProcessor, "_create_temp_file")
@patch("convert_videos.video_processor.FFmpegConverter")
@patch.object(VideoProcessor, "_move_output_video")
@patch("convert_videos.video_processor.Video")
def test_converted(mock_video, m1, m2, m3, m4, target):
    mock_video.return_value = Video("converted.mkv", "/asdf/foo")
    response = target.process()
    assert response["status"] == Status.CONVERTED
    assert "converted_video" in response


@patch.object(VideoProcessor, "already_processed", return_value=False)
@patch.object(VideoProcessor, "_create_temp_file")
@patch("convert_videos.video_processor.FFmpegConverter", side_effect=Exception)
@patch.object(VideoProcessor, "_move_output_video")
def test_failed(m1, m2, m3, m4, target):
    response = target.process()
    assert response["status"] == Status.FAILED


@patch.object(VideoProcessor, "_is_below_minimum_size", return_value=True)
def test_below_minimum_size(mock_is_below_minimum_size, target):
    response = target.process()
    assert response["status"] == Status.BELOW_MINIMUM_SIZE


def test_is_below_minimum_size_per_hour_true(target):
    target.minimum_size_per_hour_mb = 100  # 100 MB per hour
    target.video.duration = 2 * 60 * 60 * 1000  # 2 hours in ms
    target.video.size_b = 150 * 1024 * 1024  # 150 MB (below 200 MB required)
    result = target._is_below_minimum_size()
    assert result is True


def test_is_below_minimum_size_per_hour_false(target):
    target.minimum_size_per_hour_mb = 100  # 100 MB per hour
    target.video.duration = 2 * 60 * 60 * 1000  # 2 hours in ms
    target.video.size_b = 250 * 1024 * 1024  # 250 MB (above 200 MB required)
    result = target._is_below_minimum_size()
    assert result is False


def test_is_below_minimum_size_per_hour_no_duration(target):
    target.minimum_size_per_hour_mb = 100
    target.video.duration = None
    target.video.size_b = 50 * 1024 * 1024
    result = target._is_below_minimum_size()
    assert result is False


def test_is_below_minimum_size_per_hour_zero(target):
    target.minimum_size_per_hour_mb = 0
    target.video.duration = 2 * 60 * 60 * 1000
    target.video.size_b = 50 * 1024 * 1024
    result = target._is_below_minimum_size()
    assert result is False
