from graph import TransferGraph


def greedy(graph: TransferGraph) -> list[tuple[str, str, int, int]]:

    supply = graph.supply.copy()
    demand = graph.demand.copy()
    transfers = []

    edges = sorted(graph.distance_m.items(), key=lambda item: (item[1], item[0]))
    for (origin, destination), distance in edges:
        bikes = min(supply[origin], demand[destination])
        if bikes == 0:
            continue

        transfers.append((origin, destination, bikes, distance))
        supply[origin] -= bikes
        demand[destination] -= bikes

    return transfers
