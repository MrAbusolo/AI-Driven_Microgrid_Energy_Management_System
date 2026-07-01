class Grid:
    def __init__(self, name: str, electricity_price: float, max_import_power: float, max_export_power: float):
        self.name = name
        self.electricity_price = electricity_price  # in $/kWh
        self.max_import_power = max_import_power  # in kW
        self.max_export_power = max_export_power  # in kW


        
    def __str__(self):      return (
            f"Grid("
            f"name={self.name}, "
            f"electricity_price={self.electricity_price} $/kWh, "
            f"max_import_power={self.max_import_power} kW, "
            f"max_export_power={self.max_export_power} kW"
            f")"
        )