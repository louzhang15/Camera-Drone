# EmberCam microSD card

The iPhone page loads the object detector from this card, so tracking works with no internet. Flying and video work without the card.

## Card

- microSD, 32 GB or smaller, formatted FAT32. The ESP32-CAM does not read exFAT (most 64 GB+ cards ship as exFAT).
- About 20 MB of files.

## Layout on the card

```
<card root>/
  models/
    tf.min.js                          1,469,843 B
    coco-ssd.min.js                        9,299 B
    ssdlite_mobilenet_v2/
      model.json                         527,315 B
      group1-shard1of5                 4,194,304 B
      group1-shard2of5                 4,194,304 B
      group1-shard3of5                 4,194,304 B
      group1-shard4of5                 4,194,304 B
      group1-shard5of5                 1,257,312 B
```

The page asks for `http://192.168.43.200/models/...`. The camera maps that to `/models/...` on the card. Names are case-sensitive in the page, so keep them exactly as above.

## Easiest way

From the `software` folder, with Python 3 and internet:

```
python tools/fetch_models.py
```

This fills `software/sdcard/models/`. Copy the `models` folder to the card root. Or write straight to the card (Windows example, card is `E:`):

```
python tools/fetch_models.py --out E:\
```

## Manual download

| File on card | Source |
|---|---|
| `models/tf.min.js` | npm package `@tensorflow/tfjs` version `4.22.0`, file `dist/tf.min.js`. Tarball: `https://registry.npmjs.org/@tensorflow/tfjs/-/tfjs-4.22.0.tgz`. Also at `https://cdn.jsdelivr.net/npm/@tensorflow/tfjs@4.22.0/dist/tf.min.js` |
| `models/coco-ssd.min.js` | npm package `@tensorflow-models/coco-ssd` version `2.2.3`, file `dist/coco-ssd.min.js`. Tarball: `https://registry.npmjs.org/@tensorflow-models/coco-ssd/-/coco-ssd-2.2.3.tgz`. Also at `https://cdn.jsdelivr.net/npm/@tensorflow-models/coco-ssd@2.2.3/dist/coco-ssd.min.js` |
| `models/ssdlite_mobilenet_v2/model.json` | `https://storage.googleapis.com/tfjs-models/savedmodel/ssdlite_mobilenet_v2/model.json` |
| `models/ssdlite_mobilenet_v2/group1-shard1of5` to `group1-shard5of5` | Same folder URL, for example `https://storage.googleapis.com/tfjs-models/savedmodel/ssdlite_mobilenet_v2/group1-shard1of5` |

The model URL is the one coco-ssd 2.2.3 uses for `base: "lite_mobilenet_v2"`. The npm tarballs unpack to a `package/` folder; take the file from `package/dist/`.

## First load

The first page load copies about 20 MB from the card over Wi-Fi. Expect 20 to 60 seconds. The camera sends the files with `Cache-Control: max-age=31536000, immutable`, so Safari keeps them for later visits unless it clears its cache. "Add to Home Screen" keeps the cache more reliably than a normal tab.

## If tracking says "Tracking off"

- Check the card is FAT32 and the serial log says `SD card: mounted`.
- Open `http://192.168.43.200/models/coco-ssd.min.js` in Safari. You should see JavaScript. A 404 means a wrong folder or file name.
