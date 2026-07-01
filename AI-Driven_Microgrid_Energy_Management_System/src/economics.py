class Economics:
    def __init__(self, export_rate_factor: float = 0.8):
        self.export_rate_factor = export_rate_factor
        self.total_import_cost = 0.0
        self.total_export_revenue = 0.0
        self.hourly_log = []

    def update(self, hour: int, grid_import_kWh: float, grid_export_kWh: float, price: float):
        import_cost = grid_import_kWh * price
        export_revenue = grid_export_kWh * price * self.export_rate_factor

        self.total_import_cost += import_cost
        self.total_export_revenue += export_revenue

        self.hourly_log.append({
            "hour": hour,
            "grid_import_kWh": grid_import_kWh,
            "grid_export_kWh": grid_export_kWh,
            "import_cost": import_cost,
            "export_revenue": export_revenue,
            "net_cost": import_cost - export_revenue
        })

    def net_cost(self):
        return self.total_import_cost - self.total_export_revenue

    def summary(self):
        print("=" * 40)
        print("ECONOMICS SUMMARY")
        print("=" * 40)
        print(f"Total import cost:    ${self.total_import_cost:.2f}")
        print(f"Total export revenue: ${self.total_export_revenue:.2f}")
        print(f"Net cost:             ${self.net_cost():.2f}")
        print("=" * 40)
