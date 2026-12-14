"""LinkedIn's 2025+ server-driven UI: generated class names, so structure-only parsing."""

from bs4 import BeautifulSoup

from linkedin_cv.scraper import sdui
from linkedin_cv.scraper.parser import ProfileParser

ME = "https://www.linkedin.com/in/jdoe/"
LOGO = "https://media.licdn.com/dms/image/v2/{}/company-logo_100_100/0/1"
PHOTO = "https://media.licdn.com/dms/image/v2/ABC123/profile-displayphoto-{}/0/1?e=1&amp;t=x"

PROFILE = f"""<html><body><main class="x1 x2">
<section componentkey="com.linkedin.sdui.profile.card.refXYZ">
  <img alt="Cover photo" src="https://media.licdn.com/dms/image/v2/COVER/profile-displaybackgroundimage/0/1">
  <img alt="" src="{PHOTO.format("scale_100_100")}">
  <h2>Jo Doe</h2>
  <p>CTO @ Acme</p><p>Acme + 1 more</p><p>Lisbon, Portugal</p><p>·</p><p>Contact info</p>
  <p>500+ connections</p>
</section>
<script>{{"url":"{PHOTO.format("crop_800_800")}"}}</script>
<section><h2>About</h2>
  <span data-testid="expandable-text-box">Builder.<br>Climber.<button data-testid="expandable-text-button">…more</button></span>
</section>
</main></body></html>"""

EXPERIENCE = f"""<html><body><main>
<div componentkey="entity-collection-item-1">
  <a href="https://www.linkedin.com/company/1/"><img alt="Acme logo" src="{LOGO.format("ACME")}"></a>
  <a href="{ME}"><p>CTO</p><p>Acme · Full-time</p><p>Jan 2024 - Present · 2 yrs</p><p>Lisbon · Hybrid</p></a>
  <span data-testid="expandable-text-box">Leads platform.</span>
  <a href="{ME}"><img src="deck.png"><p>Pitch deck</p></a>
  <a href="https://acme.example"><svg></svg><p>acme.example | Home</p></a>
</div>
<div componentkey="entity-collection-item-2">
  <a href="https://www.linkedin.com/company/2/"><img src="{LOGO.format("GLOBEX")}"></a>
  <a href="https://www.linkedin.com/company/2/"><p>Globex</p><p>Contract · 1 yr 5 mos</p><p>Madrid · Remote</p></a>
  <ul>
    <li><a href="{ME}"><p>Architect</p><p>Oct 2022 - Dec 2023 · 1 yr 3 mos</p></a>
        <span data-testid="expandable-text-box">Designed things.</span></li>
    <li><a href="{ME}"><p>Engineer</p><p>Part-time</p><p>Aug 2022 - Oct 2022 · 3 mos</p><p>Porto</p></a></li>
  </ul>
</div>
</main></body></html>"""

SKILLS = """<html><body><main>
<div componentkey="entity-collection-item-a"><span>Rust</span><span>1,204 endorsements</span></div>
<div componentkey="entity-collection-item-b"><span>Go</span><span>Used at 2 companies</span></div>
</main></body></html>"""

EDUCATION = f"""<html><body><main>
<div componentkey="entity-collection-item-e"><img src="{LOGO.format("UNI")}"><p>Uni Lisboa</p><p>MSc, Computer Science</p><p>2015 – 2017</p><p>Grade: 18/20</p></div>
</main></body></html>"""

LANGUAGES = """<html><body><main>
<div componentkey="entity-collection-item-l"><p>Portuguese</p><p>Native or bilingual proficiency</p></div>
</main></body></html>"""

CERTS = """<html><body><main>
<div componentkey="entity-collection-item-c"><p>CKA</p><p>CNCF</p><p>Issued Jan 2023</p><p>Credential ID ABC-1</p></div>
</main></body></html>"""


def soup(html):
    return BeautifulSoup(html, "lxml")


def test_detects_sdui_but_not_classic_markup():
    assert sdui.is_sdui(soup(EXPERIENCE))
    assert not sdui.is_sdui(
        soup('<main class="scaffold-layout__main"><li class="pvs"></li></main>')
    )


def test_top_card_about_and_largest_photo():
    profile = sdui.parse_profile(soup(PROFILE))
    assert profile["name"] == "Jo Doe"
    assert profile["headline"] == "CTO @ Acme"
    assert profile["location"] == "Lisbon, Portugal"
    assert profile["stats"] == {"connections": "500+"}
    assert profile["about"] == "Builder.\nClimber."
    assert "crop_800_800" in profile["profile_picture_url"]
    assert "&amp;" not in profile["profile_picture_url"]


def test_experience_single_and_grouped_roles():
    jobs = sdui.parse_experience(soup(EXPERIENCE))
    assert [j["title"] for j in jobs] == ["CTO", "Architect", "Engineer"]

    cto = jobs[0]
    assert cto["company"] == "Acme · Full-time"
    assert cto["employment_type"] == "Full-time"
    assert cto["duration"] == "Jan 2024 - Present · 2 yrs"
    assert cto["location"] == "Lisbon · Hybrid"
    assert cto["description"] == "Leads platform."  # attachments are not the description
    assert cto["logo_url"] == LOGO.format("ACME")  # not the pitch-deck thumbnail

    architect, engineer = jobs[1], jobs[2]
    assert architect["company"] == "Globex · Contract"  # type inherited from the group
    assert architect["location"] == "Madrid · Remote"  # place inherited, not "1 yr 5 mos"
    assert architect["description"] == "Designed things."
    assert engineer["company"] == "Globex · Part-time"  # own type wins
    assert engineer["location"] == "Porto"
    assert engineer["description"] is None
    assert architect["logo_url"] == engineer["logo_url"] == LOGO.format("GLOBEX")


def test_skills_education_languages_certifications():
    assert sdui.parse_skills(soup(SKILLS)) == [
        {"name": "Rust", "endorsements": 1204},
        {"name": "Go", "endorsements": 0},
    ]
    (edu,) = sdui.parse_education(soup(EDUCATION))
    assert (edu["institution"], edu["degree"], edu["field"]) == (
        "Uni Lisboa",
        "MSc",
        "Computer Science",
    )
    assert (edu["duration"], edu["grade"]) == ("2015 – 2017", "18/20")
    assert edu["logo_url"] == LOGO.format("UNI")
    assert sdui.parse_languages(soup(LANGUAGES)) == [
        {"name": "Portuguese", "proficiency": "Native or bilingual proficiency"}
    ]
    (cert,) = sdui.parse_section(soup(CERTS), "certifications")
    assert (cert["name"], cert["issuer"], cert["date"]) == ("CKA", "CNCF", "Issued Jan 2023")
    assert cert["credential_id"] == "ABC-1"


def test_profile_parser_merges_all_section_pages():
    data = ProfileParser().parse_sections(
        {"profile": PROFILE, "experience": EXPERIENCE, "skills": SKILLS, "projects": ""}
    )
    assert data["name"] == "Jo Doe"
    assert len(data["experience"]) == 3
    assert data["skills"][0]["name"] == "Rust"
    assert data["projects"] == []
    assert {"name", "about", "experience", "skills"} <= set(data["sections"])
