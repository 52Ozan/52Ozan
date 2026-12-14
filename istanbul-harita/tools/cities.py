"""Per-city settings for the map tools. Pick the city with the environment variable MAP_CITY
(default: istanbul). `area` says how to find the city's boundary in Overture's division_area:
a region by name (its territorial-water polygon is the map area), or a list of counties whose
union is the area."""
import os

LONDON_BOROUGHS = [
    "City of London", "Westminster", "Camden", "Islington", "Hackney", "Tower Hamlets", "Southwark", "Lambeth",
    "Wandsworth", "Hammersmith and Fulham", "Kensington and Chelsea", "Greenwich", "Lewisham", "Newham",
    "Haringey", "Waltham Forest", "Redbridge", "Barking and Dagenham", "Havering", "Bexley", "Bromley", "Croydon",
    "Sutton", "Merton", "Kingston upon Thames", "Richmond upon Thames", "Hounslow", "Hillingdon", "Ealing",
    "Brent", "Harrow", "Barnet", "Enfield",
]

CITIES = {
    "istanbul": {"origin": (28.98, 41.02), "area": {"region": "İstanbul"}, "tz": "Europe/Istanbul",
                 "weather": (41.01, 28.97)},
    "london": {"origin": (-0.1276, 51.5072), "area": {"counties": LONDON_BOROUGHS}, "tz": "Europe/London",
               "weather": (51.507, -0.128)},
}

NAME = os.environ.get("MAP_CITY", "istanbul")
CITY = CITIES[NAME]
