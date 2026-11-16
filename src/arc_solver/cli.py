"""Run a bounded local ARC-AGI-3 evaluation and save action traces."""

import argparse
import csv
import hashlib
import logging
from collections import Counter
from pathlib import Path

from arc_agi import Arcade, OperationMode
from arcengine import GameAction

from .agent import Explorer, Observation, RandomAgent

GAMES = ("ls20-9607627b", "ft09-0d8bbf25", "vc33-5430563c")
AGENTS = {"explorer": Explorer, "random": RandomAgent}
TERMINAL = {"WIN", "GAME_OVER"}
TRACE_FIELDS = ("game", "agent", "seed", "step", "action", "x", "y", "reason",
                "before", "after", "frame_changed", "levels", "status")


def read_observation(response):
    if response is None or not response.frame:
        raise RuntimeError("The ARC toolkit returned no frame")
    actions = tuple(sorted(
        code for code in response.available_actions if code != GameAction.RESET.value
    ))
    grid = tuple(map(tuple, response.frame[-1].tolist()))
    observation = Observation(grid, response.levels_completed, actions, response.state.name)
    if not actions and observation.status not in TERMINAL:
        raise RuntimeError("The game did not advertise any playable actions")
    return observation


def evaluate(env, agent, budget):
    state = read_observation(env.reset())
    seen = {state}
    before = frame_id(state)
    reasons = Counter()
    trace = []
    for step in range(1, budget + 1):
        if state.status in TERMINAL:
            break
        decision = agent.choose(state)
        move = decision.action
        data = dict(zip(("x", "y"), move.cell)) if move.cell is not None else None
        next_state = read_observation(env.step(GameAction.from_id(move.code), data=data))
        agent.observe(state, move, next_state)
        reasons[decision.reason] += 1
        seen.add(next_state)
        x, y = move.cell or (None, None)
        after = frame_id(next_state)
        trace.append(dict(
            step=step, action=move.code, x=x, y=y, reason=decision.reason,
            before=before, after=after, frame_changed=state.grid != next_state.grid,
            levels=next_state.level, status=next_state.status,
        ))
        state, before = next_state, after
    summary = dict(
        budget=budget, actions=len(trace), levels=state.level, status=state.status,
        stop=state.status.lower() if state.status in TERMINAL else "budget",
        observations=len(seen), unchanged_frames=sum(not entry["frame_changed"] for entry in trace),
        probes=reasons["probe"], routes=reasons["route"], fallbacks=reasons["fallback"],
    )
    return summary, trace


def frame_id(state):
    pixels = bytes(pixel % 256 for row in state.grid for pixel in row)
    shape = f"{len(state.grid)}x{len(state.grid[0])}:".encode()
    return hashlib.sha256(shape + pixels).hexdigest()[:16]


def write_csv(path, rows, fields=None):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields or tuple(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--games", nargs="+", default=GAMES)
    parser.add_argument("--agents", nargs="+", choices=AGENTS, default=tuple(AGENTS))
    parser.add_argument("--seeds", nargs="+", type=int, default=(0, 1, 2))
    parser.add_argument("--budget", type=int, default=150)
    parser.add_argument("--environments", type=Path, default=Path("environment_files"))
    parser.add_argument("--output", type=Path, default=Path("results"))
    parser.add_argument("--download", action="store_true", help="Fetch public games from the official toolkit")
    args = parser.parse_args()
    if args.budget < 1 or any(seed < 0 for seed in args.seeds):
        parser.error("budget must be positive and seeds must be nonnegative")

    logger = logging.getLogger("arc_solver.toolkit")
    logger.setLevel(logging.WARNING)
    arcade = Arcade(
        operation_mode=OperationMode.NORMAL if args.download else OperationMode.OFFLINE,
        environments_dir=str(args.environments),
        logger=logger,
    )
    if args.download:
        for game in args.games:
            if arcade.make(game) is None:
                parser.error(f"Could not download {game}")
        return

    summaries, traces = [], []
    for game in args.games:
        for seed in args.seeds:
            for name in args.agents:
                env = arcade.make(game, seed=seed)
                if env is None:
                    parser.error(f"Could not load {game}. Run with --download first.")
                summary, trace = evaluate(env, AGENTS[name](seed), args.budget)
                identity = dict(game=env.environment_info.game_id, agent=name, seed=seed)
                summaries.append({**identity, **summary})
                traces.extend({**identity, **row} for row in trace)
                print(f"{game} {name} seed={seed} levels={summary['levels']} "
                      f"actions={summary['actions']} stop={summary['stop']}", flush=True)
    args.output.mkdir(parents=True, exist_ok=True)
    write_csv(args.output / "runs.csv", summaries)
    write_csv(args.output / "actions.csv", traces, TRACE_FIELDS)


if __name__ == "__main__":
    main()
