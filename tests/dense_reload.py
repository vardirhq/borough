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


def expanded_cell(x, z):
    if z == 44 and 41 <= x <= 45:
        return "10"
    if z == 45:
        return {42: "21", 43: "31", 44: "41", 45: "c0"}.get(x, "00")
    if not (8 <= x <= 39 and 24 <= z <= 43):
        return "00"
    if z % 4 == 0 or x in (8, 39):
        return "10"
    if (x + 2 * z) % 17 == 0:
        return "c0"
    if (x + z) % 9 == 0:
        return "60"
    if (x + z) % 7 == 0:
        return "a0"
    if x % 7 == 3:
        return "43"
    if x % 6 == 2:
        return "33"
    return "23" if (x + z) % 4 == 1 else "22"


def fire_response_cell(x, z):
    if z in (8, 12) and 4 <= x <= 21:
        return "10"
    if x == 4 and 9 <= z <= 11:
        return "10"
    return {(15, 13): "e0", (19, 13): "e0", (19, 7): "21"}.get((x, z), "00")


def police_ambulance_cell(x, z):
    if (x, z) == (15, 13):
        return "d0"
    if (x, z) == (19, 13):
        return "b0"
    return fire_response_cell(x, z)


def neighborhood_cell(x, z):
    if z == 12 and 7 <= x <= 21 and x != 15:
        return "10"
    return {(13, 13): "21", (10, 11): "60", (18, 11): "31", (20, 11): "c0"}.get((x, z), "00")


def utility_priority_cell(x, z):
    if z in (8, 12) and 4 <= x <= 18:
        return "10"
    if x == 4 and 9 <= z <= 11:
        return "10"
    if (x, z) == (16, 13):
        return "90"
    if (x, z) == (16, 14):
        return "a0"
    if (x, z) == (16, 7) or (z == 11 and x in (5, 6, 8, 10, 14, 15, 17)):
        return "43"
    return "00"


def commuter_cell(x, z):
    if z == 24 and 6 <= x <= 40 and x != 23:
        return "10"
    if z == 32 and 6 <= x <= 40:
        return "10"
    if x in (6, 40) and 25 <= z <= 31:
        return "10"
    if (x, z) == (20, 23):
        return "b0"
    if z in (23, 25) and 7 <= x <= 21:
        return "23"
    if z in (23, 25) and 29 <= x <= 39:
        return "33"
    return {(5, 24): "d0", (5, 25): "e0"}.get((x, z), "00")



def local_delivery_cell(x, z):
    if z == 12 and 9 <= x <= 14:
        return "10"
    # Both driveways meet the same street tile: the van needs to turn around.
    return {(11, 11): "21", (11, 13): "31", (12, 13): "60"}.get((x, z), "00")



def planning_cell(x, z):
    if (x, z) == (9, 12):
        return "10"
    return {(8, 12): "70", (9, 11): "90"}.get((x, z), "00")


def planning_infill_cell(x, z):
    if z == 12 and 9 <= x <= 12:
        return "10"
    return planning_cell(x, z)



def planning_office_cell(x, z):
    if z == 12 and 5 <= x <= 19:
        return "10"
    if z == 12 and x == 4:
        return "70"
    if z == 11 and x in (5, 18):
        return "90"
    return "00"


def planning_market_cell(x, z):
    # An existing small town with housing already approved beyond its population.
    if z == 12 and 5 <= x <= 19:
        return "10"
    if z == 13 and 6 <= x <= 9:
        return "21"
    if z == 13 and 10 <= x <= 17:
        return "20"
    return {(4, 12): "70", (5, 11): "90", (18, 11): "90"}.get((x, z), "00")


def industrial_siting_cell(x, z, *, alternate_site):
    # Reserve two feasible sites. The first is upwind of the homes.
    if z == 12 and 5 <= x <= 7:
        return "10"
    if 5 <= x <= 7 and z in (13, 14):
        return "00"
    if (x, z) == (6, 11):
        return "90"
    if x == 5 and z in (10, 11):
        return "20"
    if z == 13 and 8 <= x <= 11:
        return "21"
    if (x, z) == (8, 14):
        return "20"
    if z == 12 and 9 <= x <= 11:
        return "31"
    if alternate_site:
        if z == 16 and 15 <= x <= 17:
            return "10"
        if 15 <= x <= 17 and z in (17, 18):
            return "00"
        if (x, z) == (16, 15):
            return "90"
    return "70"


def industrial_safe_cell(x, z):
    return industrial_siting_cell(x, z, alternate_site=True)


def industrial_exposed_cell(x, z):
    return industrial_siting_cell(x, z, alternate_site=False)


def housing_siting_cell(x, z):
    if (z == 7 and 8 <= x <= 10) or (z == 17 and 5 <= x <= 7):
        return "10"
    if (z in (8, 9) and 8 <= x <= 10) or (z in (18, 19) and 5 <= x <= 7):
        return "00"
    return {(7, 7): "40", (6, 16): "90"}.get((x, z), "70")


def power_network_cell(x, z):
    # The coal plant already powers a different, disconnected street.
    if (z == 10 and 4 <= x <= 8) or (z == 12 and 14 <= x <= 17):
        return "10"
    if z in (13, 14) and 14 <= x <= 17:
        return "00"
    return {(6, 9): "60", (15, 11): "00"}.get((x, z), "70")


def service_planning_cell(x, z):
    # Eight occupied homes on a powered street with no green space nearby.
    if z == 10 and 2 <= x <= 14:
        return "10"
    if z == 11 and 3 <= x <= 10:
        return "21"
    return {(13, 11): "60"}.get((x, z), "00")


def water_planning_cell(x, z):
    # Small homes beside powered works: homes are wanted, but none can grow
    # past their wells because the borough has no tower.
    if z == 10 and 2 <= x <= 16:
        return "10"
    if z == 11 and 3 <= x <= 6:
        return "21"
    if z == 11 and 8 <= x <= 14:
        return "41"
    return {(15, 11): "60"}.get((x, z), "00")


def prepare(project, layout, *, size=24, entry="classic.scene", planning=False, auto_districts=False):
    manifest = (ROOT / "sindri.toml").read_text(encoding="utf-8")
    manifest = manifest.replace('main_scene = "assets/menu.scene"',
                                'main_scene = "assets/dense-save-fixture.scene"')
    manifest = manifest.replace('scenes = [', 'scenes = ["assets/menu.scene", ', 1)
    (project / "sindri.toml").write_text(manifest, encoding="utf-8")
    assets = project / "assets"
    shutil.copytree(ROOT / "assets", assets)
    cells = size * size
    prefix = "borough." if size == 24 else "borough.valley."
    land = "".join(layout(x, z) for z in range(size) for x in range(size))
    snapshot = "2" + land + "0" * cells
    region = '' if size == 24 else 'Save.set_number("borough.selected_world", 1.0);'
    planning_mode = int(planning)
    automatic_districts = int(auto_districts)
    seed = assets / "scripts" / "dense-save-fixture.decay"
    seed.write_text(
        f"""script DenseSaveFixture {{
    fn start() {{
        {region}
        Save.set_text("{prefix}land", "{"00" * cells}");
        Save.set_text("{prefix}land.v2", "{snapshot}");
        Save.set_number("{prefix}money", 1543133.0);
        Save.set_number("{prefix}year", 94.0);
        Save.set_number("{prefix}month", 11.0);
        Save.set_number("{prefix}level", 5.0);
        Save.set_number("{prefix}goal", 16.0);
        Save.set_number("{prefix}planning.mode", {planning_mode}.0);
        Save.set_number("{prefix}planning.district_auto", {automatic_districts}.0);
        Scene.go("{entry}");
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


def play_fixture(sindri, shots, name, layout, **options):
    steps_file = Path(__file__).with_name("play") / "fixtures" / f"{name}.steps"
    steps = " ".join(line.split("#", 1)[0].strip() for line in steps_file.read_text().splitlines())
    report = Path(shots) / f"{name}.json"
    with tempfile.TemporaryDirectory(prefix=f"borough-{name}-") as temp:
        project = Path(temp)
        prepare(project, layout, **options)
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
        play_fixture(sindri, shots, "expanded-region", expanded_cell, size=48, entry="borough.scene"),
        play_fixture(sindri, shots, "legacy-launcher", education_cell, entry="menu.scene"),
        play_fixture(sindri, shots, "utility-priority", utility_priority_cell),
        play_fixture(sindri, shots, "neighborhood", neighborhood_cell),
        play_fixture(sindri, shots, "fire-response", fire_response_cell),
        play_fixture(sindri, shots, "police-ambulance", police_ambulance_cell),
        play_fixture(sindri, shots, "commuter-traffic", commuter_cell, size=48, entry="borough.scene"),
        play_fixture(sindri, shots, "local-delivery", local_delivery_cell),
        play_fixture(sindri, shots, "private-planning", planning_cell, planning=True),
        play_fixture(sindri, shots, "planning-office", planning_office_cell, planning=True),
        play_fixture(sindri, shots, "industrial-siting", industrial_safe_cell, planning=True),
        play_fixture(sindri, shots, "industrial-exposure", industrial_exposed_cell, planning=True),
        play_fixture(sindri, shots, "housing-siting", housing_siting_cell, planning=True),
        play_fixture(sindri, shots, "planning-power-network", power_network_cell, planning=True),
        play_fixture(sindri, shots, "planning-market", planning_market_cell, planning=True),
        play_fixture(sindri, shots, "automatic-planning", planning_infill_cell, planning=True, auto_districts=True),
        play_fixture(sindri, shots, "service-planning", service_planning_cell, planning=True),
        play_fixture(sindri, shots, "water-planning", water_planning_cell, planning=True),
    ]
    return int(any(results))


if __name__ == "__main__":
    sys.exit(main())
