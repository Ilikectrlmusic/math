from open import query,ThreadPoolExecutor
refs={'rate':'10.1109/lcsys.2025.3580036',
      'traces':'10.1109/tac.2025.3541577',
      'worstcase':'10.1007/bfb0036258',
      'info':'10.1016/0005-1098(82)90110-8',
      'design':'10.1016/j.automatica.2006.12.013',
      'finite':'10.1109/lcsys.2024.3514995'}
if __name__=='__main__':
    with ThreadPoolExecutor(3) as pool:
        for x in pool.map(query,refs.items()):print(str(x)[:200],flush=True)
