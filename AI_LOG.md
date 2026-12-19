
# Use of Coding Agents (Codex: ASTRA 6.3)

### The agent is used only for code implementation. All ideas are original except explicitly mentioned in this log. 

## 1. Data cleaning, parsing. (data.py)
## 2. Loading data into graph ready for use. (graph.py)
## 3. Streamlit App (app.py, pure AI generated)
## 4. Test Folder (Pure AI generated)
## 5. Powerpoint for explaining SSAP

# Major questions for the project:

### The following questions guide the direction of this project.

## 1. Q: (Proposal provided) What algorithm should I use for this project?

## Answered by ASTRA 6.3:

For your **bike-sharing station rebalancing project**, I recommend considering the following graph algorithms.

Model the bike-sharing network as a weighted graph \(G=(V,E)\), where

- **Vertices:** Bike-sharing stations.
- **Edges:** Possible bike transportation routes between stations.
- **Weights:** Distance or transportation cost between stations.
- **Supply:** Number of excess bikes at a station.
- **Demand:** Number of bikes a station needs.

## 1. Candidate algorithms

| Algorithm                        | Purpose                                                                              | Difficulty |
| -------------------------------- | ------------------------------------------------------------------------------------ | ---------- |
| Greedy Nearest Neighbor          | Move bikes from surplus stations to the nearest deficit stations                     | Easy       |
| Dijkstra's Algorithm             | Find the shortest transportation paths on a road network                             | Easy       |
| Maximum Flow                     | Maximize the number of bikes successfully redistributed                              | Medium     |
| Minimum-Cost Flow                | Minimize total transportation cost while satisfying demand                           | Medium     |
| Hungarian Algorithm              | Find optimal one-to-one assignments between individual excess bikes and demand slots | Medium     |
| Traveling Salesman Problem (TSP) | Find an efficient route for a truck visiting multiple stations                       | Hard       |

## 2. My recommendation

I would compare **Greedy Nearest Neighbor and Minimum-Cost Flow**.

### Algorithm A — Greedy Nearest Neighbor

1. Identify surplus and deficit stations.
2. Select a surplus station.
3. Find its nearest deficit station.
4. Transfer as many bikes as possible.
5. Repeat until no more transfers are possible.

This algorithm is straightforward and computationally inexpensive, but it may produce a globally suboptimal solution.

### Algorithm B — Minimum-Cost Flow

Construct a directed graph with a super source and a super sink.

```mermaid
graph LR
    S((Source)) -->|5 bikes| A[A]
    S -->|3 bikes| B[B]
    A -->|2 km| C[C]
    A -->|4 km| D[D]
    B -->|3 km| C
    B -->|8 km| D
    C -->|4 bikes| T((Sink))
    D -->|4 bikes| T
```

The objective is to minimize

\[
\min \sum_{i,j} c_{ij}x_{ij}
\]

where

- \(c_{ij}\) is the distance between stations \(i\) and \(j\).
- \(x_{ij}\) is the number of bikes transferred from \(i\) to \(j\).

This algorithm finds the globally optimal redistribution under the specified linear transportation cost model.

## 3. How to compare them

Using the same real-world bike-sharing data, compare the two algorithms based on

- Total transportation cost (bike-kilometers).
- Execution time.
- Percentage of demand satisfied.
- Scalability as the number of stations increases.

**Research question:** How much transportation cost can Minimum-Cost Flow save compared with a greedy nearest-neighbor approach, and how much additional computation does it require?

I think this is an appropriate scope for your SI 507 capstone because it involves graph representation, algorithm implementation, real-world data, and meaningful performance comparisons while remaining relatively manageable.

## 2. Q: I am wondering how to determine the distances between two places? Just by geographical location?

## Answered by ASTRA 6.3:

Yes. For your bike-sharing rebalancing project, there are two main ways to determine the distance between stations.

## 1. Geographical distance (Haversine formula)

Using the latitude and longitude of two stations, calculate the shortest surface distance between them on Earth.

\[
a=\sin^2\left(\frac{\Delta\phi}{2}\right)
+\cos(\phi_1)\cos(\phi_2)
\sin^2\left(\frac{\Delta\lambda}{2}\right)
\]

\[
d=2R\arcsin(\sqrt{a})
\]

where

- \(\phi\) is latitude in radians.
- \(\lambda\) is longitude in radians.
- \(R=6371\) km is Earth's approximate radius.

This is easy to implement in Python and requires only station coordinates.

## 2. Actual road network distance

You can obtain road network data from **OpenStreetMap (OSM)** and represent it as a weighted graph.

- **Vertices:** Road intersections.
- **Edges:** Road segments.
- **Weights:** Road segment lengths.

Then use **Dijkstra's algorithm** to calculate the shortest driving distance between stations.

## Comparison

|                                   | Haversine           | Road network              |
| --------------------------------- | ------------------- | ------------------------- |
| Data required                     | Station coordinates | Coordinates and road data |
| Implementation                    | Easy                | Moderate                  |
| Computational cost                | Low                 | Higher                    |
| Accounts for rivers and buildings | No                  | Yes                       |
| Accounts for one-way streets      | No                  | Yes, if modeled           |
| Realism                           | Lower               | Higher                    |

**My recommendation:** Use the Haversine formula for your project. Since your main objective is comparing greedy and minimum-cost flow algorithms, geographical distance is a reasonable approximation that keeps the project manageable.

You can explicitly state in your report that you assume transportation cost is proportional to geographical distance.

## 3. Q: I am wondering whether it is better to let this project focus on comparison or just on the topic rebalancing bikes itself?

## (Partial) Answer by ASTRA 6.3:
However, simply demonstrating that minimum-cost flow produces a lower transportation cost than greedy is mathematically predictable, assuming identical constraints and total flow.

A more interesting research question would be:
### ***Under what conditions does minimum-cost flow provide sufficient transportation cost savings to justify its additional computational expense compared with greedy algorithms?***

# Minor questions for the project

### 1. What kinds of files should I need and what files I do not need? Can I delete somthing such as gitignore?

### 2. What should a falsification line be like in this context?

### 3.  
