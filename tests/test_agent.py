import unittest
from dataclasses import replace

from arc_solver.agent import Action, Explorer, Observation, RandomAgent, candidates, click_targets


def state(color, level=0):
    return Observation(((color,),), level, (1, 2))


class ExplorerTests(unittest.TestCase):
    def test_repeated_frame_does_not_repeat_probe(self):
        agent = Explorer(4)
        start = state(0)
        first = agent.choose(start)
        agent.observe(start, first.action, start)
        second = agent.choose(start)
        self.assertEqual(second.reason, "probe")
        self.assertNotEqual(first.action, second.action)

    def test_bfs_returns_first_step_to_frontier(self):
        agent = Explorer(0)
        start, middle, end = map(state, range(3))
        agent.choose(start)
        agent.observe(start, Action(1), middle)
        agent.observe(start, Action(2), start)
        agent.observe(middle, Action(1), end)
        agent.observe(middle, Action(2), start)
        choice = agent.choose(start)
        self.assertEqual((choice.action, choice.reason), (Action(1), "route"))

    def test_exhausted_graph_and_new_level(self):
        agent = Explorer(1)
        start = state(0)
        agent.choose(start)
        for action in candidates(start):
            agent.observe(start, action, start)
        self.assertEqual(agent.choose(start).reason, "fallback")
        self.assertEqual(agent.choose(replace(start, level=1)).reason, "probe")
        self.assertEqual(agent.edges, {})

    def test_clicks_are_actual_component_members(self):
        grid = ((1, 1, 1), (1, 0, 1), (1, 1, 1))
        self.assertEqual(click_targets(grid), [(1, 0), (1, 1)])
        self.assertEqual(candidates(Observation(grid, 0, (1, 6))),
                         (Action(1), Action(6, (1, 0)), Action(6, (1, 1))))

    def test_seeded_baseline_is_reproducible(self):
        left, right = RandomAgent(17), RandomAgent(17)
        start = state(0)
        self.assertEqual([left.choose(start) for _ in range(10)],
                         [right.choose(start) for _ in range(10)])


if __name__ == "__main__":
    unittest.main()
