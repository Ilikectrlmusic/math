"""Extra metadata searches for the error constant and information model."""
from search_routes import qs,item,ThreadPoolExecutor
extra=[
'Silence Goren Moses synchronous communication silence information flow',
'optimal recovery bounded noise worst case linear algorithms coordinate functionals l infinity norm',
'minimax estimation deterministic bounded errors linear model optimal experiment design parameter estimation',
'set membership identification exact worst case uncertainty radius linear regression duality',
'optimal estimation bounded error observation unknown but bounded parameter identification system continuous time',
'optimal design parameter estimation nonlinear bounded error identification worst case experiment design',
'minimum worst case error experiment design estimation bounded noise dynamical systems optimal sampling',
'worst case errors set-membership parameter estimation robot dynamic identification robust excitation trajectory',
'optimal sampling times continuous time systems parameter estimation bounded error measurements',
'communication lower bounds distributed system identification adaptive control joint excitation multi agent',
'optimal recovery radius information scalar linear functional inaccurate data Foucart',
'synchronization robot manipulator adaptive parameter estimation minimal excitation complete parameter convergence',
'optimal recovery nonlinear inverse problems small deterministic errors linearization modulus of continuity',
'non stochastic multiagent identification set membership optimal experimental design robotic systems']
if __name__=='__main__':
    start=len(qs);qs.extend(extra)
    with ThreadPoolExecutor(3) as p:
        for z in p.map(item,range(start,len(qs))):print(z,flush=True)
