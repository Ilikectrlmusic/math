"""Temporary public metadata and manuscript retrieval for the identification study."""
from open import query, ThreadPoolExecutor
refs={
'safe':'10.15607/rss.2025.xxi.121',
'worst':'10.23919/acc.1993.4792824',
'accel':'10.31390/lsucontrol.26.24',
'active':'10.2139/ssrn.7507404',
'none':'10.1109/tac.2023.3269359',
'minimal':'10.1002/rnc.7106',
'bounded':'10.1109/cdc40024.2019.9030003',
'stats':'10.1016/j.conengprac.2024.106008',
'sample':'10.1109/cdc40024.2019.9029303',
'inertia':'10.1109/robot.1997.619067',
'optimal':'10.1109/icma.2018.8484475'
}
if __name__=='__main__':
    with ThreadPoolExecutor(3) as pool:
        for r in pool.map(query,refs.items()):print(str(r)[:220],flush=True)
