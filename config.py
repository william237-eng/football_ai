# Configuration file for Football AI
# This file is optional. If present, app.py will load these constants to configure SportMonks usage.
# WARNING: This file contains an API key. Do not commit to public repositories.

SPORTMONKS_API_KEY = "UHGI7OWWWadLXew1yZAUpZitGjT2xLxNdRwg7UI5Ym5GinCnhx3owmdWjquK"
SPORTMONKS_BASE_URL = "https://api.sportmonks.com/v3/football"
# Backwards-compatibility: app.py will accept SPORTMONKS_BASE_URL or SPORTMONKS_BASE
SPORTMONKS_BASE = SPORTMONKS_BASE_URL

HEADERS = {
    "Accept": "application/json",
    # You may add 'User-Agent' or other headers here if needed
}

