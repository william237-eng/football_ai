# ============================================================================
# WORLDWIDE FOOTBALL COMPETITIONS DATABASE
# Football AI - Complete Global Coverage
# ============================================================================

"""
Comprehensive database of all worldwide football competitions.
This file maps competition names to SportMonks/Football-Data API IDs
and provides metadata for UI rendering (logos, flags, etc.)
"""

# ============================================================================
# 🌍 FIFA INTERNATIONAL COMPETITIONS
# ============================================================================

FIFA_COMPETITIONS = {
    "FIFA World Cup": {
        "sportmonks_id": 1,
        "football_data_id": 467,
        "type": "international",
        "region": "world",
        "frequency": "every 4 years",
        "logo_url": "https://cdn-icons-png.flaticon.com/512/3143/3143615.png",
        "flag_url": "🌍",
    },
    "FIFA Club World Cup": {
        "sportmonks_id": 16,
        "football_data_id": 525,
        "type": "club",
        "region": "world",
        "frequency": "annual",
        "logo_url": "https://cdn-icons-png.flaticon.com/512/3143/3143615.png",
    },
    "FIFA U17 World Cup": {
        "sportmonks_id": 35,
        "type": "youth",
        "region": "world",
        "age_group": "U17",
        "frequency": "every 2 years",
    },
    "FIFA U20 World Cup": {
        "sportmonks_id": 36,
        "type": "youth",
        "region": "world",
        "age_group": "U20",
        "frequency": "every 2 years",
    },
    "FIFA Arab Cup": {
        "sportmonks_id": 156,
        "type": "regional",
        "region": "middle_east",
        "frequency": "annual/biennial",
    },
    "FIFA Intercontinental Cup": {
        "sportmonks_id": 15,
        "type": "club",
        "region": "world",
    },
    "Olympic Games Football": {
        "type": "international",
        "region": "world",
        "frequency": "every 4 years",
        "notes": "U23 for men, U24 for women",
    },
    "Youth Olympic Football": {
        "type": "youth",
        "region": "world",
        "frequency": "every 4 years",
    },
}

# ============================================================================
# 🇪🇺 UEFA (EUROPE) COMPETITIONS
# ============================================================================

UEFA_COMPETITIONS = {
    "UEFA Champions League": {
        "sportmonks_id": 2,
        "football_data_id": 530,
        "type": "club",
        "region": "europe",
        "tier": "elite",
        "logo_url": "https://img.uefa.com/imgml/TP/competitions/Logo/c1_2x.png",
    },
    "UEFA Europa League": {
        "sportmonks_id": 3,
        "football_data_id": 531,
        "type": "club",
        "region": "europe",
        "tier": "secondary",
    },
    "UEFA Europa Conference League": {
        "sportmonks_id": 890,
        "football_data_id": 532,
        "type": "club",
        "region": "europe",
        "tier": "tertiary",
    },
    "UEFA Super Cup": {
        "sportmonks_id": 4,
        "football_data_id": 533,
        "type": "club",
        "region": "europe",
        "frequency": "annual",
    },
    "UEFA Youth League": {
        "sportmonks_id": 102,
        "type": "youth",
        "region": "europe",
        "age_group": "U19",
    },
    "UEFA Nations League": {
        "sportmonks_id": 271,
        "football_data_id": 541,
        "type": "international",
        "region": "europe",
    },
    "UEFA European Championship (EURO)": {
        "sportmonks_id": 5,
        "football_data_id": 451,
        "type": "international",
        "region": "europe",
        "frequency": "every 4 years",
    },
    "UEFA EURO Qualification": {
        "sportmonks_id": 241,
        "football_data_id": 452,
        "type": "international",
        "region": "europe",
        "notes": "Qualifying matches for EURO",
    },
    "UEFA U21 Championship": {
        "sportmonks_id": 8,
        "football_data_id": 533,
        "type": "youth",
        "region": "europe",
        "age_group": "U21",
    },
    "UEFA Women's Champions League": {
        "sportmonks_id": 103,
        "type": "club",
        "region": "europe",
        "gender": "women",
    },
}

# ============================================================================
# 🇬🇧 ENGLAND
# ============================================================================

ENGLAND_COMPETITIONS = {
    "Premier League": {
        "sportmonks_id": 501,
        "football_data_id": 39,
        "type": "domestic",
        "tier": "1",
        "country": "England",
        "logo_url": "https://img.uefa.com/imgml/TP/competitions/Logo/c1_2x.png",
    },
    "Championship": {
        "sportmonks_id": 502,
        "football_data_id": 40,
        "type": "domestic",
        "tier": "2",
        "country": "England",
    },
    "League One": {
        "sportmonks_id": 503,
        "football_data_id": 41,
        "type": "domestic",
        "tier": "3",
        "country": "England",
    },
    "League Two": {
        "sportmonks_id": 504,
        "football_data_id": 42,
        "type": "domestic",
        "tier": "4",
        "country": "England",
    },
    "National League": {
        "football_data_id": 45,
        "type": "domestic",
        "tier": "5",
        "country": "England",
    },
    "FA Cup": {
        "sportmonks_id": 20,
        "football_data_id": 43,
        "type": "domestic_cup",
        "country": "England",
        "frequency": "annual",
    },
    "EFL Cup": {
        "sportmonks_id": 21,
        "football_data_id": 44,
        "type": "domestic_cup",
        "country": "England",
        "frequency": "annual",
    },
    "Community Shield": {
        "sportmonks_id": 22,
        "type": "domestic_cup",
        "country": "England",
        "frequency": "annual",
    },
    "FA Trophy": {
        "type": "domestic_cup",
        "country": "England",
    },
    "FA Vase": {
        "type": "domestic_cup",
        "country": "England",
    },
}

# ============================================================================
# 🇪🇸 SPAIN
# ============================================================================

SPAIN_COMPETITIONS = {
    "La Liga": {
        "sportmonks_id": 564,
        "football_data_id": 140,
        "type": "domestic",
        "tier": "1",
        "country": "Spain",
    },
    "Segunda Division": {
        "sportmonks_id": 565,
        "football_data_id": 141,
        "type": "domestic",
        "tier": "2",
        "country": "Spain",
    },
    "Primera RFEF": {
        "type": "domestic",
        "tier": "3",
        "country": "Spain",
    },
    "Copa del Rey": {
        "sportmonks_id": 24,
        "football_data_id": 142,
        "type": "domestic_cup",
        "country": "Spain",
    },
    "Supercopa de España": {
        "sportmonks_id": 25,
        "football_data_id": 143,
        "type": "domestic_cup",
        "country": "Spain",
        "frequency": "annual",
    },
}

# ============================================================================
# 🇩🇪 GERMANY
# ============================================================================

GERMANY_COMPETITIONS = {
    "Bundesliga": {
        "sportmonks_id": 525,
        "football_data_id": 78,
        "type": "domestic",
        "tier": "1",
        "country": "Germany",
    },
    "Bundesliga 2": {
        "sportmonks_id": 526,
        "football_data_id": 79,
        "type": "domestic",
        "tier": "2",
        "country": "Germany",
    },
    "3. Liga": {
        "sportmonks_id": 527,
        "football_data_id": 80,
        "type": "domestic",
        "tier": "3",
        "country": "Germany",
    },
    "DFB Pokal": {
        "sportmonks_id": 26,
        "football_data_id": 81,
        "type": "domestic_cup",
        "country": "Germany",
    },
    "DFL Supercup": {
        "type": "domestic_cup",
        "country": "Germany",
        "frequency": "annual",
    },
}

# ============================================================================
# 🇮🇹 ITALY
# ============================================================================

ITALY_COMPETITIONS = {
    "Serie A": {
        "sportmonks_id": 548,
        "football_data_id": 135,
        "type": "domestic",
        "tier": "1",
        "country": "Italy",
    },
    "Serie B": {
        "sportmonks_id": 549,
        "football_data_id": 136,
        "type": "domestic",
        "tier": "2",
        "country": "Italy",
    },
    "Serie C": {
        "type": "domestic",
        "tier": "3",
        "country": "Italy",
    },
    "Coppa Italia": {
        "sportmonks_id": 28,
        "football_data_id": 137,
        "type": "domestic_cup",
        "country": "Italy",
    },
    "Supercoppa Italiana": {
        "type": "domestic_cup",
        "country": "Italy",
        "frequency": "annual",
    },
}

# ============================================================================
# 🇫🇷 FRANCE
# ============================================================================

FRANCE_COMPETITIONS = {
    "Ligue 1": {
        "sportmonks_id": 528,
        "football_data_id": 61,
        "type": "domestic",
        "tier": "1",
        "country": "France",
    },
    "Ligue 2": {
        "sportmonks_id": 529,
        "football_data_id": 62,
        "type": "domestic",
        "tier": "2",
        "country": "France",
    },
    "National": {
        "type": "domestic",
        "tier": "3",
        "country": "France",
    },
    "Coupe de France": {
        "sportmonks_id": 29,
        "football_data_id": 63,
        "type": "domestic_cup",
        "country": "France",
    },
    "Trophée des Champions": {
        "type": "domestic_cup",
        "country": "France",
        "frequency": "annual",
    },
}

# ============================================================================
# 🇵🇹 PORTUGAL
# ============================================================================

PORTUGAL_COMPETITIONS = {
    "Primeira Liga": {
        "sportmonks_id": 562,
        "football_data_id": 94,
        "type": "domestic",
        "tier": "1",
        "country": "Portugal",
    },
    "Liga Portugal 2": {
        "sportmonks_id": 563,
        "football_data_id": 95,
        "type": "domestic",
        "tier": "2",
        "country": "Portugal",
    },
    "Taça de Portugal": {
        "type": "domestic_cup",
        "country": "Portugal",
    },
    "Supertaça": {
        "type": "domestic_cup",
        "country": "Portugal",
        "frequency": "annual",
    },
}

# ============================================================================
# 🇳🇱 NETHERLANDS
# ============================================================================

NETHERLANDS_COMPETITIONS = {
    "Eredivisie": {
        "sportmonks_id": 537,
        "football_data_id": 88,
        "type": "domestic",
        "tier": "1",
        "country": "Netherlands",
    },
    "Eerste Divisie": {
        "sportmonks_id": 538,
        "football_data_id": 89,
        "type": "domestic",
        "tier": "2",
        "country": "Netherlands",
    },
    "KNVB Cup": {
        "sportmonks_id": 30,
        "football_data_id": 90,
        "type": "domestic_cup",
        "country": "Netherlands",
    },
    "Johan Cruyff Shield": {
        "type": "domestic_cup",
        "country": "Netherlands",
        "frequency": "annual",
    },
}

# ============================================================================
# 🇧🇪 BELGIUM
# ============================================================================

BELGIUM_COMPETITIONS = {
    "Belgian Pro League": {
        "sportmonks_id": 531,
        "football_data_id": 33,
        "type": "domestic",
        "tier": "1",
        "country": "Belgium",
    },
    "Challenger Pro League": {
        "sportmonks_id": 532,
        "football_data_id": 34,
        "type": "domestic",
        "tier": "2",
        "country": "Belgium",
    },
    "Belgian Cup": {
        "sportmonks_id": 32,
        "football_data_id": 35,
        "type": "domestic_cup",
        "country": "Belgium",
    },
    "Belgian Super Cup": {
        "type": "domestic_cup",
        "country": "Belgium",
        "frequency": "annual",
    },
}

# ============================================================================
# 🇹🇷 TURKEY
# ============================================================================

TURKEY_COMPETITIONS = {
    "Süper Lig": {
        "sportmonks_id": 572,
        "football_data_id": 203,
        "type": "domestic",
        "tier": "1",
        "country": "Turkey",
    },
    "TFF First League": {
        "sportmonks_id": 573,
        "football_data_id": 204,
        "type": "domestic",
        "tier": "2",
        "country": "Turkey",
    },
    "Turkish Cup": {
        "type": "domestic_cup",
        "country": "Turkey",
    },
    "Turkish Super Cup": {
        "type": "domestic_cup",
        "country": "Turkey",
        "frequency": "annual",
    },
}

# ============================================================================
# 🇸🇦 SAUDI ARABIA
# ============================================================================

SAUDI_ARABIA_COMPETITIONS = {
    "Saudi Pro League": {
        "sportmonks_id": 576,
        "football_data_id": 179,
        "type": "domestic",
        "tier": "1",
        "country": "Saudi Arabia",
    },
    "King's Cup": {
        "type": "domestic_cup",
        "country": "Saudi Arabia",
    },
    "Saudi Super Cup": {
        "type": "domestic_cup",
        "country": "Saudi Arabia",
        "frequency": "annual",
    },
}

# ============================================================================
# 🇺🇸 NORTH AMERICA (MLS/CONCACAF)
# ============================================================================

NORTH_AMERICA_COMPETITIONS = {
    "Major League Soccer": {
        "sportmonks_id": 469,
        "football_data_id": 253,
        "type": "domestic",
        "tier": "1",
        "country": "USA/Canada",
    },
    "US Open Cup": {
        "type": "domestic_cup",
        "country": "USA",
    },
    "Leagues Cup": {
        "sportmonks_id": 472,
        "type": "regional",
        "region": "north_america",
    },
    "CONCACAF Champions Cup": {
        "sportmonks_id": 13,
        "football_data_id": 482,
        "type": "regional",
        "region": "north_america",
    },
}

# ============================================================================
# 🌎 SOUTH AMERICA (CONMEBOL)
# ============================================================================

SOUTH_AMERICA_COMPETITIONS = {
    "Copa Libertadores": {
        "sportmonks_id": 6,
        "football_data_id": 544,
        "type": "regional",
        "region": "south_america",
    },
    "Copa Sudamericana": {
        "sportmonks_id": 7,
        "football_data_id": 545,
        "type": "regional",
        "region": "south_america",
    },
    "Recopa Sudamericana": {
        "sportmonks_id": 9,
        "type": "regional",
        "region": "south_america",
        "frequency": "annual",
    },
    "Copa America": {
        "sportmonks_id": 10,
        "football_data_id": 546,
        "type": "international",
        "region": "south_america",
    },
    "Brasileirão Serie A": {
        "sportmonks_id": 513,
        "football_data_id": 71,
        "type": "domestic",
        "tier": "1",
        "country": "Brazil",
    },
    "Brasileirão Serie B": {
        "sportmonks_id": 514,
        "football_data_id": 72,
        "type": "domestic",
        "tier": "2",
        "country": "Brazil",
    },
    "Argentine Primera División": {
        "sportmonks_id": 509,
        "football_data_id": 83,
        "type": "domestic",
        "tier": "1",
        "country": "Argentina",
    },
    "Copa Argentina": {
        "type": "domestic_cup",
        "country": "Argentina",
    },
    "Chile Primera División": {
        "sportmonks_id": 517,
        "football_data_id": 87,
        "type": "domestic",
        "tier": "1",
        "country": "Chile",
    },
    "Liga BetPlay Colombia": {
        "sportmonks_id": 519,
        "football_data_id": 219,
        "type": "domestic",
        "tier": "1",
        "country": "Colombia",
    },
    "Liga Peru": {
        "type": "domestic",
        "tier": "1",
        "country": "Peru",
    },
    "Liga Uruguay": {
        "type": "domestic",
        "tier": "1",
        "country": "Uruguay",
    },
}

# ============================================================================
# 🌍 AFRICA (CAF)
# ============================================================================

AFRICA_COMPETITIONS = {
    "Africa Cup of Nations": {
        "sportmonks_id": 85,
        "football_data_id": 600,
        "type": "international",
        "region": "africa",
        "frequency": "every 2 years",
    },
    "CAF Champions League": {
        "sportmonks_id": 11,
        "football_data_id": 536,
        "type": "regional",
        "region": "africa",
    },
    "CAF Confederation Cup": {
        "sportmonks_id": 12,
        "football_data_id": 537,
        "type": "regional",
        "region": "africa",
    },
    "CAF Super Cup": {
        "type": "regional",
        "region": "africa",
        "frequency": "annual",
    },
    "African Nations Championship": {
        "type": "international",
        "region": "africa",
        "notes": "Domestic players only",
    },
    "COSAFA Cup": {
        "type": "regional",
        "region": "africa_south",
    },
    "CECAFA Cup": {
        "type": "regional",
        "region": "africa_east",
    },
}

# ============================================================================
# 🌏 ASIA (AFC)
# ============================================================================

ASIA_COMPETITIONS = {
    "AFC Asian Cup": {
        "sportmonks_id": 60,
        "football_data_id": 580,
        "type": "international",
        "region": "asia",
        "frequency": "every 4 years",
    },
    "AFC Champions League Elite": {
        "sportmonks_id": 97,
        "football_data_id": 433,
        "type": "regional",
        "region": "asia",
    },
    "AFC Champions League Two": {
        "sportmonks_id": 98,
        "type": "regional",
        "region": "asia",
    },
    "AFC Cup": {
        "sportmonks_id": 99,
        "football_data_id": 434,
        "type": "regional",
        "region": "asia",
    },
    "SAFF Championship": {
        "type": "regional",
        "region": "asia_south",
    },
    "ASEAN Championship": {
        "type": "regional",
        "region": "asia_southeast",
    },
}

# ============================================================================
# 🇯🇵 JAPAN
# ============================================================================

JAPAN_COMPETITIONS = {
    "J1 League": {
        "sportmonks_id": 650,
        "football_data_id": 98,
        "type": "domestic",
        "tier": "1",
        "country": "Japan",
    },
    "J2 League": {
        "sportmonks_id": 651,
        "football_data_id": 99,
        "type": "domestic",
        "tier": "2",
        "country": "Japan",
    },
    "Emperor Cup": {
        "type": "domestic_cup",
        "country": "Japan",
    },
    "Japanese Super Cup": {
        "type": "domestic_cup",
        "country": "Japan",
        "frequency": "annual",
    },
}

# ============================================================================
# 🇰🇷 SOUTH KOREA
# ============================================================================

SOUTH_KOREA_COMPETITIONS = {
    "K League 1": {
        "sportmonks_id": 645,
        "football_data_id": 55,
        "type": "domestic",
        "tier": "1",
        "country": "South Korea",
    },
    "K League 2": {
        "sportmonks_id": 646,
        "football_data_id": 56,
        "type": "domestic",
        "tier": "2",
        "country": "South Korea",
    },
    "Korean FA Cup": {
        "type": "domestic_cup",
        "country": "South Korea",
    },
}

# ============================================================================
# 🇨🇳 CHINA
# ============================================================================

CHINA_COMPETITIONS = {
    "Chinese Super League": {
        "sportmonks_id": 640,
        "football_data_id": 47,
        "type": "domestic",
        "tier": "1",
        "country": "China",
    },
    "China League One": {
        "sportmonks_id": 641,
        "football_data_id": 48,
        "type": "domestic",
        "tier": "2",
        "country": "China",
    },
    "Chinese FA Cup": {
        "type": "domestic_cup",
        "country": "China",
    },
}

# ============================================================================
# 🇦🇺 AUSTRALIA
# ============================================================================

AUSTRALIA_COMPETITIONS = {
    "A-League": {
        "sportmonks_id": 686,
        "football_data_id": 57,
        "type": "domestic",
        "tier": "1",
        "country": "Australia",
    },
    "Australia Cup": {
        "type": "domestic_cup",
        "country": "Australia",
    },
}

# ============================================================================
# 🌍 INTERNATIONAL QUALIFYING MATCHES
# ============================================================================

INTERNATIONAL_QUALIFIERS = {
    "World Cup Qualifiers - UEFA": {
        "type": "international_qualifier",
        "region": "europe",
        "tournament": "World Cup",
    },
    "World Cup Qualifiers - CONMEBOL": {
        "type": "international_qualifier",
        "region": "south_america",
        "tournament": "World Cup",
    },
    "World Cup Qualifiers - AFC": {
        "type": "international_qualifier",
        "region": "asia",
        "tournament": "World Cup",
    },
    "World Cup Qualifiers - CAF": {
        "type": "international_qualifier",
        "region": "africa",
        "tournament": "World Cup",
    },
    "World Cup Qualifiers - CONCACAF": {
        "type": "international_qualifier",
        "region": "north_america",
        "tournament": "World Cup",
    },
    "World Cup Qualifiers - OFC": {
        "type": "international_qualifier",
        "region": "oceania",
        "tournament": "World Cup",
    },
    "EURO Qualifying": {
        "sportmonks_id": 241,
        "football_data_id": 452,
        "type": "international_qualifier",
        "region": "europe",
        "tournament": "EURO",
    },
    "Copa America Qualifying": {
        "type": "international_qualifier",
        "region": "south_america",
        "tournament": "Copa America",
    },
    "Africa Cup of Nations Qualifiers": {
        "type": "international_qualifier",
        "region": "africa",
        "tournament": "Africa Cup of Nations",
    },
    "AFC Asian Cup Qualifiers": {
        "type": "international_qualifier",
        "region": "asia",
        "tournament": "AFC Asian Cup",
    },
    "CONCACAF Gold Cup Qualifiers": {
        "type": "international_qualifier",
        "region": "north_america",
        "tournament": "Gold Cup",
    },
    "International Friendlies": {
        "type": "international",
        "region": "world",
        "notes": "Friendly matches between national teams",
    },
}

# ============================================================================
# SPECIAL MATCH TYPES
# ============================================================================

SPECIAL_MATCH_TYPES = {
    "Live Matches": {
        "type": "special",
        "description": "All currently live matches across all competitions",
    },
    "Today's Matches": {
        "type": "special",
        "description": "All matches scheduled for today",
    },
    "Upcoming Matches": {
        "type": "special",
        "description": "Matches scheduled in the next 7 days",
    },
    "Recent Results": {
        "type": "special",
        "description": "Recently completed matches",
    },
    "Women's Football": {
        "type": "special",
        "gender": "women",
        "description": "All women's football matches",
    },
    "Youth Football (U17)": {
        "type": "special",
        "age_group": "U17",
        "description": "All U17 youth matches",
    },
    "Youth Football (U20)": {
        "type": "special",
        "age_group": "U20",
        "description": "All U20 youth matches",
    },
    "Youth Football (U21)": {
        "type": "special",
        "age_group": "U21",
        "description": "All U21 youth matches",
    },
    "Friendly Matches": {
        "type": "special",
        "description": "Club and international friendly matches",
    },
    "Pre-Season Tournaments": {
        "type": "special",
        "description": "Pre-season competitions and tournaments",
    },
}

# ============================================================================
# CONSOLIDATED COMPETITIONS DATABASE
# ============================================================================

ALL_COMPETITIONS = {
    **FIFA_COMPETITIONS,
    **UEFA_COMPETITIONS,
    **ENGLAND_COMPETITIONS,
    **SPAIN_COMPETITIONS,
    **GERMANY_COMPETITIONS,
    **ITALY_COMPETITIONS,
    **FRANCE_COMPETITIONS,
    **PORTUGAL_COMPETITIONS,
    **NETHERLANDS_COMPETITIONS,
    **BELGIUM_COMPETITIONS,
    **TURKEY_COMPETITIONS,
    **SAUDI_ARABIA_COMPETITIONS,
    **NORTH_AMERICA_COMPETITIONS,
    **SOUTH_AMERICA_COMPETITIONS,
    **AFRICA_COMPETITIONS,
    **ASIA_COMPETITIONS,
    **JAPAN_COMPETITIONS,
    **SOUTH_KOREA_COMPETITIONS,
    **CHINA_COMPETITIONS,
    **AUSTRALIA_COMPETITIONS,
    **INTERNATIONAL_QUALIFIERS,
    **SPECIAL_MATCH_TYPES,
}

# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def get_competition(name: str) -> dict:
    """Get competition details by name."""
    return ALL_COMPETITIONS.get(name, {})


def get_competitions_by_region(region: str) -> dict:
    """Get all competitions for a specific region."""
    return {
        name: comp for name, comp in ALL_COMPETITIONS.items()
        if comp.get("region") == region
    }


def get_competitions_by_country(country: str) -> dict:
    """Get all competitions for a specific country."""
    return {
        name: comp for name, comp in ALL_COMPETITIONS.items()
        if comp.get("country") == country
    }


def get_competitions_by_type(comp_type: str) -> dict:
    """Get all competitions of a specific type."""
    return {
        name: comp for name, comp in ALL_COMPETITIONS.items()
        if comp.get("type") == comp_type
    }


def get_league_names() -> list:
    """Get all competition names as list."""
    return list(ALL_COMPETITIONS.keys())


def get_domestic_competitions() -> dict:
    """Get all domestic league competitions."""
    return {
        name: comp for name, comp in ALL_COMPETITIONS.items()
        if comp.get("type") == "domestic"
    }


def get_international_competitions() -> dict:
    """Get all international competitions."""
    return {
        name: comp for name, comp in ALL_COMPETITIONS.items()
        if comp.get("type") in ["international", "international_qualifier"]
    }


def get_regional_competitions() -> dict:
    """Get all regional competitions."""
    return {
        name: comp for name, comp in ALL_COMPETITIONS.items()
        if comp.get("type") == "regional"
    }


def get_cup_competitions() -> dict:
    """Get all cup competitions."""
    return {
        name: comp for name, comp in ALL_COMPETITIONS.items()
        if "cup" in comp.get("type", "").lower()
    }
