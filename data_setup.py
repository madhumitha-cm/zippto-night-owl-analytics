import sys
import subprocess
import zipfile
import io
import shutil
import urllib.request
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).resolve().parent


def ensure_data():

    orders = ROOT / "data/cleaned/orders_with_economics.csv"
    assignments = ROOT / "data/raw/experiment_assignment.csv"

    # Use existing data when running locally
    if orders.exists() and assignments.exists():
        return

    # Prepare folders on the cloud server
    raw = ROOT / "data/raw"
    cleaned = ROOT / "data/cleaned"

    raw.mkdir(parents=True, exist_ok=True)
    cleaned.mkdir(parents=True, exist_ok=True)
    (ROOT / "outputs").mkdir(exist_ok=True)

    # Download from the competition's dataset source
    url = st.secrets["ZIPPTO_DATASET_URL"]

    with urllib.request.urlopen(url, timeout=120) as response:
        archive = response.read()

    required_files = [
        "orders.csv",
        "customers.csv",
        "stores.csv",
        "riders.csv",
        "experiment_assignment.csv",
        "cost_sheet.json",
        "cost_rider_by_hour.csv"
    ]

    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        for filename in required_files:
            with z.open(filename) as source:
                with open(raw / filename, "wb") as target:
                    shutil.copyfileobj(source, target)

    # Recreate cleaned data and unit economics
    for script in [
        "02_data_cleaning.py",
        "03_unit_economics.py"
    ]:
        subprocess.run(
            [sys.executable, str(ROOT / "scripts" / script)],
            cwd=ROOT,
            check=True
        )