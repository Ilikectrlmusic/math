from search import OUT,get,ThreadPoolExecutor,json,urlencode
A={
"knots2":"Free knot spline approximation asymptotically optimal knots",
"knots3":"Asymptotic behavior of best approximation by piecewise polynomials",
"density":"high resolution sampling of deterministic signals",
"measure":"Optimal sampling of signals for minimum mean square error",
"knots4":"Optimal knots for odd-degree splines",
"approx":"On the asymptotic behavior of best uniform polynomial spline approximations",
"nonuniform":"Optimal sampling rate assignment for real-time control systems",
"optimal":"Optimal sampling for linear control systems",
"zohreg":"sampled data regulation intersample ripple free output regulation",
"sampling":"On the optimal sampling period for control systems",
"controlnew":"event-triggered tracking control systems with guaranteed positive minimum inter-event time",
"nonvanish":"event-triggered control of nonlinear systems tracking time varying references",
"zhang":"Consensus of Euler-Lagrange Multiagent Systems With Distributed Event-Triggered Communications",
"observation":"event triggered cooperative output regulation minimum inter event time",
"calibration":"identification of robot dynamic parameters optimal excitation trajectories",
"idd":"Closed-loop identification of robot dynamics with torque measurements",
"piecewise":"optimal control sampling nonuniform sampling performance bound",
"asynch":"asynchronous sampling for output feedback consensus heterogeneous multiagent systems",
"robust":"Event-triggered multi-agent systems consensus with directed graphs external disturbances Euler Lagrange",
"frequency":"Optimal high rate sampling of signals"}
def item(pair):
    name,query=pair
    u='https://api.crossref.org/works?'+urlencode({'query.title':query,'rows':12})
    try:
        rec=json.loads(get(u))['message']['items']
        rows=[dict(title=r.get('title',[''])[0],doi=r['DOI'].lower(),year=r.get('published',{}).get('date-parts',[[None]])[0][0]) for r in rec]
        (OUT/('t_'+name+'.json')).write_text(json.dumps(dict(query=query,url=u,date='2026-12-12',records=rows),ensure_ascii=False,indent=1))
        print(name,len(rows),rows[0]['title'][:68],rows[0]['doi'],flush=True)
    except Exception as e:print(name,str(e))
if __name__=='__main__':
    with ThreadPoolExecutor(3) as pool:list(pool.map(item,A.items()))
    recs=[r['doi'] for p in OUT.glob('*.json') for r in json.loads(p.read_text())['records']]
    print(len(recs),len(set(recs)))
