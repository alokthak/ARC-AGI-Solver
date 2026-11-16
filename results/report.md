# ARC-AGI-3 evaluation

## Setup

The public game builds were `ls20-9607627b`, `ft09-0d8bbf25`, and `vc33-5430563c`. Both policies played each game with seeds 0, 1, and 2 under the same 150-action cap. Each run started from one initial reset and stopped at a win, game over, or the action cap. Every step request counts, including clicks that leave the frame unchanged. The runner records levels and action counts for this local study. Official Relative Human Action Efficiency (RHAE) requires a calibrated human baseline for each level and an evaluation set. [Official scoring methodology](https://github.com/arcprize/docs/blob/main/methodology.mdx)

## Results

Lists in the action columns are in seed order (0, 1, 2).

| Public game | Explorer levels by seed | Random levels by seed | Explorer actions | Random actions | Stops |
| --- | --- | --- | --- | --- | --- |
| `ls20` | 0, 0, 0 | 0, 0, 0 | 129, 130, 129 | 135, 129, 132 | Game over |
| `ft09` | 0, 0, 0 | 0, 0, 0 | 150, 150, 150 | 150, 150, 150 | Action cap |
| `vc33` | 0, 1, 0 | 0, 0, 0 | 50, 84, 50 | 50, 50, 50 | Game over |

**`vc33`.** On seed 1, the explorer's 34th action clicked `(61, 33)` and advanced the level counter from zero to one. The run ended at action 84 without clearing the second level. The other seeds and the random baseline did not clear a level. One successful seed shows that the policy can make progress and gives a trajectory to inspect. This sample is too small to establish a general advantage.

**`ls20`.** In explorer seed 0, action 2 changed only two pixels at `(14, 61)` and `(14, 62)`, both in the bottom display strip. The rest of the grid stayed identical, yet the agent assigned a new state key. Each explorer run showed a new observation on every action, and all 388 explorer actions on this game were local probes. A general improvement would be to identify and represent persistent objects separately from counters, while retaining resource changes when they affect what can be achieved. The challenge is verifying which changes can safely be ignored.

**`ft09`.** Between 127 and 135 of the explorer's 150 clicks per run left the frame unchanged. Seed 0 clicked `(54, 38)` at steps 9, 11, and 17, with a different frame after each of those clicks. The policy can suppress retries of an ineffective click on one exact frame, but it learns no reusable rule about how a click changes related configurations. A model of local changes could test hypotheses about click effects and then plan a sequence to match a candidate target.

**What BFS contributed.** The explorer recorded zero route actions across the nine runs. Every decision had a local candidate to try. The unit test exercises multi-step routing on a constructed graph, and the public traces show where the route policy lacked opportunities. On this sample, the empirical comparison is between trying candidates without replacement on repeated observations and uniform sampling with replacement, along with seed-dependent action order. There is no evidence here of a gain from BFS.

## Scaling and priors

With `V` reachable observations and `E` recorded transitions, BFS can scan the reachable graph in time proportional to `V + E` if action lists have bounded size. The agent also scans each visited node's candidate actions, including untried actions. Storing exact grids costs memory proportional to the number of observations times the grid area. The practical bottleneck is how many real moves are needed to acquire useful edges. Different layouts and counters can multiply the number of distinct observations, and identical frames may conceal different histories. A single stored successor per edge can then mispredict a repeat action.

The policy assumes that objects often form same-color connected components and that observed frame transitions can sometimes be reused. One click per component reduces the number of moves to consider, but large regions can contain several distinct interactive locations. Its internal target is an untried action, and game feedback alone signals level completion. Clearing a level demonstrates limited task skill. It does not show that the agent inferred a rule or carried a skill forward to later levels.

- [Per-run summaries](runs.csv)
- [Action-by-action traces](actions.csv)
