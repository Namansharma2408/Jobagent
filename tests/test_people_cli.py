"""CLI isolation and configuration tests for People Outreach."""

from pathlib import Path

import pytest

import main as main_mod
from apps.outreach.people_config import (
    load_company_urls,
    load_people_campaign_config,
)


PEOPLE_ENV_VARS = [
    "PEOPLE_CAMPAIGN_CONFIG",
    "PEOPLE_COMPANY_INPUT_FILE",
    "PEOPLE_MAX_TARGETS_PER_COMPANY",
    "PEOPLE_MAX_COMPANIES_PER_RUN",
    "PEOPLE_MAX_PROFILES_TO_VISIT_PER_RUN",
    "PEOPLE_DRY_RUN",
    "PEOPLE_REVIEW_MODE",
]


def clear_people_env(monkeypatch):
    for name in PEOPLE_ENV_VARS:
        monkeypatch.delenv(name, raising=False)


def test_people_flag_dispatches_before_job_configuration(monkeypatch):
    monkeypatch.setattr(
        "sys.argv",
        ["main.py", "--people-outreach"],
    )

    monkeypatch.setattr(
        main_mod,
        "run_people_outreach_command",
        lambda **kw: 7,
    )

    monkeypatch.setattr(
        main_mod,
        "get_search_config",
        lambda: (
            _ for _ in ()
        ).throw(
            AssertionError(
                "job config was loaded"
            )
        ),
    )

    assert main_mod.main() == 7


@pytest.mark.parametrize(
    "flags",
    [
        ["--outreach"],
        ["--career-pages"],
        [
            "--career-url",
            "https://example.com/jobs",
        ],
        ["--monitor"],
        ["--auto-submit"],
        ["--boards", "linkedin"],
        ["--limit", "1"],
        ["--only-unseen"],
        [
            "--auth-login",
            "https://www.linkedin.com/login",
        ],
    ],
)
def test_people_command_rejects_conflicting_modes(
    monkeypatch,
    flags,
):
    monkeypatch.setattr(
        "sys.argv",
        [
            "main.py",
            "--people-outreach",
            *flags,
        ],
    )

    with pytest.raises(SystemExit) as exc:
        main_mod.parse_args()

    assert exc.value.code == 2


def test_people_flag_coexists_with_headless_and_dry_run(
    monkeypatch,
):
    monkeypatch.setattr(
        "sys.argv",
        [
            "main.py",
            "--people-outreach",
            "--headless",
            "--dry-run",
        ],
    )

    args = main_mod.parse_args()

    assert args.people_outreach is True
    assert args.headless is True
    assert args.dry_run is True


def test_config_file_exists_and_defaults_are_safe(
    monkeypatch,
):
    clear_people_env(monkeypatch)

    cfg = load_people_campaign_config()

    assert Path(
        cfg.company_input_file
    ).is_file()

    assert cfg.dry_run is True
    assert cfg.review_mode is True
    assert cfg.max_companies_per_run == 5


def test_config_reads_current_company_file_without_hardcoding_contents(
    monkeypatch,
):
    clear_people_env(monkeypatch)

    cfg = load_people_campaign_config()

    urls = load_company_urls(
        cfg.company_input_file
    )

    assert urls
    assert all(
        url.startswith(
            "https://www.linkedin.com/company/"
        )
        for url in urls
    )


def test_yaml_dry_run_is_respected(
    monkeypatch,
    tmp_path,
):
    clear_people_env(monkeypatch)

    config_file = tmp_path / "people.yaml"

    config_file.write_text(
        """
company_input_file: companies.txt
max_companies_per_run: 5
dry_run: true
review_mode: true
""",
        encoding="utf-8",
    )

    (tmp_path / "companies.txt").write_text(
        "https://www.linkedin.com/company/a/\n",
        encoding="utf-8",
    )

    cfg = load_people_campaign_config(
        config_file
    )

    assert cfg.dry_run is True
    assert cfg.dry_run_source == "yaml/default"
    assert cfg.max_companies_per_run == 5


def test_environment_can_override_dry_run(
    monkeypatch,
    tmp_path,
):
    clear_people_env(monkeypatch)

    config_file = tmp_path / "people.yaml"

    config_file.write_text(
        """
company_input_file: companies.txt
dry_run: true
review_mode: true
""",
        encoding="utf-8",
    )

    (tmp_path / "companies.txt").write_text(
        "https://www.linkedin.com/company/a/\n",
        encoding="utf-8",
    )

    monkeypatch.setenv(
        "PEOPLE_DRY_RUN",
        "false",
    )

    cfg = load_people_campaign_config(
        config_file
    )

    assert cfg.dry_run is False
    assert cfg.dry_run_source == "environment"


@pytest.mark.parametrize(
    "value",
    [
        "1",
        "true",
        "yes",
        "on",
    ],
)
def test_environment_true_values(
    monkeypatch,
    tmp_path,
    value,
):
    clear_people_env(monkeypatch)

    config_file = tmp_path / "people.yaml"

    config_file.write_text(
        """
company_input_file: companies.txt
dry_run: false
""",
        encoding="utf-8",
    )

    (tmp_path / "companies.txt").write_text(
        "https://www.linkedin.com/company/a/\n",
        encoding="utf-8",
    )

    monkeypatch.setenv(
        "PEOPLE_DRY_RUN",
        value,
    )

    cfg = load_people_campaign_config(
        config_file
    )

    assert cfg.dry_run is True


@pytest.mark.parametrize(
    "value",
    [
        "0",
        "false",
        "no",
        "off",
    ],
)
def test_environment_false_values(
    monkeypatch,
    tmp_path,
    value,
):
    clear_people_env(monkeypatch)

    config_file = tmp_path / "people.yaml"

    config_file.write_text(
        """
company_input_file: companies.txt
dry_run: true
""",
        encoding="utf-8",
    )

    (tmp_path / "companies.txt").write_text(
        "https://www.linkedin.com/company/a/\n",
        encoding="utf-8",
    )

    monkeypatch.setenv(
        "PEOPLE_DRY_RUN",
        value,
    )

    cfg = load_people_campaign_config(
        config_file
    )

    assert cfg.dry_run is False


def test_invalid_environment_boolean_fails_loudly(
    monkeypatch,
):
    clear_people_env(monkeypatch)

    monkeypatch.setenv(
        "PEOPLE_DRY_RUN",
        "not-a-bool",
    )

    with pytest.raises(ValueError):
        load_people_campaign_config()


def test_environment_can_override_company_limit(
    monkeypatch,
):
    clear_people_env(monkeypatch)

    monkeypatch.setenv(
        "PEOPLE_MAX_COMPANIES_PER_RUN",
        "3",
    )

    cfg = load_people_campaign_config()

    assert cfg.max_companies_per_run == 3
    assert cfg.max_companies_source == "environment"


def test_company_limit_is_applied_deterministically(
    monkeypatch,
    tmp_path,
):
    clear_people_env(monkeypatch)

    config_file = tmp_path / "people.yaml"
    company_file = tmp_path / "companies.txt"

    config_file.write_text(
        """
company_input_file: companies.txt
max_companies_per_run: 2
dry_run: true
""",
        encoding="utf-8",
    )

    company_file.write_text(
        "\n".join(
            [
                "https://www.linkedin.com/company/a/",
                "https://www.linkedin.com/company/b/",
                "https://www.linkedin.com/company/c/",
                "https://www.linkedin.com/company/d/",
            ]
        ),
        encoding="utf-8",
    )

    cfg = load_people_campaign_config(
        config_file
    )

    urls = load_company_urls(
        tmp_path / cfg.company_input_file
    )

    selected = urls[
        : cfg.max_companies_per_run
    ]

    assert len(urls) == 4
    assert len(selected) == 2


def test_company_input_ignores_blanks_normalizes_and_deduplicates(
    tmp_path,
):
    company_file = tmp_path / "companies.txt"

    company_file.write_text(
        "\n# campaign\n"
        "https://www.linkedin.com/company/zest-co/home/\n"
        "https://linkedin.com/company/zest-co/people/?trk=tab\n"
        "https://www.linkedin.com/company/keeper-tax/\n\n",
        encoding="utf-8",
    )

    assert load_company_urls(
        company_file
    ) == [
        "https://www.linkedin.com/company/zest-co/",
        "https://www.linkedin.com/company/keeper-tax/",
    ]