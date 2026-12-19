# Citi Bike redistribution

## 1. What the system does

**How do network size, supply-demand balance, and transfer distance constraints affect the trade-off between transportation cost savings and computational expense when comparing minimum-cost flow with greedy redistribution?**

The [dashboard](app.py) and [command line](main.py) compare shortest-route-first greedy and minimum-cost maximum-flow on the same graph. Select a time window, the number of busiest stations and an optional maximum transfer distance. Each plan lists the origin, destination, bike count and distance of each transfer.

### What we measure

- **Network size** counts selected stations and available routes.
- **Balance** compares total supply $S$ with total demand $D$ before filtering routes. A ratio of 1 means equal positive totals. If both totals are zero, the ratio is undefined.
- **Distance limit** keeps routes at or below the specified length.

$$
B=\frac{\min(S,D)}{\max(S,D)}
\qquad \text{when } \max(S,D)>0
$$

For each route $(i,j)$, let $x_{ij}$ be bikes moved and $d_{ij}$ be distance in meters. Total transportation cost in bike-km is

$$
C=\frac{1}{1000}\sum_{(i,j)} x_{ij}d_{ij}
$$

Let $G$ denote greedy, $F$ denote flow and $T$ denote median runtime in milliseconds.

$$
\text{Savings}=\frac{C_G-C_F}{C_G}\times100\%,
\qquad
\text{Extra time}=T_F-T_G
$$

[comparison.py](comparison.py) reports savings only at equal positive delivery volumes with positive greedy cost. When volumes differ, it reports how many more bikes flow delivers. An empty plan moves zero bikes.

## 2. Data contract

[data.ipynb](data.ipynb) reads 97,124 rows from the June 2025 Jersey City [Citi Bike trip file](https://citibikenyc.com/system-data). The CSV uses local timestamps, string IDs and coordinates in decimal degrees.

| Fields | Processing |
| --- | --- |
| `ride_id`, `started_at`, `ended_at` | Trim IDs, parse timestamps, reject missing IDs and invalid or reversed times, and keep the first valid ride per ID. All 97,124 rides passed. |
| Start and end station IDs and names | Trim blanks. Count each known endpoint separately. Exclude 389 unidentified endpoints. Use the first available name per station. |
| Start and end latitude and longitude | Take monthly medians of complete, valid coordinate pairs. Exclude out-of-range values and (0, 0). Every active station must have a location. |

Count departures at ride start and arrivals at ride end on June 17 and 21. The windows are 07:00–10:00, 12:00–15:00 and 16:00–19:00, including the start and excluding the end.

- [selected_stations.csv](data/processed/selected_stations.csv) has one row per station and window. Activity is arrivals plus departures. Net is arrivals minus departures. Positive net gives supply and negative net gives demand equal to its magnitude.
- [transfers.csv](data/processed/transfers.csv) has one row per supplier, receiver and window. Haversine distance uses a 6,371 km Earth radius and rounds to the nearest meter.

[graph.py](graph.py) ranks stations by activity, breaking ties by ascending ID. It keeps balanced and isolated stations. Missing routes are unavailable. Net activity estimates redistribution needs. The data does not provide actual inventory, truck routes or dock limits.

## 3. Data structure and algorithm decision

A `TransferGraph` holds station IDs in a tuple and supply, demand and route distances in dictionaries. For $V$ stations and $E$ routes, lookup takes expected $O(1)$ time and storage and traversal take $O(V+E)$. A dense matrix has the same lookup time but takes $O(V^2)$ space and scanning time even with few allowed routes.

Building from $N$ station rows and $M$ route rows takes expected $O(N+M)$ time, plus $O(N\log N)$ to rank stations. Computing all distances takes one calculation per supplier–receiver pair.

| Method | How it works | Time per plan |
| --- | --- | --- |
| [Greedy](greedy.py) | Sort routes by distance, then station IDs. Move as many bikes as possible on each route. Earlier choices are final. | $O(V+E\log(E+2))$ |
| [Minimum-cost flow](min_cost_flow.py) | Repeatedly find a cheapest path and send as many bikes as it allows. Reverse edges let the solver undo earlier transfers. | $O((Q+1)(V+E)\log(V+2))$ |

Both use $O(V+E)$ extra space. Here $Q$ is the number of bikes delivered by flow. Each successful search adds at least one bike. Supply and demand cap shipments. Vertex potentials keep the costs used by Dijkstra nonnegative. When no path remains, flow has delivered the maximum volume at minimum cost. Greedy can miss either goal.

[benchmark.py](benchmark.py) tests 10, 20, 50 or all stations with route limits of 1, 2, 3 km or unrestricted. Each of the six windows produces 16 graphs. Balance varies with the stations and window. After one warm-up per solver, ten timed trials alternate which solver runs first. Timing excludes loading and reporting. [results.csv](results.csv) stores one row per graph.

## 4. Falsification line

The corresponding hypothesis is falsified if increasing network size fails to increase either median percentage savings or median additional runtime, if balanced networks exhibit no greater median percentage savings than imbalanced networks, or if tighter distance constraints fail to increase the frequency of delivery advantages for minimum-cost flow.

## 5. Limitations

- **Limited sample.** All 96 graphs come from six time windows on one Tuesday and one Saturday in Jersey City. The results may differ in other cities, seasons or traffic conditions.
- **Network size and balance vary together.** Each larger network includes the busiest stations from the smaller networks in the same window. Adding stations can change supply, demand and the available routes, so we cannot isolate the effect of station count alone.
- **Simplified transportation cost.** Bike-km uses straight-line distances and counts each bike separately. Trucks can carry several bikes at once and must follow roads. A percentage reduction in bike-km therefore does not establish the same reduction in driving distance or operating cost.
