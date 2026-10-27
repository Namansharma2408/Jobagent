"""Per-board configuration overrides.

A board may need different values from the shared ones. Indeed, for
example, needs a human-scale cadence and a single page per keyword
because it answers a burst of requests with a challenge page.

The overrides are a runtime setting: they live in the Django
``JobAgentConfig`` model (``board_overrides``) and are resolved into the
search configuration the runner uses.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from apps.configs.models import (  # noqa: E402
    DEFAULT_BOARD_OVERRIDES,
    _merge_board_overrides,
)
from apps.jobboards.boards.base import board_config_overrides  # noqa: E402


class TestMergeBoardOverrides:
    def test_the_defaults_are_always_present(self):
        merged = _merge_board_overrides({})
        assert merged["indeed"]["inter_job_delay_s"] == [20.0, 40.0]
        assert merged["indeed"]["max_pages_per_keyword"] == 1
        assert merged["indeed"]["keywords"] == ["software development engineer"]
        assert merged["indeed"]["location"] == "Remote"
        assert merged["indeed"]["locations"] == ["Remote"]

    def test_a_stored_override_wins_over_the_default(self):
        merged = _merge_board_overrides(
            {"indeed": {"inter_job_delay_s": [60.0, 90.0]}}
        )
        assert merged["indeed"]["inter_job_delay_s"] == [60.0, 90.0]
        # the untouched defaults survive
        assert merged["indeed"]["max_pages_per_keyword"] == 1

    def test_an_unknown_board_is_kept(self):
        merged = _merge_board_overrides({"custom": {"keywords": ["x"]}})
        assert merged["custom"] == {"keywords": ["x"]}

    def test_a_malformed_override_is_ignored(self):
        merged = _merge_board_overrides({"indeed": "not a dict"})
        assert merged["indeed"] == DEFAULT_BOARD_OVERRIDES["indeed"]

    def test_the_defaults_are_not_mutated_by_a_merge(self):
        _merge_board_overrides({"indeed": {"max_pages_per_keyword": 9}})
        assert (
            DEFAULT_BOARD_OVERRIDES["indeed"]["max_pages_per_keyword"] == 1
        )


class TestBoardConfigOverrides:
    def test_the_runtime_shape_is_resolved(self):
        config = {
            "board_overrides": {
                "indeed": {"max_pages_per_keyword": 1},
            }
        }
        assert board_config_overrides(config, "indeed") == {
            "max_pages_per_keyword": 1
        }

    def test_the_flat_shape_is_resolved(self):
        config = {"indeed": {"max_pages_per_keyword": 2}}
        assert board_config_overrides(config, "indeed") == {
            "max_pages_per_keyword": 2
        }

    def test_a_board_without_overrides_gets_nothing(self):
        assert board_config_overrides({}, "indeed") == {}
        assert board_config_overrides({"board_overrides": {}}, "indeed") == {}

    def test_the_board_name_is_normalised(self):
        config = {"board_overrides": {"indeed": {"keywords": ["x"]}}}
        assert board_config_overrides(config, "Indeed") == {"keywords": ["x"]}

    def test_a_malformed_section_is_ignored(self):
        assert board_config_overrides({"board_overrides": "nope"}, "indeed") == {}

    def test_no_config_is_safe(self):
        assert board_config_overrides(None, "indeed") == {}
        assert board_config_overrides({}, "") == {}
