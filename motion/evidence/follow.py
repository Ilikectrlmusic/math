"""Title queries aimed at potential overlaps. Identification tests are entirely local."""
from search import OUT, get, ThreadPoolExecutor, json, urlencode
queries=['Safe learning of dynamics from short trajectories',
'Optimal experiment design for system identification with limited switching',
'Safe exploration in linear systems identification',
'Set membership active learning for system identification',
'Minimum number of samples in system identification bounded noise',
'Optimal experiments for identification of robots',
'Adaptive experiment design safe parameter estimation system identification',
'Safe learning with safety constraints rate system identification linear systems',
'Sample complexity of safe linear system identification',
'Minimax rates for learning dynamical systems with bounded noise',
'Distributed parameter estimation for cooperative robot manipulators',
'Sample complexity lower bounds system identification adversarial noise']
def fetch(t):
    i,q=t
    u="https://api.crossref.org/works?"+urlencode({'query.title':q,'rows':12})
    try:
        R=json.loads(get(u))['message']['items']
        rows=[dict(doi=r['DOI'].lower(),title=r.get('title',[''])[0],year=r.get('published',{}).get('date-parts',[[None]])[0][0]) for r in R]
        (OUT/('f_'+str(i)+'.json')).write_text(json.dumps(dict(query=q,url=u,date='2026-12-13',records=rows),ensure_ascii=False,indent=1))
        return i,rows[:2]
    except Exception as e:return i,str(e)
if __name__=='__main__':
    with ThreadPoolExecutor(3) as pool:
        for x in pool.map(fetch,enumerate(queries)):print(x,flush=True)
