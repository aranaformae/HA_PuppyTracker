"""Read-only calendar of open Puppy Tracker care for each litter."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import date, datetime, timedelta
import logging
from typing import Any

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util import dt as dt_util

from .care_occurrences import derive_litter_care_occurrences
from .care_status import care_occurrence_status, index_care_result_records
from .const import DOMAIN, SIGNAL_DASHBOARD_UPDATE, SIGNAL_NEW_LITTER
from .dog_identity import puppy_selector_label
from .recurring_reminders import (
    completion_state_from_records,
    next_due_at,
)
from .runtime import PuppyTrackerRuntimeData
from .records import sorted_records
from .storage_lock import mutation_coordinator
from .upcoming import upcoming_actions
from .time_utils import resolve_wall_time

_LOGGER = logging.getLogger(__name__)

REFRESH_INTERVAL = timedelta(minutes=30)
CARE_EVENT_DURATION = timedelta(minutes=30)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create one calendar for each existing and newly added litter."""
    runtime = entry.runtime_data
    if not isinstance(runtime, PuppyTrackerRuntimeData):
        raise RuntimeError("Puppy Tracker runtime is unavailable")
    known = set(runtime.storage.get_litters())
    async_add_entities([LitterCareCalendar(entry, litter_id) for litter_id in known])

    @callback
    def add_litter(litter_id: str) -> None:
        if litter_id not in known:
            known.add(litter_id)
            async_add_entities([LitterCareCalendar(entry, litter_id)])

    entry.async_on_unload(async_dispatcher_connect(hass, SIGNAL_NEW_LITTER, add_litter))


def _overlaps(event: CalendarEvent, start: datetime, end: datetime) -> bool:
    """Match Home Assistant's exclusive end boundary for calendar queries."""
    return dt_util.as_utc(event.start_datetime_local) < dt_util.as_utc(end) and dt_util.as_utc(event.end_datetime_local) > dt_util.as_utc(start)


def _timed_event_end(start: datetime) -> datetime:
    """Keep elapsed duration except when HA rejects a backwards wall-clock end."""
    end = dt_util.as_local(dt_util.as_utc(start) + CARE_EVENT_DURATION)
    local_start = dt_util.as_local(start)
    if end.replace(tzinfo=None) < local_start.replace(tzinfo=None):
        # HA validates local wall-clock ordering, ignoring fold. A first-fold
        # 02:30 -> second-fold 02:00 is rejected even though 30 minutes elapsed.
        # Use the end of the 30-minute wall-clock block at this boundary only.
        return resolve_wall_time(local_start + CARE_EVENT_DURATION)
    return end


@dataclass(frozen=True)
class _CalendarSnapshot:
    """Detached input: executor jobs never read mutable integration stores."""

    litter: dict[str, Any] | None
    programs: list[dict[str, Any]]
    reminders: list[dict[str, Any]]
    mother_records: list[dict[str, Any]] | None


def _calendar_snapshot(runtime: PuppyTrackerRuntimeData, litter_id: str) -> _CalendarSnapshot:
    """Copy one committed litter once, reusing its owner histories afterwards."""
    litter = runtime.storage.get_litter(litter_id)
    if litter is None or litter.get("active", True) is False:
        return _CalendarSnapshot(litter, [], [], [])
    mother_records = None
    mother_id = litter.get("mother_id")
    mother = runtime.storage.get_mother(str(mother_id)) if mother_id and hasattr(runtime.storage, "get_mother") else None
    if mother is not None:
        mother_records = [record for record in sorted_records(mother.get("records", []), copy_items=False)
                          if record.get("litter_id") == litter_id]
    return _CalendarSnapshot(
        litter,
        runtime.care_programs.get_programs(litter_id=litter_id) if runtime.care_programs else [],
        runtime.recurring_reminders.get_reminders(litter_id=litter_id) if runtime.recurring_reminders else [],
        mother_records,
    )


def _recurring_reminder_events(
    snapshot: _CalendarSnapshot,
    litter: dict[str, Any],
    puppies: dict[str, dict[str, Any]],
    histories: dict[tuple[str, str], list[dict[str, Any]]],
    start: datetime,
    end: datetime,
) -> list[CalendarEvent]:
    """Show the one currently open moment using already copied owner histories."""
    now = dt_util.now()
    events: list[CalendarEvent] = []
    for reminder in snapshot.reminders:
        if reminder.get("enabled", True) is False:
            continue
        scope = reminder.get("owner_scope")
        owner_id = str(reminder.get("owner_id") or "")
        if scope == "puppy":
            puppy = puppies.get(owner_id)
            if puppy is None:
                continue
            owner_label = puppy_selector_label(puppy)
        elif scope == "mother":
            if owner_id != str(litter.get("mother_id") or ""):
                continue
            owner_label = "Moederhond"
        elif scope == "litter":
            owner_label = "Hele nest"
        else:
            continue
        owner_key = (str(scope), owner_id)
        if owner_key not in histories:
            continue
        effective = completion_state_from_records(reminder, histories[owner_key], now)
        due = next_due_at(effective, now=now)
        if due is None:
            continue
        event = CalendarEvent(
            start=due, end=_timed_event_end(due),
            summary=f"Herinnering · {reminder['title']} · {owner_label}",
            uid=f"reminder:{reminder['id']}",
        )
        if _overlaps(event, start, end):
            events.append(event)
    return events


def care_calendar_events(
    runtime: PuppyTrackerRuntimeData,
    litter_id: str,
    start: datetime,
    end: datetime,
) -> list[CalendarEvent]:
    """Synchronous projection helper; entities execute detached snapshots off-loop."""
    if dt_util.as_utc(end) <= dt_util.as_utc(start):
        return []
    return _events_from_snapshot(_calendar_snapshot(runtime, litter_id), litter_id, start, end)


def _events_from_snapshot(
    snapshot: _CalendarSnapshot, litter_id: str, start: datetime, end: datetime,
) -> list[CalendarEvent]:
    if dt_util.as_utc(end) <= dt_util.as_utc(start):
        return []
    litter = snapshot.litter
    if litter is None or litter.get("active", True) is False:
        return []
    puppies = {
        str(puppy_id): puppy for puppy_id, puppy in (litter.get("puppies") or {}).items()
        if isinstance(puppy, dict) and puppy.get("active", True) is not False
    }
    histories = {("litter", litter_id): sorted_records(litter.get("records", []), copy_items=False)}
    records = list(histories[("litter", litter_id)])
    for puppy_id, puppy in puppies.items():
        history = sorted_records(puppy.get("records", []), copy_items=False)
        histories[("puppy", puppy_id)] = history
        records.extend({**record, "puppy_name": puppy_selector_label(puppy)} for record in history)
    mother_id = litter.get("mother_id")
    if mother_id and snapshot.mother_records is not None:
        histories[("mother", str(mother_id))] = snapshot.mother_records
        records.extend(snapshot.mother_records)

    events: list[CalendarEvent] = []
    local_start, local_end = dt_util.as_local(start), dt_util.as_local(end)
    days_ahead = (local_end.date() - local_start.date()).days + 1
    for action in upcoming_actions(records, today=local_start.date(), days_ahead=days_ahead,
                                   include_overdue=False, litter_id=litter_id):
        due = date.fromisoformat(action["due_date"])
        summary = action["title"]
        if action.get("puppy_name"):
            summary = f"{summary} · {action['puppy_name']}"
        elif action.get("scope") == "mother":
            summary = f"{summary} · Moederhond"
        event = CalendarEvent(
            start=due, end=due + timedelta(days=1), summary=summary,
            uid=f"dossier:{action['source_record_id']}:{action['due_field']}",
        )
        if _overlaps(event, start, end):
            events.append(event)

    if snapshot.programs:
        result_records = {puppy_id: index_care_result_records(histories[("puppy", puppy_id)]) for puppy_id in puppies}
        # Include overlap from a previous day and timezone/DST boundary differences;
        # the final instant-based overlap check remains authoritative.
        date_from = dt_util.as_local(start - CARE_EVENT_DURATION).date() - timedelta(days=1)
        date_to = local_end.date() + timedelta(days=1)
        for program in snapshot.programs:
            if program.get("enabled", True) is False:
                continue
            try:
                occurrences = derive_litter_care_occurrences(program, list(puppies.values()), date_from=date_from, date_to=date_to)
            except (KeyError, TypeError, ValueError):
                continue
            for occurrence in occurrences:
                puppy_id = str(occurrence["puppy_id"])
                scheduled = dt_util.parse_datetime(occurrence["scheduled_at"])
                if scheduled is None:
                    continue
                if scheduled.tzinfo is None:
                    scheduled = scheduled.replace(tzinfo=dt_util.get_default_time_zone())
                event = CalendarEvent(
                    start=scheduled, end=_timed_event_end(scheduled),
                    summary=f"{occurrence['title']} · {puppy_selector_label(puppies[puppy_id])}",
                    uid=f"care:{occurrence['id']}",
                )
                if not _overlaps(event, start, end):
                    continue
                status = care_occurrence_status(occurrence, result_records[puppy_id].get(occurrence["id"], []))
                if status["status"] not in ("completed", "missed"):
                    events.append(event)
    events.extend(_recurring_reminder_events(snapshot, litter, puppies, histories, start, end))
    return sorted(events, key=lambda item: (dt_util.as_utc(item.start_datetime_local), item.uid or ""))


class LitterCareCalendar(CalendarEntity):
    """Calendar projection of pending care, without historical dossier content."""

    _attr_icon = "mdi:calendar-heart"
    _attr_should_poll = False

    def __init__(self, entry: ConfigEntry, litter_id: str) -> None:
        self._entry = entry
        self._litter_id = litter_id
        self._attr_unique_id = f"{litter_id}_care_calendar"
        self._events: list[CalendarEvent] = []
        self._refresh_task: asyncio.Task | None = None
        self._refresh_again = False
        self._removed = False
        self._update_metadata(self._runtime.storage.get_litter(litter_id))

    @property
    def _runtime(self) -> PuppyTrackerRuntimeData:
        return self._entry.runtime_data

    def _update_metadata(self, litter: dict[str, Any] | None) -> None:
        self._attr_available = litter is not None
        litter = litter or {}
        self._attr_name = f"{litter.get('name') or 'Nest'} geplande zorg"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"litter_{self._litter_id}")},
            name=litter.get("name", "Nest"), manufacturer="Puppy Tracker", model="Nest",
        )

    @property
    def event(self) -> CalendarEvent | None:
        """HA reads this repeatedly, including at event boundaries: never derive here."""
        now = dt_util.as_utc(dt_util.now())
        return next((event for event in self._events if dt_util.as_utc(event.end_datetime_local) > now), None)

    async def _async_snapshot(self) -> _CalendarSnapshot:
        # Capture on the event loop under the existing cross-store barrier. Only
        # detached copies cross into the executor; unload/cancellation cannot
        # leave a background thread reading live state during a write/restore.
        async with mutation_coordinator(self.hass).snapshot():
            return _calendar_snapshot(self._runtime, self._litter_id)

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime,
    ) -> list[CalendarEvent]:
        if dt_util.as_utc(end_date) <= dt_util.as_utc(start_date):
            return []
        snapshot = await self._async_snapshot()
        return await hass.async_add_executor_job(_events_from_snapshot, snapshot, self._litter_id, start_date, end_date)

    async def async_added_to_hass(self) -> None:
        self._removed = False
        await super().async_added_to_hass()
        self.async_on_remove(async_dispatcher_connect(self.hass, SIGNAL_DASHBOARD_UPDATE, self._refresh))
        self.async_on_remove(async_track_time_interval(self.hass, self._refresh, REFRESH_INTERVAL))
        self.async_on_remove(self._cancel_refresh)
        await self.async_update()

    async def async_update(self) -> None:
        """Also honor an explicit homeassistant.update_entity request."""
        self._refresh()
        if self._refresh_task is not None:
            await asyncio.shield(self._refresh_task)

    @callback
    def _cancel_refresh(self) -> None:
        self._removed = True
        if self._refresh_task is not None:
            self._refresh_task.cancel()

    @callback
    def _refresh(self, *args: Any) -> None:
        if self._removed:
            return
        self._refresh_again = True
        if self._refresh_task is None:
            # HA otherwise may finish an eager task before this handle is assigned.
            self._refresh_task = self.hass.async_create_task(self._async_refresh(), "Puppy Tracker calendar refresh", eager_start=False)

    async def _async_refresh(self) -> None:
        try:
            while self._refresh_again:
                self._refresh_again = False
                snapshot = await self._async_snapshot()
                now = dt_util.now()
                events = await self.hass.async_add_executor_job(
                    _events_from_snapshot, snapshot, self._litter_id, now, now + timedelta(days=366),
                )
                if self._refresh_again:
                    continue
                self._update_metadata(snapshot.litter)
                self._events = events
                self.async_write_ha_state()
        except Exception:
            _LOGGER.exception("Could not refresh Puppy Tracker care calendar for %s", self._litter_id)
            self._attr_available = False
            self.async_write_ha_state()
        finally:
            self._refresh_task = None
