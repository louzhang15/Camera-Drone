"""Download the OpenCV Zoo NanoDet model once, before joining drone Wi-Fi."""
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

MODEL = Path(__file__).with_name("nanodet.onnx")
URL = ("https://media.githubusercontent.com/media/opencv/opencv_zoo/main/"
       "models/object_detection_nanodet/object_detection_nanodet_2022nov.onnx")
DIGEST = "4b82da9944b88577175ee23a459dce2e26e6e4be573def65b1055dc2d9720186"

if __name__ == "__main__":
    with urlopen(URL, timeout=45) as response:
        data = response.read(4_000_000)
    if sha256(data).hexdigest() != DIGEST:
        raise SystemExit("Model checksum mismatch. Nothing saved.")
    MODEL.write_bytes(data)
    print("Verified and saved", MODEL)
