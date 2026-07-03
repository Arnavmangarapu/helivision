"""
Cleanup Service

Runs in the background to delete older output images 
and prevent the SD card from filling up.
"""
import os
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
BASE_OUTPUT_DIR = PROJECT_ROOT / "output"
MAX_IMAGES = 40
CHECK_INTERVAL = 10  # seconds

def get_latest_output_folder(base_dir):
    subdirs = [d for d in Path(base_dir).iterdir() if d.is_dir()]
    if not subdirs:
        return None
    return max(subdirs, key=lambda d: d.stat().st_mtime)

def cleanup_images(folder, max_images):
    images = sorted(folder.glob("*.jpg"), key=lambda f: f.stat().st_mtime)
    if len(images) > max_images:
        for img in images[:len(images) - max_images]:
            try:
                img.unlink()
                print(f"[DELETED] {img.name}")
            except Exception as e:
                print(f"[ERROR] Could not delete {img.name}: {e}")

if __name__ == "__main__":
    print("[STARTED] Dynamic image cleanup service.")
    print(f"[WATCHING] Base directory: {BASE_OUTPUT_DIR}")
    while True:
        latest_folder = get_latest_output_folder(BASE_OUTPUT_DIR)
        if latest_folder:
            cleanup_images(latest_folder, MAX_IMAGES)
        else:
            print("[INFO] No folders yet.")
        time.sleep(CHECK_INTERVAL)
