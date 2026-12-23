\# EcoTwin — PPO v2 Performance Evaluation Report



\*\*Evaluation date:\*\* 20 December 2026  

\*\*Project:\*\* EcoTwin — Reinforcement Learning for Urban Carbon Dispersal  

\*\*Evaluation:\*\* PPO v2 vs. Fixed-Time Traffic Signal Control



\## 1. Executive Summary



This experiment evaluates whether a Proximal Policy Optimization (PPO) traffic-signal controller can improve traffic flow and emissions efficiency compared with a conventional fixed-time traffic-signal policy.



Both controllers were evaluated using the same 10 simulation seeds (42–51), the same SUMO environment, and a 120-second simulation horizon.



\*\*Main finding:\*\* PPO v2 reduced pooled CO₂ intensity by approximately 1.14% and stopped vehicle-seconds by approximately 54.73%. It also increased average speed and completed vehicles. However, total CO₂ emissions increased by approximately 1.36%.



These results indicate improved traffic and emissions efficiency, but not a reduction in absolute total emissions.



\## 2. Experimental Configuration



| Parameter | Configuration |

|---|---|

| Simulation engine | SUMO 1.29.0 |

| RL algorithm | PPO |

| PPO checkpoint | ppo\_ecotwin\_v2 |

| Baseline controller | Fixed-time |

| Fixed green duration | 20 seconds |

| Yellow transition | 3 seconds |

| Decision interval | 5 seconds |

| Simulation horizon | 120 seconds |

| Evaluation seeds | 42–51 |

| Number of episodes | 10 per policy |

| Reward weights | 0.5 congestion / 0.5 CO₂ |



The PPO policy used deterministic inference during evaluation. Both policies used the same environment configuration and matched random seeds.



\## 3. Quantitative Results



| Performance metric | Fixed-time | PPO v2 | Change |

|---|---:|---:|---:|

| Mean total CO₂ (g) | 7,418.81 | 7,519.68 | +1.36% |

| Mean vehicle distance (km) | 36.7468 | 37.6751 | +2.53% |

| Mean episode CO₂ intensity (g/km) | 201.8951 | 199.6009 | -1.14% |

| Pooled CO₂ intensity (g/km) | 201.8902 | 199.5931 | -1.14% |

| Stopped vehicle-seconds | 177.6 | 80.4 | -54.73% |

| Average speed (m/s) | 11.1616 | 11.5232 | +3.24% |

| Completed vehicles | 12.1 | 12.9 | +6.61% |

| Entered vehicles | 59.9 | 59.8 | -0.17% |



\*Percentage changes compare PPO v2 against the fixed-time baseline. Negative CO₂ intensity and stopped-time changes indicate improvement.\*



\## 4. Emissions Efficiency Analysis



The primary emissions-efficiency metric is pooled CO₂ intensity:



\*\*Pooled CO₂ intensity = Total CO₂ emissions / Total vehicle distance\*\*



\- Fixed-time: 201.8902 g/km

\- PPO v2: 199.5931 g/km

\- Absolute difference: 2.2971 g/km

\- Relative improvement: approximately 1.14%



PPO v2 also achieved lower CO₂ intensity in 9 out of the 10 matched simulation seeds.



The increase in total CO₂ emissions does not contradict the reduction in CO₂ intensity. PPO moved vehicles over a greater aggregate distance during the evaluation horizon, resulting in slightly higher total emissions but lower emissions per vehicle-kilometre.



\## 5. Traffic Performance Analysis



PPO v2 produced the following improvements:



\- Stopped vehicle-seconds decreased from 177.6 to 80.4 on average.

\- Average speed increased from 11.1616 to 11.5232 m/s.

\- Average completed vehicles increased from 12.1 to 12.9.



This suggests that PPO learned a traffic-signal strategy that reduces observed stopping and improves vehicle movement relative to the fixed-time controller.



\## 6. Limitations



The results should be interpreted as an initial controlled simulation evaluation, not as proof of real-world performance.



1\. Only 10 matched random seeds were evaluated.

2\. The simulation horizon was limited to 120 seconds.

3\. The experiment uses a single test intersection and a limited traffic configuration.

4\. Many vehicles remain unfinished at the end of the simulation.

5\. Observed stopped vehicle-seconds are not equivalent to complete trip delay.

6\. The results are descriptive; statistical significance and confidence intervals have not yet been established.

7\. The PPO and fixed-time controllers use different decision schedules, so their switching behaviour is not identical.



\## 7. Conclusion



The initial evaluation demonstrates that PPO v2 outperforms the fixed-time baseline on several traffic-flow metrics and achieves a modest improvement in network-wide observed CO₂ emissions per vehicle-kilometre.



However, absolute CO₂ emissions increased slightly. Therefore, the current evidence supports improved emissions efficiency, not absolute emissions reduction.



PPO v2 should be retained as the current experimental checkpoint while broader evaluation is conducted.



\## 8. Recommended Next Experiments



1\. Extend simulation duration to 600 seconds or longer.

2\. Evaluate more random seeds and traffic demand levels.

3\. Compare PPO against additional fixed-time signal schedules.

4\. Calculate paired-seed differences and confidence intervals.

5\. Evaluate multiple intersections and network configurations.

6\. Track total CO₂, CO₂ per vehicle-kilometre, throughput, travel time, and queue length together.

7\. Investigate whether PPO v3 can improve emissions efficiency without sacrificing throughput.



\*\*Current project status:\*\* PPO v2 demonstrates promising preliminary results. Further validation is required before making broader claims about urban carbon reduction.

