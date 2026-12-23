#!/usr/bin/env python3
"""Check for the seven required town SVG layer files."""
import argparse
from pathlib import Path
from rich.console import Console
from rich.table import Table

LAYERS = ('terrain', 'ground', 'water', 'roads', 'streets', 'blocks', 'buildings')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('asset', help='Asset number or directory name, e.g. 000001 or asset-000001')
    args = parser.parse_args()
    asset = args.asset if args.asset.startswith('asset-') else f'asset-{args.asset}'
    directory = Path('cms') / asset / 'layers'
    console = Console()
    console.print(f'Town layers: {directory}', markup=False)
    table = Table('Layer', 'Status')
    missing = 0
    for layer in LAYERS:
        filename = f'{layer}.svg'
        found = (directory / filename).is_file()
        table.add_row(filename, '[green]Found[/green]' if found else '[red]Missing[/red]')
        missing += not found
    console.print(table)
    console.print(f'{len(LAYERS) - missing}/{len(LAYERS)} layers found.')
    return 1 if missing else 0


if __name__ == '__main__':
    raise SystemExit(main())
