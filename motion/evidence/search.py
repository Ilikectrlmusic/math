import subprocess,json,time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode
from pathlib import Path
Q={
"zoh":"zero order hold sampled data asymptotic tracking output regulation intersample ripple lower bounds",
"regulation":"sampled data output regulation ripple free continuous time tracking generalized hold nonlinear systems",
"evt":"event triggered consensus Euler Lagrange systems tracking Zeno minimum inter event time nonzero velocity",
"event":"networked Euler Lagrange systems distributed event triggered control actuator sample hold communication",
"mi":"minimum inter event time asymptotic tracking time varying reference event triggered control zero order hold",
"tracking":"event triggered tracking lower bounds communication frequency threshold tracking nonlinear systems control",
"rate":"optimal sampling rate tracking control nonlinear systems high resolution sampling asymptotic error",
"cost":"asymptotic optimal sampling event triggered control tracking asymptotic sampling density high rate",
"timing":"nonuniform sampling optimal hold instants robot manipulator trajectory tracking feedforward torque",
"spline":"free knot spline piecewise linear approximation uniform asymptotic error convex functions",
"knots":"asymptotically optimal piecewise linear approximation functions free knots Chebyshev asymptotically exact error",
"periodic":"output regulation intersample ripple suppression sampled data tracking periodic reference zero order hold",
"data":"data rate theorem tracking nonlinear systems continuous time invariance entropy practical stabilization",
"nonlinear":"sampled data tracking nonlinear controlled systems piecewise constant controls asymptotic rate of convergence",
"switch":"minimum number of switches piecewise constant controls optimal tracking approximation trajectory",
"distributed":"asymptotic tracking distributed event triggered control Euler Lagrange follower time varying reference sampled",
"lower":"best approximation simultaneous derivatives spline uniform norm variable knots asymptotic",
"control":"optimal sampling discrete time control mechanical systems optimal time grid high resolution quantization",
"smart":"event triggered sampling minimum interevent times asymptotic tracking event separation",
"robust":"positive minimum inter event time cooperative adaptive control Euler Lagrange systems sampled actuator dynamics",
"zhang":"Ruimei Zhang Euler Lagrange distributed control consensus event triggered communication channel attacks",
"asym":"asymptotically optimal sampling schedules linear quadratic control nonuniform sampling",
"bound":"data rate limitations of event based control nonzero reference event triggering lower bound",
"schedule":"control network sampled data optimal allocation sampling resources time varying tracking quality",
"robot":"event triggered control networked robot manipulators zero-order hold position tracking actuators communication"
}
OUT = Path(__file__).parent / "queries"


def get(url):
    for i in range(2):
        r = subprocess.run(
            ["curl", "-fLsS", "--max-time", "20", url], capture_output=True
        )
        if not r.returncode and r.stdout:
            return r.stdout
        time.sleep(1)
    raise RuntimeError(str(r.returncode))


def fetch(pair):
    name, query = pair
    p = {"query.bibliographic": query, "rows": 25}
    if name in ("zhang","robot","robust","bound"):
        p["filter"] = "from-pub-date:2023-01-01,until-pub-date:2026-12-12"
    u = "https://api.crossref.org/works?" + urlencode(p)
    try:
        a = json.loads(get(u))["message"]["items"]
        b = [
            dict(
                doi=v["DOI"].lower(),
                title=v.get("title", [""])[0],
                year=v.get("published", {}).get("date-parts", [[None]])[0][0],
            )
            for v in a
        ]
        (OUT / (name + ".json")).write_text(
            json.dumps(
                dict(query=query, date="2026-12-12", url=u, records=b),
                ensure_ascii=False,
                indent=1,
            )
        )
        return name, len(b)
    except Exception as e:
        return name, str(e)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    with ThreadPoolExecutor(3) as p:
        for v in p.map(fetch, Q.items()):
            print(v, flush=True)
    recs = [
        v["doi"]
        for f in OUT.glob("*.json")
        for v in json.loads(f.read_text())["records"]
    ]
    print(len(recs), len(set(recs)))
