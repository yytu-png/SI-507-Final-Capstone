# Citi Bike redistribution

**How do network size, supply-demand balance, and transfer distance constraints affect the trade-off between transportation cost savings and computational expense when comparing minimum-cost flow with greedy redistribution?**

The project compares two ways to move bikes from stations with a surplus to stations with a shortage. **Greedy** uses the shortest available route first. **Minimum-cost flow** can revise earlier transfers to deliver as many bikes as possible at the lowest total cost.

## Run the project

Use Python 3.12 in the project folder. The [processed data](data/processed) and [benchmark results](results.csv) are included.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run app.py
```

### macOS or Linux

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python -m streamlit run app.py
```

## Read the results

Transportation cost is measured in **bike-km**. Moving three bikes two kilometers costs six bike-km. Runtime is the median of ten solver calls. The charts compare flow with greedy.

$$
\text{Savings} = \frac{C_G-C_F}{C_G}\times 100\%,
\qquad
\text{Extra time} = T_F-T_G
$$

Here $C$ is cost, $T$ is runtime in milliseconds, $G$ is greedy and $F$ is flow. **We compare costs only when both plans deliver the same positive number of bikes and greedy cost is positive.** Otherwise, we report the difference in deliveries.

## Findings from the saved benchmark

The experiment uses six time windows, four station selections and four route limits. The dashboard has one view for each research factor.

| View | What the June 2025 data shows |
| --- | --- |
| **Network size** | With unrestricted routes, larger networks generally saved more distance and took longer to solve. |
| **Supply-demand balance** | At 50 stations, Tuesday afternoon had closer supply and demand totals than Tuesday morning. Savings rose from 0.57% to 12.25% while extra time fell from 6.08 to 3.27 ms. |
| **Transfer distance** | At 1 km, flow delivered more bikes in 16 of 24 cases. With unrestricted routes, both methods delivered equal volumes in all 24. |

The network size view starts with unrestricted routes. Each row below summarizes six windows.

| Busiest stations | Median savings | Median extra time |
| --- | ---: | ---: |
| 10 | 0.00% | 0.06 ms |
| 20 | 3.01% | 0.33 ms |
| 50 | 5.11% | 5.45 ms |
| All (79–85) | 8.84% | 18.74 ms |

Try **One scenario** on Weekday Morning. With all routes available, both methods delivered 314 bikes. Flow saved 42.560 bike-km (10.39%). With a 1,000 m limit, greedy delivered 165 bikes and flow delivered 192. The dashboard shows 27 extra bikes in place of a savings percentage.

These observations cover one Tuesday and one Saturday in the Jersey City area. Station selections overlap, so the effects of size and balance are hard to separate. Distances are straight-line estimates, and runtimes depend on the computer.

## Optional commands

Run one comparison in the terminal or regenerate all 96 rows of `results.csv`. On Windows, replace `python` with `.\.venv\Scripts\python.exe` below.

```sh
python main.py weekday_morning --stations 50 --max-distance-m 1000
python benchmark.py
```

To rebuild the processed data, download `JC-202506-citibike-tripdata.csv.zip` from [Citi Bike](https://citibikenyc.com/system-data). Extract the CSV to `data/raw/JC-202506-citibike-tripdata.csv`. Install Jupyter with `python -m pip install notebook`, run `python -m notebook data.ipynb` and execute all cells.

