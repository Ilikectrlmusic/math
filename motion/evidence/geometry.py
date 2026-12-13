"""Adjacent problems in optimal recovery and bounded-error active experiment design."""
from follow import fetch,ThreadPoolExecutor
queries = [
    'Adaptive information for optimal recovery of linear operators',
    'Optimal recovery from adaptive linear measurements with bounded noise',
    'Information based complexity adaptive noisy information',
    'Adaptive input design set membership identification bounded error',
    'Optimal input design for bounded error identification',
    'Active set membership identification adaptive model predictive control',
    'Optimal sequential experiment design bounded errors',
    'Set membership parameter estimation input design worst case convergence',
    'Adaptive estimation worst case bounded noise active sampling',
    'Geometric methods adaptive optimal identification ellipsoids identification',
    'Maximum allowable sampling interval robust control uncertain nonlinear systems',
    'Self triggered control unknown dynamics safety safe sampling intervals']
if __name__=='__main__':
    with ThreadPoolExecutor(3) as pool:
        for r in pool.map(fetch,enumerate(queries,12)):print(r,flush=True)
