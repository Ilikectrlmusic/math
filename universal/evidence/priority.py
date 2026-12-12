from target import target, ThreadPoolExecutor

B = {
    "peierls": "On calibrated and separating sub-actions",
    "ergodic": "Ergodic optimization in dynamical systems Jenkinson",
    "selected": "Selection of ground states in the zero-temperature limit for a class of potentials",
    "cohomology": "A Leaking proof of the Mañé-Conze-Guivarch lemma",
    "well": "Zero-temperature phase diagrams for double-well type potentials in the summable variation class",
    "well2": "Selection of Maximal Measures for a one-parameter family of potentials",
    "selection": "Zero temperature limits of Gibbs measures for locally constant potentials",
    "ground": "Max-plus version of the van der Waals law in thermodynamic formalism",
    "barrier": "Flatness is a criterion for selection of maximizing measures",
    "cost": "Selection and nonselection of the subaction and the measure for the zero temperature limit",
    "pressure1": "The speed of convergence of the pressure at zero temperature",
    "pressure2": "The zero temperature limit and selection of maximizing measures",
    "rotation": "Rotation sets for subshifts of finite type",
    "rotation2": "Geometry and entropy of generalized rotation sets",
    "rotation3": "Relative maximization of locally constant functions on subshifts of finite type",
    "pattern": "Optimal trajectories and optimal control of switched systems",
    "peierls2": "The Peierls barrier and the dynamics of Lagrangian systems",
    "cell": "Cell problems periodic homogenization optimal control networks state constraints",
    "regshift": "Optimal switching and the long-run average cost criterion",
    "capacity": "Average time constraints on switched linear systems",
    "refmort": "Unsolvability in 3×3 matrices",
    "refmort1": "Improved undecidability results for reachability problems on matrices",
    "refmort2": "Mortality problem for 2 x 2 matrices is NP-hard",
    "stablepair": "The stabilizability of linear switched systems is undecidable",
    "approx": "The lyapunov exponent and joint spectral radius of pairs of matrices are hard when not impossible to compute and to approximate",
    "positive2": "Lower spectral radius for nonnegative matrices",
    "robust": "Robustly periodically stable switched linear systems and their stabilizability",
    "dual": "Constrained ergodic optimization",
    "voltage": "switching costs optimal control problems fast switching slow switching asymptotic expansion",
    "fluid": "Fluid limits and stability of multiclass queueing networks",
    "phase": "A note on selection of hyperbolic periodic orbits in a hyperbolic set",
    "zerot": "Ergodic optimization and the zero-temperature limit",
    "amp": "Asymptotics for the pressure and convexity of the entropy function",
    "joint": "On some aspects of spectral theory for linear cocycles",
    "approx2": "The spectrum of Lyapunov exponents for nonconformal repellers",
    "mark": "Markov decision processes with switching costs optimality of threshold policies",
}
if __name__ == "__main__":
    with ThreadPoolExecutor(3) as p:
        for v in p.map(target, B.items()):
            print(v, flush=True)
