"""Full-map Modbus RTU coordinator for SAVE and legacy CD4.

Read all eligible registers every refresh. No rotating cursor, no overlapping
sweeps. Adjacent addresses of the same function code are read in blocks.
"""
from __future__ import annotations

import logging
import time
from datetime import timedelta
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .derived import compute_derived
from .model_identity import read_save_model_name
from .airflow import update_save_airflow

_LOGGER = logging.getLogger(__name__)
POLL_SECONDS = 30  # Default RTU interval; can be overridden by entry options.
MAX_BLOCK_WORDS = 12
DEPENDENCIES = {
    "filter_time_remaining_s": ("time_to_filter_replacement",),
    "filter_time_remaining_days": ("time_to_filter_replacement",),
    "filter_time_remaining_months": ("time_to_filter_replacement",),
    "next_filter_change_status": ("time_to_filter_replacement", "filter_alarm", "filter_warning_alarm"),
    "next_filter_change_bucket": ("time_to_filter_replacement",),
    "next_filter_change": ("time_to_filter_replacement", "filter_alarm", "filter_warning_alarm"),
    "active_season": ("summer_winter_operation_1_0",),
    "iaq_level_text": ("iaq_level",),
    "regulation_mode_text": ("supply_air_room_exhaust_reg",),
    "mode_status_text": ("mode_status_register", "manual_mode_command_register"),
    "exhaust_air_flow_rate": ("extractor_fan_pwr_fact",),
    "supply_air_flow_rate": ("supply_air_fan_pwr_fact",),
}


# Consecutive blocks without any answer (timeout / lost link) before the sweep
# is aborted. With a 10 s response timeout a dead RS485 bus is detected after
# about 20 s instead of trying every register on its own (several minutes).
NO_RESPONSE_ABORT_AFTER = 2


def _is_no_response(exc: Exception) -> bool:
    """The unit or bus did not answer, as opposed to a Modbus exception reply."""
    if isinstance(exc, TimeoutError):
        return True
    name = type(exc).__name__.lower()
    message = str(exc).lower()
    return "timeout" in name or "timeout" in message or "connection lost" in message


def _is_serial_port_unavailable(exc: Exception) -> bool:
    """Only classify transport-open failures, not Modbus register exceptions."""
    message = str(exc).lower()
    return "could not open serial port" in message or "cannot open serial port" in message


def _width(reg):
    return 2 if reg.data_type == "uint32" else 1


def _build_blocks(registers):
    """Only join exactly adjacent addresses; never read unlisted gap registers."""
    ordered = sorted(registers, key=lambda r: (r.input_type, r.address))
    blocks = []
    for reg in ordered:
        if blocks:
            prev = blocks[-1]
            last = prev[-1]
            size = reg.address + _width(reg) - prev[0].address
            if (reg.input_type == last.input_type
                    and reg.address == last.address + _width(last)
                    and size <= MAX_BLOCK_WORDS):
                prev.append(reg)
                continue
        blocks.append([reg])
    return tuple(tuple(b) for b in blocks)


class SerialModbusCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, client, model, scan_interval_s=POLL_SECONDS):
        self.client = client
        self.model = model
        self._values = {}
        self._airflow_override = None
        self._failed = set()
        self._cycles = 0
        self._startup_serial_failure_logged = False
        self._registers = tuple(model.REGISTERS)
        self._blocks = _build_blocks(self._registers)
        super().__init__(hass, _LOGGER, name=f"Systemair Modbus RTU {model.model_id} full",
                         update_interval=timedelta(seconds=max(10, int(scan_interval_s))))

    def _report_serial_unavailable(self, exc: Exception) -> None:
        """Startup race is informational once; later failures remain warnings."""
        if self._cycles == 0 and not self._startup_serial_failure_logged:
            self._startup_serial_failure_logged = True
            _LOGGER.info("Modbus RTU serial port not ready during initial read; next scheduled update will retry: %s", exc)
        else:
            _LOGGER.warning("Modbus RTU serial port unavailable; aborting sweep: %s", exc)

    async def _async_update_data(self):
        if not self._registers:
            raise UpdateFailed("No eligible model registers")
        started = time.monotonic()
        # SAVE identifies itself using an ASCII holding-register range.
        # CD4 has a normal numeric system_type register in its model map.
        if self.model.model_id == "save":
            model_name = await read_save_model_name(
                self.client, self.model, self._values.get("system_type")
            )
            if model_name:
                self._values["system_type"] = model_name
            update_save_airflow(self.model, self._values.get("system_type"), self._airflow_override)
        failures = set()
        requests = 0
        ok_this_sweep = 0
        no_response_in_a_row = 0

        def _no_response(reg_or_block_keys, exc):
            """Forget values that did not answer; abort when the bus looks dead."""
            nonlocal no_response_in_a_row
            no_response_in_a_row += 1
            for key in reg_or_block_keys:
                self._values.pop(key, None)
                failures.add(key)
            if no_response_in_a_row >= NO_RESPONSE_ABORT_AFTER:
                _LOGGER.warning("Modbus RTU: no response from the unit (%s); aborting sweep", exc)
                raise UpdateFailed("Modbus RTU: no response from the unit") from exc

        for block in self._blocks:
            try:
                requests += 1
                values = await self.client.read_block(block)
                for key, value in values.items():
                    self._values[key] = value
                ok_this_sweep += len(values)
                no_response_in_a_row = 0
            except Exception as exc:
                if _is_serial_port_unavailable(exc):
                    # A disconnected serial port cannot be repaired by 98 single reads.
                    self._report_serial_unavailable(exc)
                    raise UpdateFailed("Modbus RTU serial port unavailable") from exc
                if _is_no_response(exc):
                    # No answer at all: single reads would each wait for the
                    # same timeout. Skip the block (as Modbus TCP does).
                    _LOGGER.warning("Modbus RTU block read at %s (%s) got no response: %s",
                                    block[0].address, block[0].input_type, exc)
                    _no_response([reg.key for reg in block], exc)
                    continue
                # The unit answered with an error: a failed block must not
                # hide healthy registers in that block.
                _LOGGER.warning("Modbus RTU block read failed at %s (%s): %s; trying singles",
                                block[0].address, block[0].input_type, exc)
                for reg in block:
                    try:
                        requests += 1
                        self._values[reg.key] = await self.client.read_register(reg)
                        ok_this_sweep += 1
                        no_response_in_a_row = 0
                    except Exception as individual_exc:
                        if _is_serial_port_unavailable(individual_exc):
                            self._report_serial_unavailable(individual_exc)
                            raise UpdateFailed("Modbus RTU serial port unavailable") from individual_exc
                        _LOGGER.warning("Modbus RTU register %s addr=%s failed: %s",
                                        reg.key, reg.address, individual_exc)
                        if _is_no_response(individual_exc):
                            _no_response([reg.key], individual_exc)
                        else:
                            self._values.pop(reg.key, None)
                            failures.add(reg.key)
        self._failed = failures
        self._cycles += 1
        if ok_this_sweep == 0:
            # Not a single register answered (unit or RS485 link down): fail the
            # poll so entities become unavailable instead of showing derived
            # values computed from missing data.
            raise UpdateFailed("Modbus RTU: no register answered in this sweep")
        result = dict(self._values)
        result.update(compute_derived(self.model, result, dependencies=DEPENDENCIES))
        result.update({
            "serial_registers_total": len(self._registers),
            "serial_registers_attempted": len(self._registers),
            "serial_registers_ok": sum(r.key in self._values for r in self._registers),
            "serial_registers_failed": len(failures),
            "serial_sweep_percent": 100,
            "serial_sweep_seconds": round(time.monotonic() - started, 2),
            "serial_requests_per_sweep": requests,
        })
        self._update_register_plan()
        return result

    def _update_register_plan(self) -> None:
        """Skip generation-inapplicable legacy registers after EC detection."""
        registers_for_data = getattr(self.model, "registers_for_data", None)
        if registers_for_data is None:
            return
        planned = tuple(registers_for_data(self._values))
        if planned == self._registers:
            return
        self._registers = planned
        self._blocks = _build_blocks(self._registers)
        planned_keys = {reg.key for reg in planned}
        all_keys = {reg.key for reg in self.model.REGISTERS}
        for key in all_keys - planned_keys:
            self._values.pop(key, None)
