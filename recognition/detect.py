"""Visible-light bench demo. No flight commands or rescue decisions."""
import argparse
import json
from pathlib import Path
from urllib.request import urlopen

import cv2
import numpy as np

from download_model import MODEL

LABELS = (
    "person,bicycle,car,motorcycle,airplane,bus,train,truck,boat,traffic light,"
    "fire hydrant,stop sign,parking meter,bench,bird,cat,dog,horse,sheep,cow,"
    "elephant,bear,zebra,giraffe,backpack,umbrella,handbag,tie,suitcase,frisbee,"
    "skis,snowboard,sports ball,kite,baseball bat,baseball glove,skateboard,"
    "surfboard,tennis racket,bottle,wine glass,cup,fork,knife,spoon,bowl,banana,"
    "apple,sandwich,orange,broccoli,carrot,hot dog,pizza,donut,cake,chair,couch,"
    "potted plant,bed,dining table,toilet,tv,laptop,mouse,remote,keyboard,"
    "cell phone,microwave,oven,toaster,sink,refrigerator,book,clock,vase,"
    "scissors,teddy bear,hair drier,toothbrush"
).split(",")
SIZE = 416


def detect(net, frame, threshold):
    h, w = frame.shape[:2]
    scale = SIZE / max(h, w)
    nw, nh = max(1, round(w * scale)), max(1, round(h * scale))
    x, y = (SIZE - nw) // 2, (SIZE - nh) // 2
    square = np.zeros((SIZE, SIZE, 3), np.float32)
    square[y:y+nh, x:x+nw] = cv2.resize(frame, (nw, nh))[:, :, ::-1]
    square -= (103.53, 116.28, 123.675)
    square /= (57.375, 57.12, 58.395)
    net.setInput(cv2.dnn.blobFromImage(square))
    outputs = net.forward(net.getUnconnectedOutLayersNames())
    boxes, scores, classes = [], [], []
    for stride, probs, logits in zip((8, 16, 32), outputs[::2], outputs[1::2]):
        # Each grid cell predicts 80 class scores and four 8-bin edge distances.
        for i in np.flatnonzero(probs[0].max(axis=1) > threshold):
            row, col = divmod(i, SIZE // stride)
            center = (np.array([col, row, col, row]) + .5) * stride - .5
            bins = logits[0, i].reshape(4, 8)
            weights = np.exp(bins - bins.max(axis=1, keepdims=True))
            distances = (weights @ np.arange(8)) / weights.sum(axis=1)
            edges = center + stride * distances * [-1, -1, 1, 1]
            coords = (edges - [x, y, x, y]) / scale
            a, b, c, d = np.clip(coords.round(), 0, [w, h, w, h]).astype(int).tolist()
            if c > a and d > b:
                boxes.append([a, b, c-a, d-b])
                scores.append(float(probs[0, i].max()))
                classes.append(int(probs[0, i].argmax()))
    keep = cv2.dnn.NMSBoxesBatched(boxes, scores, classes, threshold, .55)
    return [dict(label=LABELS[classes[i]], score=round(scores[i], 3), xywh=boxes[i])
            for i in keep]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", nargs="?", default="http://192.168.4.1/camera.jpg")
    parser.add_argument("--once", action="store_true", help="Print JSON and exit without a window")
    parser.add_argument("--threshold", type=float, default=.4)
    args = parser.parse_args()
    if not 0 < args.threshold < 1:
        parser.error("threshold must be between 0 and 1")
    if not MODEL.exists():
        parser.error("Run download_model.py while online first")
    net = cv2.dnn.readNet(str(MODEL))
    live = args.source.startswith(("http://", "https://"))
    while True:
        if live:
            with urlopen(args.source, timeout=2) as response:
                data = response.read(4_000_000)
        else:
            data = Path(args.source).read_bytes()
        frame = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR) if data else None
        if frame is None:
            raise SystemExit("Invalid camera image. No result available.")
        results = detect(net, frame, args.threshold)
        print(json.dumps(results), flush=True)
        if args.once:
            return
        for result in results:
            x, y, w, h = result["xywh"]
            cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 255), 2)
            cv2.putText(frame, f"{result['label']} {result['score']:.2f}",
                        (x, max(16, y-4)), cv2.FONT_HERSHEY_SIMPLEX, .5, (0, 255, 255), 2)
        cv2.imshow("RGB bench demo | unverified | Q to quit", frame)
        if cv2.waitKey(250 if live else 0) & 255 in (27, ord("q")) or not live:
            return


if __name__ == "__main__":
    try:
        main()
    except OSError as exc:
        raise SystemExit(f"Image unavailable: {exc}") from exc
    finally:
        cv2.destroyAllWindows()
