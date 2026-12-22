from pathlib import Path
import copy
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
ROUTES = ROOT / "simulation" / "routes"
CONFIGS = ROOT / "simulation" / "config"

source = ROUTES / "ecotwin_tls_test.rou.xml"
tree = ET.parse(source)
root = tree.getroot()

vehicles = root.findall("vehicle")
assert len(vehicles) == 300, f"Expected 300 vehicles, found {len(vehicles)}"

# LOW: retain every second vehicle and space departures 4 seconds apart.
low_tree = copy.deepcopy(tree)
low_root = low_tree.getroot()
low_vehicles = low_root.findall("vehicle")

for index, vehicle in enumerate(low_vehicles):
    if index % 2 != 0:
        low_root.remove(vehicle)
    else:
        vehicle.set("depart", f"{(index // 2) * 4:.2f}")

low_path = ROUTES / "ecotwin_tls_low.rou.xml"
low_tree.write(low_path, encoding="UTF-8", xml_declaration=True)

# HIGH: duplicate all 300 vehicles, producing 600 departures 1 second apart.
high_tree = copy.deepcopy(tree)
high_root = high_tree.getroot()
high_vehicles = high_root.findall("vehicle")

for index, vehicle in enumerate(high_vehicles):
    vehicle.set("depart", f"{index:.2f}")

for index, original in enumerate(high_vehicles):
    duplicate = copy.deepcopy(original)
    duplicate.set("id", f"high_{index}")
    duplicate.set("depart", f"{index + 300:.2f}")
    high_root.append(duplicate)

high_path = ROUTES / "ecotwin_tls_high.rou.xml"
high_tree.write(high_path, encoding="UTF-8", xml_declaration=True)

# Create independent SUMO configurations and output paths.
for scenario, route_file in [
    ("low", low_path.name),
    ("high", high_path.name),
]:
    config = ET.Element("configuration")
    inputs = ET.SubElement(config, "input")
    ET.SubElement(inputs, "net-file", value="../network/ecotwin_tls_test.net.xml")
    ET.SubElement(inputs, "route-files", value=f"../routes/{route_file}")

    timing = ET.SubElement(config, "time")
    ET.SubElement(timing, "begin", value="0")
    ET.SubElement(timing, "end", value="600")
    ET.SubElement(timing, "step-length", value="1")

    output = ET.SubElement(config, "output")
    ET.SubElement(output, "tripinfo-output", value=f"../outputs/tripinfo_{scenario}_600.xml")
    ET.SubElement(output, "emission-output", value=f"../outputs/emissions_{scenario}_600.xml")

    ET.indent(config, space="    ")
    ET.ElementTree(config).write(
        CONFIGS / f"ecotwin_tls_{scenario}.sumocfg",
        encoding="UTF-8",
        xml_declaration=True,
    )

print("Demand scenarios created successfully.")
for path in [low_path, high_path]:
    parsed = ET.parse(path).getroot()
    generated = parsed.findall("vehicle")
    print(f"{path.name}: {len(generated)} vehicles")
