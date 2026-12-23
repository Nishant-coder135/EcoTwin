# EcoTwin — PPO v2 600-Second Performance Evaluation

**Evaluation date:** 20 December 2026  
**Controller:** PPO v2 (`checkpoints/ppo_ecotwin_v2`)  
**Baseline:** 20-second fixed-time traffic-light controller  
**Network:** EcoTwin 3×3 SUMO test network  
**Simulation horizon:** 600 seconds  
**Seeds:** 42–51 (10 matched pairs)

## 1. Executive summary

PPO v2 outperformed the fixed-time baseline on the principal traffic-efficiency and emissions metrics in this 600-second evaluation.

Across 10 matched seeds, PPO achieved:
- 1.40% lower mean total CO₂ emissions.
- 1.78% lower pooled CO₂ intensity per vehicle-kilometre.
- 48.21% fewer stopped vehicle-seconds.
- 2.93% higher mean average speed.
- 0.62% more completed vehicles on average.

All 10 PPO episodes and all 10 baseline episodes reached the full 600-second simulation horizon.

This is encouraging evidence that PPO v2 generalizes beyond its 120-second training/evaluation horizon on this test network. It is not proof of generalization to other networks, traffic demand patterns, or real-world deployments.

## 2. Experimental methodology

Both controllers were evaluated using:
- The same SUMO network and route demand.
- The same 600-second simulation horizon.
- The same 10 random seeds: 42 through 51.
- The same environment instrumentation for CO₂, vehicle distance, speed, stopped time, and vehicle counts.

The PPO policy was loaded from the existing `ppo_ecotwin_v2` checkpoint. No retraining was performed for this evaluation.

The fixed-time controller used a 20-second green duration. PPO selected actions using its trained policy.

**Important horizon qualification:** PPO v2 was trained with a 120-second environment horizon. Its 600-second evaluation is therefore a longer-horizon generalization test, not evidence that it was trained for 600-second episodes.

## 3. Aggregate results

| Metric | Fixed-time baseline | PPO v2 | PPO change |
|---|---:|---:|---:|
| Mean total CO₂ | 64,051.61 g | 63,155.56 g | -1.40% |
| Pooled CO₂ intensity | 207.9116 g/km | 204.2090 g/km | -1.78% |
| Mean vehicle distance | 308.0713 km | 309.2692 km | +0.39% |
| Mean entered vehicles | 299.9 | 299.7 | -0.07% |
| Mean completed vehicles | 243.1 | 244.6 | +0.62% |
| Mean stopped vehicle-seconds | 1,513.8 s | 784.0 s | -48.21% |
| Observed stopped seconds per entered vehicle | 5.0476 s | 2.6156 s | -48.18% |
| Mean average speed | 11.0921 m/s | 11.4167 m/s | +2.93% |
| Mean simulation time | 600 s | 600 s | No change |

Pooled CO₂ intensity is calculated as total CO₂ across all episodes divided by total vehicle-kilometres across all episodes. It is the primary emissions-efficiency metric in this report.

## 4. Paired-seed statistical analysis

The analysis pairs each PPO result with the baseline result from the same random seed.

The following confidence intervals are 95% paired t-test confidence intervals for the difference (PPO minus baseline).

| Metric | Mean paired difference | Relative change | 95% confidence interval | Paired t-test p-value |
|---|---:|---:|---:|---:|
| Total CO₂ | -896.05 g | -1.40% | [-1,138.12, -653.98] g | 0.0000153 |
| CO₂ intensity | -3.703 g/km | -1.78% | [-4.451, -2.955] g/km | 0.00000138 |
| Stopped vehicle-seconds | -729.8 s | -48.21% | [-813.89, -645.71] s | 0.0000000107 |

An exact two-sided Wilcoxon signed-rank test returned p = 0.001953 for each of the three metrics above.

PPO had lower total CO₂, lower CO₂ intensity, and fewer stopped vehicle-seconds in all 10 matched seeds. Completed-vehicle counts were higher in 7 seeds, equal in 2, and lower in 1.

These statistical tests are exploratory. Ten matched seeds provide useful preliminary evidence, but the experiment uses one network and one demand configuration. The results should not be presented as universal or real-world guarantees.

## 5. Interpretation

### Emissions

PPO reduced average total CO₂ by approximately 896 grams per 600-second episode. It also reduced pooled CO₂ intensity by approximately 3.70 grams per vehicle-kilometre.

The intensity result matters because PPO also travelled slightly farther in aggregate. The improvement is therefore not simply the result of moving less traffic.

### Congestion and traffic flow

Stopped vehicle-seconds fell by approximately 48.21%. Average speed increased by approximately 2.93%, while completed vehicles increased modestly.

The stopped-time metric is accumulated stopped vehicle-seconds across the network. The reported stopped seconds per entered vehicle is an observed aggregate ratio, not a complete-trip delay measurement.

### Longer-horizon evaluation

All PPO episodes completed the 600-second horizon even though the policy was trained using a 120-second environment horizon. This is a positive longer-horizon generalization result for this specific test setup.

## 6. Limitations and threats to validity

1. Only one 3×3 test network was evaluated.
2. Only one traffic-demand configuration was evaluated.
3. The PPO policy was trained using a 120-second horizon; the 600-second run tests longer-horizon generalization.
4. The fixed-time controller and PPO used different decision schedules: 105 baseline decisions versus 75 PPO decisions per episode.
5. Ten seeds are a limited sample. Additional demand scenarios, networks, and independent replications are needed.
6. SUMO simulation results do not by themselves establish real-world emissions reductions.
7. The evaluation does not establish performance under incidents, unusual traffic surges, sensor failures, or deployment constraints.

## 7. Conclusion

On the EcoTwin 3×3 SUMO test network with the evaluated demand configuration, PPO v2 outperformed the 20-second fixed-time baseline on total CO₂, pooled CO₂ intensity, stopped vehicle time, and average speed.

The strongest measured result was a 48.21% reduction in stopped vehicle-seconds. The emissions results were a 1.40% reduction in mean total CO₂ and a 1.78% reduction in pooled CO₂ intensity.

The results justify continuing to broader traffic-demand and network validation. They do not yet justify claiming universal traffic optimization or real-world emissions reduction.

## 8. Artifacts

- `training/evaluate_baseline_600.py`
- `training/evaluate_ppo_600.py`
- `results/baseline_600s_evaluation.txt`
- `results/ppo_v2_600s_evaluation.txt`
- `checkpoints/ppo_ecotwin_v2`

## 9. Recommended next experiment

Keep PPO v2 unchanged and evaluate it against the baseline under multiple demand levels (for example, lower, current, and higher traffic demand) and, subsequently, on a larger network.

Preserve matched seeds and identical simulation horizons for each comparison. Consider matching or explicitly controlling action-frequency differences in a future experiment.

Do not retrain PPO v2 solely on the basis of this successful evaluation. Use broader validation results to decide whether a new training run is warranted.
