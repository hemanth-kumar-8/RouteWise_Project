# Project change record — OpenStreetMap interface

## Updated interface

- Replaced the Google Maps live mode with an OpenStreetMap route-planning mode.
- Removed Google Maps API clients, browser map code, API-key secrets and Google Maps links.
- Added start and destination fields.
- Added Nominatim place lookup and OSRM alternative driving-route retrieval.
- Added comparison by shortest distance or fastest estimated drive time.
- Added OpenStreetMap route visualization with start/end markers and alternative route lines.
- Kept the offline sample-data comparison mode.

## Data and service limitations

Sample records remain demonstration-only. OpenStreetMap mode reports road-driving distance and estimated duration from OSRM; it does not estimate fares, public transit, or live traffic. Public Nominatim and OSRM endpoints are rate-limited and subject to their usage policies.
