# EcoTwin — Traffic Demand Robustness Evaluation

**Evaluation date:** 22 December 2026  
**Controller:** PPO v2  
**Baseline:** Fixed-time traffic-light controller  
**Evaluation duration:** 600 seconds per episode  
**Evaluation seeds:** 42–51 (10 episodes per controller and demand level)

## 1. Objective

Evaluate whether the trained PPO v2 traffic-light controller maintains its performance under different traffic-demand levels.

Three scenarios were evaluated:
- Low demand: 150 vehicles
- Current demand: 300 vehicles
- High demand: 600 vehicles

All scenarios use the same SUMO network and matched evaluation seeds.

## 2. Consolidated Results

### 2.1 Low demand — 150 vehicles

| Metric | Fixed baseline | PPO v2 |
|---|---:|---:|
| Mean total CO2 (g) | 31,292.5658 | 31,004.8993 |
| Pooled CO2 intensity (g/km) | 202.5331 | 199.8728 |
| Mean stopped vehicle-seconds | 584.8 | 234.0 |
| Mean average speed (m/s) | 11.3917 | 11.6875 |
| Mean completed vehicles | 121.8 | 121.6 |

### 2.2 Current demand — 300 vehicles

| Metric | Fixed baseline | PPO v2 |
|---|---:|---:|
| Mean total CO2 (g) | 64,051.6084 | 63,155.5564 |
| Pooled CO2 intensity (g/km) | 207.9116 | 204.2090 |
| Mean stopped vehicle-seconds | 1,513.8 | 784.0 |
| Mean average speed (m/s) | 11.0921 | 11.4167 |
| Mean completed vehicles | 243.1 | 244.6 |

### 2.3 High demand — 600 vehicles

| Metric | Fixed baseline | PPO v2 |
|---|---:|---:|
| Mean total CO2 (g) | 139,562.2414 | 137,482.8057 |
| Pooled CO2 intensity (g/km) | 229.6172 | 225.6313 |
| Mean stopped vehicle-seconds | 7,305.2 | 5,405.2 |
| Mean average speed (m/s) | 9.7599 | 10.0208 |
| Mean completed vehicles | 477.2 | 480.7 |

## 3. Percentage Improvement with PPO v2

Positive values indicate improvement. For CO2 and stopped vehicle-seconds, improvement means a reduction. For speed and completed vehicles, it means an increase.

| Metric | Low demand | Current demand | High demand |
|---|---:|---:|---:|
| Total CO2 reduction | 0.92% | 1.40% | 1.49% |
| CO2 intensity reduction | 1.31% | 1.78% | 1.74% |
| Stopped vehicle-seconds reduction | 60.00% | 48.21% | 26.01% |
| Average speed increase | 2.60% | 2.93% | 2.67% |
| Completed vehicles change | -0.16% | +0.62% | +0.73% |

## 4. Observations

1. PPO v2 reduced total CO2 emissions in all three demand scenarios.
2. CO2 intensity was lower under PPO v2 at every demand level.
3. The controller reduced stopped vehicle-seconds substantially, with the largest improvement under low demand.
4. Average vehicle speed improved across all three scenarios.
5. Completed vehicle counts were broadly comparable or slightly higher under PPO v2.
6. The relative reduction in stopping became smaller as traffic demand increased, suggesting that congestion remains a challenge under heavy demand.

## 5. Experimental Limitations

- Results are from a single simulated 3x3 SUMO road network with one controlled traffic-light location.
- Traffic routes and demand patterns are synthetic, not measurements from a real city.
- Each demand scenario was evaluated over 10 matched random seeds.
- The PPO training environment used a 120-second horizon, whereas these robustness evaluations used 600-second episodes. This tests generalization beyond the training horizon.
- The high-demand scenario schedules vehicles close to the end of the 600-second evaluation. Completed vehicle counts must therefore be interpreted within the fixed simulation window.
- These results demonstrate simulated performance improvements, not verified real-world emissions reductions.
- Further evaluation on larger networks, more intersections, additional demand patterns, and longer training horizons is needed.

## 6. Conclusion

PPO v2 demonstrated consistent improvements over the fixed-time baseline across low, current, and high traffic-demand scenarios.

The most substantial benefit was the reduction in stopped vehicle-seconds. Emissions intensity and average speed also improved in every scenario.

The results provide evidence that the learned traffic-light policy generalizes across the three tested demand levels. However, further testing is required before claiming generalization to different road networks or real-world traffic conditions.

**Overall conclusion:** PPO v2 outperformed the fixed-time baseline on the primary measured metrics across all three tested traffic-demand scenarios.
