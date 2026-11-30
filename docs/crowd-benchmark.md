# Borough crowd rendering benchmark

This benchmark measures the cost of drawing a crowd in the pinned Sindri web
player. It uses Borough’s actual walker and car meshes on the existing dense
24 × 24 stress town. Each crowd is 80% walkers and 20% cars, spread along road
tiles at repeatable positions.

| Camera | Authored actors per scene | Question |
| --- | --- | --- |
| Town overview | 0, 250, 1,000, 2,500 | How much work does the rendered crowd add as it gets larger? |
| Close street | 0, 2,500 | How much crowd work does narrowing the view remove? |

The scene generator creates isolated projects under the requested output
directory. The actors are static and there is no game HUD, traffic simulation,
or character animation in these fixtures. Each image uses the same lighting
and shadows as the existing stress scene.

## Run it

The Borough workflow runs this benchmark when a benchmark tool or the engine
pin changes in a PR. A manual workflow run also produces the
`borough-crowd-<run-id>` artifact with raw samples at 1280 × 720 and
390 × 844. Visual proof comes from the native captures in the Borough shots
artifact. CI uses headless Chromium with software WebGPU. Its frame intervals
describe the runner, and a phone-sized viewport keeps its CSS-pixel
dimensions.

To run the same fixtures, use the exporter and browser player from Borough’s
engine pin. Set `SINDRI_EXPORT` to the exporter binary, `SINDRI_PLAYER` to the
directory containing the browser JS and WASM, and `CHROMIUM_PATH` to Chrome or
Chromium. Use a browser and machine with working WebGPU.

```sh
bench=$(mktemp -d)
python3 tools/crowd_scenes.py "$bench/projects"
for project in "$bench"/projects/*; do
  name=$(basename "$project")
  "$SINDRI_EXPORT" "$project" "$bench/web/$name" --base "/$name/"
  mkdir -p "$bench/web/$name/pkg"
  cp "$SINDRI_PLAYER/sindri_player.js" "$SINDRI_PLAYER/sindri_player_bg.wasm" "$bench/web/$name/pkg/"
done
npm install --prefix "$bench/node" --no-audit --no-fund playwright@1.62.1
NODE_PATH="$bench/node/node_modules" CHROMIUM_PATH="$CHROMIUM_PATH" \
  node tools/crowd_benchmark.cjs "$bench/web" "$bench/report"
```

The runner records submitted WebGPU draw calls across the render passes,
including shadow work, and the instance counts supplied to direct draws.
One instanced draw can include many model primitives. The instance total
counts submissions across primitives and passes, so one actor can contribute
several instances. The runner checks culling using the crowd's added instances
and checks batching using its added draws. It also records the time between
browser frames with submitted draws. A mapped-buffer allocation or lost device instance triggers up to two
retries in fresh browsers. The raw report preserves the earlier attempts.
Missing assets and generic timeouts fail the run. Compare a crowd against
its own successful control. A software run with no complete overview pair
records diagnostics and a CI warning. A hardware run requires a complete
pair. Intermittent device failures can affect the control too, so they
cannot establish an actor limit. After the loading screen leaves, it discards ten warm-up frames and samples thirty. Frame intervals
include browser overhead and display scheduling. Keep the browser, viewport,
device scale, and shadow settings fixed when comparing changes. Subtract
each camera's own zero-actor scene to isolate the cost of the crowd.

CI also captures the two largest workloads with the native player.
The same generated projects run in Sindri's native
`project-benchmark <project> <report.json> [frames] [settle]` harness. Use its
script, extraction, and GPU counters to isolate native costs. For a phone
performance claim, repeat the browser test on physical hardware at its actual
device scale and record hardware and browser details.

## Imported model instancing baseline

[Sindri PR #713](https://github.com/vardirhq/sindri-engine/pull/713) measured
these fixtures offscreen at 1280 × 720 using Vulkan and llvmpipe. The values
are median physical 3D draws per frame, including shadows.

| Camera and actor count | Before | Instanced |
| --- | ---: | ---: |
| Overview, 0 actors | 5,569 | 84 |
| Overview, 250 actors | 7,786 | 122 |
| Overview, 2,500 actors | 27,684 | 122 |
| Street, 2,500 actors | 16,116 | 122 |
