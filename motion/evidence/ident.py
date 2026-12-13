"""Public keyword searches for adjacent literature. Saves bibliographic metadata only."""
from search import OUT, get, ThreadPoolExecutor, json, urlencode
queries = {
    "a": "safe system identification minimax sample complexity constraints safe exploration",
    "b": "safe learning system identification bounded noise unknown dynamics set membership safety",
    "c": "minimax identification bounded error feedback control active experiment design",
    "d": "optimal experiment design identification robotic manipulators trajectory constraints excitation motion",
    "e": "integral identification manipulators inertial parameters momentum acceleration free least squares",
    "f": "active identification bounded disturbances adaptive control excitation lower bounds trajectory tracking",
    "g": "constrained identification synchronized robot manipulators cooperative parameter estimation excitation",
    "h": "event triggered identification parameter convergence unknown Euler Lagrange multi agent systems",
    "i": "optimal number switches identification adaptive control regret switching cost",
    "j": "lower bounds sample complexity safe system identification nonlinear systems",
    "k": "system identification measurement noise hard constraints minimax error input design",
    "l": "safe identification nonlinear systems set membership nonlinear robotics tracking errors multiagent consensus",
    "m": "safety constraints adaptive control learning rate identification safe linear dynamical systems",
    "n": "identifiability of inertial parameters robot manipulators excitation trajectories without acceleration measurements",
    "o": "safe exploration system identification lower bounds adaptive control bounded adversarial noise",
    "p": "safe online dynamics identification uncertain Euler Lagrange robotic systems parameter estimation"
}
def item(pair):
    name,q=pair
    u="https://api.crossref.org/works?"+urlencode({"query.bibliographic":q,"rows":20})
    try:
        rec=json.loads(get(u))["message"]["items"]
        rows=[dict(title=r.get("title",[""])[0],doi=r["DOI"].lower(),year=r.get("published",{}).get("date-parts",[[None]])[0][0]) for r in rec]
        (OUT/("id_"+name+".json")).write_text(json.dumps(dict(query=q,url=u,date="2026-12-13",records=rows),ensure_ascii=False,indent=1))
        return name,len(rows),rows[0]
    except Exception as e:return name,str(e)
if __name__=='__main__':
    with ThreadPoolExecutor(3) as pool:
        for result in pool.map(item,queries.items()): print(result,flush=True)
