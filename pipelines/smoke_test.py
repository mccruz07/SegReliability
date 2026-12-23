"""Create a tiny synthetic image pair or check its CellProfiler CSV exports."""
import argparse
import csv
import hashlib
from pathlib import Path

import numpy as np
import tifffile

ROOT = Path(__file__).resolve().parent
CHANNELS = {
    "BBBC038": ("Nuclear",),
    "LIVECell": ("Phase",),
    "TissueNet": ("Nuclear", "Membrane"),
}


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def create(folder, dataset):
    """The image stays fixed. Merging the two labels changes the count but preserves the foreground."""
    y, x = np.indices((96, 96))
    r2 = (y - 48) ** 2 + np.minimum((x - 31) ** 2, (x - 65) ** 2)
    merged = (r2 <= 17**2).astype(np.uint16)
    reference = merged * (1 + (x > 48)).astype(np.uint16)
    images = {
        "Nuclear": 20 + 180 * np.exp(-r2 / 155),
        "Phase": 60 + 110 * np.exp(-((r2 - 289) / 120) ** 2),
        "Membrane": 20 + 200 * np.exp(-((r2 - 289) / 60) ** 2),
    }
    folder.mkdir(parents=True, exist_ok=False)
    for channel in CHANNELS[dataset]:
        data = images[channel]
        dtype = np.float32 if dataset == "TissueNet" else np.uint8
        tifffile.imwrite(folder / f"{channel}.tif", data.astype(dtype), metadata=None)
    rows = []
    for name, labels in (("reference", reference), ("merged", merged)):
        tifffile.imwrite(folder / f"{name}.tif", labels, metadata=None)
        row = {
            "Metadata_Dataset": dataset,
            "Metadata_ObjectType": "cell" if dataset == "LIVECell" else "nucleus",
            "Metadata_SampleID": "example",
            "Metadata_Condition": name,
            "Metadata_RunID": f"example_{name}",
            "Metadata_ImageSetKey": f"example_{name}",
            "Image_ObjectsPathName_Objects": str(folder),
            "Image_ObjectsFileName_Objects": f"{name}.tif",
        }
        for channel in CHANNELS[dataset]:
            row["Image_PathName_" + channel] = str(folder)
            row["Image_FileName_" + channel] = f"{channel}.tif"
        rows.append(row)
    with (folder / "LoadData.csv").open("x", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Prepared {folder / 'LoadData.csv'} for {dataset}.cppipe")


def check(folder, dataset):
    images = read_csv(folder / "MyExpt_Image.csv")
    objects = read_csv(folder / "MyExpt_Objects.csv")
    counts = {r["Metadata_RunID"]: int(float(r["Count_Objects"])) for r in images}
    if len(images) != 2 or counts != {"example_reference": 2, "example_merged": 1}:
        raise ValueError(f"Expected two objects and one merged object. Found {counts}")
    if len(objects) != 3:
        raise ValueError(f"Expected three object rows. Found {len(objects)}")
    keys = read_csv(ROOT / "features" / f"{dataset}.csv")
    wanted = {row["csv_name"] for row in keys}
    missing = wanted.difference(objects[0])
    if missing:
        raise ValueError(f"Missing object features: {sorted(missing)}")
    print(f"{dataset}: both counts and all {len(wanted)} feature names match.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("create", "check"))
    parser.add_argument("dataset", choices=CHANNELS)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    for row in read_csv(ROOT / "provenance.csv"):
        data = (ROOT / row["pipeline"]).read_bytes().replace(b"\r\n", b"\n")
        if hashlib.sha256(data).hexdigest() != row["pipeline_sha256"]:
            raise ValueError(f"Pipeline differs from the published file: {row['pipeline']}")
    action = create if args.action == "create" else check
    action(args.folder.resolve(), args.dataset)


if __name__ == "__main__":
    main()

