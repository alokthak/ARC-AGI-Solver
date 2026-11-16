import unittest

from arcengine import FrameDataRaw, GameAction, GameState
from numpy import array

from arc_solver.agent import Explorer
from arc_solver.cli import evaluate


def frame(status, levels=0):
    response = FrameDataRaw(state=status, levels_completed=levels, available_actions=[6])
    response.frame = [array([[0]])]
    return response


class ClickGame:
    def __init__(self, win):
        self.win = win
        self.moves = []

    def reset(self):
        return frame(GameState.NOT_FINISHED)

    def step(self, action, data):
        self.moves.append((action, data))
        return frame(GameState.WIN, 1) if self.win else frame(GameState.NOT_FINISHED)


class EvaluationTests(unittest.TestCase):
    def test_click_and_stop_on_win(self):
        game = ClickGame(win=True)
        summary, trace = evaluate(game, Explorer(0), 5)
        self.assertEqual(game.moves, [(GameAction.ACTION6, {"x": 0, "y": 0})])
        self.assertEqual((summary["actions"], summary["levels"], summary["stop"]), (1, 1, "win"))
        self.assertFalse(trace[0]["frame_changed"])

    def test_budget_counts_steps_with_unchanged_frames(self):
        summary, trace = evaluate(ClickGame(win=False), Explorer(0), 3)
        self.assertEqual((summary["actions"], summary["unchanged_frames"], summary["stop"]), (3, 3, "budget"))
        self.assertEqual([row["reason"] for row in trace], ["probe", "fallback", "fallback"])
