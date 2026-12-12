from search import *

A = {
    "mort": "Mortality is undecidable for bounded sets of 3 x 3 matrices",
    "mort1": "Improved undecidability results for reachability problems on matrices",
    "mort2": "undecidable problems for 3 by 3 matrices Paterson mortality",
    "mort3": "mortality matrix semigroups nonsingular lower spectral radius computability",
    "lowsr": "Computability of the lower spectral radius",
    "subrad": "the lower spectral radius of non-negative matrices",
    "switchgame": "Entropy games and matrix multiplication games",
    "nonlin": "The Operator Approach to Entropy Games",
    "energy1": "First Cycle Games Bounding Games Multi-Dimensional Energy Games",
    "adv": "Average-energy games with lower and upper bounds",
    "wmp": "Looking at mean-payoff and total-payoff through windows",
    "velocity": "A general approach to the asymptotic behavior of a class of non-expansive operators",
    "zerogame": "Generalized Mean-Payoff and Energy Games",
    "finite": "The complexity of multi mean-payoff and multi-energy games",
    "nodist": "Optimal strategies multiobjective mean payoff games",
    "vector1": "Blackwell approachability with switching costs",
    "approach2": "Approachability in repeated games with vector payoffs a survey",
    "lagrange1": "Constrained Markov decision processes and games with average payoff criteria",
    "duality": "Constrained zero sum games strategy optimality Lagrange multiplier stochastic games",
    "queue": "Universal scheduling for networks with arbitrary traffic channels and mobility",
    "discount": "Discrete stochastic games unbounded stage costs constraints average",
    "energy2": "The complexity of boundedness games",
    "indep": "Playing with subshifts winning shifts and independence entropy",
    "lang": "The per-character cost of repairing word languages",
    "language": "The asymptotic cost of regular language repair",
    "zero": "Winning through redundancy zero-error channel capacity",
    "online": "Online control with adversarial disturbances",
    "jsr": "Minimax joint spectral radius and stabilizability of discrete-time linear switching control systems",
    "phase": "Selection of ground states in the zero temperature limit for a one-parameter family of potentials",
    "aubry": "Sub-actions for amenable groups",
    "aubry2": "Zero-temperature phase transitions and double-well type potentials",
    "pressure": "Singular value pressure and the dimension of self-affine sets",
    "wordgame": "zero-sum games for switching control of positive systems",
    "approach3": "Approachability, regret and calibration simultaneous convergence",
    "anti": "Antinorms on cones duality and applications",
    "recogn": "weighted automata mean payoff games decidability mortality problem",
    "official": "Consensus of Euler-Lagrange Multiagent Systems With Distributed Event-Triggered Communications",
    "nonneg": "Computing a lower spectral radius for nonnegative matrices",
    "positive": "Joint spectral characteristics of matrices a conic programming approach",
    "matrixgame": "On the decidability of matrix semigroup problems",
    "rank": "Horton Strahler number game trees pathwidth online learning",
}


def target(pair):
    k, q = pair
    u = "https://api.crossref.org/works?" + urlencode({"query.title": q, "rows": 10})
    try:
        r = json.loads(get(u))["message"]["items"]
        b = [
            dict(
                doi=v["DOI"].lower(),
                title=v.get("title", [""])[0],
                year=v.get("published", {}).get("date-parts", [[None]])[0][0],
            )
            for v in r
        ]
        (OUT / ("t_" + k + ".json")).write_text(
            json.dumps(
                dict(query=q, date="2026-12-12", url=u, records=b),
                ensure_ascii=False,
                indent=1,
            )
        )
        return k, [(i["doi"], i["title"][:65]) for i in b[:2]]
    except Exception as e:
        return k, str(e)


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as p:
        for v in p.map(target, A.items()):
            print(v, flush=True)
