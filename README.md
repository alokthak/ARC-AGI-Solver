# ARC-AGI-3 Solver

A small classical AI attempt at the interactive ARC-AGI-3 benchmark for CSE643 Assignment 3. The explorer records a graph of observed frames and searches for nearby opportunities to try new actions. It cleared one level in a bounded evaluation on three public games. See the [experiment report](results/report.md) and [exam study notes](study-notes.md).

## Run locally

Use Python 3.12 or newer. From the repository root on macOS or Linux:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
arc-solver --download
arc-solver --output /tmp/arc-agi-results
python -m unittest discover -s tests -v
```

The first command using `arc-solver` fetches the three pinned public environments with the official toolkit. It needs internet access. Subsequent runs use the local environment cache in offline mode. The default evaluation runs two policies with seeds 0, 1, and 2, allowing up to 150 actions per run. The runner saves `runs.csv` and `actions.csv`. [Official ARC-AGI toolkit](https://github.com/arcprize/ARC-AGI)

To reproduce the level completion by itself:

```sh
arc-solver --games vc33-5430563c --agents explorer --seeds 1 --output /tmp/vc33-replay
```

## How the agent works

The policy receives the final frame after each action, the level count, the available action IDs, and the game status. It uses the exact grid as part of its state key. For click actions it samples one pixel nearest the centroid of each four-connected same-color component. The baseline samples uniformly from the same action candidates.

The explorer records edges of the form `(observation, action) → next observation`. It tries a local untried action first. Once the current observation has no untried actions, breadth-first search follows known edges to the nearest reachable observation that does. If none exists, the agent samples an action again. It starts a fresh graph at each level. The policy uses no model calls, hidden state, game-specific rules, or lookahead through simulator copies.

Start with [agent.py](src/arc_solver/agent.py) for the policy and [cli.py](src/arc_solver/cli.py) for the SDK adapter and evaluation loop.
