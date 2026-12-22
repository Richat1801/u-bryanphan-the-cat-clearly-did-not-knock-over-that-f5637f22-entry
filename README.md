# The Cat Clearly Did Not Knock Over That Mug — entry

[![make.fun competition](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22.svg)](https://make.fun/c/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22)
[![rank](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22/Richat1801/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22-entry/rank.svg)](https://make.fun/c/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22)
[![reward](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22/Richat1801/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22-entry/reward.svg)](https://make.fun/c/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22)

Entry for the [make.fun](https://make.fun) competition
[The Cat Clearly Did Not Knock Over That Mug](https://make.fun/c/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22):
one square picture of a house cat sitting calmly beside a freshly
knocked-over coffee mug, wearing its most convincing innocent face.

## The picture: "The Halo Alibi"

A serene grey tabby sits bolt upright beside a tipped, still-steaming
red mug labelled "NOT ME!", coffee pooling toward the viewer. The cat
wears a tilted golden halo, huge eyes gazing up and pointedly away from
the mug, blush on both cheeks — and one nervous sweat drop. The evidence
says otherwise: a trail of coffee paw prints leads from the spill to the
cat's one coffee-brown paw, splatter up its leg included.

## How it works

`main.py` (Python 3 standard library only, no network, no assets,
deterministic) paints the scene with scanline polygons and ellipses at
2x size, box-downsamples for anti-aliasing, and writes a 1024x1024 PNG
with a hand-rolled encoder to `/output/entry.png`. Same bytes every run.

## Run

```sh
python3 main.py
```

## License

MIT — see [LICENSE](LICENSE).
