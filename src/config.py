"""Assumptions for the simulated European network. All values are editable.

Rates are round planning figures in the range of public European road freight
benchmarks (roughly EUR 1.4 to 1.9 per km for a full truck in 2024 to 2026).
They are assumptions for the model, not quotes from any carrier.
"""
SEED = 7
WEEKS = 12                      # simulation horizon
WORKDAYS = 5

# Equipment
FTL_PALLETS = 33                # standard 13.6 m trailer, euro pallets
FTL_MAX_T = 24.0
PALLET_T = 0.40                 # average pallet weight (tonnes)

# Road full truck load (FTL): cost per km, plus a fixed stop charge
FTL_EUR_PER_KM = 1.60
FTL_MIN_EUR = 450.0
STOP_EUR = 60.0                 # extra charge per additional stop (milk run)

# Part load / groupage (LTL): per pallet, falling with distance band
def ltl_eur_per_pallet(km: float) -> float:
    return 38.0 + 0.105 * km    # groupage tariff assumption

# Intermodal road-rail for long lanes
RAIL_MIN_KM = 900
RAIL_DISCOUNT = 0.20            # cheaper than road FTL per load
RAIL_EXTRA_DAYS = 2

# Speed and transit
TRUCK_KM_PER_DAY = 650          # one driver, EU driving-time rules

# Inventory holding (pipeline + cycle stock)
PALLET_VALUE_EUR = 2500.0
CARRYING_RATE = 0.20            # per year
HOLD_EUR_PER_PALLET_DAY = PALLET_VALUE_EUR * CARRYING_RATE / 365

# CO2e intensity (well-to-wheel, g per tonne-km), GLEC-style default values
CO2_ROAD_G_TKM = 62.0
CO2_RAIL_G_TKM = 22.0
CO2_LTL_FACTOR = 1.35           # groupage runs extra handling and detours

ROAD_FACTOR = 1.22              # great-circle to road distance
FREQUENCIES = [5, 3, 2, 1]      # shipments per week to choose from
