from pathlib import Path
import io, zipfile, requests
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
URL = 'https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip'
DATA.mkdir(exist_ok=True)
required = ['orders.csv', 'customers.csv', 'stores.csv', 'riders.csv', 'experiment_assignment.csv', 'cost_sheet.json', 'cost_rider_by_hour.csv']
if all((DATA / name).exists() for name in required):
    print('Dataset files already exist in data/.')
else:
    print('Downloading challenge dataset...')
    response = requests.get(URL, timeout=120)
    response.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        archive.extractall(DATA)
    print('Extracted dataset into', DATA)
