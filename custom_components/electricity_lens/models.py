"""Data classes shared by the coordinator, the sensors, and diagnostics."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, cast

from .calculation import Timeline
from .const import (
    CATEGORY_HEAT_PUMP,
    CATEGORY_WALLBOX,
    COMPARISON_COMBUSTION,
    COMPARISON_NONE,
    CONF_BATTERY_INVESTMENT,
    CONF_BEFORE,
    CONF_BONUS_UNTIL,
    CONF_COMPARISON,
    CONF_CURRENT,
    CONF_HEAT_METERS,
    CONF_HEATING,
    CONF_INVESTMENT,
    CONF_METERS,
    CONF_RECOMPUTE,
    CONF_SELF_CONSUMPTION_BONUS,
    CONF_SETUP_AT,
    CONF_STANDING_CHARGE,
    HEATING_GAS,
    HEATING_NONE,
    VALUE_COMBUSTION_CONSUMPTION,
    VALUE_EV_CONSUMPTION,
    VALUE_PRICE,
    VALUE_PRICE_ENTITY,
    VALUE_REIMBURSEMENT,
    VALUE_SCOP,
    VALUE_TARIFF,
)

# The values each category asks for. They have an average for the time before
# the setup, and a current value with its own timeline after it.
CATEGORY_VALUES: dict[str, tuple[str, ...]] = {
    CATEGORY_HEAT_PUMP: (VALUE_PRICE, VALUE_SCOP, VALUE_TARIFF),
    CATEGORY_WALLBOX: (
        VALUE_EV_CONSUMPTION,
        VALUE_COMBUSTION_CONSUMPTION,
        VALUE_PRICE,
        VALUE_TARIFF,
        VALUE_REIMBURSEMENT,
    ),
}


def _numbers(data: Any) -> dict[str, float]:
    if not isinstance(data, Mapping):
        return {}
    return {
        key: float(value)
        for key, value in cast(Mapping[str, Any], data).items()
        if isinstance(value, int | float) and not isinstance(value, bool)
    }


@dataclass(frozen=True, slots=True)
class CategoryConfig:
    """What the user entered for one category."""

    category: str
    investment: float | None = None
    battery_investment: float | None = None
    """The PV plant's battery on its own, beside the plant's investment."""
    meters: tuple[str, ...] = ()
    heat_meters: tuple[str, ...] = ()
    heating: str = HEATING_GAS
    comparison: str = COMPARISON_COMBUSTION
    """What the electric car is compared with."""
    setup_at: float = 0.0
    before: Mapping[str, float] = field(default_factory=dict[str, float])
    current: Mapping[str, float] = field(default_factory=dict[str, float])
    price_entity: str | None = None
    recompute: float | None = None
    bonus: float | None = None
    """The PV plant's self-consumption bonus per kWh, if it earns one."""
    bonus_until: str | None = None
    """The bonus's last day, as an ISO date."""

    @classmethod
    def from_data(cls, category: str, data: Mapping[str, Any]) -> CategoryConfig:
        """Create from subentry data."""
        investment = data.get(CONF_INVESTMENT)
        battery = data.get(CONF_BATTERY_INVESTMENT)
        current: Mapping[str, Any] = data.get(CONF_CURRENT) or {}
        recompute = data.get(CONF_RECOMPUTE)
        bonus = data.get(CONF_SELF_CONSUMPTION_BONUS)
        return cls(
            category=category,
            investment=float(investment) if investment is not None else None,
            battery_investment=float(battery) if battery is not None else None,
            meters=tuple(data.get(CONF_METERS, ())),
            heat_meters=tuple(data.get(CONF_HEAT_METERS, ())),
            heating=data.get(CONF_HEATING, HEATING_GAS),
            comparison=data.get(CONF_COMPARISON, COMPARISON_COMBUSTION),
            setup_at=float(data.get(CONF_SETUP_AT, 0.0)),
            before=_numbers(data.get(CONF_BEFORE)),
            current=_numbers(current),
            price_entity=current.get(VALUE_PRICE_ENTITY) or None,
            recompute=float(recompute) if recompute is not None else None,
            bonus=float(bonus) if bonus else None,
            bonus_until=data.get(CONF_BONUS_UNTIL) or None,
        )

    @property
    def total_investment(self) -> float | None:
        """Return what the category cost: a PV plant with its battery."""
        if self.investment is None and self.battery_investment is None:
            return None
        return (self.investment or 0.0) + (self.battery_investment or 0.0)

    @property
    def values(self) -> tuple[str, ...]:
        """Return the keys of the values this category asks for."""
        return CATEGORY_VALUES.get(self.category, ())

    @property
    def is_compared(self) -> bool:
        """Return whether the category is compared with what it replaced.

        Only then does it save. A heat pump without a former heating, as in a
        new build, still has its heat, seasonal COP, and heat price; an
        electric car without a combustion car its charging costs and mix, and
        a saving only when its charging is reimbursed.
        """
        if self.category == CATEGORY_HEAT_PUMP:
            return self.heating != HEATING_NONE
        if self.category == CATEGORY_WALLBOX:
            return self.comparison != COMPARISON_NONE or self.is_reimbursed
        return True

    @property
    def is_reimbursed(self) -> bool:
        """Return whether an employer pays for the car's charging.

        Its reimbursement is income, so a car compared with nothing saves too.
        """
        return self.category == CATEGORY_WALLBOX and any(
            values.get(VALUE_REIMBURSEMENT) for values in (self.before, self.current)
        )

    @property
    def fingerprint(self) -> str:
        """Identify the settings that change the computed past.

        Current values and investments are left out: they apply from now on.
        Meters, the former heating, and the averages before the setup change
        what was computed, so the category is computed again.
        """
        # Paired electricity and heat meters are matched by position.
        paired = len(self.heat_meters) > 1
        relevant = {
            "meters": list(self.meters) if paired else sorted(self.meters),
            "heat_meters": (
                list(self.heat_meters) if paired else sorted(self.heat_meters)
            ),
            "heating": self.heating,
            # Only when set, so that the cars compared as before keep their past.
            **(
                {"comparison": self.comparison}
                if self.comparison != COMPARISON_COMBUSTION
                else {}
            ),
            "setup_at": self.setup_at,
            "before": dict(sorted(self.before.items())),
            "recompute": self.recompute,
        }
        return settings_hash(relevant)


@dataclass(slots=True)
class CategoryState:
    """The persisted progress of one category."""

    fingerprint: str = ""
    household: str | None = None
    """The household's fingerprint the past was computed with."""
    heating: str | None = None
    """The former heating the timelines were recorded for."""
    comparison: str | None = None
    """The car comparison the timelines were recorded for."""
    setup_at: float | None = None
    """The setup timestamp the timelines were recorded for."""
    data_start: float | None = None
    heat_start: float | None = None
    """First hour of heat data; None without heat meters or data."""
    battery_start: float | None = None
    """First hour the PV plant's battery charged or gave; None without one."""
    next_hour: float | None = None
    """Start of the next hour to compute; None before the past is computed."""
    past_until: float | None = None
    """End of the past being computed; its figures count once next_hour is there."""
    saving: float = 0.0
    last_prices: dict[str, float] = field(default_factory=dict[str, float])
    """Last electricity price per grid import meter, to bridge gaps."""
    measured_heat: float = 0.0
    measured_electricity: float = 0.0
    estimated: bool = False
    """Whether some heat was estimated instead of measured."""
    totals: dict[str, float] = field(default_factory=dict[str, float])
    """Cumulative heat, distance, and the alternative's costs."""
    timelines: dict[str, Timeline] = field(default_factory=dict[str, Timeline])

    def reset(self, fingerprint: str) -> None:
        """Forget the computed past, keeping the timelines of current values."""
        self.fingerprint = fingerprint
        self.data_start = None
        self.heat_start = None
        self.battery_start = None
        self.next_hour = None
        self.past_until = None
        self.saving = 0.0
        self.last_prices = {}
        self.measured_heat = 0.0
        self.measured_electricity = 0.0
        self.estimated = False
        self.totals = {}

    @property
    def computing_past(self) -> bool:
        """Return whether the past is still being computed."""
        return _computing_past(self.next_hour, self.past_until)

    def timeline(self, key: str) -> Timeline:
        """Return the timeline of a value, creating it if needed."""
        return self.timelines.setdefault(key, Timeline())

    def as_dict(self) -> dict[str, Any]:
        """Return the state for storage."""
        return {
            "fingerprint": self.fingerprint,
            "household": self.household,
            "heating": self.heating,
            "comparison": self.comparison,
            "setup_at": self.setup_at,
            "data_start": self.data_start,
            "heat_start": self.heat_start,
            "battery_start": self.battery_start,
            "next_hour": self.next_hour,
            "past_until": self.past_until,
            "saving": self.saving,
            "last_prices": self.last_prices,
            "measured_heat": self.measured_heat,
            "measured_electricity": self.measured_electricity,
            "estimated": self.estimated,
            "totals": self.totals,
            "timelines": {
                key: timeline.as_list() for key, timeline in self.timelines.items()
            },
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> CategoryState:
        """Restore the state from storage."""
        return cls(
            fingerprint=data.get("fingerprint", ""),
            household=data.get("household"),
            heating=data.get("heating"),
            comparison=data.get("comparison"),
            setup_at=data.get("setup_at"),
            data_start=data.get("data_start"),
            heat_start=data.get("heat_start"),
            battery_start=data.get("battery_start"),
            next_hour=data.get("next_hour"),
            past_until=data.get("past_until"),
            saving=float(data.get("saving", 0.0)),
            last_prices=dict(data.get("last_prices", {})),
            measured_heat=float(data.get("measured_heat", 0.0)),
            measured_electricity=float(data.get("measured_electricity", 0.0)),
            estimated=bool(data.get("estimated", False)),
            totals=_numbers(data.get("totals")),
            timelines={
                key: Timeline.from_list(points)
                for key, points in data.get("timelines", {}).items()
            },
        )


@dataclass(frozen=True, slots=True)
class HouseholdConfig:
    """What the user entered for the household, all optional."""

    standing_charge: float | None = None
    recompute: float | None = None

    @classmethod
    def from_options(cls, options: Mapping[str, Any]) -> HouseholdConfig:
        """Create from the config entry's options."""
        numbers = _numbers(options)
        return cls(
            standing_charge=numbers.get(CONF_STANDING_CHARGE),
            recompute=numbers.get(CONF_RECOMPUTE),
        )


@dataclass(slots=True)
class HouseholdState:
    """The persisted progress of the household."""

    fingerprint: str = ""
    data_start: float | None = None
    next_hour: float | None = None
    """Start of the next hour to compute; None before the past is computed."""
    past_until: float | None = None
    """End of the past being computed; its figures count once next_hour is there."""
    totals: dict[str, float] = field(default_factory=dict[str, float])
    """Cumulative value of each figure, keyed like household_hour's result."""
    last_prices: dict[str, float] = field(default_factory=dict[str, float])
    standing_charge: Timeline = field(default_factory=Timeline)
    debts: dict[str, float] = field(default_factory=dict[str, float])
    """What meters reported beyond the household, to be paid back by "other"."""
    recent_prices: list[list[float]] = field(default_factory=list[list[float]])
    """Start and mean price of the hours of the last seven days."""
    levels: dict[str, float] = field(default_factory=dict[str, float])
    """Start of the last hour of each price level, cheap or expensive."""
    battery: dict[str, float] = field(default_factory=dict[str, float])
    """What the batteries hold by origin and its cost, as battery_hour keeps it."""

    def reset(self, fingerprint: str) -> None:
        """Forget the computed past, keeping the standing charge's timeline."""
        self.fingerprint = fingerprint
        self.data_start = None
        self.next_hour = None
        self.past_until = None
        self.totals = {}
        self.last_prices = {}
        self.debts = {}
        self.recent_prices = []
        self.levels = {}
        self.battery = {}

    @property
    def computing_past(self) -> bool:
        """Return whether the past is still being computed."""
        return _computing_past(self.next_hour, self.past_until)

    def as_dict(self) -> dict[str, Any]:
        """Return the state for storage."""
        return {
            "fingerprint": self.fingerprint,
            "data_start": self.data_start,
            "next_hour": self.next_hour,
            "past_until": self.past_until,
            "totals": self.totals,
            "last_prices": self.last_prices,
            "standing_charge": self.standing_charge.as_list(),
            "debts": self.debts,
            "recent_prices": self.recent_prices,
            "levels": self.levels,
            "battery": self.battery,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> HouseholdState:
        """Restore the state from storage."""
        return cls(
            fingerprint=data.get("fingerprint", ""),
            data_start=data.get("data_start"),
            next_hour=data.get("next_hour"),
            past_until=data.get("past_until"),
            totals=_numbers(data.get("totals")),
            last_prices=_numbers(data.get("last_prices")),
            standing_charge=Timeline.from_list(data.get("standing_charge", [])),
            debts=_numbers(data.get("debts")),
            recent_prices=[list(row) for row in data.get("recent_prices", [])],
            levels=_numbers(data.get("levels")),
            battery=_numbers(data.get("battery")),
        )


def _computing_past(next_hour: float | None, past_until: float | None) -> bool:
    """Return whether the past up to past_until is not computed yet.

    The past is computed in chunks, and each chunk is kept, so that a restart
    continues where it stopped. Its figures count only once it is complete.
    """
    if next_hour is None:
        return True
    return past_until is not None and next_hour < past_until


def settings_hash(relevant: Mapping[str, Any]) -> str:
    """Return a short hash of settings that change the computed past."""
    encoded = json.dumps(relevant, sort_keys=True).encode()
    return hashlib.sha256(encoded).hexdigest()[:16]


@dataclass(frozen=True, slots=True)
class BatteryResult:
    """The battery's part of the PV plant: its saving and payback."""

    saving: float
    investment: float | None
    per_year: float | None
    payback: float | None
    years_left: float | None
    counting_since: datetime


@dataclass(frozen=True, slots=True)
class BonusResult:
    """The self-consumption bonus's part of the PV plant's saving."""

    saving: float
    per_year: float | None


@dataclass(frozen=True, slots=True)
class CategoryResult:
    """What the sensors and the card show for one category."""

    category: str
    calculating: bool
    saving: float | None = None
    investment: float | None = None
    payback: float | None = None
    per_year: float | None = None
    years_left: float | None = None
    annual_return: float | None = None
    counting_since: datetime | None = None
    yearly_from: datetime | None = None
    price: float | None = None
    """The gas, oil, or fuel price in effect now."""
    heating: str | None = None
    heat_estimated: bool | None = None
    compared: bool = True
    """Whether it saves: without a comparison it stays out of the balance."""
    battery: BatteryResult | None = None
    """The PV plant's battery, whose saving is part of the plant's."""
    bonus: BonusResult | None = None
    """The PV plant's self-consumption bonus, part of its saving."""

    @property
    def balance_ready(self) -> bool:
        """Return whether this category can take part in the overall balance."""
        return not self.calculating and self.saving is not None

    @property
    def balance(self) -> float | None:
        """Return the saving minus the investment, once the saving is known."""
        if not self.balance_ready:
            return None
        return (self.saving or 0.0) - (self.investment or 0.0)


@dataclass(frozen=True, slots=True)
class PaybackData:
    """Coordinator data: one result per category, keyed by subentry id."""

    categories: dict[str, CategoryResult] = field(
        default_factory=dict[str, CategoryResult]
    )

    @property
    def _compared(self) -> list[CategoryResult]:
        """Return the categories that save; only they take part in the balance."""
        return [result for result in self.categories.values() if result.compared]

    @property
    def balance(self) -> float | None:
        """Return all savings minus all investments.

        Unknown while any category is still calculating or has no data yet.
        """
        results = self._compared
        if not results or not all(result.balance_ready for result in results):
            return None
        return sum(
            (result.saving or 0.0) - (result.investment or 0.0) for result in results
        )

    @property
    def saved(self) -> float:
        """Return all savings so far."""
        return sum(result.saving or 0.0 for result in self._compared)

    @property
    def invested(self) -> float:
        """Return all investments."""
        return sum(result.investment or 0.0 for result in self._compared)

    @property
    def per_year(self) -> float | None:
        """Return all yearly savings, once every category has a yearly figure."""
        yearly = [result.per_year for result in self._compared]
        if self.balance is None or None in yearly:
            return None
        return sum(value or 0.0 for value in yearly)

    @property
    def payback(self) -> float | None:
        """Return the share of all investments the savings have covered, in percent."""
        if self.balance is None or self.invested <= 0:
            return None
        return self.saved / self.invested * 100

    @property
    def years_left(self) -> float | None:
        """Return the years until all savings cover all investments.

        At the yearly savings, as for each category; None once the balance is
        in the plus, or while there is no yearly figure to go by.
        """
        balance, per_year = self.balance, self.per_year
        if balance is None or balance >= 0 or per_year is None or per_year <= 0:
            return None
        return -balance / per_year
