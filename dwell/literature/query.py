"""Opt-in rerun of public, bibliographic queries. Keep the dated snapshot independent."""
from pathlib import Path
import sys, json, subprocess, datetime, urllib.parse, time
from concurrent.futures import ThreadPoolExecutor

Q = {
 "tree":"quantized consensus finite alphabet tree multi-agent systems worst-case communication limits diameter",
 "el":"Euler Lagrange multi agent systems event triggered communication stabilization sampled data uncertainty",
 "attack":"secure consensus multi-agent Euler Lagrange denial of service sampled control robustness",
 "bounded":"worst case bounded error input design identification minimax uncertainty experiment optimal control",
 "probe":"safe active identification exploration unknown gain robot inertia finite time deterministic control",
 "joint":"joint control communication zero error capacity networked control channels bounded noise estimation",
 "zero":"zero-error capacity noisy channels state estimation stabilization control systems nonstochastic",
 "invariance":"invariance feedback entropy practical stabilization quantized feedback nonlinear plants",
 "graph":"zero error capacity confusability graph feedback uncertain channels control",
 "dual":"dual control safe learning minimax information regulation trade off active sensing system identification",
 "teams":"decentralized control zero error communication team decision feedback channel coding separation",
 "arms":"cooperative manipulators physical parameter identification excitation tracking safety constraints robot calibration",
 "broadcast":"one bit communication multi-agent consensus randomized quantized finite-time tree networks",
 "coordination":"distributed coordination synchronization worst case quantization feedback tree optimal communication",
 "outage":"denial service resilient control packet losses frequency duration sampled data systems stability",
 "latest":"Ruimei Zhang Sichuan University Euler Lagrange systems multiagent secure control consensus",
 "cycle":"Shannon Lovasz zero error capacity graph pentagon independent sets",
 "disturb":"anytime capacity zero error control stabilization bounded disturbances nonstochastic channels",
 "ident":"learning stabilization data rate unknown linear systems distributed set membership identification",
 "minimax":"minimax adaptive control finite horizon unknown control direction unknown gain bounded deterministic noise",
 "interval":"zero error source channel coding convex interval graphs scalar quantization worst case coding",
 "delay":"fundamental limits distributed control network delays communication constraints speed consensus",
 "entropy":"network entropy zero error distributed invariance control decentralized channels graph capacity",
}
def get(url):
    p = subprocess.run(["curl","-fsSL","--max-time","22",url],capture_output=True,timeout=28)
    if p.returncode: raise RuntimeError(p.stderr.decode()[:180])
    return json.loads(p.stdout)
def run(task):
    key,source,recent=task
    params={"query.bibliographic":Q[key],"rows":35}
    period="from-pub-date:2023-01-01,until-pub-date:"+datetime.date.today().isoformat()
    if recent: params["filter"]=period
    if source=="crossref":
        url="https://api.crossref.org/works?"+urllib.parse.urlencode(params)
    else:
        params={"search":Q[key],"per_page":25,"select":"id,doi,title,publication_year,open_access"}
        if recent: params["filter"]=period.replace("-pub-","-publication-")
        url="https://api.openalex.org/works?"+urllib.parse.urlencode(params)
    obj={"key":key,"date":str(datetime.date.today()),"source":source,"query":Q[key],"recent":recent,"url":url,"items":[]}
    try:
        r=get(url)
        if source=="crossref":
            for v in r["message"]["items"]:
                obj["items"].append(dict(doi=v.get("DOI","").lower(),title=(v.get("title")or[""])[0],
                      year=v.get("published",{}).get("date-parts",[[None]])[0][0]))
        else:
            for v in r["results"]:
                obj["items"].append(dict(doi=(v.get("doi")or"").lower().replace("https://doi.org/",""),
                      title=v["title"],year=v["publication_year"],url=v["open_access"]["oa_url"]))
    except Exception as e: obj["error"]=str(e)
    (out/(source+"_"+key+("_recent" if recent else "")+".json")).write_text(json.dumps(obj,ensure_ascii=False,indent=1))
    time.sleep(.3)
    return (source,key,len(obj['items']),obj.get("error",""))
if __name__=="__main__":
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
    jobs=[(key,"crossref",False) for key in Q]+[(key,"crossref",True) for key in Q if key not in {"cycle","latest"}]+[(key,"openalex",True) for key in ["latest","zero","joint","el","ident","dual","entropy","probe"]]
    with ThreadPoolExecutor(3) as pool:
        for v in pool.map(run,jobs): print(*v,flush=True)
