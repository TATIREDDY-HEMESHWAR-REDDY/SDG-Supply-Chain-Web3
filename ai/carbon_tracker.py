def calculate_carbon(distance, weight):
    # Emission factor (kg CO2 per km per ton)
    emission_factor = 0.1
    return distance * weight * emission_factor

# Example usage
distance = 500  # km
weight = 2  # tons
print(f"Carbon Footprint: {calculate_carbon(distance, weight)} kg CO2")
