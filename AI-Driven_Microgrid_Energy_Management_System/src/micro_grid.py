from ev import EV
from solar import Solar
from wind import Wind
from battery import Battery
from load import Load
from grid import Grid




class MicroGrid:
    def __init__(
        self,
        name: str,
        solar: Solar,
        wind: Wind,
        battery: Battery,
        load: Load,
        grid: Grid,
        ev: EV = None,
    ):
        self.name = name
        self.solar = solar
        self.wind = wind
        self.battery = battery
        self.load = load
        self.grid = grid
        self.ev = ev
    def __str__(self):
        return (
            f"MicroGrid("
            f"name={self.name}, "
            f"solar={self.solar}, "
            f"wind={self.wind}, "
            f"battery={self.battery}, "
            f"load={self.load}, "
            f"grid={self.grid}, "
            f"ev={self.ev}"
            f")"
        )

    def calculate_net_power(self):
        solar_power = self.solar.calculate_power()
        wind_power = self.wind.calculate_power()
        load_power = self.load.calculate_power_demand()

        net_power = solar_power + wind_power - load_power 

        if net_power > 0:

            print(
                f"Excess power of {net_power:.2f} kW can be stored "
                f"in the battery or exported to the grid."
            )

        elif net_power < 0:

            print(
                f"Deficit of {abs(net_power):.2f} kW needs to be "
                f"supplied by the battery or imported from the grid."
            )

        return net_power 


    def manage_energy(self, dt_hours: float = 1.0, current_hour: float = 0.0):



        net_power = self.calculate_net_power()
        efficiency = self.battery.efficiency / 100
        effective_capacity = self.battery.calculate_effective_capacity()


        remaining_power = 0
        charged_energy = 0
        discharged_energy = 0
        grid_import_kWh = 0
        grid_export_kWh = 0


        if net_power > 0:
            dynamic_charging_power = self.battery.calculate_dynamic_charging_power()

            available_storage_energy = effective_capacity - self.battery.current_stored_energy
            max_charging_power_by_capacity = available_storage_energy / dt_hours

            charging_power = min(
                net_power,
                dynamic_charging_power,
                max_charging_power_by_capacity
            )

            energy_added = charging_power * dt_hours * efficiency
            charged_energy = energy_added / efficiency
            self.battery.current_stored_energy += energy_added

            remaining_power = net_power - charging_power

            print(f"Battery charged with {energy_added:.2f} kWh.")

            if remaining_power > 0:
                grid_export_kWh = remaining_power * dt_hours
                print(f"Remaining excess {remaining_power:.2f} kW exported to grid.")
            else:
                print("Excess fully stored in battery.")

        elif net_power < 0:
            dynamic_discharging_power = self.battery.calculate_dynamic_discharging_power()

            required_power = abs(net_power)
            available_energy = self.battery.current_stored_energy

            max_discharging_power_by_energy = available_energy * efficiency / dt_hours

            discharging_power = min(
                required_power,
                dynamic_discharging_power,
                max_discharging_power_by_energy
            )

            energy_removed = discharging_power * dt_hours / efficiency
            discharged_energy = energy_removed * efficiency
            self.battery.current_stored_energy -= energy_removed

            remaining_power = required_power - discharging_power

            if self.battery.current_stored_energy < 0:
                self.battery.current_stored_energy = 0

            if available_energy <= 0:
                print("Battery is empty. No discharge possible.")
                grid_import_kWh = required_power * dt_hours
                print(f"Deficit of {required_power:.2f} kW imported from grid.")
            else:
                print(f"Battery discharged with {energy_removed:.2f} kWh.")

                if remaining_power > 0:
                    grid_import_kWh = remaining_power * dt_hours
                    print(f"Remaining deficit {remaining_power:.2f} kW imported from grid.")
                else:
                    print("Deficit fully covered by battery.")

        else:
            print("No battery or grid action needed.")
            remaining_power = 0

        self.battery.current_stored_energy = max(
            0,
            min(self.battery.current_stored_energy, effective_capacity)
        )

        self.battery.state_of_charge = (
            self.battery.current_stored_energy / effective_capacity
        ) * 100

        print(f"Battery stored energy: {self.battery.current_stored_energy:.2f} kWh")
        print(f"Battery SOC: {self.battery.state_of_charge:.2f}%")

        energy_throughput = charged_energy + discharged_energy
        self.battery.update_state_of_health(energy_throughput)


 
        if self.ev and self.ev.is_connected:
            urgency_power = self.ev.calculate_urgency_power(current_hour, dt_hours)

            if urgency_power > 0:
                
                if remaining_power > 0:

                    available_power_for_ev = min(remaining_power, urgency_power)
                    self.ev.charge(available_power_for_ev, dt_hours)

                    urgency_power -= available_power_for_ev
                    remaining_power -= available_power_for_ev

                if urgency_power > 0 and self.battery.state_of_charge > 50 :
                    available_power_for_ev = self.battery.calculate_dynamic_discharging_power()
                    available_power_for_ev = min(available_power_for_ev, urgency_power)
                    self.ev.charge(available_power_for_ev, dt_hours)
                    battery_energy_removed = available_power_for_ev * dt_hours / efficiency
                    self.battery.current_stored_energy -= battery_energy_removed
                    urgency_power -= available_power_for_ev

                if urgency_power > 0:
                    print("Battery is empty. No discharge is possible for EV, We will import from the grid.")
                    grid_import_kWh += urgency_power * dt_hours
                    self.ev.charge(urgency_power, dt_hours)

            else:
                print("EV is fully charged or not connected.")



        



                                
                




        return net_power, charged_energy, discharged_energy, energy_throughput, grid_import_kWh, grid_export_kWh


    def time_step(self, dt_hours: float, current_hour: float = 0.0):
        if self.ev is not None:

            if current_hour == self.ev.departure_time and self.ev.is_connected:
                self.ev.disconnect(current_hour)
            if current_hour == self.ev.arrival_time and not self.ev.is_connected:
                self.ev.connect(current_hour) 

        print(f"Time step of {dt_hours} hours:")
        result = self.manage_energy(dt_hours, current_hour)
        print()
        return result
    









        


