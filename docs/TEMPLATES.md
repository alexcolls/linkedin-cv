# Themes

Nine themes ship with the generator. Each one renders the same data, supports
every option (photo, contact overrides, palettes, hidden sections, page size)
and produces both PDF and standalone HTML.

| Theme       | Look                                                                 | Best for                      |
| ----------- | -------------------------------------------------------------------- | ----------------------------- |
| `modern`    | Gradient header, sidebar with skill bars, experience timeline        | Default, most roles           |
| `minimal`   | Swiss typography, hairline rules, label column, one accent colour    | Designers, anyone who wants calm |
| `midnight`  | Dark mode, neon accents, photo sidebar                               | Screen sharing, portfolios    |
| `terminal`  | Monospace, terminal-window header, `❯ cat experience.log` headings   | Developers                    |
| `elegant`   | Serif headings, centred header, gold ornaments                       | Senior, legal, academic       |
| `aurora`    | Vibrant gradient hero, rounded cards, colourful chips                | Product, marketing, startups  |
| `creative`  | Bold uppercase header, card sidebars                                 | Creative roles                |
| `executive` | Traditional single column, serif, contact bar                        | Leadership                    |
| `classic`   | The original LinkedIn-like layout with company initials              | A familiar LinkedIn feel      |

Previews live in [`docs/themes/`](themes/). List everything from the CLI:

```bash
linkedin-cv --list-themes
```

## Customising any theme

```bash
linkedin-cv --from-json examples/sample_profile.json \
  --theme aurora \
  --palette ocean \                 # ocean, forest, sunset, royal, rose, graphite
  --color-accent '#f97316' \        # explicit colours beat the palette
  --photo me.jpg --photo-shape rounded \
  --email me@example.com --github octocat --link 'Blog=https://blog.dev' \
  --hide publications --hide courses \
  --page-size Letter --format html
```

Colours map to the CSS custom properties every theme uses: `--primary-color`,
`--secondary-color` and `--accent-color`.

## Writing a theme

A theme is a folder in `src/linkedin_cv/pdf/templates/`. Add one and it is picked up
automatically (CLI choices, `--list-themes`, the test suite):

```
src/linkedin_cv/pdf/templates/my-theme/
├── theme.json        {"description": "...", "icon_color": "#2563eb"}
├── cv_template.html  layout
└── style.css         look
```

The smallest useful template reuses the shared layout and section macros:

```jinja
{% extends "_partials/layout.html" %}
{% import "_partials/macros.html" as m with context %}
{% block body %}
<div class="page">
    <header>{{ m.photo() }}<h1 class="name">{{ name }}</h1>{{ m.contact_list() }}</header>
    {{ m.main_sections() }}   {# about, experience, education, projects, ... #}
    {{ m.side_sections() }}   {# skills, languages, certifications, courses #}
    {{ m.qr_block() }}
</div>
{% endblock %}
```

Every macro accepts a custom title, e.g. `m.experience_section("Work")`; a
profile's `labels` still take precedence over it. The
macros emit stable class names (`.section`, `.section-title`, `.entry`,
`.entry-title`, `.entry-sub`, `.entry-meta`, `.tags`, `.tag`, `.contact-item`,
`.profile-photo`) for the stylesheet to target. Entries with a logo get an
`img.entry-logo` before `.entry-main`.

`m.qr_block(caption)` renders one block per QR code; `%s` in the caption is
replaced by the profile name, e.g. `m.qr_block("$ open %s")` gives
`$ open LinkedIn` and `$ open GitHub`.

Template context, beyond the raw profile fields:

| Variable        | Meaning                                                         |
| --------------- | --------------------------------------------------------------- |
| `contact_items` | `[{kind, label, value, href}]`: email, phone, website, LinkedIn, GitHub, custom links; `label` is already translated |
| `label(key, default)` | The profile's label for `key` (see `LABEL_KEYS` in `template_manager.py`), else `default`: write `{{ label("experience", "Work History") }}` for every word the theme prints, so it can be translated |
| `lang`          | The page language from the profile; the shared layout puts it on `<html lang>` |
| `tech_stack`    | `[{category, skills}]` from the profile JSON or `--github-stack`; `m.tech_stack_section(title)` renders it |
| `github_projects` | `[{category, projects: [{name, url, description}]}]` from `--github-projects`; `m.github_projects_section(title)` renders it |
| `qr_codes`      | `[{label, url, image}]`: LinkedIn, plus GitHub when given; empty with `--no-qr-code` |
| `job.logo`, `edu.logo` | Company / school logo as a data URI, or `None` (show initials instead) |
| `photo_shape`   | `circle` / `rounded` / `square`, or `None` for the theme default |
| `icon_color`    | Colour for inline SVG icons (see below)                        |
| `theme_css`     | Shared + theme + override CSS, inlined by the layout            |

### WeasyPrint rules of thumb

PDFs are rendered by WeasyPrint, which paginates differently from a browser.
These rules keep themes from breaking across pages:

- **Columns: use floats, not flex or grid.** Flex and grid containers are not
  split across pages, so a two-column layout pushes whole columns to the next
  page. `float: left` for the sidebar and `margin-left` for the main column
  paginates correctly.
- **Never `break-inside: avoid` on a whole section**, only on entries. A long
  Experience section cannot fit on one page and would be moved wholesale.
- **No `flex-wrap` rows or `flex-direction: column` stacks** inside entries:
  WeasyPrint mis-sizes them near page breaks. Use `display: inline-block` chips
  and plain block flow.
- **SVG icons ignore inherited `color`.** The icon macro sets the colour inline
  from `icon_color` (from `theme.json`, or the user's primary colour).
- **Dark themes:** set the background on `@page` so margins are painted too.
- Use `@media screen` for browser-only chrome (page shadow, backdrop).

Preview while you work:

```bash
linkedin-cv --from-json examples/sample_profile.json --photo examples/avatar.jpg --theme my-theme
```

The integration suite renders every discovered theme and fails if a theme loses
content or spreads the sample profile over too many pages.
