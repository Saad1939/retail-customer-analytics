"""Download the Online Retail II workbook from the UCI repository.

Run once. The raw file is ~45 MB and is not committed to git; the cleaned
outputs in data/processed and data/marts are.
"""

import io
import urllib.request
import zipfile

from config import DATASET_PAGE, DATASET_URL, RAW_XLSX


def main() -> None:
    if RAW_XLSX.exists():
        print(f"Raw file already present: {RAW_XLSX}")
        return

    print(f"Downloading {DATASET_URL} ...")
    with urllib.request.urlopen(DATASET_URL, timeout=180) as response:
        payload = response.read()

    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        name = next(n for n in archive.namelist() if n.lower().endswith(".xlsx"))
        with archive.open(name) as source, open(RAW_XLSX, "wb") as target:
            target.write(source.read())

    print(f"Saved {RAW_XLSX} ({RAW_XLSX.stat().st_size / 1e6:.1f} MB)")
    print(f"Source: {DATASET_PAGE}")


if __name__ == "__main__":
    main()
