from __future__ import annotations

# These display-name overrides help match abbreviated country labels seen on source pages.
COUNTRY_DISPLAY_NAME_OVERRIDES: dict[str, str] = {
    "AE": "UAE",
    "AW": "Aruba",
    "BA": "Bosnia & Herz.",
    "BO": "Bolivia",
    "BN": "Brunei",
    "BS": "Bahamas",
    "CD": "DR Congo",
    "CF": "C. Afr. Rep.",
    "CG": "Congo",
    "CI": "Ivory Coast",
    "CV": "Cape Verde",
    "CW": "Curacao",
    "CZ": "Czech Republic",
    "DO": "Dom. Rep.",
    "FM": "Micronesia",
    "GB": "United Kingdom",
    "IR": "Iran",
    "KR": "South Korea",
    "KP": "North Korea",
    "LA": "Laos",
    "LC": "Saint Lucia",
    "MD": "Moldova",
    "MK": "North Macedonia",
    "RU": "Russia",
    "SY": "Syria",
    "SZ": "Eswatini",
    "TT": "Trinidad & Tobago",
    "TW": "Taiwan",
    "TZ": "Tanzania",
    "US": "USA",
    "VE": "Venezuela",
    "VN": "Vietnam",
    "WF": "Wallis and Futuna",
    "YT": "Mayotte",
}

# These aliases help match country names used by source pages and price tables.
COUNTRY_NAME_ALIASES_BY_CODE: dict[str, tuple[str, ...]] = {
    "AE": ("UAE", "United Arab Emirates"),
    "AW": ("Aruba",),
    "BA": ("Bosnia & Herz.", "Bosnia and Herzegovina"),
    "BN": ("Brunei", "Brunei Darussalam"),
    "BO": ("Bolivia", "Bolivia, Plurinational State of"),
    "CD": ("DR Congo", "DRC", "Democratic Republic of the Congo", "Congo", "Congo-Kinshasa"),
    "CF": ("C. Afr. Rep.", "Central African Republic", "CAR"),
    "CG": ("Congo", "Republic of the Congo", "Congo-Brazzaville", "Congo Republic"),
    "CI": ("Ivory Coast", "Cote d'Ivoire", "Cote d Ivoire", "Côte d'Ivoire"),
    "CV": ("Cape Verde", "Cabo Verde"),
    "CW": ("Curacao",),
    "CZ": ("Czech Republic", "Czechia"),
    "DO": ("Dom. Rep.", "Dominican Republic"),
    "FM": ("Micronesia", "Federated States of Micronesia"),
    "GB": ("United Kingdom", "UK", "Great Britain", "Britain"),
    "IR": ("Iran", "Iran, Islamic Republic of"),
    "KP": ("North Korea", "Korea, North", "Democratic People's Republic of Korea"),
    "KR": ("South Korea", "Korea, South", "Republic of Korea"),
    "LA": ("Laos", "Lao PDR", "Lao People's Democratic Republic"),
    "LC": ("Saint Lucia", "St Lucia"),
    "MD": ("Moldova", "Republic of Moldova"),
    "MK": ("North Macedonia", "Macedonia", "Republic of North Macedonia"),
    "PS": ("Palestine", "State of Palestine"),
    "RU": ("Russia", "Russian Federation"),
    "SY": ("Syria", "Syrian Arab Republic"),
    "SZ": ("Eswatini", "Swaziland"),
    "TT": ("Trinidad & Tobago", "Trinidad and Tobago"),
    "TW": ("Taiwan", "Taiwan, Province of China"),
    "TZ": ("Tanzania", "United Republic of Tanzania"),
    "US": ("USA", "United States", "United States of America", "U.S.", "U.S.A.", "America"),
    "VE": ("Venezuela", "Bolivarian Republic of Venezuela"),
    "VN": ("Vietnam", "Viet Nam"),
    "WF": ("Wallis and Futuna",),
    "YT": ("Mayotte",),
}

# These labels are used when mapping countries to broader regions.
CONTINENT_LABELS_BY_CODE: dict[str, str] = {
    "AF": "Africa",
    "AS": "Asia",
    "EU": "Europe",
    "NA": "North America",
    "OC": "Oceania",
    "SA": "South America",
}

# Some territories need stable continent mapping without extra libraries.
CONTINENT_CODE_OVERRIDES: dict[str, str] = {
    "AW": "NA",
    "BL": "NA",
    "BQ": "NA",
    "CW": "NA",
    "FK": "SA",
    "GL": "NA",
    "MF": "NA",
    "NC": "OC",
    "PF": "OC",
    "PM": "NA",
    "RE": "AF",
    "SX": "NA",
    "WF": "OC",
    "YT": "AF",
}

# These countries map to the Middle East pricing zone.
MIDDLE_EAST_ZONE_COUNTRY_CODES: set[str] = {
    "AE",
    "BH",
    "EG",
    "IL",
    "IQ",
    "IR",
    "JO",
    "KW",
    "LB",
    "OM",
    "PS",
    "QA",
    "SA",
    "SY",
    "YE",
}

# These countries map to the North America pricing zone.
NORTH_AMERICA_ZONE_COUNTRY_CODES: set[str] = {"BM", "CA", "GL", "PM", "US"}

# This label is used when only the global reference price is available.
GLOBAL_REFERENCE_ZONE_LABEL = "Global / Jet fuel price"

# These inputs are accepted as region-level pricing zone hints.
ZONE_LABEL_BY_REGION_INPUT: dict[str, str] = {
    "africa": "Africa",
    "asia": "Asia & Oceania",
    "asia oceania": "Asia & Oceania",
    "australia": "Asia & Oceania",
    "caribbean": "Latin America & Caribbean",
    "cis": "Europe & CIS",
    "europe": "Europe & CIS",
    "europe cis": "Europe & CIS",
    "global": GLOBAL_REFERENCE_ZONE_LABEL,
    "latin america": "Latin America & Caribbean",
    "latin america caribbean": "Latin America & Caribbean",
    "middle east": "Middle East",
    "north america": "North America",
    "oceania": "Asia & Oceania",
    "south america": "Latin America & Caribbean",
}
