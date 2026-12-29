import json
from pathlib import Path

import heapq
from itertools import count

from line_graph import (
    build_line_graph,
    convert_station_ids,
    add_walking_connection,
)

from weighted_graph import (
    load_travel_times,
    load_travel_time_corrections,
    validate_correction,
)

from graph import build_graph

def find_fastest_interchange_route(graph, start, destination):
    sequence = count()

    priority_queue = [(0, next(sequence), start, None)]

    interchange_penalty = 4

    best_times = {(start, None): 0}

    previous_states = {}

    while priority_queue:
        current_time, _, current_station, current_line = heapq.heappop(priority_queue)

        current_state = (current_station, current_line)

        if current_time > best_times[current_state]:
            continue

        if current_station == destination:
            route = []

            state = current_state

            while state in previous_states:
                route.append(state)
                state = previous_states[state]

            route.append(state)
            route.reverse()

            print("Reconstructed route:", route)

            return current_time

        for neighbour, connections in graph[current_station].items():
            for connection in connections:

                if connection.get("type") == "walking":
                    connection_type = "walking"
                else:
                    connection_type = "train"

                journey_minutes = connection["minutes"]

                new_time = current_time + journey_minutes

                if connection_type == "train":
                    next_line = connection["line"]

                    if current_line is not None and current_line != next_line:
                        new_time += interchange_penalty

                else:
                    next_line = None

                next_state = (neighbour, next_line)

                if new_time < best_times.get(next_state, float("inf")):
                    best_times[next_state] = new_time

                    previous_states[next_state] = current_state

                    heapq.heappush(
                        priority_queue, (new_time, next(sequence), neighbour, next_line)
                    )
    return None


if __name__ == "__main__":

    project_root = Path(__file__).resolve().parent.parent

    stations_file = project_root / "data" / "stations.json"

    with open(stations_file, "r", encoding="utf-8") as file:
        underground = json.load(file)

    print("Underground lines loaded:", len(underground))

    travel_times_file = project_root / "data" / "tubedata.csv"

    travel_times = load_travel_times(travel_times_file)

    print("Travel-time records loaded:", len(travel_times))

    corrections_file = project_root / "data" / "travel_time_corrections.csv"

    corrections = load_travel_time_corrections(corrections_file)

    print("Correction records loaded:", len(corrections))

    station_network = build_graph(underground)

    print("Stations in network:", len(station_network))

    valid_corrections = []

    for correction in corrections:
        if validate_correction(correction):
            valid_corrections.append(correction)

    print("Valid correction records:", len(valid_corrections))

    valid_connections = []

    for station_a, station_b, line, minutes in travel_times:
        if station_b in station_network.get(station_a, []):
            valid_connections.append((station_a, station_b, line, minutes))

    print("Valid historical connections:", len(valid_connections))

    correction_connections = []

    for correction in valid_corrections:
        station_a = correction["station_a"].strip()
        station_b = correction["station_b"].strip()
        line = correction["line"].strip()
        minutes = int(correction["minutes"].strip())

        correction_connections.append((station_a, station_b, line, minutes))

    print("Correction connections converted:", len(correction_connections))

    checked_corrections = []

    for station_a, station_b, line, minutes in correction_connections:
        if station_b in station_network.get(station_a, []):
            checked_corrections.append((station_a, station_b, line, minutes))

    print("Corrections passing adjacency check:", len(checked_corrections))

    all_connections = valid_connections + checked_corrections

    print("Total Underground connections:", len(all_connections))

    converted_connections = convert_station_ids(all_connections)

    print("Station IDs converted:", len(converted_connections))

    complete_line_graph = build_line_graph(converted_connections)

    print("Stations in line-aware graph:", len(complete_line_graph))

    add_walking_connection(
        complete_line_graph,
        "Hammersmith_DP",
        "Hammersmith_CH",
        4)

    print(
        "Hammersmith walking connection:",
        complete_line_graph["Hammersmith_DP"]["Hammersmith_CH"]
    )

    test_graph = {
        "Barons Court": {
            "Hammersmith_DP": [
                {"line": "District", "minutes": 1}
            ]
        },

        "Hammersmith_DP": {
            "Hammersmith_CH": [
                {"type": "walking", "minutes": 4}
            ]
        },

        "Hammersmith_CH": {
            "Goldhawk Road": [
                {"line": "Hammersmith & City", "minutes": 2}
            ]
        },

        "Goldhawk Road": {}
    }

result = find_fastest_interchange_route(test_graph, "Barons Court", "Goldhawk Road")

print("Journey time:", result, "minutes")

print("\nTesting the complete Underground network")

result = find_fastest_interchange_route(
    complete_line_graph,
    "Brixton",
    "Green Park"
)

print("Brixton to Green Park:", result, "minutes")

result = find_fastest_interchange_route(
    complete_line_graph,
    "Hyde Park Corner",
    "Ruislip Manor"
)
print("Hyde Park Corner to Ruislip Manor:", result, "minutes")
