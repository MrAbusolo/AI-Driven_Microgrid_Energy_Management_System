class Battery:
    def __init__(
        self,
        max_capacity: float,
        current_stored_energy: float,
        state_of_charge: float,
        charging_power: float,
        discharging_power: float,
        efficiency: float,
        depth_of_discharge: float,
        state_of_health: float,
        state_of_power: float,
        C_rate: float,
    ):
        self.max_capacity = max_capacity                    # kWh — physical size of the battery
        self.current_stored_energy = current_stored_energy  # kWh — energy currently stored
        self.state_of_charge = state_of_charge              # % — current charge level
        self.charging_power = charging_power                # kW — max hardware charging rate
        self.discharging_power = discharging_power          # kW — max hardware discharging rate
        self.efficiency = efficiency                        # % — round-trip efficiency
        self.depth_of_discharge = depth_of_discharge        # % — allowed discharge depth
        self.state_of_health = state_of_health              # % — battery health (100=new, 80=EOL)
        self.state_of_power = state_of_power                # % — rated power capability
        self.C_rate = C_rate                                # C — nominal C-rate

    def __str__(self):
        return (
            f"Battery("
            f"max_capacity={self.max_capacity} kWh, "
            f"current_stored_energy={self.current_stored_energy:.2f} kWh, "
            f"state_of_charge={self.state_of_charge:.2f}%, "
            f"charging_power={self.charging_power} kW, "
            f"discharging_power={self.discharging_power} kW, "
            f"efficiency={self.efficiency}%, "
            f"depth_of_discharge={self.depth_of_discharge}%, "
            f"state_of_health={self.state_of_health:.2f}%, "
            f"state_of_power={self.state_of_power}%, "
            f"C_rate={self.C_rate}"
            f")"
        )

    # -------------------------------------------------------------------------
    # State calculations
    # -------------------------------------------------------------------------

    def calculate_effective_capacity(self) -> float:
        """Usable capacity shrinks as the battery ages (SOH degrades)."""
        return self.max_capacity * (self.state_of_health / 100)

    def calculate_available_storage_energy(self) -> float:
        """How much more energy the battery can still accept right now."""
        return self.calculate_effective_capacity() - self.current_stored_energy

    def calculate_usable_discharging_energy(self) -> float:
        """Energy deliverable out, accounting for efficiency loss."""
        return self.current_stored_energy * (self.efficiency / 100)

    def calculate_state_of_charge(self) -> float:
        """SOC as a percentage of effective (health-adjusted) capacity."""
        effective = self.calculate_effective_capacity()
        if effective <= 0:
            return 0.0
        return (self.current_stored_energy / effective) * 100

    def calculate_depth_of_discharge(self) -> float:
        """DOD is simply 100% minus SOC."""
        return 100 - self.calculate_state_of_charge()

    def calculate_state_of_health(self) -> float:
        return self.state_of_health

    def calculate_state_of_power(self) -> float:
        return self.state_of_power

    def calculate_C_rate(self, power: float) -> float:
        """Instantaneous C-rate for a given power draw or input."""
        if self.max_capacity <= 0:
            return 0.0
        return power / self.max_capacity

    def calculate_equivalent_full_cycles(self, energy_throughput: float) -> float:
        """Convert total energy cycled into equivalent full charge-discharge cycles."""
        return energy_throughput / (2 * self.max_capacity)

    # -------------------------------------------------------------------------
    # Dynamic power limits — SOC-aware and SOH-aware
    # -------------------------------------------------------------------------

    def calculate_dynamic_charging_power(self) -> float:
        """
        Charging power limit as a function of SOC and SOH.

        Shape: high when empty (easy to accept charge), tapers toward full.
        Uses inverted parabola: -4x(1-x)+1 = 1 at x=0 and x=1, dips at x=0.5.
        Reflects real CC-CV charging profile where charging slows near full.
        SOH factor: a degraded battery can handle less power overall.
        """
        x = self.state_of_charge / 100
        SOC_factor = -4 * x * (1 - x) + 1
        SOH_factor = self.state_of_health / 100
        return self.state_of_power * SOC_factor * SOH_factor

    def calculate_dynamic_discharging_power(self) -> float:
        """
        Discharging power limit as a function of SOC and SOH.

        Shape: zero at empty and full, peaks at 50% SOC.
        Uses parabola: 4x(1-x) = 0 at x=0 and x=1, peaks at x=0.5.
        Prevents deep over-discharge and limits power when nearly empty.
        SOH factor: a degraded battery can handle less power overall.
        """
        x = self.state_of_charge / 100
        SOC_factor = 4 * x * (1 - x)
        SOH_factor = self.state_of_health / 100
        return self.state_of_power * SOC_factor * SOH_factor

    # -------------------------------------------------------------------------
    # Degradation model
    # -------------------------------------------------------------------------

    def update_state_of_health(self, energy_throughput: float, power: float = 0.0):
        """
        Realistic degradation model with three stress factors:

        Factor 1 — Base throughput degradation:
            Every kWh cycled causes fixed wear. base_rate = 0.0005% SOH per kWh.

        Factor 2 — Depth of Discharge (DOD) stress:
            Deep cycling causes more wear than shallow cycling.
            DOD=1.0 (full cycle) degrades 2x faster than DOD=0.1 (shallow).
            dod_factor = 1 + DOD  →  range: 1.0 to 2.0

        Factor 3 — C-rate stress:
            Fast charging/discharging causes heat and lithium plating.
            No penalty below 0.5C. Above 0.5C: c_rate_factor = 1 + (C - 0.5)
            Example: 1C → 1.5x stress, 2C → 2.5x stress.

        Combined:
            degradation = base_rate × throughput × dod_factor × c_rate_factor

        End-of-life floor: SOH clamped at 80% (industry standard).
        """
        base_rate = 0.0005

        # Factor 2: DOD — how deeply was the battery cycled this step?
        dod = self.calculate_depth_of_discharge() / 100     # 0.0 to 1.0
        dod_factor = 1.0 + dod                              # 1.0 to 2.0

        # Factor 3: C-rate — how fast is power flowing vs capacity?
        if power > 0 and self.max_capacity > 0:
            current_c_rate = power / self.max_capacity
        else:
            current_c_rate = 0.0
        c_rate_factor = 1.0 + max(0.0, current_c_rate - 0.5)

        # Apply combined degradation
        degradation = base_rate * energy_throughput * dod_factor * c_rate_factor
        self.state_of_health -= degradation

        # Hard floor — battery retired at 80% SOH
        if self.state_of_health < 80:
            self.state_of_health = 80

    # -------------------------------------------------------------------------
    # Charge and discharge actions
    # -------------------------------------------------------------------------

    def charge_battery(self, requested_energy: float):
        """
        Charge with up to requested_energy kWh.
        Respects available storage space, updates SOC and SOH.
        """
        available = self.calculate_available_storage_energy()
        if available <= 0:
            print("Battery is full — charging not possible.")
            return
        energy_added = min(requested_energy, available)
        self.current_stored_energy += energy_added
        self.state_of_charge = self.calculate_state_of_charge()
        self.update_state_of_health(energy_added)

    def discharge_battery(self, requested_energy: float):
        """
        Discharge up to requested_energy kWh.
        Respects stored energy floor, updates SOC.
        """
        if self.current_stored_energy <= 0:
            print("Battery is empty — discharging not possible.")
            return
        energy_removed = min(requested_energy, self.current_stored_energy)
        self.current_stored_energy -= energy_removed
        self.current_stored_energy = max(0.0, self.current_stored_energy)
        self.state_of_charge = self.calculate_state_of_charge()