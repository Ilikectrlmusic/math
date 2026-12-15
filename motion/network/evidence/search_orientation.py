from search_limit import qs,extra,item,ThreadPoolExecutor
queries=[
    'robot parameter identification guaranteed error bound optimal excitation trajectories set membership robot manipulators',
    'rotations optimal excitation robot parameter identification worst case minimax trajectory inertia',
    'optimal experiment design bounded error robot multibody system parameter identification manipulator robust optimal excitation',
    'bounded error identification optimal inputs sensitivity functions nonlinear parameters minimax experiment design',
    'optimal trajectory design set membership identification information radius parameter experiment design',
    'finite number switches minimum switching robot identification experimental design short time',
    'robot optimal parameter identification trajectories interval uncertainty dynamic parameters bounded noise excitation',
    'non-asymptotic system identification bounded noise worst case optimal least squares deterministic disturbances',
    'cooperative excitation joint parameter identification coordination robotic manipulators multi-agent communication consensus',
    'input design adaptive control set membership identification minimax error information radius ell infinity']
if __name__=='__main__':
    qs.extend(extra)
    start=len(qs)
    qs.extend(queries)
    with ThreadPoolExecutor(3) as p:
        for res in p.map(item,range(start,len(qs))):print(res,flush=True)
