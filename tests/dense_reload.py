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


def registry_cell(x, z):
    if x == 12:
        return "00"  # The two street networks never meet.
    if z % 4 == 0 or x in (0, 14):
        return "10"
    if x == 1:
        return "c0" if z % 3 == 0 else "43" if z % 3 == 1 else "33"
    if x >= 15:
        return "43"
    if 2 <= x <= 11:
        index = (z - 1 - z // 4) * 10 + x - 2
        if index < 68:
            return "23"
        if index < 75:
            return "21"
    return "00"


def education_cell(x, z):
    if z == 12 and 6 <= x <= 18:
        return "10"
    return {(9, 11): "21", (8, 11): "31", (9, 13): "41", (14, 11): "c0"}.get((x, z), "00")


def prepare(project, layout):
    manifest = (ROOT / "sindri.toml").read_text(encoding="utf-8")
    manifest = manifest.replace('main_scene = "assets/borough.scene"',
                                'main_scene = "assets/dense-save-fixture.scene"')
    manifest = manifest.replace('scenes = [', 'scenes = ["assets/borough.scene", ', 1)
    (project / "sindri.toml").write_text(manifest, encoding="utf-8")
    assets = project / "assets"
    shutil.copytree(ROOT / "assets", assets)
    land = "".join(layout(x, z) for z in range(24) for x in range(24))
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


def play_fixture(sindri, shots, name, layout):
    steps_file = Path(__file__).with_name("play") / "fixtures" / f"{name}.steps"
    steps = " ".join(line.split("#", 1)[0].strip() for line in steps_file.read_text().splitlines())
    report = Path(shots) / f"{name}.json"
    with tempfile.TemporaryDirectory(prefix=f"borough-{name}-") as temp:
        project = Path(temp)
        prepare(project, layout)
        with report.open("w", encoding="utf-8") as out:
            run = subprocess.run(
                [sindri, "play", "run", str(project), "--steps", steps, "--size", "390x844", "--shots", str(Path(shots) / name),
                 "--format", "json"],
                stdout=out,
                check=False,
            )
    if run.returncode:
        print(f"FAIL {name}. See {report}", file=sys.stderr)
    else:
        print(f"pass {name}")
    return run.returncode


def main():
    sindri, shots = sys.argv[1:]
    results = [
        play_fixture(sindri, shots, "dense-reload", cell),
        play_fixture(sindri, shots, "resident-registry", registry_cell),
        play_fixture(sindri, shots, "school-progression", education_cell),
    ]
    return int(any(results))


if __name__ == "__main__":
    sys.exit(main())
