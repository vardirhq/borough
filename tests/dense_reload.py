"""Open a dense v2 save on the pinned engine, then edit it and reopen it."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]


def cell(x, z):
    if z % 4 == 0:
        return "10"  # Road
    if (x + 3 * z) % 5 == 0:
        return "60" if (x + z) % 2 else "a0"  # Power plant or water tower
    if (x + z) % 6 == 0:
        return "43"  # Large factory
    if (x + z) % 4 == 0:
        return "33"  # Large shop
    return "23"  # Large residence


def prepare(project):
    manifest = (ROOT / "sindri.toml").read_text(encoding="utf-8")
    manifest = manifest.replace('main_scene = "assets/borough.scene"',
                                'main_scene = "assets/dense-save-fixture.scene"')
    manifest = manifest.replace('scenes = [', 'scenes = ["assets/borough.scene", ', 1)
    (project / "sindri.toml").write_text(manifest, encoding="utf-8")
    assets = project / "assets"
    shutil.copytree(ROOT / "assets", assets)
    land = "".join(cell(x, z) for z in range(24) for x in range(24))
    snapshot = "2" + land + "0" * 576
    seed = assets / "scripts" / "dense-save-fixture.decay"
    seed.write_text(
        f"""script DenseSaveFixture {{
    fn start() {{
        Save.set_text("borough.land", "{"00" * 576}");
        Save.set_text("borough.land.v2", "{snapshot}");
        Save.set_number("borough.money", 1543133.0);
        Save.set_number("borough.year", 94.0);
        Save.set_number("borough.month", 11.0);
        Save.set_number("borough.level", 5.0);
        Save.set_number("borough.goal", 16.0);
        Scene.go("borough.scene");
    }}
}}
""",
        encoding="utf-8",
    )
    scene = {
        "format_version": 10,
        "metadata": {"name": "Dense save fixture"},
        "entities": [{
            "id": "seed-save",
            "name": "Seed save",
            "components": {"sindri.script": {
                "source": "scripts/dense-save-fixture.decay",
                "script": "DenseSaveFixture",
            }},
        }],
    }
    (assets / "dense-save-fixture.scene").write_text(json.dumps(scene), encoding="utf-8")


def main():
    sindri, shots = sys.argv[1:]
    steps_file = Path(__file__).with_name("play") / "fixtures" / "dense-reload.steps"
    steps = " ".join(line.split("#", 1)[0].strip() for line in steps_file.read_text().splitlines())
    report = Path(shots) / "dense-reload.json"
    with tempfile.TemporaryDirectory(prefix="borough-dense-reload-") as temp:
        project = Path(temp)
        prepare(project)
        with report.open("w", encoding="utf-8") as out:
            run = subprocess.run(
                [sindri, "play", "run", str(project), "--steps", steps, "--size", "390x844",
                 "--format", "json"],
                stdout=out,
                check=False,
            )
    if run.returncode:
        print(f"FAIL dense-reload. See {report}", file=sys.stderr)
    return run.returncode


if __name__ == "__main__":
    sys.exit(main())
