"""Calendar projections use pending care, not historical dossier content."""

from copy import deepcopy
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.puppy_tracker.calendar import (
    LitterCareCalendar, async_setup_entry, care_calendar_events,
)
from custom_components.puppy_tracker.care_occurrences import derive_puppy_care_occurrences
from custom_components.puppy_tracker.care_programs import normalize_care_program
from custom_components.puppy_tracker.const import DOMAIN, SIGNAL_NEW_LITTER
from custom_components.puppy_tracker.mother_storage import MotherScopeStorage
from custom_components.puppy_tracker.recurring_reminders import (
    completion_state_from_records, normalize_reminder, reminder_owner_records,
)
from custom_components.puppy_tracker.runtime import PuppyTrackerRuntimeData


def _window(end_day: int = 3):
    return (datetime(2026, 8, 30, tzinfo=timezone.utc),
            datetime(2026, 9, end_day, tzinfo=timezone.utc))


async def test_calendar_shows_open_followups_and_care_then_hides_completed(storage, install_litter):
    litter_id, puppy_id = install_litter()
    program = normalize_care_program({
        "id": "ens", "litter_id": litter_id, "title": "ENS", "record_type": "note",
        "schedule_type": "once", "start_age_days": 3, "time_of_day": "09:00",
    })
    runtime = PuppyTrackerRuntimeData(
        storage=storage,
        care_programs=SimpleNamespace(get_programs=lambda **kwargs: [program]),
    )
    source_id = await storage.async_add_record(
        litter_id, puppy_id=puppy_id, record_type="deworming", note="Private worming note",
        data={"product": "Private product", "next_due_date": "2026-09-01"},
    )
    start, end = _window()
    events = care_calendar_events(runtime, litter_id, start, end)
    assert len(events) == 2
    assert [item.uid for item in events] == [
        f"care:ens:{puppy_id}:3", f"dossier:{source_id}:next_due_date",
    ]
    assert events[0].start.hour == 9
    assert events[1].all_day is True
    assert "Private" not in str(events)

    occurrence = derive_puppy_care_occurrences(program, storage.get_puppy(litter_id, puppy_id))[0]
    await storage.async_add_record(
        litter_id, puppy_id=puppy_id, record_type="note",
        data={"care_occurrence_id": occurrence["id"], "care_status": "completed"},
    )
    await storage.async_add_record(
        litter_id, puppy_id=puppy_id, record_type="deworming",
        followup_record_id=source_id, followup_due_date="2026-09-01",
        data={"product": "New product"},
    )
    assert care_calendar_events(runtime, litter_id, start, end) == []


async def test_calendar_query_respects_exclusive_end_and_inactive_litter(storage, install_litter):
    litter_id, puppy_id = install_litter()
    runtime = PuppyTrackerRuntimeData(storage=storage)
    await storage.async_add_record(
        litter_id, puppy_id=puppy_id, record_type="vaccination",
        data={"vaccine": "DP", "next_due_date": "2026-09-01"},
    )
    assert care_calendar_events(runtime, litter_id, *_window(end_day=1)) == []
    assert len(care_calendar_events(runtime, litter_id, *_window(end_day=2))) == 1
    assert care_calendar_events(runtime, "missing", *_window(end_day=2)) == []
    storage._data["litters"][litter_id]["active"] = False
    assert care_calendar_events(runtime, litter_id, *_window(end_day=2)) == []


async def test_calendar_includes_mother_followup_only_for_its_litter(hass, storage, install_litter):
    litter_id, _ = install_litter()
    mother_storage = MotherScopeStorage(hass)
    mother_storage._data = deepcopy(storage.get_data())
    mother_storage._data["litters"][litter_id]["mother_id"] = "mother-1"
    mother_storage._data["mothers"] = {"mother-1": {"id": "mother-1", "name": "Luna", "records": []}}
    mother_storage.async_save = AsyncMock()
    runtime = PuppyTrackerRuntimeData(storage=mother_storage)
    source_id = await mother_storage.async_add_record(
        litter_id, mother_id="mother-1", record_type="deworming",
        data={"product": "Test", "next_due_date": "2026-09-01"},
    )
    events = care_calendar_events(runtime, litter_id, *_window())
    assert len(events) == 1
    assert events[0].summary == "Ontworming · Moederhond"
    await mother_storage.async_add_record(
        litter_id, mother_id="mother-1", record_type="deworming",
        followup_record_id=source_id, followup_due_date="2026-09-01",
        data={"product": "Done"},
    )
    assert care_calendar_events(runtime, litter_id, *_window()) == []


async def test_calendar_reminder_completion_and_undo_follow_dossier_history(storage, install_litter):
    litter_id, puppy_id = install_litter()
    reminder = normalize_reminder({
        "id": "once-1", "litter_id": litter_id, "owner_scope": "puppy", "owner_id": puppy_id,
        "title": "Controle", "record_type": "note", "match_title": "Controle gedaan",
        "schedule_mode": "once", "start_at": "2026-08-30T08:00:00+00:00",
        "due_at": "2026-09-01T10:00:00+00:00",
    })
    runtime = PuppyTrackerRuntimeData(
        storage=storage,
        recurring_reminders=SimpleNamespace(get_reminders=lambda **kwargs: [reminder]),
    )
    events = care_calendar_events(runtime, litter_id, *_window())
    assert len(events) == 1
    assert events[0].uid == "reminder:once-1"
    assert events[0].summary == "Herinnering · Controle · Groen"
    assert events[0].start.hour == 10

    completion_id = await storage.async_add_record(
        litter_id, puppy_id=puppy_id, record_type="note", title="Controle gedaan",
        occurred_at="2026-09-01T10:15:00+00:00", note="Private details",
    )
    assert care_calendar_events(runtime, litter_id, *_window()) == []
    await storage.async_delete_record(litter_id, completion_id, puppy_id)
    assert [item.uid for item in care_calendar_events(runtime, litter_id, *_window())] == ["reminder:once-1"]
    storage._data["litters"][litter_id]["puppies"][puppy_id]["active"] = False
    assert care_calendar_events(runtime, litter_id, *_window()) == []


async def test_calendar_interval_and_fixed_reminders_show_only_current_moment(storage, install_litter):
    litter_id, puppy_id = install_litter()
    local_zone = dt_util.get_default_time_zone()

    def local_time(hour: int, minute: int = 0) -> str:
        return datetime(2026, 9, 1, hour, minute, tzinfo=local_zone).isoformat()

    interval = normalize_reminder({
        "id": "interval-1", "litter_id": litter_id, "owner_scope": "puppy", "owner_id": puppy_id,
        "title": "Voeren", "record_type": "note", "match_title": "Voeding gegeven",
        "schedule_mode": "interval", "interval_minutes": 240,
        "start_at": "2026-09-01T08:00:00+00:00",
    })
    fixed = normalize_reminder({
        "id": "fixed-1", "litter_id": litter_id, "owner_scope": "litter",
        "title": "Nestcontrole", "record_type": "note", "match_title": "Nest nagekeken",
        "schedule_mode": "fixed_times", "fixed_times": ["08:00", "14:00"],
        "start_at": local_time(7),
    })
    disabled = normalize_reminder({**fixed, "id": "disabled", "enabled": False})
    runtime = PuppyTrackerRuntimeData(
        storage=storage,
        recurring_reminders=SimpleNamespace(get_reminders=lambda **kwargs: [interval, fixed, disabled]),
    )
    events = care_calendar_events(runtime, litter_id, *_window())
    assert {item.uid: item.start.hour for item in events} == {
        "reminder:fixed-1": 8, "reminder:interval-1": 12,
    }

    await storage.async_add_record(
        litter_id, puppy_id=puppy_id, record_type="note", title="Voeding gegeven",
        occurred_at="2026-09-01T13:00:00+00:00",
    )
    fixed_completion = await storage.async_add_record(
        litter_id, record_type="note", title="Nest nagekeken",
        occurred_at=local_time(8, 5),
        data={"recurring_due_at": local_time(8)},
    )
    assert completion_state_from_records(
        fixed, reminder_owner_records(storage, fixed), datetime.now(timezone.utc),
    )["last_completed_record_id"] == fixed_completion
    events = care_calendar_events(runtime, litter_id, *_window())
    assert {item.uid: item.start.hour for item in events} == {
        "reminder:fixed-1": 14, "reminder:interval-1": 17,
    }

    fixed["postponement"] = {
        "scheduled_at": local_time(14),
        "until": local_time(15),
        "completed_at": local_time(8, 5),
        "completed_record_id": fixed_completion,
    }
    events = care_calendar_events(runtime, litter_id, *_window())
    assert {item.uid: item.start.hour for item in events} == {
        "reminder:fixed-1": 15, "reminder:interval-1": 17,
    }


async def test_calendar_mother_reminder_keeps_litter_scope(hass, storage, install_litter):
    litter_id, _ = install_litter()
    mother_storage = MotherScopeStorage(hass)
    mother_storage._data = deepcopy(storage.get_data())
    mother_storage._data["litters"][litter_id]["mother_id"] = "mother-1"
    mother_storage._data["mothers"] = {"mother-1": {"id": "mother-1", "name": "Luna", "records": []}}
    reminder = normalize_reminder({
        "id": "mother-1", "litter_id": litter_id, "owner_scope": "mother", "owner_id": "mother-1",
        "title": "Temperatuur", "record_type": "temperature", "schedule_mode": "once",
        "start_at": "2026-08-30T08:00:00+00:00", "due_at": "2026-09-01T09:00:00+00:00",
    })
    runtime = PuppyTrackerRuntimeData(
        storage=mother_storage,
        recurring_reminders=SimpleNamespace(get_reminders=lambda **kwargs: [reminder]),
    )
    assert [event.summary for event in care_calendar_events(runtime, litter_id, *_window())] == [
        "Herinnering · Temperatuur · Moederhond",
    ]
    mother_storage._data["litters"][litter_id]["mother_id"] = "other"
    assert care_calendar_events(runtime, litter_id, *_window()) == []


async def test_calendar_platform_adds_one_entity_per_litter_and_tracks_new_litters(hass, storage, install_litter):
    litter_id, _ = install_litter()
    entry = MockConfigEntry(domain=DOMAIN)
    entry.runtime_data = PuppyTrackerRuntimeData(storage=storage)
    entry.add_to_hass(hass)
    entities = []
    await async_setup_entry(hass, entry, lambda new: entities.extend(new))
    assert len(entities) == 1
    assert isinstance(entities[0], LitterCareCalendar)
    assert entities[0].unique_id == f"{litter_id}_care_calendar"
    async_dispatcher_send(hass, SIGNAL_NEW_LITTER, "litter-2")
    async_dispatcher_send(hass, SIGNAL_NEW_LITTER, "litter-2")
    assert len(entities) == 2


async def test_entity_properties_are_cached_and_advance_at_event_end(hass, storage, install_litter, monkeypatch):
    from homeassistant.components.calendar import CalendarEvent
    from unittest.mock import Mock
    import custom_components.puppy_tracker.calendar as calendar
    litter, _ = install_litter()
    runtime = PuppyTrackerRuntimeData(storage=storage)
    entity = LitterCareCalendar(SimpleNamespace(runtime_data=runtime), litter)
    entity.hass = hass
    entity.async_write_ha_state = Mock()
    now = datetime(2026, 9, 1, 10, tzinfo=timezone.utc)
    monkeypatch.setattr(dt_util, "now", lambda: now)
    await storage.async_add_record(litter, record_type="vaccination", data={"next_due_date": "2026-09-02"})
    await entity.async_update()
    assert entity.event is not None
    assert not entity.should_poll
    # Real HA reads name/availability/device/state attributes repeatedly. None
    # of these reads may copy history or perform occurrence derivation.
    monkeypatch.setattr(storage, "get_litter", Mock(side_effect=AssertionError("Uncached store read")))
    monkeypatch.setattr(calendar, "care_calendar_events", Mock(side_effect=AssertionError("Uncached derivation")))
    first = CalendarEvent(start=now, end=now.replace(hour=11), summary="First")
    second = CalendarEvent(start=now.replace(hour=12), end=now.replace(hour=13), summary="Next")
    entity._events = [first, second]
    for _ in range(10):
        assert entity.name == "Luna 2026 geplande zorg" and entity.available
        assert entity.device_info["name"] == "Luna 2026"
        assert entity.event == first
        assert entity.state == "on"
        assert entity.state_attributes["message"] == "First"
    now = now.replace(hour=11)
    assert entity.event == second and entity.state == "off"
    now = now.replace(hour=13)
    assert entity.event is None


async def test_refresh_is_off_loop_coalesces_updates_and_never_publishes_stale_results(hass, storage, install_litter, monkeypatch):
    import asyncio
    import threading
    from unittest.mock import Mock
    import custom_components.puppy_tracker.calendar as calendar
    litter, puppy = install_litter()
    program = normalize_care_program({"id": "ens", "litter_id": litter, "title": "ENS", "schedule_type": "once", "start_age_days": 3})
    runtime = PuppyTrackerRuntimeData(storage=storage, care_programs=SimpleNamespace(get_programs=lambda **kw: deepcopy([program])))
    entity = LitterCareCalendar(SimpleNamespace(runtime_data=runtime), litter)
    entity.hass = hass
    entity.async_write_ha_state = Mock()
    monkeypatch.setattr(dt_util, "now", lambda: datetime(2026, 8, 30, tzinfo=timezone.utc))
    original = calendar._events_from_snapshot
    entered = asyncio.Event()
    release = threading.Event()
    main_thread = threading.get_ident()
    calls = []
    def derive(*args):
        assert threading.get_ident() != main_thread
        if not calls:
            calls.append(None)
            hass.loop.call_soon_threadsafe(entered.set)
            if not release.wait(timeout=5):
                raise AssertionError("Test did not release worker")
            result = original(*args)
            calls[0] = len(result)
            return result
        result = original(*args)
        calls.append(len(result))
        return result
    monkeypatch.setattr(calendar, "_events_from_snapshot", derive)
    entity._refresh()
    try:
        await asyncio.wait_for(entered.wait(), 2)
        occurrence = derive_puppy_care_occurrences(program, storage.get_puppy(litter, puppy))[0]
        await storage.async_add_record(litter, puppy_id=puppy, record_type="note", data={"care_occurrence_id": occurrence["id"], "care_status": "completed"})
        for _ in range(10):
            entity._refresh()
    finally:
        release.set()
    await hass.async_block_till_done()
    assert calls == [1, 0]
    entity.async_write_ha_state.assert_called_once()
    assert entity.event is None and entity._refresh_task is None
    await storage.async_set_litter_active(litter, False)
    entity._refresh()
    await hass.async_block_till_done()
    assert entity.event is None
    del storage._data["litters"][litter]
    entity._refresh()
    await hass.async_block_till_done()
    assert not entity.available


async def test_calendar_reuses_one_litter_snapshot_for_all_histories(storage, install_litter, monkeypatch):
    from unittest.mock import Mock
    litter, puppy = install_litter()
    reminder = normalize_reminder({"id": "once", "litter_id": litter, "owner_scope": "puppy", "owner_id": puppy, "title": "Care", "schedule_mode": "once", "start_at": "2026-08-30T08:00:00Z", "due_at": "2026-09-01T09:00:00Z"})
    runtime = PuppyTrackerRuntimeData(storage=storage, recurring_reminders=SimpleNamespace(get_reminders=lambda **kw: [reminder]))
    copied = Mock(wraps=storage.get_litter)
    monkeypatch.setattr(storage, "get_litter", copied)
    monkeypatch.setattr(storage, "get_records", Mock(side_effect=AssertionError("History was already copied")))
    assert len(care_calendar_events(runtime, litter, *_window())) == 1
    copied.assert_called_once_with(litter)


async def test_unload_cancels_pending_refresh_without_late_state_writes(hass, storage, install_litter, monkeypatch):
    import asyncio
    import threading
    from unittest.mock import Mock
    import custom_components.puppy_tracker.calendar as calendar
    litter, _ = install_litter()
    entity = LitterCareCalendar(SimpleNamespace(runtime_data=PuppyTrackerRuntimeData(storage=storage)), litter)
    entity.hass = hass
    entity.async_write_ha_state = Mock()
    entered, release = asyncio.Event(), threading.Event()
    def derive(*_args):
        hass.loop.call_soon_threadsafe(entered.set)
        if not release.wait(timeout=5):
            raise AssertionError("Test did not release worker")
        return []
    monkeypatch.setattr(calendar, "_events_from_snapshot", derive)
    entity._refresh()
    try:
        await asyncio.wait_for(entered.wait(), 2)
        task = entity._refresh_task
        entity._cancel_refresh()
    finally:
        release.set()
    await hass.async_block_till_done()
    assert task.cancelled() and entity._refresh_task is None
    entity._refresh()  # A dispatcher callback already queued before removal is harmless.
    await hass.async_block_till_done()
    assert entity._refresh_task is None
    entity.async_write_ha_state.assert_not_called()


async def test_date_range_queries_do_not_replace_the_entity_next_event_cache(hass, storage, install_litter):
    from homeassistant.components.calendar import CalendarEvent
    litter, _ = install_litter()
    entity = LitterCareCalendar(SimpleNamespace(runtime_data=PuppyTrackerRuntimeData(storage=storage)), litter)
    entity.hass = hass
    event = CalendarEvent(start=dt_util.now(), end=dt_util.now().replace(year=dt_util.now().year + 1), summary="Cached next care")
    entity._events = [event]
    assert await entity.async_get_events(hass, *_window()) == []
    assert entity.event == event
