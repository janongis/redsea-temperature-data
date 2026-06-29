import requests
import json
from datetime import datetime
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import Polygon
import numpy as np


def read_geojson(file_path="localaties.geojson"):
    """
    Read GeoJSON file and extract locality data with geometries
    """
    with open(file_path, 'r', encoding='utf-8') as file:
        data = json.load(file)

    localities = []
    target_localities = ['Hala\'ib', 'Sawakin', 'Port Sudan', 'Agig']

    for feature in data.get('features', []):
        properties = feature.get('properties', {})
        geometry = feature.get('geometry', {})
        name = properties.get('adm2_name', '')

        if name not in target_localities:
            continue

        lat = properties.get('center_lat')
        lon = properties.get('center_lon')

        polygons = []
        if geometry.get('type') == 'MultiPolygon':
            for polygon in geometry.get('coordinates', []):
                coords = [(coord[0], coord[1]) for coord in polygon[0]]
                polygons.append(coords)
        elif geometry.get('type') == 'Polygon':
            coords = [(coord[0], coord[1])
                      for coord in geometry.get('coordinates', [])[0]]
            polygons.append(coords)

        if lat and lon and name:
            localities.append({
                'name': name,
                'latitude': lat,
                'longitude': lon,
                'polygons': polygons,
                'pcode': properties.get('adm2_pcode', ''),
                'area': properties.get('area_sqkm', 0)
            })

    return localities


def get_temperature(latitude, longitude, forecast_days=7):
    """
    Fetch temperature data from Open-Meteo API
    """
    API_URL = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "daily": ["temperature_2m_max", "temperature_2m_min"],
        "timezone": "Africa/Khartoum",
        "forecast_days": forecast_days
    }

    try:
        response = requests.get(API_URL, params=params, timeout=15)
        if response.status_code == 200:
            return response.json()
        return None
    except requests.exceptions.RequestException:
        return None


def get_temperature_color(temp):
    """
    Get color based on temperature value
    """
    if temp >= 40:
        return '#8B0000'
    elif temp >= 35:
        return '#FF0000'
    elif temp >= 30:
        return '#FF6600'
    elif temp >= 25:
        return '#FFCC00'
    elif temp >= 20:
        return '#33CC33'
    elif temp >= 15:
        return '#3399FF'
    else:
        return '#3333FF'


def create_temperature_map(localities, output_filename="temperature_map_selected.png"):
    """
    Create a temperature map with colored polygons for selected localities
    """
    temp_data = {}
    for locality in localities:
        data = get_temperature(locality['latitude'], locality['longitude'], 1)
        if data:
            daily = data.get('daily', {})
            max_temps = daily.get('temperature_2m_max', [])
            min_temps = daily.get('temperature_2m_min', [])
            if max_temps and min_temps:
                temp_data[locality['name']] = {
                    'max_temp': max_temps[0],
                    'min_temp': min_temps[0],
                    'avg_temp': (max_temps[0] + min_temps[0]) / 2
                }

    fig, ax = plt.subplots(figsize=(14, 10))
    ax.set_facecolor('#e8f4f8')

    lats = [loc['latitude'] for loc in localities]
    lons = [loc['longitude'] for loc in localities]
    padding = 3
    ax.set_xlim(min(lons) - padding, max(lons) + padding)
    ax.set_ylim(min(lats) - padding, max(lats) + padding)

    ax.grid(True, linestyle='--', alpha=0.3, color='gray', linewidth=0.5)
    ax.set_title('Temperature Map - Selected Localities\nHala\'ib | Sawakin | Port Sudan | Agig\n' +
                 datetime.now().strftime('%Y-%m-%d %H:%M'), fontsize=16, fontweight='bold', pad=20)
    ax.set_xlabel('Longitude', fontsize=12, fontweight='bold')
    ax.set_ylabel('Latitude', fontsize=12, fontweight='bold')

    for locality in localities:
        name = locality['name']
        if name not in temp_data:
            continue

        temp = temp_data[name]['avg_temp']
        color = get_temperature_color(temp)

        if locality['polygons']:
            for polygon_coords in locality['polygons']:
                poly = Polygon(polygon_coords, closed=True, facecolor=color,
                               edgecolor='black', linewidth=2, alpha=0.8)
                ax.add_patch(poly)
        else:
            circle = plt.Circle((locality['longitude'], locality['latitude']),
                                0.2, color=color, edgecolor='black', linewidth=2)
            ax.add_patch(circle)

        label_color = 'white' if temp > 30 else 'black'
        ax.text(locality['longitude'], locality['latitude'], f"{name}\n{temp:.1f}C",
                fontsize=11, fontweight='bold', ha='center', va='center', color=label_color,
                bbox=dict(boxstyle='round,pad=0.4', facecolor='white', edgecolor='black', alpha=0.85, linewidth=1.5))

    from matplotlib.patches import Patch
    legend_elements = [
        Patch(facecolor='#8B0000', edgecolor='black',
              label='>= 40C (Extreme Heat)'),
        Patch(facecolor='#FF0000', edgecolor='black', label='35-40C (Very Hot)'),
        Patch(facecolor='#FF6600', edgecolor='black', label='30-35C (Hot)'),
        Patch(facecolor='#FFCC00', edgecolor='black', label='25-30C (Warm)'),
        Patch(facecolor='#33CC33', edgecolor='black', label='20-25C (Moderate)'),
        Patch(facecolor='#3399FF', edgecolor='black', label='15-20C (Cool)'),
        Patch(facecolor='#3333FF', edgecolor='black', label='< 15C (Cold)')
    ]
    ax.legend(handles=legend_elements, loc='upper right', fontsize=10, title='Temperature Legend',
              title_fontsize=11, framealpha=0.9, edgecolor='black', fancybox=True)

    ax.annotate('N', xy=(0.02, 0.97), xycoords='axes fraction', fontsize=18, fontweight='bold',
                ha='center', va='center', bbox=dict(boxstyle='circle', facecolor='white', edgecolor='black', linewidth=2))
    ax.annotate('^', xy=(0.02, 0.92), xycoords='axes fraction',
                fontsize=16, fontweight='bold', ha='center', va='center')

    if temp_data:
        avg_temps = [d['avg_temp'] for d in temp_data.values()]
        stats_text = f"Temperature Statistics:\nHighest: {max(avg_temps):.1f}C\nLowest: {min(avg_temps):.1f}C\nAverage: {np.mean(avg_temps):.1f}C"
        ax.text(0.02, 0.35, stats_text, transform=ax.transAxes, fontsize=10, verticalalignment='top',
                bbox=dict(boxstyle='round', facecolor='white', alpha=0.8, edgecolor='black'))

    plt.tight_layout()
    plt.savefig(output_filename, dpi=300, bbox_inches='tight')
    print(f"Map saved as: {output_filename}")
    plt.show()
    return output_filename


def create_temperature_chart(localities, output_filename="temperature_chart_selected.png"):
    """
    Create a bar chart comparing temperatures for selected localities
    """
    temp_data = []
    for locality in localities:
        data = get_temperature(locality['latitude'], locality['longitude'], 1)
        if data:
            daily = data.get('daily', {})
            max_temps = daily.get('temperature_2m_max', [])
            min_temps = daily.get('temperature_2m_min', [])
            if max_temps and min_temps:
                temp_data.append({
                    'name': locality['name'],
                    'max_temp': max_temps[0],
                    'min_temp': min_temps[0],
                    'avg_temp': (max_temps[0] + min_temps[0]) / 2
                })

    if not temp_data:
        print("No temperature data available for chart")
        return None

    temp_data.sort(key=lambda x: x['avg_temp'], reverse=True)
    fig, ax = plt.subplots(figsize=(12, 7))

    names = [d['name'] for d in temp_data]
    max_temps = [d['max_temp'] for d in temp_data]
    min_temps = [d['min_temp'] for d in temp_data]
    avg_temps = [d['avg_temp'] for d in temp_data]

    x = np.arange(len(names))
    width = 0.25

    bars1 = ax.bar(x - width, max_temps, width, label='Max Temp',
                   color='red', alpha=0.7, edgecolor='black')
    bars2 = ax.bar(x, avg_temps, width, label='Avg Temp',
                   color='orange', alpha=0.7, edgecolor='black')
    bars3 = ax.bar(x + width, min_temps, width, label='Min Temp',
                   color='blue', alpha=0.7, edgecolor='black')

    for bars in [bars1, bars2, bars3]:
        for bar in bars:
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                    f'{height:.1f}C', ha='center', va='bottom', fontsize=9, fontweight='bold')

    ax.set_xlabel('Locality', fontsize=12, fontweight='bold')
    ax.set_ylabel('Temperature (C)', fontsize=12, fontweight='bold')
    ax.set_title('Temperature Comparison - Selected Localities\nHala\'ib | Sawakin | Port Sudan | Agig\n' +
                 datetime.now().strftime('%Y-%m-%d'), fontsize=14, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=0, ha='center', fontsize=10)
    ax.legend(loc='upper right', fontsize=10)
    ax.grid(True, alpha=0.3, axis='y', linestyle='--')

    ax.axhline(y=30, color='gray', linestyle='--', alpha=0.5)
    ax.axhline(y=35, color='orange', linestyle='--', alpha=0.3)
    ax.axhspan(40, 50, alpha=0.05, color='red')
    ax.axhspan(35, 40, alpha=0.05, color='orange')
    ax.axhspan(25, 35, alpha=0.05, color='yellow')

    plt.tight_layout()
    plt.savefig(output_filename, dpi=300, bbox_inches='tight')
    print(f"Chart saved as: {output_filename}")
    plt.show()
    return output_filename


def display_temperatures(localities, forecast_days=7):
    """
    Display temperature data in a formatted table
    """
    print("=" * 80)
    print("DAILY TEMPERATURE FORECAST - SELECTED LOCALITIES")
    print(f"Update Time: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"Total Localities: {len(localities)}")
    print("=" * 80)

    temp_data = {}
    for locality in localities:
        print(f"Fetching data for: {locality['name']}...", end=" ")
        data = get_temperature(
            locality['latitude'], locality['longitude'], forecast_days)
        if data:
            temp_data[locality['name']] = data
            print("SUCCESS")
        else:
            print("FAILED")

    print("\n" + "=" * 80)

    for locality in localities:
        name = locality['name']
        if name not in temp_data:
            continue

        data = temp_data[name]
        daily = data.get('daily', {})
        dates = daily.get('time', [])
        max_temps = daily.get('temperature_2m_max', [])
        min_temps = daily.get('temperature_2m_min', [])

        print(f"\nLocality: {name}")
        print(
            f"Coordinates: {locality['latitude']:.4f}, {locality['longitude']:.4f}")
        print(f"Area: {locality['area']:.2f} sqkm")
        print("-" * 65)
        print(
            f"{'Date':^12} | {'Max Temp C':^12} | {'Min Temp C':^12} | {'Avg Temp C':^12}")
        print("-" * 65)

        for i in range(len(dates)):
            date_obj = datetime.fromisoformat(dates[i])
            formatted_date = date_obj.strftime("%Y-%m-%d")
            avg_temp = (max_temps[i] + min_temps[i]) / 2
            print(
                f"{formatted_date:^12} | {max_temps[i]:^12.1f} | {min_temps[i]:^12.1f} | {avg_temp:^12.1f}")
        print("-" * 65)


def export_to_csv(localities, filename="temperature_data_selected.csv"):
    """
    Export temperature data to CSV file
    """
    import csv
    with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(['Locality', 'Latitude', 'Longitude',
                        'Date', 'Max Temp C', 'Min Temp C', 'Avg Temp C'])

        for locality in localities:
            data = get_temperature(
                locality['latitude'], locality['longitude'], 7)
            if data:
                daily = data.get('daily', {})
                dates = daily.get('time', [])
                max_temps = daily.get('temperature_2m_max', [])
                min_temps = daily.get('temperature_2m_min', [])

                for i in range(len(dates)):
                    date_obj = datetime.fromisoformat(dates[i])
                    avg_temp = (max_temps[i] + min_temps[i]) / 2
                    writer.writerow([
                        locality['name'],
                        f"{locality['latitude']:.4f}",
                        f"{locality['longitude']:.4f}",
                        date_obj.strftime("%Y-%m-%d"),
                        f"{max_temps[i]:.1f}",
                        f"{min_temps[i]:.1f}",
                        f"{avg_temp:.1f}"
                    ])
    print(f"Data exported to: {filename}")


if __name__ == "__main__":
    GEOJSON_FILE = "localaties.geojson"

    try:
        print("=" * 60)
        print("PORT SUDAN STATE - TEMPERATURE MAPPING SYSTEM")
        print("Selected Localities: Hala'ib, Sawakin, Port Sudan, Agig")
        print("=" * 60)

        localities = read_geojson(GEOJSON_FILE)

        if not localities:
            print("Error: No localities found in GeoJSON file")
        else:
            print(f"Status: Found {len(localities)} localities")
            display_temperatures(localities, forecast_days=7)

            print("\nGenerating temperature map...")
            create_temperature_map(localities)

            print("\nGenerating temperature chart...")
            create_temperature_chart(localities)

            export_to_csv(localities)

            print("\n" + "=" * 60)
            print("PROGRAM COMPLETED SUCCESSFULLY")
            print("Files generated:")
            print(" - temperature_map_selected.png")
            print(" - temperature_chart_selected.png")
            print(" - temperature_data_selected.csv")
            print("=" * 60)

    except FileNotFoundError:
        print(f"Error: GeoJSON file not found: {GEOJSON_FILE}")
    except json.JSONDecodeError:
        print("Error: Invalid GeoJSON format")
    except Exception as e:
        print(f"Unexpected error: {e}")
