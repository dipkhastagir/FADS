# FADS: Reproduce All Experiments and Figures

import exp1_policy_comparison
import exp2_outage_sensitivity
import exp3_lease_fencing
import exp4_ablation
import exp5_rate_limit_sensitivity
import make_figures

if __name__ == "__main__":
    for exp in (exp1_policy_comparison, exp2_outage_sensitivity, exp3_lease_fencing,
                exp4_ablation, exp5_rate_limit_sensitivity):
        print(f"\n== {exp.__name__}")
        exp.main()
    make_figures.main()
    print("\nResults written to experiments/results, figures to experiments/figures.")
