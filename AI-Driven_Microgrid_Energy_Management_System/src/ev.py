class EV:
    def __init__(
        self,
        battery_capacity: float,
        current_battery_energy: float,
        target_charge: float,
        arrival_time: float,
        departure_time: float,
        max_charging_power: float,
        is_connected: bool = False,
    ):
        self.battery_capacity = battery_capacity            # kWh — total EV battery size
        self.current_battery_energy = current_battery_energy  # kWh — energy currently stored
        self.target_charge = target_charge                  # kWh — desired charge by departure
        self.arrival_time = arrival_time                    # hour — when EV plugs in (1–24)
        self.departure_time = departure_time                # hour — when EV must leave (1–24)
        self.max_charging_power = max_charging_power        # kW — onboard charger limit
        self.is_connected = is_connected                    # bool — currently plugged in?

        # Internal tracking
        self._initial_energy = current_battery_energy       # kWh — energy at arrival (for reporting)
        self._energy_from_solar = 0.0                       # kWh — how much came from solar excess
        self._energy_from_battery = 0.0                     # kWh — how much came from main battery
        self._energy_from_grid = 0.0                        # kWh — how much came from grid

    def __str__(self):
        soc = (self.current_battery_energy / self.battery_capacity * 100) if self.battery_capacity > 0 else 0
        return (
            f"EV("
            f"battery_capacity={self.battery_capacity} kWh, "
            f"current_battery_energy={self.current_battery_energy:.2f} kWh, "
            f"SOC={soc:.1f}%, "
            f"target_charge={self.target_charge} kWh, "
            f"arrival_time={self.arrival_time}h, "
            f"departure_time={self.departure_time}h, "
            f"max_charging_power={self.max_charging_power} kW, "
            f"is_connected={self.is_connected}"
            f")"
        )

    # -------------------------------------------------------------------------
    # Connection management
    # -------------------------------------------------------------------------

    def connect(self, current_hour: float):
        """Called when the EV arrives and plugs in."""
        self.is_connected = True
        self._initial_energy = self.current_battery_energy
        self._energy_from_solar = 0.0
        self._energy_from_battery = 0.0
        self._energy_from_grid = 0.0
        soc = (self.current_battery_energy / self.battery_capacity * 100) if self.battery_capacity > 0 else 0
        print(f"EV connected at hour {current_hour:.0f}. "
              f"Arrival SOC: {soc:.1f}% ({self.current_battery_energy:.1f} kWh). "
              f"Target: {self.target_charge} kWh by hour {self.departure_time}.")

    def disconnect(self, current_hour: float):
        """Called when the EV leaves. Prints a session summary."""
        self.is_connected = False
        soc = (self.current_battery_energy / self.battery_capacity * 100) if self.battery_capacity > 0 else 0
        target_met = self.current_battery_energy >= self.target_charge
        status = "TARGET MET" if target_met else "TARGET NOT MET"
        print(f"EV disconnected at hour {current_hour:.0f}. "
              f"Final SOC: {soc:.1f}% ({self.current_battery_energy:.1f} kWh). "
              f"[{status}]")
        print(f"  Charging breakdown — "
              f"Solar: {self._energy_from_solar:.2f} kWh | "
              f"Battery: {self._energy_from_battery:.2f} kWh | "
              f"Grid: {self._energy_from_grid:.2f} kWh")

    # -------------------------------------------------------------------------
    # State queries
    # -------------------------------------------------------------------------

    def energy_needed(self) -> float:
        """How much more energy is needed to reach the target charge."""
        return max(0.0, self.target_charge - self.current_battery_energy)

    def state_of_charge(self) -> float:
        """Current SOC as a percentage of battery capacity."""
        if self.battery_capacity <= 0:
            return 0.0
        return (self.current_battery_energy / self.battery_capacity) * 100

    def is_target_met(self) -> bool:
        """True if the EV has reached or exceeded its target charge."""
        return self.current_battery_energy >= self.target_charge

    def hours_remaining(self, current_hour: float) -> float:
        """
        Hours left until departure, handling overnight charging correctly.
        If departure_time < arrival_time, the EV stays overnight and departs
        the next day — so we add 24 to departure when calculating remaining time
        for hours after arrival.
        """
        if self.departure_time < self.arrival_time:
            # Overnight: e.g. arrival=18, departure=7 (next day)
            if current_hour >= self.arrival_time:
                return (self.departure_time + 24) - current_hour
            else:
                return self.departure_time - current_hour
        else:
            # Same day: e.g. arrival=8, departure=17
            return self.departure_time - current_hour

    # -------------------------------------------------------------------------
    # Smart charging
    # -------------------------------------------------------------------------

    def calculate_urgency_power(self, current_hour: float, dt_hours: float = 1.0) -> float:
        """
        Minimum power (kW) needed right now to still reach target by departure.

        urgency = energy_still_needed / hours_remaining

        This is capped at max_charging_power (onboard charger limit).
        Returns 0 if disconnected, already at target, or departure has passed.

        The urgency concept enables smart charging: when time is plentiful,
        the EV accepts only cheap/free energy. As the deadline approaches,
        urgency rises and the EV will use any available source including grid.
        """
        if not self.is_connected:
            return 0.0

        if self.is_target_met():
            return 0.0

        remaining = self.hours_remaining(current_hour)
        if remaining <= 0:
            return 0.0

        needed = self.energy_needed()
        urgency = needed / remaining
        return min(urgency, self.max_charging_power)

    def charge(self, available_power: float, dt_hours: float = 1.0, source: str = "unknown") -> float:
        """
        Charge the EV with up to available_power kW for dt_hours.

        Respects:
        - Onboard charger limit (max_charging_power)
        - Remaining energy needed (won't overshoot target)

        source: "solar", "battery", or "grid" — tracked for session reporting.
        Returns actual energy added (kWh).
        """
        if not self.is_connected:
            return 0.0

        needed = self.energy_needed()
        if needed <= 0:
            return 0.0

        # Cap by charger limit and by what's actually needed
        max_from_charger = self.max_charging_power * dt_hours
        actual_charge = min(available_power * dt_hours, max_from_charger, needed)
        actual_charge = max(0.0, actual_charge)

        self.current_battery_energy += actual_charge

        # Track source breakdown
        if source == "solar":
            self._energy_from_solar += actual_charge
        elif source == "battery":
            self._energy_from_battery += actual_charge
        elif source == "grid":
            self._energy_from_grid += actual_charge

        soc = self.state_of_charge()
        print(f"  EV charged {actual_charge:.2f} kWh from {source}. "
              f"Battery: {self.current_battery_energy:.2f} kWh ({soc:.1f}% SOC).")

        return actual_charge