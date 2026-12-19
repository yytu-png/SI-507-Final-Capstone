from heapq import heappop, heappush
from math import inf

from graph import TransferGraph


def min_cost_flow(graph: TransferGraph) -> list[tuple[str, str, int, int]]:
    index = {station: i for i, station in enumerate(graph.station_ids)}
    source, sink = len(index), len(index) + 1

    residual = [{} for _ in range(len(index) + 2)]
    cost = {}

    def connect(u, v, capacity, meters):
        residual[u][v] = capacity
        residual[v][u] = 0
        cost[u, v] = meters
        cost[v, u] = -meters

    for station, bikes in graph.supply.items():
        connect(source, index[station], bikes, 0)
    for station, bikes in graph.demand.items():
        connect(index[station], sink, bikes, 0)
    for (a, b), meters in graph.distance_m.items():
        connect(index[a], index[b], min(graph.supply[a], graph.demand[b]), meters)

    potential = [0] * len(residual)
    while True:
        distance = [inf] * len(residual)
        distance[source] = 0
        parent = {}
        queue = [(0, source)]
        while queue:
            d, u = heappop(queue)
            if d != distance[u]:
                continue
            for v, capacity in residual[u].items():
                if capacity == 0:
                    continue
                candidate = d + cost[u, v] + potential[u] - potential[v]
                if candidate < distance[v]:
                    distance[v] = candidate
                    parent[v] = u
                    heappush(queue, (candidate, v))
        if sink not in parent:
            break
        for i, d in enumerate(distance):
            if d != inf:
                potential[i] += d

        path = []
        v = sink
        while v != source:
            u = parent[v]
            path.append((u, v))
            v = u
        bikes = min(residual[u][v] for u, v in path)
        for u, v in path:
            residual[u][v] -= bikes
            residual[v][u] += bikes


    transfers = []
    for (a, b), meters in graph.distance_m.items():
        bikes = residual[index[b]][index[a]]
        if bikes:
            transfers.append((a, b, bikes, meters))
    return transfers
