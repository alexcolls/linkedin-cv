"""Tests for CLI module."""

import pytest
from click.testing import CliRunner

from linkedin_cv.cli import main, normalize_profile_url


class TestCLI:
    """Test suite for CLI functions."""

    def test_cli_help(self):
        """Test CLI help command."""
        runner = CliRunner()
        result = runner.invoke(main, ["--help"])

        assert result.exit_code == 0
        assert "LinkedIn profile URL" in result.output or "PROFILE_URL" in result.output

    def test_cli_version(self):
        from linkedin_cv import __version__

        result = CliRunner().invoke(main, ["--version"])

        assert result.exit_code == 0
        assert result.output == f"linkedin-cv {__version__}\n"

    def test_normalize_profile_url_full(self):
        """Test URL normalization with full URL."""
        url = "https://www.linkedin.com/in/john-doe/"
        result = normalize_profile_url(url)
        assert result == "https://www.linkedin.com/in/john-doe"

    def test_normalize_profile_url_username_only(self):
        """Test URL normalization with username only."""
        username = "john-doe"
        result = normalize_profile_url(username)
        assert result == "https://www.linkedin.com/in/john-doe/"

    def test_normalize_profile_url_removes_trailing_slash(self):
        """Test URL normalization removes trailing slash."""
        url = "https://www.linkedin.com/in/john-doe/"
        result = normalize_profile_url(url)
        assert not result.endswith("/")

    def test_normalize_profile_url_with_at_symbol(self):
        """Test URL normalization with @ symbol."""
        username = "@john-doe"
        result = normalize_profile_url(username)
        assert "@" not in result
        assert "john-doe" in result

    def test_normalize_profile_url_partial(self):
        """Test URL normalization with partial URL."""
        url = "linkedin.com/in/john-doe"
        result = normalize_profile_url(url)
        assert result.startswith("https://")

    def test_cli_version_exists(self):
        """Test that CLI module can be imported."""
        from linkedin_cv import cli

        assert cli is not None

    def test_cli_main_function_exists(self):
        """Test that main function exists."""
        assert callable(main)

    def test_cli_no_banner_flag(self):
        """Test CLI with --no-banner flag."""
        runner = CliRunner()
        result = runner.invoke(main, ["--help", "--no-banner"])

        # Should execute without error
        assert result.exit_code == 0


class TestCLIEdgeCases:
    """Test edge cases for CLI."""

    def test_normalize_empty_string(self):
        """Test normalization with empty string."""
        result = normalize_profile_url("")
        assert result == "https://www.linkedin.com/in//"

    def test_normalize_whitespace(self):
        """Test normalization with whitespace."""
        result = normalize_profile_url("  john-doe  ")
        assert result.strip() == "https://www.linkedin.com/in/john-doe/"

    def test_normalize_complex_username(self):
        """Test normalization with complex username."""
        username = "john-doe-123"
        result = normalize_profile_url(username)
        assert "john-doe-123" in result


class TestCLIIntegration:
    """Integration tests for CLI."""

    def test_cli_with_invalid_option(self):
        """Test CLI with invalid option."""
        runner = CliRunner()
        result = runner.invoke(main, ["--invalid-option"])

        # Should show error
        assert result.exit_code != 0

    def test_cli_debug_flag(self):
        """Test CLI with debug flag."""
        runner = CliRunner()
        result = runner.invoke(main, ["--help", "--debug"])

        # Should execute
        assert result.exit_code == 0

    def test_cli_json_export_flag_exists(self):
        """Test that --json flag exists."""
        runner = CliRunner()
        result = runner.invoke(main, ["--help"])

        # Help should mention JSON option
        assert "--json" in result.output or "json" in result.output.lower()


# --- option parsing ---------------------------------------------------------

import click  # noqa: E402

from linkedin_cv.cli import _parse_links, build_options  # noqa: E402
from linkedin_cv.exceptions import ValidationError  # noqa: E402
from linkedin_cv.security import SecurityValidator  # noqa: E402


def _flags(**overrides):
    """Every CLI flag at its default, as click would pass it."""
    ctx = main.make_context("linkedin-cv", [], resilient_parsing=True)
    from types import SimpleNamespace

    return SimpleNamespace(**{**ctx.params, **overrides})


class TestOptionParsing:
    def test_parse_links(self):
        assert _parse_links(("Blog=https://b.dev", " Talks = t.dev ")) == [
            ("Blog", "https://b.dev"),
            ("Talks", "t.dev"),
        ]

    @pytest.mark.parametrize("bad", ["no-equals", "=https://x", "Label="])
    def test_parse_links_rejects_malformed(self, bad):
        with pytest.raises(click.BadParameter):
            _parse_links((bad,))

    def test_build_options_maps_every_flag(self):
        opts = build_options(
            _flags(
                color_primary="#112233",
                palette="ocean",
                photo="me.jpg",
                photo_shape="square",
                name="N",
                summary="S",
                email="e@x.io",
                github="gh",
                link=("Blog=https://b.dev",),
                hide=("skills",),
                page_size="Letter",
                add_qr_code=False,
            ),
            SecurityValidator(),
        )
        assert opts.colors == {"primary": "#112233"}
        assert opts.palette == "ocean"
        assert (opts.photo, opts.show_photo, opts.photo_shape) == ("me.jpg", True, "square")
        assert opts.profile["name"] == "N" and opts.profile["about"] == "S"
        assert opts.contact["email"] == "e@x.io" and opts.contact["github"] == "gh"
        assert opts.links == [("Blog", "https://b.dev")]
        assert opts.hide_sections == {"skills"}
        assert (opts.page_size, opts.qr_code) == ("Letter", False)

    def test_build_options_rejects_bad_colour(self):
        with pytest.raises(ValidationError):
            build_options(_flags(color_accent="red; } body { display:none"), SecurityValidator())


class TestCommandSurface:
    def test_list_themes_shows_themes_and_palettes(self):
        result = CliRunner().invoke(main, ["--list-themes"])
        assert result.exit_code == 0
        for word in ("midnight", "terminal", "aurora", "elegant", "minimal", "ocean", "graphite"):
            assert word in result.output

    def test_unknown_theme_is_a_usage_error(self):
        result = CliRunner().invoke(main, ["--theme", "nope", "--list-themes"])
        assert result.exit_code == 2

    def test_malformed_link_exits_with_message(self):
        result = CliRunner().invoke(main, ["--list-themes", "--link", "oops"])
        assert result.exit_code == 1
        assert "LABEL=URL" in result.output


class TestProfileUrlFromEnv:
    @pytest.mark.parametrize("key", ["PROFILE_URL", "LINKEDIN_PROFILE_URL"])
    def test_reads_either_key_from_dotenv(self, key, tmp_path, monkeypatch):
        from linkedin_cv.cli import _profile_url_from_env_or_prompt

        monkeypatch.chdir(tmp_path)
        monkeypatch.delenv("PROFILE_URL", raising=False)
        monkeypatch.delenv("LINKEDIN_PROFILE_URL", raising=False)
        (tmp_path / ".env").write_text(f'{key}="https://www.linkedin.com/in/from-file/"\n')
        assert _profile_url_from_env_or_prompt().rstrip("/").endswith("/in/from-file")

    def test_environment_beats_dotenv(self, tmp_path, monkeypatch):
        from linkedin_cv.cli import _profile_url_from_env_or_prompt

        monkeypatch.chdir(tmp_path)
        (tmp_path / ".env").write_text("PROFILE_URL=from-file\n")
        monkeypatch.setenv("PROFILE_URL", "from-env")
        assert _profile_url_from_env_or_prompt().rstrip("/").endswith("/in/from-env")
