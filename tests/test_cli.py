from unittest.mock import patch
from convert_videos.util import format_duration


class TestFormatDuration:
    def test_format_duration_minutes_only(self):
        # 42 minutes in milliseconds
        duration_ms = 42 * 60 * 1000
        assert format_duration(duration_ms) == "42m"

    def test_format_duration_hours_and_minutes(self):
        # 1 hour 5 minutes in milliseconds
        duration_ms = (1 * 60 + 5) * 60 * 1000
        assert format_duration(duration_ms) == "1h5m"

    def test_format_duration_hours_only(self):
        # Exactly 2 hours in milliseconds
        duration_ms = 2 * 60 * 60 * 1000
        assert format_duration(duration_ms) == "2h"

    def test_format_duration_zero_minutes(self):
        # 0 minutes
        duration_ms = 0
        assert format_duration(duration_ms) == "0m"

    def test_format_duration_less_than_minute(self):
        # 30 seconds (should round down to 0 minutes)
        duration_ms = 30 * 1000
        assert format_duration(duration_ms) == "0m"

    def test_format_duration_multiple_hours(self):
        # 3 hours 42 minutes in milliseconds
        duration_ms = (3 * 60 + 42) * 60 * 1000
        assert format_duration(duration_ms) == "3h42m"


class TestCLI:
    def test_cli_help_includes_amd(self):
        from click.testing import CliRunner
        from convert_videos.cli import main

        runner = CliRunner()
        result = runner.invoke(main, ["--help"])
        assert result.exit_code == 0
        assert "amd" in result.output
        assert "Skip videos smaller than this threshold" in result.output

    @patch("convert_videos.cli.Processor")
    @patch("convert_videos.cli.print_conversion_results")
    def test_cli_explicit_amd_encoder(
        self, mock_print_results, mock_processor, tmp_path
    ):
        from click.testing import CliRunner
        from convert_videos.cli import main

        mock_processor.return_value.start.return_value = []
        runner = CliRunner()
        result = runner.invoke(main, ["--encoder", "amd", str(tmp_path)])
        assert result.exit_code == 0
        assert mock_processor.call_args[1]["video_settings"].encoder == "amd"

    @patch("convert_videos.cli.check_hardware_acceleration_support")
    @patch("convert_videos.cli.Processor")
    @patch("convert_videos.cli.print_conversion_results")
    def test_cli_auto_detect_amd(
        self, mock_print_results, mock_processor, mock_check_hw, tmp_path
    ):
        from click.testing import CliRunner
        from convert_videos.cli import main

        mock_check_hw.return_value = {
            "intel_quicksync": False,
            "nvidia_nvenc": False,
            "amd_vaapi": True,
        }
        mock_processor.return_value.start.return_value = []
        runner = CliRunner()
        result = runner.invoke(main, ["--encoder", "auto-detect", str(tmp_path)])
        assert result.exit_code == 0
        assert mock_processor.call_args[1]["video_settings"].encoder == "amd"

    def test_cli_help_includes_intel_presets_and_defaults(self):
        from click.testing import CliRunner
        from convert_videos.cli import main

        runner = CliRunner()
        result = runner.invoke(main, ["--help"])
        assert result.exit_code == 0
        normalized = " ".join(result.output.split())
        assert "intel-hq" in normalized
        assert "intel-archive" in normalized
        assert "[default: 17]" in normalized
        assert "[default: slow]" in normalized
        assert "[default: HEVC]" in normalized

    @patch("convert_videos.cli.Processor")
    @patch("convert_videos.cli.print_conversion_results")
    def test_cli_defaults(self, mock_print_results, mock_processor, tmp_path):
        from click.testing import CliRunner
        from convert_videos.cli import main

        mock_processor.return_value.start.return_value = []
        runner = CliRunner()
        result = runner.invoke(main, ["--encoder", "intel", str(tmp_path)])
        assert result.exit_code == 0
        vs = mock_processor.call_args[1]["video_settings"]
        assert vs.codec.format_name == "HEVC"
        assert vs.quality == 17
        assert vs.preset == "slow"
        assert vs.encoder == "intel"

    @patch("convert_videos.cli.Processor")
    @patch("convert_videos.cli.print_conversion_results")
    def test_cli_explicit_intel_hq_encoder(
        self, mock_print_results, mock_processor, tmp_path
    ):
        from click.testing import CliRunner
        from convert_videos.cli import main

        mock_processor.return_value.start.return_value = []
        runner = CliRunner()
        result = runner.invoke(main, ["--encoder", "intel-hq", str(tmp_path)])
        assert result.exit_code == 0
        assert mock_processor.call_args[1]["video_settings"].encoder == "intel-hq"

    @patch("convert_videos.cli.Processor")
    @patch("convert_videos.cli.print_conversion_results")
    def test_cli_explicit_intel_archive_encoder(
        self, mock_print_results, mock_processor, tmp_path
    ):
        from click.testing import CliRunner
        from convert_videos.cli import main

        mock_processor.return_value.start.return_value = []
        runner = CliRunner()
        result = runner.invoke(main, ["--encoder", "intel-archive", str(tmp_path)])
        assert result.exit_code == 0
        assert mock_processor.call_args[1]["video_settings"].encoder == "intel-archive"
