# Borough

A small city builder for phones and desktops, made with the
[Sindri](https://github.com/vardirhq/sindri-engine) engine.

Lay roads, zone land for homes, shops and works, and watch the borough grow
where it is wanted. Every winter the council votes: keep residents in work and
out of the smoke, or be voted out.

Play it in a browser at <https://vardirhq.github.io/borough/> once `main` has
deployed (WebGPU: a recent Chrome, Edge or Safari).

## Working on it

Borough builds against the Sindri commit in `.sindri-engine`. From a checkout
of `vardirhq/sindri-engine` at that commit, next to this one:

```bash
cargo build -p sindri-cli -p decay-lsp
../sindri-engine/target/debug/sindri project check
../sindri-engine/target/debug/decay-lsp --check .
tests/play.sh ../sindri-engine/target/debug/sindri
```

The buildings are generated, not modelled:

```bash
python3 tools/buildings.py   # every model and prefab, from the palette
python3 tools/scene.py       # the game, review and stress scenes
python3 -m unittest discover -s tests
```

`docs/plan.md` is the design and the order of work; `AGENTS.md` is the guide
for coding agents; `docs/working-with-sindri.md` is a report on what building
Borough with Sindri has been like.
