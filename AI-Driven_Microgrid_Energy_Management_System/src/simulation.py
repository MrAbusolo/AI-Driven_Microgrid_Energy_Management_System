import pandas as pd

from solar import Solar
from wind import Wind
from battery import Battery
from load import Load
from grid import Grid
from micro_grid import MicroGrid
from economics import Economics
from ev import EV

from visualization import (
    plot_ev_charging,
    plot_power_energy,
    plot_battery_states,
    create_results_table,
    plot_economics_pie,
    show_plots
)

wind_speed_profile = [9, 9, 10, 10, 9, 8, 7, 6, 5, 4, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 9, 9]


solar_irradiance_profile  = pd.read_csv("data/solar_profile.csv")["irradiance_w_m2"].tolist()
load_demand_profile       = pd.read_csv("data/load_profile.csv")["load_kw"].tolist()
electricity_price_profile = pd.read_csv("data/electricity_prices.csv")["price_usd_per_kwh"].tolist()


microgrid = MicroGrid(
    name="Test MicroGrid",
    solar=Solar(
        name="Test Solar",
        rated_power=300,
        irradiance=solar_irradiance_profile[0],
        temperature=300,
    ),
    wind=Wind(
        air_density=1.225,
        swept_area=50,
        wind_speed=wind_speed_profile[0],
        power_coefficient=0.4,
        rated_power=95.0,
        cut_in_speed=3.0,
        cut_out_speed=25.0,
    ),
    battery=Battery(
        max_capacity=500,
        current_stored_energy=350,
        state_of_charge=50,
        charging_power=100,
        discharging_power=100,
        efficiency=90,
        depth_of_discharge=1 - 50 / 100,
        state_of_health=100,
        state_of_power=90,
        C_rate=1,
    ),
    load=Load(
        name="Test Load",
        current_power_demand=load_demand_profile[0],
    ),
    grid=Grid(
        name="Test Grid",
        electricity_price=0.15,
        max_import_power=100,
        max_export_power=100,
    ),
    ev=EV(
        battery_capacity=75,
        current_battery_energy=20,
        target_charge=60,
        arrival_time=18,
        departure_time=8,
        max_charging_power=11,
        is_connected=False,
    )
)


hours = []
solar_power_data = []
wind_power_data = []
load_demand_data = []
battery_energy_data = []
battery_soc_data = []
battery_soh_data = []
battery_sop_data = []
ev_energy_data = []

economics = Economics(export_rate_factor=0.8)


for hour in range(24):
    microgrid.solar.irradiance = solar_irradiance_profile[hour]
    microgrid.wind.wind_speed = wind_speed_profile[hour]
    microgrid.load.current_power_demand = load_demand_profile[hour]

    print(f"--- Hour {hour + 1} ---")
    net_power, charged, discharged, throughput, grid_import, grid_export = microgrid.time_step(dt_hours=1.0, current_hour=hour + 1)

    economics.update(hour + 1, grid_import, grid_export, microgrid.grid.electricity_price)

    hours.append(hour + 1)
    solar_power_data.append(microgrid.solar.calculate_power())
    wind_power_data.append(microgrid.wind.calculate_power())
    load_demand_data.append(microgrid.load.calculate_power_demand())
    battery_energy_data.append(microgrid.battery.current_stored_energy)
    battery_soc_data.append(microgrid.battery.state_of_charge)
    battery_soh_data.append(microgrid.battery.state_of_health)
    battery_sop_data.append(
        microgrid.battery.calculate_dynamic_charging_power() if net_power > 0
        else microgrid.battery.calculate_dynamic_discharging_power()
    )
    ev_energy_data.append(microgrid.ev.current_battery_energy if microgrid.ev else 0)

economics.summary()

plot_economics_pie(economics.total_import_cost, economics.total_export_revenue, economics.hourly_log, battery_energy_data)

plot_power_energy(
    hours,
    solar_power_data,
    wind_power_data,
    load_demand_data,
    battery_energy_data,
)

plot_battery_states(
    hours,
    battery_soc_data,
    battery_soh_data,
    battery_sop_data,
)

create_results_table(
    hours,
    solar_power_data,
    wind_power_data,
    load_demand_data,
    battery_energy_data,
    battery_soc_data,
    battery_soh_data,
    battery_sop_data,
)


plot_ev_charging(
    hours, 
    ev_energy_data, 
    target_charge = microgrid.ev.target_charge,
    arrival_time = microgrid.ev.arrival_time, 
    departure_time = microgrid.ev.departure_time
    )


show_plots()
