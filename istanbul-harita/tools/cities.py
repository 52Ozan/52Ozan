"""Per-city settings for the map tools. Pick the city with the environment variable MAP_CITY
(default: istanbul). `area` says how to find the city's boundary in Overture's division_area:
a region by name (its territorial-water polygon is the map area), a list of counties whose
union is the area, a county whose outline takes in its waters (its land being the part on the
country's land), or a locality on the coast with a strip of the sea `sea` degrees wide (the sea
being what lies outside the country's land)."""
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
    "paris": {"origin": (2.3488, 48.8530), "area": {"counties": ["Paris"]}, "tz": "Europe/Paris",
              "weather": (48.857, 2.352)},
    "barcelona": {"origin": (2.1700, 41.3870), "area": {"locality": "Barcelona", "country": "España", "sea": 0.02},
                  "tz": "Europe/Madrid", "weather": (41.387, 2.170)},
    "newyork": {"origin": (-73.9800, 40.7600), "area": {"county": "New York County", "country": "United States"},
                "tz": "America/New_York", "weather": (40.758, -73.985)},
}

NAME = os.environ.get("MAP_CITY", "istanbul")
CITY = CITIES[NAME]
