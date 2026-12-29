import json

from graph import build_graph
from weighted_graph import (
    load_travel_times,
    load_travel_time_corrections,
    validate_correction,
)

def build_line_graph(connections):
    line_graph = {}

    for station_a, station_b, line, minutes in connections:

        if station_a not in line_graph:
            line_graph[station_a] = {}

        if station_b not in line_graph:
            line_graph[station_b] = {}

        if station_b not in line_graph[station_a]:
            line_graph[station_a][station_b] = []

        if station_a not in line_graph[station_b]:
            line_graph[station_b][station_a] = []

        connection = {"line": line, "minutes": minutes}

        if connection not in line_graph[station_a][station_b]:
            line_graph[station_a][station_b].append(connection)

        if connection not in line_graph[station_b][station_a]:
            line_graph[station_b][station_a].append(connection)

    return line_graph

def find_duplicate_connections(connections):
    seen = set()
    duplicates = []

    for station_a, station_b, line, minutes in connections:
        connection_key = (
            tuple(sorted((station_a, station_b))),
            line,
        )

        if connection_key in seen:
            duplicates.append((station_a, station_b, line, minutes))
        else:
            seen.add(connection_key)

    return duplicates


def find_station_lines(underground, station_name):
    serving_lines = []

    for line_name, line_data in underground.items():

        if isinstance(line_data, dict):
            for branch_name, stations in line_data.items():
                if station_name in stations:
                    if line_name not in serving_lines:
                        serving_lines.append(line_name)

        else:
            if station_name in line_data:
                serving_lines.append(line_name)

    return serving_lines


def get_station_id(station_name, line_name):

    if station_name == "Hammersmith":

        if line_name in ["District", "Piccadilly"]:
            return "Hammersmith_DP"

        if line_name in ["Circle", "Hammersmith & City"]:
            return "Hammersmith_CH"

    return station_name


def add_walking_connection(graph, station_a, station_b, minutes):

    if station_a not in graph:
        graph[station_a] = {}

    if station_b not in graph:
        graph[station_b] = {}

    connection = {"type": "walking", "minutes": minutes}

    graph[station_a][station_b] = [connection]
    graph[station_b][station_a] = [connection]

    return graph


def convert_station_ids(connections):
    converted_connections = []

    for station_a, station_b, line, minutes in connections:
        station_a_id = get_station_id(station_a, line)
        station_b_id = get_station_id(station_b, line)

        converted_connections.append((station_a_id, station_b_id, line, minutes))

    return converted_connections

if __name__ == "__main__":
    test_connections = [
        ("Green Park", "Hyde Park Corner", "Piccadilly", 2),
        ("Green Park", "Oxford Circus", "Victoria", 2),
        ("Green Park", "Bond Street", "Jubilee", 2),
        ("Westminster", "Embankment", "Circle", 2),
        ("Westminster", "Embankment", "District", 2),
    ]

    graph = build_line_graph(test_connections)

    print("\nGreen Park connections:")

    for station, connections in graph["Green Park"].items():
        print(station, ":", connections)

    print("\nWestminster to Embankment:")

    for connection in graph["Westminster"]["Embankment"]:
        print("Line:", connection["line"], "| Minutes:", connection["minutes"])

    print("\nLoading real Underground connections:")

    with open("data/stations.json", "r", encoding="utf-8") as file:
        underground = json.load(file)

    network = build_graph(underground)

    connections = load_travel_times("data/tubedata.csv")

    valid_connections = [
        (station_a, station_b, line, minutes)
        for station_a, station_b, line, minutes in connections
        if station_b in network.get(station_a, [])
    ]

    print("Valid historical connections:", len(valid_connections))

    real_line_graph = build_line_graph(valid_connections)

    print("Stations in line-aware graph:", len(real_line_graph))

    print("\nReal Green Park connections:")

    for station, connections in real_line_graph["Green Park"].items():
        print("\nNeighbour:", station)

        for connection in connections:
            print("  Line:", connection["line"], "| Minutes:", connection["minutes"])

    print("\nLoading travel-time corrections:")

    corrections = load_travel_time_corrections("data/travel_time_corrections.csv")

    valid_corrections = [
        correction for correction in corrections if validate_correction(correction)
    ]

    print("Valid corrections loaded:", len(valid_corrections))

    correction_connections = []

    for correction in valid_corrections:
        station_a = correction["station_a"].strip()
        station_b = correction["station_b"].strip()
        line = correction["line"].strip()
        minutes = int(correction["minutes"].strip())

        correction_connections.append((station_a, station_b, line, minutes))

    print("Correction connections prepared:", len(correction_connections))

    print("\nCombining Underground connections:")

    all_connections = valid_connections + correction_connections

    print("Historical connections:", len(valid_connections))
    print("Correction connections:", len(correction_connections))
    print("Total connection records:", len(all_connections))

    complete_line_graph = build_line_graph(all_connections)

    print("\nComplete line-aware network:")
    print("Stations:", len(complete_line_graph))

    print("\nChecking for duplicate connections:")

    duplicates = find_duplicate_connections(all_connections)

    print("Duplicate connections found:", len(duplicates))

    for duplicate in duplicates:
        print("Duplicate:", duplicate)

    print("\nInvestigating Hammersmith connections:")

    for station_a, station_b, line, minutes in all_connections:
        if station_a == "Hammersmith" or station_b == "Hammersmith":
            print(station_a, "->", station_b, "|", line, "|", minutes)

    print("\nChecking cleaned Hammersmith connections:")

    print(
        "Hammersmith to Barons Court:",
        complete_line_graph["Hammersmith"]["Barons Court"],
    )

    print(
        "Hammersmith to Goldhawk Road:",
        complete_line_graph["Hammersmith"]["Goldhawk Road"],
    )

    print(
        "Hammersmith to Turnham Green:",
        complete_line_graph["Hammersmith"]["Turnham Green"],
    )

    print("\nLines serving Hammersmith:")

    hammersmith_lines = set()

    for neighbour, connections in complete_line_graph["Hammersmith"].items():
        for connection in connections:
            hammersmith_lines.add(connection["line"])

    for line in sorted(hammersmith_lines):
        print("-", line)

    print("\nChecking Circle line data:")

    circle_data = underground.get("Circle")

    print("Circle line data:", circle_data)

    print("\nChecking Circle line membership:")

    print("Circle key exists:", "Circle" in underground)

    print("Hammersmith in Circle:", "Hammersmith" in underground["Circle"])

    print("Circle line first station:", underground["Circle"][0])

    print("\nChecking Hammersmith line data:")

    for line_name in [
        "District",
        "Piccadilly",
        "Circle",
        "Hammersmith & City",
    ]:
        stations = underground.get(line_name, [])

        print(
            line_name,
            "| Hammersmith present:",
            "Hammersmith" in stations,
        )

    print("\nSearching for Hammersmith station names:")

    for line_name, stations in underground.items():
        for station in stations:
            if "Hammersmith" in station:
                print(line_name, ":", repr(station))

    print("\nChecking District and Piccadilly station sequences:")

    for line_name in ["District", "Piccadilly"]:
        print("\n", line_name)

        stations = underground[line_name]

        for i, station in enumerate(stations):
            if station in [
                "Ravenscourt Park",
                "Barons Court",
                "Turnham Green",
            ]:
                print(i, ":", station)

    print("\nChecking Underground branch structures:")

    for line_name in ["District", "Piccadilly"]:
        line_data = underground[line_name]

        print("\nLine:", line_name)
        print("Data type:", type(line_data))

        if isinstance(line_data, dict):
            print("Branches:", list(line_data.keys()))
        else:
            print("Stations:", len(line_data))

    print("\nSearching District and Piccadilly branches:")

    for line_name in ["District", "Piccadilly"]:
        print("\nLine:", line_name)

        branches = underground[line_name]

        for branch_name, stations in branches.items():
            if "Hammersmith" in stations:
                print("Hammersmith found in branch:", branch_name)

    print("\nTesting our new station-search function:")

    serving_lines = find_station_lines(underground, "Hammersmith")

    print("Lines serving Hammersmith:")

    for line in serving_lines:
        print(" -", line)

    print("\nTesting Hammersmith station identifiers:")

    for line in [
        "District",
        "Piccadilly",
        "Circle",
        "Hammersmith & City",
    ]:
        station_id = get_station_id("Hammersmith", line)

        print(line, "->", station_id)

    print("\nTesting Hammersmith walking interchange:")

    walking_graph = {}

    add_walking_connection(walking_graph, "Hammersmith_DP", "Hammersmith_CH", 4)

    print(
        "District/Piccadilly to Circle/H&C:",
        walking_graph["Hammersmith_DP"]["Hammersmith_CH"],
    )

    print(
        "Circle/H&C to District/Piccadilly:",
        walking_graph["Hammersmith_CH"]["Hammersmith_DP"],
    )

    print("\nTesting station ID conversion:")

    test_connections = [
        ("Hammersmith", "Barons Court", "District", 1),
        ("Hammersmith", "Barons Court", "Piccadilly", 2),
        ("Hammersmith", "Goldhawk Road", "Circle", 2),
        ("Hammersmith", "Goldhawk Road", "Hammersmith & City", 2),
    ]

    converted = convert_station_ids(test_connections)

    for connection in converted:
        print(connection)

    print("\nConverting complete Underground network:")

    converted_connections = convert_station_ids(all_connections)

    print("Original records:", len(all_connections))
    print("Converted records:", len(converted_connections))

    converted_line_graph = build_line_graph(converted_connections)

    print("Stations before conversion:", len(complete_line_graph))
    print("Stations after conversion:", len(converted_line_graph))

    print("\nAdding Hammersmith walking interchange:")

    add_walking_connection(converted_line_graph, "Hammersmith_DP", "Hammersmith_CH", 4)

    print(
        "Walking connection:", converted_line_graph["Hammersmith_DP"]["Hammersmith_CH"]
    )

    print("Stations after walking connection:", len(converted_line_graph))

    print("\nChecking separated Hammersmith stations:")

    for station_id in ["Hammersmith_DP", "Hammersmith_CH"]:
        print("\nStation:", station_id)

        for neighbour, connections in converted_line_graph[station_id].items():
            for connection in connections:
                print(" ->", neighbour, "|", connection)

    print("\nTesting Barons Court to Goldhawk Road:")

    journey_stations = [
        "Barons Court",
        "Hammersmith_DP",
        "Hammersmith_CH",
        "Goldhawk Road",
    ]

    for i in range(len(journey_stations) - 1):
        station_a = journey_stations[i]
        station_b = journey_stations[i + 1]

        connections = converted_line_graph.get(station_a, {}).get(station_b, [])

        print(station_a, "->", station_b, ":", connections)
