from open import query,ThreadPoolExecutor
refs={'set1':'10.1109/cdc.2003.1272424','set2':'10.1109/cdc.2003.1272394',
      'set3':'10.1016/j.automatica.2018.03.003','set4':'10.1109/tii.2022.3220892',
      'set5':'10.1109/acc.2007.4282953','set6':'10.1007/978-1-4471-0807-8_33',
      'set7':'10.1017/cbo9780511600814','set8':'10.3182/20110828-6-it-1002.03555'}
if __name__=='__main__':
    with ThreadPoolExecutor(3) as pool:
        for x in pool.map(query,refs.items()):print(str(x)[:200],flush=True)
