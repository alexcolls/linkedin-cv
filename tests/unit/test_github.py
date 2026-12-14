"""Reading a tech stack from a GitHub profile README."""

import pytest

from linkedin_cv.github import github_username, parse_projects, parse_tech_stack

README = """
<img src="https://img.shields.io/badge/Based_in-Barcelona-00cc00" alt="Based in Barcelona" />

## 🛠️ Tech Stack

![Git](https://img.shields.io/badge/Git-F05032)

**Languages**

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge)
![C#](https://img.shields.io/badge/C%23-512BD4) ![Python](https://img.shields.io/badge/Python-dup)

### 🗄️ Databases
<img src="https://cdn.example/postgres.svg" alt="PostgreSQL" width="40"/>
<img src="https://cdn.example/redis.svg" alt="Redis"/>

**Empty group**

## 🚀 Apps

![Followers](https://img.shields.io/github/followers/me)
"""


def test_badges_under_the_stack_heading_grouped_by_sub_heading():
    assert parse_tech_stack(README) == [
        {"category": "Tech", "skills": ["Git"]},
        {"category": "Languages", "skills": ["Python", "C#"]},
        {"category": "Databases", "skills": ["PostgreSQL", "Redis"]},
    ]


def test_no_stack_section_means_no_stack():
    assert parse_tech_stack("# Hi\n\n![Followers](https://x/y)\n## Apps\n") == []


@pytest.mark.parametrize(
    "value",
    ["octo-cat", "github.com/octo-cat", "https://github.com/octo-cat/", "www.github.com/octo-cat"],
)
def test_github_username(value):
    assert github_username(value) == "octo-cat"


@pytest.mark.parametrize("value", ["", "../etc", "octo/cat", "https://evil.example/octo", "-octo"])
def test_github_username_rejects_anything_else(value):
    with pytest.raises(ValueError):
        github_username(value)


def test_projects_are_table_rows_that_start_with_a_link():
    readme = """
## 🚀 Apps
**My apps**

| App | What it is |
| :-- | :-- |
| [**X by Nexow**](https://x.nexow.ai) | Builds **live** widgets |
| [local](file:///etc/passwd) | not a web link |
| plain text | no link |

## ✨ Open Source
| [nexow](https://github.com/me/nexow) | Trading engine in Rust |
"""
    assert parse_projects(readme) == [
        {
            "category": "My apps",
            "projects": [
                {
                    "name": "X by Nexow",
                    "url": "https://x.nexow.ai",
                    "description": "Builds live widgets",
                }
            ],
        },
        {
            "category": "Open Source",
            "projects": [
                {
                    "name": "nexow",
                    "url": "https://github.com/me/nexow",
                    "description": "Trading engine in Rust",
                }
            ],
        },
    ]
