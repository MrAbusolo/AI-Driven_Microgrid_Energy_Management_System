class Wind:
    def __init__(
        self,
        air_density: float,
        swept_area: float,
        wind_speed: float,
        power_coefficient: float,
        rated_power: float,
        cut_in_speed: float,
        cut_out_speed: float,
    ):
        self.air_density = air_density
        self.swept_area = swept_area
        self.wind_speed = wind_speed
        self.power_coefficient = power_coefficient
        self.rated_power = rated_power
        self.cut_in_speed = cut_in_speed
        self.cut_out_speed = cut_out_speed

    def __str__(self):
        return (
            f"Wind("
            f"air_density={self.air_density} kg/m^3, "
            f"swept_area={self.swept_area} m^2, "
            f"wind_speed={self.wind_speed} m/s, "
            f"power_coefficient={self.power_coefficient}, "
            f"rated_power={self.rated_power} kW, "
            f"cut_in_speed={self.cut_in_speed} m/s, "
            f"cut_out_speed={self.cut_out_speed} m/s"

            f")"
        )

    def calculate_power(self):
        if self.wind_speed < self.cut_in_speed or self.wind_speed > self.cut_out_speed:
            return 0

        calculated_power = (
            0.5
            * self.air_density
            * self.swept_area
            * self.wind_speed ** 3
            * self.power_coefficient
            / 1000
        )

        return min(calculated_power, self.rated_power)