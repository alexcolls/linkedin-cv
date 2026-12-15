# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.2.1] - 2026-12-15

### Added
- `linkedin-cv --version` prints `linkedin-cv <version>`, so tools that run the
  command, such as linkedin-spider, can check which release is installed.

### Fixed
- A PDF that can't be rendered or written, e.g. on a full disk, reports the real
  cause with the theme and output path, instead of a `TypeError`.

## [1.2.0] - 2026-12-15

### Added
- CVs in any language: `labels` in the profile JSON replace every word a theme prints
  (section titles, contact labels, words inside entries, the QR code caption and the
  document title), and `lang` sets `<html lang>`. Themes keep their own English
  wording for the labels left out, so English CVs don't change; an unknown key is an
  error. See "CV in another language" in the README.
- Custom themes get `label(key, default)` and `lang` in the template context.

### Changed
- A QR code image's alt text is its caption.

### Fixed
- A value missing from the profile prints as nothing instead of "None", in the themes
  and in custom templates: modern and creative showed a certification without an
  issuer that way.
- Executive no longer leaves a dangling bullet when a volunteering organisation or a
  certification issuer is missing, and classic prints courses given as
  `{"name": ...}` by name instead of as raw data.

## [1.1.1] - 2026-12-14

### Fixed
- Python 3.11.5 or newer is required, so every install gets soupsieve 4.1.5:
  the releases that fix its advisories need 3.11.5, and Python 3.11.0 to 3.11.4
  still resolved to the vulnerable soupsieve 2.10.

## [1.1.0] - 2026-12-14

### Changed
- Python 3.11 and Pillow 13 or newer are required. Python 3.10 reached end of life in
  October 2026, and the security fixes in Pillow 13 and filelock 4.3 no longer support
  it, so every install now gets the patched versions.
- The author's example CVs show the name "Alex Colls" and the corrected profile text.

### Fixed
- `install.sh` notices failed installs: missing packages and a failed `uv sync`.
- The `run.sh` menu runs the test suite again.

## [1.0.5] - 2026-12-14

### Added
- `--github-projects` (`CVOptions(github_projects=True)`): the projects listed in the
  GitHub profile README's tables, grouped by the heading above each table, one line
  per project. A project already on LinkedIn, or listed twice, appears once.

### Fixed
- Scraping finds the saved session again, and `.env` and the CLI banner load again:
  since the package moved to `src/linkedin_cv` they were looked up one folder too deep.
  `.session/` and `.env` are read from the working directory, like `./output`.
- The cookie extraction script saves the session owner-only (0600).
- The GitHub profile README is fetched from raw.githubusercontent.com first, so
  `--github-stack` keeps working past the GitHub API's 60 requests an hour.

### Changed
- The author's example CVs are rebuilt from the updated LinkedIn profile.

## [1.0.4] - 2026-12-14

### Added
- Nine themes (aurora, classic, creative, elegant, executive, midnight, minimal, modern,
  terminal) discovered from `theme.json`, sharing base CSS, layout and macros.
- CV options: `--photo`, `--no-photo`, `--photo-shape`; contact details (`--email`,
  `--phone`, `--website`, `--github`, `--linkedin`, `--link`); profile overrides
  (`--name`, `--headline`, `--location`, `--summary`); `--palette` and colour overrides;
  `--hide` sections; `--page-size`; `--from-json` to build without scraping.
- Company and school logos, scraped from the profile and embedded in every theme.
- A GitHub QR code next to the LinkedIn one when `--github` is given.
- `--github-stack` (`CVOptions(github_stack=True)`): a Tech Stack section read from the
  badges in the GitHub profile README, one line per group; `tech_stack` in profile JSON.
- Library API: `from linkedin_cv import build_cv, CVOptions, discover_themes`, with
  `build_cv(..., output_file=...)` to write to an exact path.
- Parser for LinkedIn's server-driven profile markup (2025 onwards).
- The author's CV in every theme, with and without photo, under `examples/`.
- Unit, integration and e2e test tiers, and a GitHub Actions workflow.

### Changed
- **Breaking:** the package is `linkedin_cv` instead of `src`; the `linkedin-cv` command
  is unchanged.
- **Breaking:** Python 3.10 or newer is required.
- **Breaking:** `--json-file` and the standalone HTML exporter are removed; use
  `--format html`.
- uv replaces Poetry for development, locking and building.
- Output files are named `<username>_<theme>_<timestamp>`.
- CVs leave out LinkedIn noise: connection and endorsement counts, emoji, "Full-time",
  "(Programming Language)" and the generator footer; every theme shows up to 30 skills.
- The Docker image runs Python 3.12 as a non-root user.

### Fixed
- Experience and skills lists are loaded in full: entries revealed by "Show more" render
  only once scrolled into view, so the scraper stopped at 10 roles and 20 skills.
- The scraper fails fast with a login hint on LinkedIn's authwall, no longer hangs trying
  Chrome's own profile, and saves the session file as owner-only (0600).
- Rate limiters with an empty window are cleaned up; logging configuration applies;
  `--parse-html` stores the profile's username; scraper debug HTML is git-ignored.
- Importing the package no longer configures the root logger of the host application.

## [0.7.0] - 2025-11-08

### Added
- 📊 **Structured Logging** - Enhanced observability with correlation tracking
  * `structured_logger` module with structlog integration
  * Correlation ID tracking for request tracing across workflows
  * Thread-safe context variables for correlation IDs
  * Decorators for function timing and error logging
  * JSON output support for production environments
  * Integrated into CLI with automatic correlation contexts
  * 22 comprehensive tests, 100% coverage
- 🔄 **Async Image Processing** - Non-blocking I/O for better performance
  * Converted ImageProcessor to use aiohttp instead of requests
  * Async process() and validate_url() methods
  * Batch processor updated to await async operations
  * 14 comprehensive tests, 100% coverage
  * Supports cache, resizing, format conversion, error handling
- ✅ **Massively Expanded Test Coverage** - From 41% to 51% overall
  * Batch processor tests: 19 tests, 93% coverage
  * HTML exporter tests: 21 tests, 100% coverage
  * Async image processor tests: 14 tests, 100% coverage
  * Structured logger tests: 22 tests, 100% coverage
  * Total: 261 tests passing (up from 185)

### Changed
- 🔧 **Dependencies** - Added aiohttp for async HTTP operations
  * aiohttp v3.13.2 for non-blocking image downloads
  * structlog v25.5.0 for structured logging
- 📝 **Logging** - Structured logging throughout CLI and workflows
  * Rich contextual information in logs (profile_url, duration_ms, etc.)
  * Correlation IDs automatically added to all log events
  * Better error tracking and debugging capabilities

### Improved
- ⚡ **Performance** - Async I/O for image processing
  * Non-blocking image downloads improve batch processing speed
  * Better resource utilization with async/await patterns
- 🔍 **Observability** - Structured logging for production debugging
  * Easy to search and filter logs by correlation ID
  * Rich context in every log event
  * JSON output compatible with log aggregation tools
- 🧪 **Code Quality** - Significantly improved test coverage
  * Critical paths now well-tested
  * Higher confidence in production deployments
  * Better error scenario coverage

### Technical Details
- **Structured Logger**: 222 lines, 100% test coverage
- **Async Image Processor**: 50 lines (refactored), 100% test coverage
- **Batch Processor Tests**: 528 lines, 93% module coverage
- **HTML Exporter Tests**: 378 lines, 100% module coverage  
- **Total New Tests**: 76 new tests (261 total, up from 185)
- **Overall Coverage**: 51% (up from 41%)
- **Key Modules Coverage**:
  * Batch processor: 94%
  * Config: 95%
  * HTML exporter: 100%
  * Image processor: 100%
  * Structured logger: 100%
  * Template manager: 96%
  * Security validator: 85%
  * Rate limiter: 97%

## [0.6.0+] - 2025-11-05

### Added
- 🔒 **Security Hardening** - Comprehensive input validation and protection (Phase 11)
  * `SecurityValidator` class with validation for URLs, filenames, paths, colors, usernames
  * Protection against path traversal, null byte injection, command injection
  * URL validation with protocol and domain enforcement
  * Reserved filename detection (Windows reserved names)
  * Dangerous directory access blocking (/etc, /root, /sys, /proc, /dev)
  * Rate limiting with multiple strategies:
    - Token bucket algorithm (RateLimiter)
    - Sliding window for accurate tracking (SlidingWindowRateLimiter)
    - Multi-key rate limiter for per-user/per-IP tracking
    - Thread-safe implementations with proper locking
  * Integrated into CLI and batch processor for early validation
  * 53 security tests (25 validator + 28 rate limiter), all passing
  * Security documentation: `docs/SECURITY_HARDENING.md` (373 lines)
  * OWASP compliance: CWE-22, CWE-78, CWE-79, CWE-434
- ⚡ **Performance Optimization** - Caching and profiling infrastructure (Phase 10)
  * `SimpleCache` class with file-based caching and TTL support
  * `ImageCache` specialized for profile images (24h TTL)
  * Cache statistics, cleanup, and size calculation
  * Decorator for function result caching
  * Integrated caching into ImageProcessor:
    - Automatic caching of downloaded/processed images
    - Cache key based on URL + processing parameters  
    - Eliminates redundant downloads and processing
  * Performance profiling script (`scripts/profile_performance.py`):
    - Profiles all CV generation phases with cProfile
    - Visual progress bars and performance summaries
    - Detailed function-level statistics
    - Save profiling data for analysis
  * 7 performance benchmark tests, all passing
  * Cache operations: <1s for 100 writes, <0.5s for 100 reads
- 📊 **HTML Export** - Standalone HTML CV generation (Phase 5 partial)
  * `HTMLExporter` class for creating standalone HTML files
  * Support for all 4 themes with embedded or external CSS
  * QR code integration in HTML exports
  * `--format {pdf|html}` CLI flag
- 🔄 **Batch Processing** - Process multiple LinkedIn profiles efficiently (Phase 6)
  * `BatchProcessor` class with asyncio parallel processing
  * CSV input support (format: url,name)
  * `--batch-file` CLI flag for batch mode
  * `--max-concurrent` to control parallelism (default: 3)
  * `--create-sample-csv` to generate example CSV
  * Progress bar with real-time status updates
  * Summary table with success rate and timing
  * Per-profile error handling (failures don't stop batch)
- ✅ **Expanded Test Coverage** - From 108 to 185 tests (Phase 12 partial)
  * QR code integration tests (17 tests)
  * Security validator tests (25 tests)
  * Rate limiter tests (28 tests)
  * Performance benchmark tests (7 tests)
  * Overall coverage: 41% (up from 37%)
  * Security modules: 85-97% coverage

### Changed
- 🔧 **CLI Enhanced** - New flags and security validation
  * `--format` for output format selection (pdf/html)
  * `--batch-file` for CSV batch processing
  * `--max-concurrent` for parallel processing control
  * `--create-sample-csv` for batch template generation
  * Early input validation for all user inputs
  * Clear security error messages
- 🏗️ **Project Structure** - New modules and organization
  * `src/security/` - validator and rate_limiter modules
  * `src/batch/` - processor module
  * `src/exporters/` - html_exporter module
  * `src/utils/cache.py` - caching utilities
  * `scripts/profile_performance.py` - profiling tool
  * `docs/SECURITY_HARDENING.md` - security documentation

### Improved  
- 🔒 **Security Posture** - Production-ready input validation
  * All user inputs validated before processing
  * Protection against common vulnerabilities
  * Rate limiting prevents abuse
  * Thread-safe implementations
- ⚡ **Performance** - Caching eliminates redundant work
  * Image caching for repeated requests
  * Configurable TTL (1h default, 24h for images)
  * Automatic cache expiry and cleanup
  * Profiling tools to identify bottlenecks
- 🎯 **User Experience** - More output options and batch mode
  * HTML export for web publishing
  * Batch processing for multiple profiles
  * Better progress indicators
  * Comprehensive error messages

### Technical Details
- **Security Validator**: 505 lines, 85% test coverage
- **Rate Limiters**: 284 lines, 97% test coverage
- **Cache System**: 327 lines, 65% test coverage
- **Batch Processor**: 339 lines with asyncio
- **HTML Exporter**: 231 lines
- **Performance Tests**: 196 lines, 7 test cases
- **Security Tests**: 277 lines (validator) + 351 lines (rate limiter)
- **Total New Tests**: 185 tests (up from 108)
- **Overall Coverage**: 41% (security modules 85-97%)

## [0.6.0] - 2025-11-05

### Added
- 🎨 **Beautiful PDF Template System** - Major redesign with 4 professional themes
  * **Modern Professional**: Two-column layout with gradient header, Inter/Poppins fonts, timeline visualization, progress bars for skills
  * **Creative Bold**: Asymmetric three-column design, vibrant purple/pink/green colors, Montserrat/Raleway fonts, organic shape borders
  * **Executive Elegant**: Traditional single-column layout, Playfair Display/Source Serif Pro serif fonts, navy/burgundy/gold colors, refined spacing
  * **Classic**: Original LinkedIn-inspired design (preserved for backwards compatibility)
- 🎨 **Template Manager Architecture** - Centralized template system with theme selection and customization
  * `TemplateManager` class for rendering templates with color schemes
  * `ColorScheme` dataclass for customizable color palettes
  * Theme validation and error handling
- 🎨 **CLI Theme Options** - New command-line flags for template customization
  * `--theme {modern|creative|executive|classic}` - Select CV template theme (default: modern)
  * `--list-themes` - Display all available themes with descriptions
  * `--color-primary #HEX` - Override primary color
  * `--color-accent #HEX` - Override accent color
- 🔲 **QR Code Integration** - QR codes in CV footers linking to LinkedIn profiles
  * Integrated into all 4 CV templates (Modern, Creative, Executive, Classic)
  * `--add-qr-code/--no-qr-code` CLI flag (enabled by default)
  * Automatic generation from LinkedIn profile URL
  * Theme-specific styling matching each template design
  * High error correction for reliability, optimized size (70-80px)
  * `QRGenerator` utility class with customizable styling
  * Support for optional logo overlay and custom colors
  * Base64 data URI output for seamless PDF embedding
- 🐳 **Production Docker Configuration** - Optimized containerization for deployment
  * Improved multi-stage Dockerfile with reduced image size
  * Comprehensive docker-compose.yml with health checks
  * Resource limits (CPU/memory) and security options
  * Volume mounts for output, sessions, and configuration
  * `.env.production.sample` with all configuration options
  * Health checks validating application dependencies
  * Non-root user execution for security
  * Redis service configuration (commented, for future caching)
- 📚 **Comprehensive Documentation** - 1,127 lines of production guides
  * `docs/TEMPLATES.md` - Complete guide to all 4 CV templates
    - Theme features, typography, colors, and best practices
    - Template comparison table and selection guide
    - Color customization and QR code integration
    - Troubleshooting and custom template development
  * `docs/DEPLOYMENT.md` - Production deployment guide
    - Docker, Docker Compose, and bare metal installation
    - Security considerations and best practices
    - Monitoring, logging, and troubleshooting
    - Backup/recovery and scaling strategies
    - CI/CD integration examples
- ✅ **Comprehensive Test Suite** - 20 new tests for template system
  * Tests for all 4 themes and color schemes
  * Template rendering with various profile data
  * Integration tests for full profiles
  * 96% coverage for template manager module
  * Total: 108 tests passing (up from 88)
- 📊 **Development Tracker** - DEVELOPMENT_STATUS.md documenting progress and roadmap

### Changed
- 🏗️ **Template Directory Structure** - Reorganized into theme-based subdirectories
  * `src/pdf/templates/modern/` - Modern Professional theme
  * `src/pdf/templates/creative/` - Creative Bold theme
  * `src/pdf/templates/executive/` - Executive Elegant theme
  * `src/pdf/templates/classic/` - Classic theme (original)
- 🔧 **PDF Generator Enhanced** - Updated to use TemplateManager
  * Support for theme parameter in constructor
  * Custom color scheme support
  * Improved error messages with context
  * Theme validation before rendering
- 📝 **CLI Workflow Updated** - Theme selection integrated throughout
  * Progress messages show selected theme
  * Theme validation and helpful error messages
  * Color customization passed through entire workflow
- ⬆️ **Dependencies Added** - New libraries for enhanced features
  * `qrcode` v8.2 - QR code generation
- 📈 **Test Coverage** - Improved from 37% to 38% overall
  * Template manager: 96% coverage
  * Config module: 95% coverage
  * Encryption module: 86% coverage

### Improved
- 🎨 **Visual Design** - Professional, modern, and elegant CV templates
  * Modern gradient headers and timeline visualizations
  * Creative asymmetric layouts with vibrant colors
  * Executive traditional design with refined typography
  * All templates print-optimized for A4 paper
- 🚀 **User Experience** - Easy theme selection and customization
  * Interactive theme list command
  * Simple color overrides via CLI
  * Clear progress indicators during generation
- 📚 **Code Quality** - Well-tested and documented template system
  * Comprehensive test coverage for new features
  * Type hints throughout template manager
  * Clear separation of concerns

### Technical Details
- **Modern Template**: 634 lines CSS, two-column with sidebar, gradient/shadow effects
- **Creative Template**: 534 lines CSS, three-column asymmetric, bold typography
- **Executive Template**: 400 lines CSS, single-column centered, serif fonts
- **Template Manager**: 241 lines, 80 statements, 96% test coverage
- **QR Generator**: 124 lines with PIL/qrcode integration
- **New Tests**: 267 lines, 20 test cases, all passing

## [0.4.2] - 2025-10-14

### Added
- 📦 **System/Development Installation Scripts** - Professional install.sh and uninstall.sh
  * Interactive installation with 3 modes: System, Development, or Both
  * System installation: Global `linkedin-cv` command in ~/.local/bin
  * Development installation: Local Poetry environment with ./run.sh
  * Automatic dependency detection (Python 3.9+, Poetry)
  * System dependencies installation (WeasyPrint, Playwright libraries)
  * Playwright browser installation (Chromium with deps)
  * Installation markers for tracking installed modes
- 🗑️ **Clean Uninstallation** - Comprehensive uninstall.sh script
  * Removes system and/or development installations
  * Optional cleanup of .env, output/, and data/ directories
  * Force mode with --force flag
  * Safe defaults with user confirmations
  * Poetry virtual environment cleanup
- 🎨 **Beautiful Terminal Output** - Colorful installation progress
  * Progress indicators with emojis
  * Clear status messages
  * Success/warning/error visual feedback
  * Installation summary at completion

### Changed
- 📚 **README Enhanced** - Added installation section with both automated and manual options
- 📁 **Project Structure** - Added install.sh and uninstall.sh to root directory
- 🔧 **Installation Process** - Now offers both global and local installation modes

### Improved
- 🚀 **User Experience** - One-command installation for easy setup
- 🧹 **Cleanup Process** - Safe uninstallation with data preservation options
- 📖 **Documentation** - Clear installation and usage instructions

## [0.5.2] - 2025-10-12

### Added
- 🤝 **User Consent for Session Storage** - First-time login now asks: "Save session? [Y/n]"
  * Clear explanation of what's stored and duration
  * Users can opt out of session persistence
  * Better transparency and user control
- 📁 **Project-Local Session Storage** - Sessions stored in `.session/` directory
  * Moved from `~/.linkedin_session.json` to `.session/linkedin_session.json`
  * Cleaner, more predictable location
  * Auto-created on first use

### Fixed
- 🐛 **Session Persistence Bug** - Sessions now save correctly after login!
  * Problem: Session not being saved → asked to login every time
  * Solution: Proper session save/load flow implemented
  * Sessions now persist for full 30 days as intended
- 🎨 **Clean Index.html** - Removed LinkedIn header and right sidebar
  * No navigation bar clutter
  * No language selector or settings panel
  * Full-width main content for better readability
  * Professional, focused profile view

### Changed
- 📂 **Session File Location** - `.session/linkedin_session.json` (project-local)
- 🔒 **Security** - Added `.session/` to `.gitignore`
- 📚 **Documentation** - Updated all session path references

### Improved
- ✅ Session persistence now works reliably
- 🎯 Better user experience with consent prompt
- 🧹 Cleaner HTML output without LinkedIn UI elements

## [0.5.1] - 2025-10-12

### Added
- 🔐 **Auto-Login on First Run** - No more pre-authentication needed!
  * Automatically detects missing/invalid LinkedIn authentication
  * Opens browser for login only when needed
  * Works with all main workflow options (1, 2, 3)
- ✅ **Smart Authentication Check** - Validates `li_at` cookie presence
- 🎯 **Seamless User Experience** - Just run, log in when prompted, done!

### Changed
- 📋 **Menu Updated** - Options 1-3 now show "(auto-login if needed)" hint
- 📚 **Documentation** - Updated README and run.sh help with auto-login info
- 🔐 **Authentication Section** - Changed from required to "Optional" in menu
- ℹ️ **Quick Start Guide** - Simplified from 3 steps to 2 steps

### Improved
- 🚀 **Developer Experience** - No need to remember to login first
- 📖 **User Guidance** - Clear messages when authentication is needed
- 🎨 **Menu Clarity** - Better indication of which options auto-authenticate

## [0.5.0] - 2025-10-12

### Added
- 🌐 **Multi-Page Scraping** - New `scrape_all_sections()` method extracts data from dedicated LinkedIn detail pages
- 📁 **Complete HTML Extraction** - Scrapes 10+ detail pages: experience, education, skills, certifications, projects, languages, volunteer, honors, publications
- 🛠️ **Three Workflow Options**:
  * Option 1: Generate CV PDF (all-in-one, recommended)
  * Option 2: Extract JSON data (with automatic HTML cleanup)
  * Option 3: Extract HTML from profile (advanced debugging)
- 🧹 **Automatic Cleanup** - Option 2 removes HTML files after JSON extraction
- 💾 **HTML Debug Files** - Each section saved as `last_scraped_<section>.html` for debugging
- 📊 **Metadata Tracking** - Timestamps and URLs tracked in metadata.json
- 📝 **Enhanced Parsers** - New methods: `parse_experience_detail()`, `parse_education_detail()`, `parse_skills_detail()`
- 📚 **Comprehensive Documentation**:
  * WORKFLOW.md - Detailed workflow options guide
  * OUTPUT_STRUCTURE.md - File organization reference
  * TROUBLESHOOTING_EMPTY_DATA.md - Debugging guide
  * All docs linked from README

### Changed
- 🔄 **Menu Reordered** - Simplified: 1) Generate PDF, 2) Extract JSON, 3) Extract HTML
- 📝 **PDF Naming** - Changed from `cv_timestamp.pdf` to `username_timestamp.pdf`
- 📂 **File Structure** - HTML files now in `output/<username>/html/` subdirectory
- 🔢 **Menu References** - Updated all option numbers (Login=4, Cookies=5, etc.)
- 📚 **Documentation** - README now includes quick links to all documentation
- 🏇 **Workflow Description** - Removed "(in order)" text, clarified each option's purpose

### Fixed
- ✅ **Experience Extraction** - Fixed to process only main UL, not nested ones (37 → 5 correct items)
- ✅ **About Section** - Fixed extraction using anchor div parent lookup
- ✅ **Grouped Experience** - Properly handles nested roles under company entries

## [0.4.1] - 2025-10-12

### Added
- 🎨 **ASCII Banner** - Beautiful ASCII art banner from src/assets/banner.txt displayed in main menu
- 📁 **User-Specific Output** - Output files now organized in `output/<linkedin-username>/` directories
- 🛠️ **Debug Utilities** - Moved debug scripts to `src/utils/debug/` for better organization

### Changed
- 🗂️ **Project Reorganization** - Cleaner structure with all Python files properly placed
- 📝 **Output Structure** - JSON saved as `profile_data.json`, PDFs as `cv_<timestamp>.pdf` per user
- 🚀 **Menu Enhanced** - Improved visual presentation with ASCII banner
- 📋 **Scripts Consolidated** - Removed test.sh, keeping only essential scripts

### Fixed
- 🐛 **Banner Display** - Now reads from external file instead of inline ASCII
- 🔧 **File Organization** - All utility scripts properly categorized

### Removed
- 🧪 **Test Files** - Temporarily removed tests directory for complete rewrite later
- 📊 **Test Coverage** - Removed coverage-related files (.coverage, .pytest_cache)

## [0.4.0] - 2025-10-09

### Added
- 🔐 **LinkedIn Authentication System** - Interactive login with persistent session cookies
- 🍪 **Cookie Extraction Script** - Extract cookies from running Chrome browser (`src/utils/extract_cookies.py`)
- 📊 **JSON-LD Parser** - Parse LinkedIn's structured data for public profiles
- ✨ **Username Normalization** - Accept just username instead of full URL (e.g., "alex-colls-outumuro")
- 🌐 **Chrome Profile Integration** - Attempt to use existing Chrome session automatically
- 📚 **Authentication Guide** - Comprehensive documentation in `docs/AUTHENTICATION_GUIDE.md`
- 🔐 **Login Command** - New `--login` flag for interactive authentication
- 💻 **Interactive Menu Enhanced** - Added "Login to LinkedIn" option in run.sh
- 🧪 **JSON-LD Tests** - Comprehensive test suite for structured data parsing
- 🎯 **Auth Wall Detection** - Smart detection of LinkedIn authentication requirements

### Changed
- ⬆️ **Test Coverage** - Improved from 21% to 40% (almost doubled!)
- 🔧 **CLI Enhanced** - Now prompts for profile URL if not provided
- 📝 **README Updated** - Added authentication instructions and workflow
- 🎨 **Menu Simplified** - Removed HTML file options from interactive menu
- ⚡ **Parser Improved** - Falls back to HTML scraping if JSON-LD not available

### Fixed
- 🐛 **Content Masking** - Solved asterisk (`*****`) issue with proper authentication
- 🔒 **Auth Wall** - Proper session management for authenticated scraping
- ✅ **All Tests** - Fixed failing e2e and CLI tests
- 🌐 **Chrome Integration** - Handle locked profile directory gracefully

## [0.3.0] - 2025-10-04

### Added
- 📜 **--html-file option** - Generate PDFs from manually saved LinkedIn HTML files
- 📖 **HTML_EXPORT_GUIDE.md** - Comprehensive guide for exporting LinkedIn profile HTML
- ⚠️ **LinkedIn authentication warning** - Documentation about authentication wall issues

### Changed
- ⬆️ **WeasyPrint updated** - Upgraded from v60.0 to v62.x to fix pydyf compatibility
- 📄 **CLI improved** - PROFILE_URL argument now optional when using --html-file
- 📝 **Documentation enhanced** - README updated with HTML file workflow

### Fixed
- 🐛 **WeasyPrint PDF generation** - Fixed `PDF.__init__()` compatibility issue with pydyf
- 🔒 **Authentication wall handling** - Added workaround for LinkedIn login requirements

## [0.2.0] - 2025-10-04

### Added
- 🚀 **install.sh** - One-command installation script with system detection
- 🚀 **run.sh** - Quick run script with automatic dependency checking
- 🧪 **test.sh** - Comprehensive test runner with coverage and code quality checks
- 🐳 **Dockerfile** - Production-ready containerization with multi-stage build
- ✅ **Complete E2E test suite** - End-to-end workflow testing
- ✅ **CLI integration tests** - Full CLI command testing
- ✅ **Enhanced unit tests** - Comprehensive test coverage for all components
- 📦 **.dockerignore** - Optimized Docker build context

### Improved
- 🧪 Test coverage increased significantly
- 📝 Better developer experience with helper scripts
- 🐳 Easy deployment with Docker support
- 🔧 Automated setup and testing workflows

## [0.1.0] - 2025-10-04

### Added
- 🎉 Initial release of LinkedIn CV Generator
- 🔍 LinkedIn profile scraping with Playwright browser automation
- 📄 PDF generation using WeasyPrint for high-quality output
- 📸 Profile picture downloading and embedding
- 🎨 Beautiful HTML/CSS templates with LinkedIn-inspired design
- 💻 Command-line interface with Click
- 📋 Support for all LinkedIn profile sections:
  - Profile header (name, headline, location, contact)
  - About/Summary
  - Experience (work history)
  - Education
  - Skills
  - Certifications
  - Languages
  - Volunteer Experience
  - Projects
  - Publications
  - Honors & Awards
  - Courses
- 🛠️ Customizable HTML/CSS templates
- ⚙️ Configurable CLI options (output directory, template, headless mode, debug)
- 🎯 Smart file naming with username and timestamp
- 🧪 Basic test suite with pytest
- 📖 Comprehensive documentation and README
- 🔒 Privacy-focused design (local processing only)
- 🎨 Rich terminal output with progress indicators
- ⚡ Async scraping for better performance
- 🔧 Development tools integration (Black, Flake8, MyPy, isort, pre-commit)

[Unreleased]: https://github.com/alexcolls/linkedin-cv/compare/v1.2.1...HEAD
[1.2.1]: https://github.com/alexcolls/linkedin-cv/releases/tag/v1.2.1
[1.2.0]: https://github.com/alexcolls/linkedin-cv/releases/tag/v1.2.0
[1.1.1]: https://github.com/alexcolls/linkedin-cv/releases/tag/v1.1.1
[1.1.0]: https://github.com/alexcolls/linkedin-cv/releases/tag/v1.1.0
[1.0.5]: https://github.com/alexcolls/linkedin-cv/releases/tag/v1.0.5
[1.0.4]: https://github.com/alexcolls/linkedin-cv/releases/tag/v1.0.4
[0.1.0]: https://github.com/alexcolls/linkedin-cv/releases/tag/v0.1.0
