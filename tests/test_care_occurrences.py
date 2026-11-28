from __future__ import annotations

from zoneinfo import ZoneInfo

from homeassistant.util import dt as dt_util

from custom_components.puppy_tracker.care_occurrences import (
    care_program_age_days,
    derive_litter_care_occurrences,
    derive_puppy_care_occurrences,
)
from custom_components.puppy_tracker.care_programs import normalize_care_program


def _puppy(puppy_id: str, name: str, birth_time: str = "2026-09-02T06:30:00+02:00") -> dict:
    return {
        "id": puppy_id,
        "name": name,
        "birth_time": birth_time,
        "active": True,
    }


def _use_amsterdam_local_time(monkeypatch) -> None:
    zone = ZoneInfo("Europe/Amsterdam")
    monkeypatch.setattr(dt_util, "as_local", lambda value: value.astimezone(zone))


def test_ens_range_creates_one_fixed_occurrence_per_age_day(monkeypatch) -> None:
    _use_amsterdam_local_time(monkeypatch)
    program = normalize_care_program({
        "id": "ens",
        "litter_id": "litter-1",
        "title": "ENS",
        "schedule_type": "range",
        "start_age_days": 3,
        "end_age_days": 17,
        "interval_days": 1,
        "time_of_day": "09:00",
        "result_fields": ["result", "score", "note"],
    })

    ages = care_program_age_days(program)
    occurrences = derive_puppy_care_occurrences(program, _puppy("pup-1", "Rood"))

    assert ages == list(range(3, 18))
    assert len(occurrences) == 15
    assert occurrences[0]["id"] == "ens:pup-1:3"
    assert occurrences[-1]["id"] == "ens:pup-1:17"
    assert occurrences[0]["program_revision"] == 1
    assert occurrences[0]["scheduled_at"] == "2026-09-05T09:00:00+02:00"
    assert occurrences[-1]["scheduled_at"] == "2026-09-19T09:00:00+02:00"
    assert occurrences[0]["time_of_day"] == "09:00"
    assert occurrences[0]["result_fields"] == ["result", "score", "note"]
    assert occurrences[0]["counts_for_attention"] is True


def test_occurrence_preserves_attention_opt_out() -> None:
    program = normalize_care_program({
        "id": "quiet-care",
        "litter_id": "litter-1",
        "title": "Rustmoment",
        "schedule_type": "once",
        "start_age_days": 3,
        "counts_for_attention": False,
    })

    occurrence = derive_puppy_care_occurrences(program, _puppy("pup-1", "Rood"))[0]

    assert occurrence["counts_for_attention"] is False


def test_occurrence_exposes_collar_without_changing_name_or_identity():
    program = normalize_care_program({"id": "ens", "litter_id": "litter-1", "title": "ENS", "schedule_type": "once", "start_age_days": 3})
    puppy = {**_puppy("pup-1", "Nova"), "collar_color": "paars"}
    occurrence = derive_puppy_care_occurrences(program, puppy)[0]
    assert occurrence["puppy_name"] == "Nova"
    assert occurrence["collar_color"] == "paars"
    assert occurrence["id"] == "ens:pup-1:3"
    assert puppy["name"] == "Nova"
    assert derive_puppy_care_occurrences(program, _puppy("pup-2", "Benen"))[0]["collar_color"] is None


def test_revision_one_keeps_v017_occurrence_ids_and_later_revisions_are_isolated() -> None:
    base = normalize_care_program({
        "id": "ens",
        "revision": 1,
        "litter_id": "litter-1",
        "title": "ENS",
        "schedule_type": "once",
        "start_age_days": 7,
    })
    revised = {**base, "revision": 2, "title": "ENS revised"}

    old = derive_puppy_care_occurrences(base, _puppy("pup-1", "Rood"))[0]
    new = derive_puppy_care_occurrences(revised, _puppy("pup-1", "Rood"))[0]

    assert old["id"] == "ens:pup-1:7"
    assert new["id"] == "ens:r2:pup-1:7"
    assert old["id"] != new["id"]


def test_configured_clock_time_uses_ha_local_timezone_and_target_dst(monkeypatch) -> None:
    _use_amsterdam_local_time(monkeypatch)
    program = normalize_care_program({
        "id": "care",
        "litter_id": "litter-1",
        "title": "Care",
        "schedule_type": "once",
        "start_age_days": 3,
        "time_of_day": "09:00",
    })

    # Stored birth timestamps are canonical UTC. The target date crosses the
    # 2026 Europe/Amsterdam DST transition, so 09:00 must become +01:00.
    occurrence = derive_puppy_care_occurrences(
        program,
        _puppy("pup-1", "Rood", "2026-10-23T06:30:00+00:00"),
    )[0]

    assert occurrence["scheduled_at"] == "2026-10-26T09:00:00+01:00"
    assert occurrence["scheduled_date"] == "2026-10-26"


def test_esi_schedule_is_independent_from_completion_timing() -> None:
    program = normalize_care_program({
        "id": "esi",
        "litter_id": "litter-1",
        "title": "ESI",
        "schedule_type": "range",
        "start_age_days": 5,
        "end_age_days": 17,
        "interval_days": 1,
    })

    occurrences = derive_puppy_care_occurrences(program, _puppy("pup-1", "Rood"))
    ids = [item["id"] for item in occurrences]

    assert len(occurrences) == 13
    assert ids[:3] == ["esi:pup-1:5", "esi:pup-1:6", "esi:pup-1:7"]
    assert ids[-1] == "esi:pup-1:17"
    assert "last_completed_at" not in occurrences[0]
    assert "completed" not in occurrences[0]


def test_once_program_creates_single_puppy_occurrence() -> None:
    program = normalize_care_program({
        "id": "deworm-5w",
        "litter_id": "litter-1",
        "title": "Ontwormen",
        "record_type": "medication",
        "schedule_type": "once",
        "start_age_days": 35,
    })

    occurrences = derive_puppy_care_occurrences(program, _puppy("pup-2", "Blauw"))

    assert len(occurrences) == 1
    assert occurrences[0]["id"] == "deworm-5w:pup-2:35"
    assert occurrences[0]["age_days"] == 35
    assert occurrences[0]["record_type"] == "medication"
    assert occurrences[0]["scheduled_at"] == "2026-10-07T06:30:00+02:00"


def test_litter_derivation_keeps_occurrences_separate_per_puppy() -> None:
    program = normalize_care_program({
        "id": "ens",
        "litter_id": "litter-1",
        "title": "ENS",
        "schedule_type": "range",
        "start_age_days": 3,
        "end_age_days": 4,
        "interval_days": 1,
    })
    inactive = _puppy("pup-3", "Groen")
    inactive["active"] = False

    occurrences = derive_litter_care_occurrences(
        program,
        [_puppy("pup-1", "Rood"), _puppy("pup-2", "Blauw"), inactive],
    )

    assert len(occurrences) == 4
    assert {item["puppy_id"] for item in occurrences} == {"pup-1", "pup-2"}
    assert {item["id"] for item in occurrences} == {
        "ens:pup-1:3",
        "ens:pup-2:3",
        "ens:pup-1:4",
        "ens:pup-2:4",
    }


def test_course_targets_only_selected_puppies_with_independent_daily_times() -> None:
    program = normalize_care_program({
        "id": "course-1", "litter_id": "litter-1", "title": "Behandeling",
        "record_type": "medication", "schedule_type": "course",
        "target_puppy_ids": ["pup-1"], "start_date": "2026-10-28",
        "end_date": "2026-10-29", "times_of_day": ["08:00", "18:00"],
        "timezone": "Europe/Amsterdam", "treatment_product": "Product A",
    })
    occurrences = derive_litter_care_occurrences(program, [
        _puppy("pup-1", "Nova", ""), _puppy("pup-2", "Benen", ""),
    ])
    assert len(occurrences) == 4
    assert {item["puppy_id"] for item in occurrences} == {"pup-1"}
    assert len({item["id"] for item in occurrences}) == 4
    assert occurrences[0]["id"] == "course-1:course:r1:pup-1:2026-10-28:08:00"
    assert occurrences[0]["age_days"] is None
    assert occurrences[0]["scheduled_at"] == "2026-10-28T08:00:00+01:00"


def test_missing_birth_time_is_rejected() -> None:
    program = normalize_care_program({
        "id": "ens",
        "litter_id": "litter-1",
        "title": "ENS",
        "schedule_type": "once",
        "start_age_days": 3,
    })

    puppy = {"id": "pup-1", "name": "Rood", "active": True}
    try:
        derive_puppy_care_occurrences(program, puppy)
    except ValueError as err:
        assert str(err) == "puppy birth_time is required"
    else:
        raise AssertionError("Expected missing birth_time to fail")


def test_requested_age_window_skips_unrelated_occurrence_construction(monkeypatch):
    from datetime import date, datetime
    from unittest.mock import Mock
    import custom_components.puppy_tracker.care_occurrences as occurrences
    puppy = _puppy("p1", "Nova", "2026-01-01T08:00:00+00:00")
    program = normalize_care_program({"id": "long", "litter_id": "l1", "title": "Care", "schedule_type": "range", "start_age_days": 0, "end_age_days": 365, "interval_days": 1})
    complete = derive_puppy_care_occurrences(program, puppy)
    construct = Mock(wraps=occurrences._scheduled_at)
    monkeypatch.setattr(occurrences, "_scheduled_at", construct)
    start, end = date(2026, 4, 10), date(2026, 4, 12)
    bounded = derive_puppy_care_occurrences(program, puppy, date_from=start, date_to=end)
    in_window = lambda items: [item for item in items if start <= dt_util.as_local(datetime.fromisoformat(item["scheduled_at"])).date() <= end]
    assert in_window(bounded) == in_window(complete)
    assert 1 <= construct.call_count <= 5


def test_bounded_calendar_projection_matches_full_schedules_across_dst_and_timezones(storage, install_litter, monkeypatch):
    from datetime import datetime, timedelta, timezone
    from types import SimpleNamespace
    from copy import deepcopy
    import custom_components.puppy_tracker.calendar as calendar
    from custom_components.puppy_tracker.runtime import PuppyTrackerRuntimeData
    litter, puppy = install_litter(puppy_overrides={"birth_time": "2026-03-25T23:30:00+00:00"})
    for zone_name in ("Europe/Amsterdam", "Pacific/Kiritimati", "America/Adak"):
        zone = ZoneInfo(zone_name)
        monkeypatch.setattr(dt_util, "as_local", lambda value: value.astimezone(zone))
        programs = [
            normalize_care_program({"id": "range", "litter_id": litter, "title": "Range", "schedule_type": "range", "start_age_days": 0, "end_age_days": 365, "time_of_day": "02:30"}),
            normalize_care_program({"id": "course", "litter_id": litter, "title": "Course", "record_type": "medication", "schedule_type": "course", "target_puppy_ids": [puppy], "start_date": "2026-03-25", "end_date": "2026-04-05", "times_of_day": ["00:00", "09:00", "23:55"], "timezone": zone_name, "treatment_product": "Test"}),
        ]
        programs.append(normalize_care_program({**programs[-1], "id": "autumn-course", "start_date": "2026-10-21", "end_date": "2026-11-02"}))
        runtime = PuppyTrackerRuntimeData(storage=storage, care_programs=SimpleNamespace(get_programs=lambda **kw: deepcopy(programs)))
        for first in (datetime(2026, 3, 28, 23, 50, tzinfo=timezone.utc), datetime(2026, 10, 24, 23, 50, tzinfo=timezone.utc)):
            end = first + timedelta(days=2)
            normal = calendar.care_calendar_events(runtime, litter, first, end)
            with monkeypatch.context() as patch:
                patch.setattr(calendar, "derive_litter_care_occurrences", lambda program, puppies, **kw: derive_litter_care_occurrences(program, puppies))
                full = calendar.care_calendar_events(runtime, litter, first, end)
            assert [(item.uid, item.start, item.end) for item in normal] == [(item.uid, item.start, item.end) for item in full]
