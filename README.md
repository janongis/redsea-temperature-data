# Red Sea State Temperature Mapping System

A Python tool to fetch, map, and analyze daily temperature forecasts for selected localities in the Red Sea State, Sudan (Port Sudan, Sawakin, Hala'ib, and Agig) using the Open-Meteo API and GeoJSON spatial data.

## Features

- Reads spatial boundaries and coordinates from GeoJSON.
- Fetches live 7-day weather forecasts.
- Generates a styled Temperature Map (`.png`) with localized color coding.
- Generates a Temperature Comparison Bar Chart (`.png`).
- Exports data to a structured `.csv` file.

## Setup & Installation

1. Clone the repository.
2. Place your `localaties.geojson` in the root folder.
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
