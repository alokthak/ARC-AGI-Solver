"""Classical exploration over observed frames and actions."""

from collections import deque
from dataclasses import dataclass
from random import Random

CLICK = 6
Grid = tuple[tuple[int, ...], ...]


@dataclass(frozen=True)
class Action:
    code: int
    cell: tuple[int, int] | None = None  # x, y


@dataclass(frozen=True)
class Observation:
    grid: Grid
    level: int
    actions: tuple[int, ...]
    status: str = "NOT_FINISHED"


@dataclass(frozen=True)
class Decision:
    action: Action
    reason: str


def click_targets(grid):
    """Sample one real pixel per four-connected same-color region."""
    height, width = len(grid), len(grid[0])
    seen = set()
    targets = []
    for y, row in enumerate(grid):
        for x, color in enumerate(row):
            if (x, y) in seen:
                continue
            pixels = [(x, y)]
            seen.add((x, y))
            for px, py in pixels:
                for nx, ny in ((px - 1, py), (px + 1, py), (px, py - 1), (px, py + 1)):
                    if (0 <= nx < width and 0 <= ny < height
                            and (nx, ny) not in seen and grid[ny][nx] == color):
                        seen.add((nx, ny))
                        pixels.append((nx, ny))
            mean_x = sum(px for px, _ in pixels) / len(pixels)
            mean_y = sum(py for _, py in pixels) / len(pixels)
            targets.append(min(pixels, key=lambda p: (p[0] - mean_x)**2 + (p[1] - mean_y)**2))
    return targets


def candidates(observation):
    actions = [Action(code) for code in observation.actions if code != CLICK]
    if CLICK in observation.actions:
        actions.extend(Action(CLICK, xy) for xy in click_targets(observation.grid))
    return tuple(actions)


class RandomAgent:
    def __init__(self, seed):
        self.rng = Random(seed)

    def choose(self, observation):
        return Decision(self.rng.choice(candidates(observation)), "random")

    def observe(self, source, action, target):
        pass


class Explorer:
    def __init__(self, seed):
        self.rng = Random(seed)
        self.level = None
        self.edges = {}
        self.actions_at = {}

    def actions(self, state):
        if state not in self.actions_at:
            order = list(candidates(state))
            self.rng.shuffle(order)
            self.actions_at[state] = order
        return self.actions_at[state]

    def choose(self, observation):
        if observation.level != self.level:
            self.level = observation.level
            self.edges.clear()
            self.actions_at.clear()

        # Search observed edges for a state that still has an untried action.
        queue = deque([(observation, None)])
        seen = {observation}
        while queue:
            state, first_step = queue.popleft()
            tried = self.edges.get(state, {})
            for action in self.actions(state):
                if action not in tried:
                    return Decision(first_step or action, "route" if first_step else "probe")
                target = tried[action]
                if target.level == self.level and target.status == "NOT_FINISHED" and target not in seen:
                    seen.add(target)
                    queue.append((target, first_step or action))

        # A repeated frame can obscure a hidden state change. Try again when
        # the known reachable graph has no frontier.
        return Decision(self.rng.choice(self.actions(observation)), "fallback")

    def observe(self, source, action, target):
        self.edges.setdefault(source, {})[action] = target
