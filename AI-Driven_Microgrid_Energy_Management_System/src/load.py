class Load:
    def __init__(self, name: str, current_power_demand: float):
        self.name = name
        self.current_power_demand = current_power_demand
        

    def __str__(self):        return (
            f"Load("
            f"name={self.name}, "
            f"current_power_demand={self.current_power_demand} kW"
            f")"
        )
    
    def calculate_power_demand(self):
        return self.current_power_demand