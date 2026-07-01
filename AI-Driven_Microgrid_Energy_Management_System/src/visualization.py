import os
import pandas as pd
import matplotlib.pyplot as plt



os.makedirs("simulations", exist_ok=True)


def plot_power_energy(hours, solar_power_data, wind_power_data, load_demand_data, battery_energy_data):
    plt.figure(figsize=(12, 6))

    plt.plot(hours, solar_power_data, label="Solar Power [kW]")
    plt.plot(hours, wind_power_data, label="Wind Power [kW]")
    plt.plot(hours, load_demand_data, label="Load Demand [kW]")
    plt.plot(hours, battery_energy_data, label="Battery Energy [kWh]")

    plt.xlabel("Hour")
    plt.ylabel("Value")
    plt.title("24-Hour Microgrid Power and Energy Simulation")
    plt.legend()
    plt.grid(True)

    plt.savefig("simulations/power_energy_results.png", dpi=300)


def plot_battery_states(hours, battery_soc_data, battery_soh_data, battery_sop_data):
    plt.figure(figsize=(12, 6))

    plt.plot(hours, battery_soc_data, label="Battery SOC [%]")
    plt.plot(hours, [100 - x for x in battery_soc_data], label="Battery DOD [%]")
    plt.plot(hours, battery_soh_data, label="Battery SOH [%]")
    plt.plot(hours, battery_sop_data, label="Battery SOP [%]")

    plt.xlabel("Hour")
    plt.ylabel("Percentage [%]")
    plt.title("Battery State Simulation")
    plt.legend()
    plt.grid(True)

    plt.savefig("simulations/battery_states.png", dpi=300)


def create_results_table(hours, solar_power_data, wind_power_data, load_demand_data,
                         battery_energy_data, battery_soc_data, battery_soh_data, battery_sop_data):

    results = pd.DataFrame({
        "Hour": hours,
        "Solar [kW]": solar_power_data,
        "Wind [kW]": wind_power_data,
        "Load [kW]": load_demand_data,
        "Battery [kWh]": battery_energy_data,
        "SOC [%]": battery_soc_data,
        "DOD [%]": [100 - x for x in battery_soc_data],
        "SOH [%]": battery_soh_data,
        "SOP [%]": battery_sop_data
    })

    fig, ax = plt.subplots(figsize=(12, 8))
    ax.axis("off")

    table = ax.table(
        cellText=results.round(2).values,
        colLabels=results.columns,
        loc="center"
    )

    table.auto_set_font_size(False)
    table.set_fontsize(10)
    table.scale(1.2, 1.5)

    plt.title("24-Hour Microgrid Simulation Results")

    plt.savefig(
        "simulations/microgrid_results_table.png",
        dpi=300,
        bbox_inches="tight"
    )

    return results


def plot_economics_pie(total_import_cost: float, total_export_revenue: float, hourly_log: list, battery_energy_data: list):
    net_cost = total_import_cost - total_export_revenue

    hours        = [e["hour"]           for e in hourly_log]
    import_costs = [e["import_cost"]    for e in hourly_log]
    export_revs  = [-e["export_revenue"] for e in hourly_log]   # negative = downward bar

    fig = plt.figure(figsize=(18, 10))
    fig.suptitle("Economics Analysis — 24-Hour Simulation", fontsize=15, fontweight="bold")

    # --- Top-left: pie chart ---
    ax_pie = fig.add_subplot(2, 2, 1)
    pie_labels = ["Import Cost", "Export Revenue"]
    pie_values = [total_import_cost, total_export_revenue]
    pie_colors = ["#e74c3c", "#2ecc71"]
    safe_values = [max(v, 0.0001) for v in pie_values]
    wedges, texts, autotexts = ax_pie.pie(
        safe_values,
        labels=pie_labels,
        colors=pie_colors,
        explode=(0.05, 0.05),
        autopct="%1.1f%%",
        startangle=140,
        textprops={"fontsize": 11},
    )
    for at in autotexts:
        at.set_fontweight("bold")
    ax_pie.set_title("Cost vs Revenue Split", fontsize=13, fontweight="bold", pad=12)

    # --- Top-right: summary bar ---
    ax_sum = fig.add_subplot(2, 2, 2)
    categories = ["Import Cost", "Export Revenue", "Net Cost"]
    amounts    = [total_import_cost, total_export_revenue, net_cost]
    bar_colors = ["#e74c3c", "#2ecc71", "#3498db"]
    bars = ax_sum.bar(categories, amounts, color=bar_colors, width=0.5, edgecolor="white", linewidth=1.2)
    for bar, amount in zip(bars, amounts):
        ax_sum.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.3,
            f"${amount:.2f}",
            ha="center", va="bottom", fontsize=11, fontweight="bold"
        )
    ax_sum.set_ylabel("Amount [$]", fontsize=11)
    ax_sum.set_title("Total Summary", fontsize=13, fontweight="bold")
    ax_sum.grid(axis="y", linestyle="--", alpha=0.4)
    ax_sum.set_ylim(0, max(amounts) * 1.25)

    # --- Bottom: diverging hourly bar + battery SOC line ---
    ax_bar = fig.add_subplot(2, 1, 2)

    # import cost bars go UP (positive, red)
    ax_bar.bar(hours, import_costs, color="#e74c3c", alpha=0.85, label="Import Cost ($) ↑", width=0.6)
    # export revenue bars go DOWN (negative, green)
    ax_bar.bar(hours, export_revs,  color="#2ecc71", alpha=0.85, label="Export Revenue ($) ↓", width=0.6)
    # zero line
    ax_bar.axhline(0, color="black", linewidth=0.8, linestyle="-")

    # battery energy on secondary axis
    ax2 = ax_bar.twinx()
    ax2.plot(hours, battery_energy_data, color="#3498db", linewidth=2,
             linestyle="--", marker="o", markersize=4, label="Battery Energy [kWh]")
    ax2.set_ylabel("Battery Energy [kWh]", fontsize=11, color="#3498db")
    ax2.tick_params(axis="y", labelcolor="#3498db")

    ax_bar.set_xlabel("Hour", fontsize=11)
    ax_bar.set_ylabel("Amount [$]", fontsize=11)
    ax_bar.set_title(
        "Hourly Grid Cost (↑) & Revenue (↓) with Battery Level\n"
        "— No bar = battery handled it, no grid needed —",
        fontsize=12, fontweight="bold"
    )
    ax_bar.set_xticks(hours)
    ax_bar.grid(axis="y", linestyle="--", alpha=0.4)

    lines1, labels1 = ax_bar.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax_bar.legend(lines1 + lines2, labels1 + labels2, fontsize=10, loc="upper right")

    plt.tight_layout()
    plt.savefig("simulations/economics_summary.png", dpi=300, bbox_inches="tight")



def plot_ev_charging(hours, ev_energy_data, target_charge, arrival_time , departure_time):    

    plt.figure(figsize=(12, 6))
    plt.plot(hours, ev_energy_data, label="EV Battery Energy [kWh]", color="#f39c12", linewidth=2, marker="o")

    plt.axhline(y=target_charge, color="green", linestyle="--", linewidth=1.5, label=f"Target Charge ({target_charge} kWh)")
    plt.axvline(x=arrival_time, color="blue", linestyle="--", linewidth=1.5, label=f"EV Arrival (Hour {arrival_time})")
    plt.axvspan(arrival_time, departure_time, alpha=0.1, color="orange", label="Charging Window")

    plt.xlabel("Hour")
    plt.ylabel("EV Battery Energy [kWh]")
    plt.title("EV Charging Simulation Over 24 Hours")
    plt.legend()
    plt.grid(True)

    plt.savefig("simulations/ev_charging_simulation.png", dpi=300)


def show_plots():
    plt.show()