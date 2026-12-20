# Laptop recognition for the RGB camera

This is a visible-light bench experiment. The laptop runs the [OpenCV Zoo NanoDet model](https://github.com/opencv/opencv_zoo/tree/main/models/object_detection_nanodet) on JPEG snapshots. The 80 COCO labels cover people, some animals and common objects. They do not include fire or smoke. A score is a model output, not a probability of survival or proof of identity. An empty list never establishes that an area is clear.

## Install while online

In PowerShell at the repository root with Python 3.10–3.13, create an environment outside the checkout.

```powershell
python -m venv "$env:LOCALAPPDATA\EmberVision"
$py = "$env:LOCALAPPDATA\EmberVision\Scripts\python.exe"
& $py -m pip install -r recognition/requirements.txt
& $py recognition/download_model.py
```

The downloader checks the model's SHA-256 before saving it. For a quick test, use an existing photo or this public test image.

```powershell
curl.exe -fsSL https://raw.githubusercontent.com/ultralytics/ultralytics/main/ultralytics/assets/bus.jpg -o "$env:TEMP\ember-bus.jpg"
& $py recognition/detect.py "$env:TEMP\ember-bus.jpg" --once
```

On Windows with Python 3.10 the sample produced a bus and three person boxes at the default threshold of 0.4. Each xywh array gives the top left x, y, width and height in pixels. Omit `--once` to view the annotated photo. Press a key to close it.

## Try the camera with propellers removed

Join the drone Wi-Fi from the laptop. Test a single frame before opening the continuous view.

```powershell
& $py recognition/detect.py --once
& $py recognition/detect.py
```

The default address is `http://192.168.4.1/camera.jpg`. Supply a different snapshot URL as the first argument if necessary. The viewer waits at least 250 ms between requests. Press Q or Escape to exit. A dropped connection ends the process. Reconnect and restart. The viewer sends no flight commands. Keep the aircraft on the bench while testing Wi-Fi load and latency. Simultaneous phone and laptop connections need hardware verification.

A local HTTP server successfully served the bus image and a blank frame through the same snapshot path. No aircraft, smoke or thermal sensor was involved. This model requires replacement and validation on representative LWIR data for thermal use.
