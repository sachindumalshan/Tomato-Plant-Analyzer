from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
FOLDER_PATH = BASE_DIR / "images"
SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg"}
MIN_IMAGE_COUNT = 9


def count_image_files(folder: Path) -> int:
    return sum(1 for path in folder.iterdir() if path.suffix.lower() in SUPPORTED_EXTENSIONS)


while True:
    if count_image_files(FOLDER_PATH) >= MIN_IMAGE_COUNT:
        print(f"Folder contains at least {MIN_IMAGE_COUNT} image files.")
        subprocess.run([sys.executable, str(BASE_DIR / "diseaseApp.py")], check=False)
    else:
        print("The folder does not contain enough image files yet.")
    time.sleep(60)
