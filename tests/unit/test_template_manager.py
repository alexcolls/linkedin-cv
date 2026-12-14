"""Theme discovery, options, context building and HTML rendering."""

import re
from html import unescape

import pytest

from linkedin_cv.pdf.template_manager import (
    LABEL_KEYS,
    PALETTES,
    CVOptions,
    TemplateManager,
    build_context,
    contact_items,
    discover_themes,
    override_css,
)

ALL_THEMES = {
    "aurora",
    "classic",
    "creative",
    "elegant",
    "executive",
    "midnight",
    "minimal",
    "modern",
    "terminal",
}

# Every section filled, with values no English word hides in; no optional extras
EVERY_SECTION = {
    "name": "N",
    "headline": "H",
    "location": "L",
    "about": "A",
    "contact_info": {
        "email": "e@x.io",
        "phone": "1",
        "website": "x.io",
        "linkedin": "in/x",
        "github": "x",
    },
    "experience": [{"title": "T", "company": "C", "duration": "D", "skills": ["s"]}],
    "education": [{"institution": "I", "degree": "B", "grade": "g", "activities": "a"}],
    "skills": [{"name": "s"}],
    "tech_stack": [{"category": "c", "skills": ["s"]}],
    "github_projects": [{"category": "c", "projects": [{"name": "p", "url": "https://x.io"}]}],
    "languages": [{"name": "l"}],
    "certifications": [{"name": "c", "credential_id": "1", "url": "https://x.io"}],
    "projects": [{"name": "p"}],
    "volunteer": [{"role": "r"}],
    "publications": [{"title": "t"}],
    "honors": [{"title": "h"}],
    "courses": [{"name": "k"}],
    "qr_codes": [{"label": "LinkedIn", "url": "https://x.io", "image": "data:,"}],
}


def printed_text(html):
    """The text a reader sees: no stylesheet, tags or attributes."""
    html = re.sub(r"<style>.*?</style>", "", html, flags=re.S)
    return [unescape(t).strip() for t in re.findall(r">([^<]+)<", html) if t.strip()]


class TestDiscovery:
    def test_finds_every_bundled_theme(self):
        assert set(discover_themes()) == ALL_THEMES

    def test_every_theme_is_complete(self):
        for theme in discover_themes().values():
            assert theme.description, theme.name
            assert (theme.path / "style.css").exists(), theme.name
            assert theme.icon_color.startswith("#"), theme.name

    def test_skips_partials_and_incomplete_folders(self, tmp_path):
        (tmp_path / "_partials").mkdir()
        (tmp_path / "_partials" / "cv_template.html").write_text("x")
        (tmp_path / "empty").mkdir()
        good = tmp_path / "good"
        good.mkdir()
        (good / "cv_template.html").write_text("x")
        assert list(discover_themes(tmp_path)) == ["good"]
        assert discover_themes(tmp_path)["good"].icon_color == "currentColor"


class TestOptions:
    @pytest.mark.parametrize(
        "kwargs",
        [
            {"palette": "neon"},
            {"photo_shape": "hexagon"},
            {"page_size": "A3"},
            {"hide_sections": {"experience", "hobbies"}},
        ],
    )
    def test_rejects_unknown_values(self, kwargs):
        with pytest.raises(ValueError):
            CVOptions(**kwargs)

    def test_explicit_colours_beat_palette(self):
        opts = CVOptions(palette="ocean", colors={"primary": "#000000"})
        assert opts.resolved_colors() == {**PALETTES["ocean"], "primary": "#000000"}

    def test_no_colours_by_default(self):
        assert CVOptions().resolved_colors() == {}


class TestContactItems:
    def test_builds_links_for_each_kind(self):
        items = contact_items(
            {
                "email": "a@b.co",
                "phone": "+34 600 000 000",
                "website": "example.com/",
                "github": "octo",
                "linkedin": "https://www.linkedin.com/in/octo/",
            }
        )
        assert [(i["kind"], i["href"], i["value"]) for i in items] == [
            ("email", "mailto:a@b.co", "a@b.co"),
            ("phone", "tel:+34600000000", "+34 600 000 000"),
            ("website", "https://example.com/", "example.com"),
            ("linkedin", "https://www.linkedin.com/in/octo/", "linkedin.com/in/octo"),
            ("github", "https://github.com/octo", "github.com/octo"),
        ]

    def test_skips_empty_values(self):
        assert contact_items({"email": "", "phone": None, "website": "   "}) == []

    def test_extra_links_keep_label_and_order(self):
        items = contact_items({}, [("Blog", "https://blog.dev"), ("Talks", "talks.dev")])
        assert [(i["label"], i["href"]) for i in items] == [
            ("Blog", "https://blog.dev"),
            ("Talks", "https://talks.dev"),
        ]

    @pytest.mark.parametrize(
        "url", ["javascript:alert(1)", "data:text/html,x", "file:///etc/passwd"]
    )
    def test_extra_links_cannot_use_dangerous_schemes(self, url):
        (item,) = contact_items({}, [("x", url)])
        assert item["href"].startswith("https://")

    def test_website_cannot_use_dangerous_schemes(self):
        (item,) = contact_items({"website": "javascript:alert(1)"})
        assert item["href"].startswith("https://")


class TestBuildContext:
    def test_overrides_and_merges(self, sample_profile):
        opts = CVOptions(
            profile={"name": "New Name", "headline": "", "location": None},
            contact={"github": "octo", "email": "new@example.com"},
        )
        ctx = build_context(sample_profile, opts)
        assert ctx["name"] == "New Name"
        assert ctx["headline"] == sample_profile["headline"]  # empty override ignored
        assert ctx["contact_info"]["email"] == "new@example.com"
        assert ctx["contact_info"]["phone"] == sample_profile["contact_info"]["phone"]
        assert "github" in [i["kind"] for i in ctx["contact_items"]]

    def test_does_not_mutate_input(self, sample_profile):
        before = repr(sample_profile)
        build_context(sample_profile, CVOptions(hide_sections={"skills"}, contact={"github": "x"}))
        assert repr(sample_profile) == before

    def test_linkedin_contact_defaults_to_profile_url(self):
        ctx = build_context({"linkedin_url": "https://linkedin.com/in/me"}, CVOptions())
        assert ctx["contact_info"]["linkedin"] == "https://linkedin.com/in/me"

    def test_hides_sections_photo_and_qr(self, sample_profile):
        data = {**sample_profile, "profile_image_data": "data:x", "qr_code": "data:y"}
        opts = CVOptions(hide_sections={"skills", "about"}, show_photo=False, qr_code=False)
        ctx = build_context(data, opts)
        assert ctx["skills"] is None and ctx["about"] is None
        assert ctx["profile_image_data"] is None and ctx["qr_code"] is None
        assert ctx["experience"]

    def test_normalises_certification_aliases(self):
        data = {
            "certifications": [{"name": "X", "issuing_organization": "Org", "issue_date": "2020"}]
        }
        (cert,) = build_context(data, CVOptions())["certifications"]
        assert (cert["issuer"], cert["date"]) == ("Org", "2020")


class TestCss:
    def test_override_css_sets_page_size_and_known_colours(self):
        css = override_css(
            CVOptions(page_size="Letter", colors={"primary": "#123456", "bogus": "#fff"})
        )
        assert "@page { size: Letter; }" in css
        assert "--primary-color: #123456;" in css
        assert "bogus" not in css

    def test_theme_css_hoists_imports_and_appends_overrides_last(self):
        css = TemplateManager().theme_css("minimal", CVOptions(colors={"accent": "#abcdef"}))
        assert css.startswith("@import url('https://fonts.googleapis.com")
        assert css.count("@import") == 1
        assert css.rstrip().endswith("--accent-color: #abcdef; }")


class TestRender:
    def test_unknown_theme_raises(self, sample_profile):
        with pytest.raises(ValueError, match="Invalid theme"):
            TemplateManager().render_template("nope", sample_profile)

    @pytest.mark.parametrize("theme", sorted(ALL_THEMES))
    def test_every_theme_renders_core_content(self, theme, sample_profile):
        html = TemplateManager().render_template(theme, sample_profile)
        assert html.lstrip().startswith(("<!DOCTYPE html>", "<!doctype html>"))
        assert '<link rel="stylesheet"' not in html  # CSS is inlined
        for text in (
            "Avery Quinn",
            "Staff Software Engineer",
            "Northwind Labs",
            "mailto:avery.quinn@example.com",
        ):
            assert text in html, f"{theme}: missing {text}"

    @pytest.mark.parametrize("theme", sorted(ALL_THEMES))
    def test_user_data_is_html_escaped(self, theme):
        html = TemplateManager().render_template(theme, {"name": "<script>alert(1)</script>"})
        assert "<script>alert(1)</script>" not in html
        assert "&lt;script&gt;" in html

    @pytest.mark.parametrize("theme", sorted(ALL_THEMES))
    def test_labels_replace_every_word_a_theme_prints(self, theme):
        labels = {key: f"§{i}" for i, key in enumerate(LABEL_KEYS)}
        profile = dict(EVERY_SECTION, labels=labels, lang="es")

        html = TemplateManager().render_template(theme, profile)

        assert '<html lang="es">' in html
        english = re.compile(
            r"About|Summary|Profile|Experience|Education|Skills|Expertise|Competencies"
            r"|Stack|Projects|Languages|Certifications|Volunteer|Engagement|Publications"
            r"|Honors|Courses|Contact|Scan|View|Connect|Grade|Activities|Verification"
            r"|Email|Phone|Website|ID|CV"
        )
        leftovers = [t for t in printed_text(html) if english.search(t)]
        assert not leftovers, f"{theme} prints English: {leftovers}"

    @pytest.mark.parametrize("theme", sorted(ALL_THEMES))
    def test_missing_values_print_nothing(self, theme):
        html = TemplateManager().render_template(theme, EVERY_SECTION)

        for text in printed_text(html):
            assert "None" not in text, f"{theme}: {text!r}"
            assert not text.startswith("•") and not text.endswith("•"), f"{theme}: {text!r}"
            assert "{'" not in text, f"{theme}: {text!r}"

    def test_unknown_labels_are_an_error(self):
        with pytest.raises(ValueError, match="Unknown label"):
            build_context({"labels": {"experiense": "Experiencia"}}, CVOptions())

    def test_icon_colour_follows_primary_override(self, sample_profile):
        tm = TemplateManager()
        default = tm.render_template("midnight", sample_profile)
        assert 'style="color: #22d3ee"' in default
        custom = tm.render_template(
            "midnight", sample_profile, options=CVOptions(colors={"primary": "#ff0066"})
        )
        assert 'style="color: #ff0066"' in custom

    def test_photo_shape_and_theme_body_classes(self, sample_profile):
        html = TemplateManager().render_template(
            "aurora", sample_profile, options=CVOptions(photo_shape="square")
        )
        assert 'class="theme-aurora photo-square"' in html

    def test_custom_colors_argument_is_merged(self, sample_profile):
        html = TemplateManager().render_template(
            "minimal", sample_profile, custom_colors={"primary": "#010203"}
        )
        assert "--primary-color: #010203;" in html


class TestProfessionalContent:
    """Scraped LinkedIn text is tidied into CV conventions."""

    def test_linkedin_flair_is_removed(self):
        ctx = build_context(
            {
                "headline": "✨ CTO",
                "about": "Builds 🔥 things.",
                "experience": [
                    {"company": "Acme · Full-time", "employment_type": "Full-time"},
                    {"company": "Globex · Contract", "employment_type": "Contract"},
                ],
                "education": [{"institution": "Uni", "duration": "2022 – 2022"}],
                "skills": [{"name": "Rust (Programming Language)"}, {"name": "Go"}],
            },
            CVOptions(),
        )
        assert (ctx["headline"], ctx["about"]) == ("CTO", "Builds things.")
        assert [(j["company"], j["employment_type"]) for j in ctx["experience"]] == [
            ("Acme", None),
            ("Globex · Contract", "Contract"),
        ]
        assert ctx["education"][0]["duration"] == "2022"
        assert [s["name"] for s in ctx["skills"]] == ["Rust", "Go"]

    def test_lists_are_tightened_but_paragraphs_kept(self):
        ctx = build_context(
            {"experience": [{"description": "Intro.\n\n1. One ·\n\n2. Two.\n\nOutro."}]},
            CVOptions(),
        )
        assert ctx["experience"][0]["description"] == "Intro.\n1. One\n2. Two.\n\nOutro."

    @pytest.mark.parametrize("theme", sorted(ALL_THEMES))
    def test_no_vanity_metrics_or_emoji_icons(self, theme, sample_profile):
        profile = dict(sample_profile, stats={"connections": "500+", "followers": "9,999"})
        html = TemplateManager().render_template(theme, profile)
        for text in ("500+", "9,999", "connections", "followers", "Generated with"):
            assert text not in html, f"{theme}: {text!r} should not be on a CV"
        for emoji in ("💼", "🎓", "🏫", "🌐", "📍", "👍", "🏆"):
            assert emoji not in html, f"{theme}: emoji icon {emoji}"
