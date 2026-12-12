from search import *

terms = {
    "finite_state": "finite memory bounds epsilon optimal strategies mean payoff games finite memory lower bound",
    "symbolic": "finite state switching linear systems switching stabilization symbolic controller minimization memory constraints",
    "diophantine": "Diophantine approximation irrational optimal frequency joint spectral radius extremal sequences matrix products",
    "supervision": "memory requirements shield synthesis minimum interference quantitative mean payoff control strategies",
    "run": "minimum Hamming distortion uniform stability switching constrained coding runlength",
    "physical": "switched systems control task scheduling transient growth communication cost overshoot finite automaton",
    "positive1": "nonnegative matrix product rank one projection cost switching extremal antinorm Sturmian",
}
if __name__ == "__main__":
    with ThreadPoolExecutor(3) as pool:
        for r in pool.map(run, terms.items()):
            print(r, flush=True)
