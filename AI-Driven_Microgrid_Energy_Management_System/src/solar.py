class Solar:
    def __init__(self, name : str , rated_power: float, irradiance: float, temperature: float):
        self.name = name
        self.rated_power = rated_power  # in kW
        self.irradiance = irradiance  # in W/m^2
        self.temperature = temperature  # in Kelvin

    def __str__(self):
        return (
            f"Solar("
            f"name={self.name}, "
            f"rated_power={self.rated_power} kW, "
            f"irradiance={self.irradiance} W/m^2, "
            f"temperature={self.temperature} K"
            f")"
        )

    def calculate_power(self):
        return self.rated_power * (self.irradiance / 1000)



        
