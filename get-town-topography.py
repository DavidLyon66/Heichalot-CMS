#!/usr/bin/env python3
"""Guided launcher for town terrain download websites."""
import webbrowser

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.prompt import Prompt
    from rich.table import Table
except ImportError:
    raise SystemExit('Install Rich first: python -m pip install rich')

PROVIDERS = {
    '1': {
        'name': 'TouchTerrain',
        'url': 'https://touchterrain.org/',
        'formats': 'STL / OBJ',
        'steps': [
            'Find the town on the map.',
            'Adjust the selection rectangle to cover the town.',
            'Choose the elevation dataset and output settings.',
            'Export and download the terrain archive.',
        ],
    },
    '2': {
        'name': 'OpenTopography',
        'url': 'https://opentopography.org/',
        'formats': 'DEM / GeoTIFF',
        'steps': [
            'Open the data portal and find a suitable elevation dataset.',
            'Locate the town and select the required area.',
            'Choose GeoTIFF elevation data where available.',
            'Submit the request and download the result. Sign in if required.',
        ],
    },
    '3': {
        'name': 'Elevation API',
        'url': 'https://elevationapi.com/',
        'formats': '3D terrain / elevation data',
        'steps': [
            'Find the terrain model or elevation download tool.',
            'Locate the town and select the required area.',
            'Choose glTF or another suitable mesh format if offered.',
            'Download the terrain and any accompanying textures or metadata.',
        ],
    },
}

console = Console()


def main():
    console.print(Panel('Town Topography Utility', title='Old Jewish Town Modeller', border_style='cyan'))
    table = Table(title='Terrain providers')
    table.add_column('No.', style='cyan')
    table.add_column('Provider')
    table.add_column('Output')
    for key, provider in PROVIDERS.items():
        table.add_row(key, provider['name'], provider['formats'])
    table.add_row('q', 'Quit', '')
    console.print(table)
    choice = Prompt.ask('Select provider', choices=[*PROVIDERS, 'q'], default='3')
    if choice == 'q':
        return
    town = Prompt.ask('Town name (include country if useful)').strip()
    provider = PROVIDERS[choice]
    console.print('\n[bold cyan]Download instructions[/bold cyan]')
    console.print(f'Town: {town or "Not specified"}', markup=False)
    console.print(f'Provider: {provider["name"]}', markup=False)
    for number, step in enumerate(provider['steps'], 1):
        console.print(f'{number}. {step}')
    console.print('\nKeep the geographical bounds, scale and elevation metadata with the download.')
    console.print('Enter the town name manually on the provider website.')
    url = provider['url']
    console.print(f'\nOpening {url}')
    try:
        if not webbrowser.open(url, new=2):
            console.print('[yellow]Could not launch browser. Open the URL above manually.[/yellow]')
    except (webbrowser.Error, OSError) as exc:
        console.print(f'Browser launch failed: {exc}', markup=False)


if __name__ == '__main__':
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        console.print('\nCancelled.')
