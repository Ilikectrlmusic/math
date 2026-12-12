from discover import query, ThreadPoolExecutor

extra = {
    "local": "10.1109/cdc40024.2019.9029301",
    "part": "10.1109/cdc.2018.8619193",
    "value1": "10.1137/1.9781611973730.69",
}
if __name__ == "__main__":
    with ThreadPoolExecutor(3) as pool:
        for r in pool.map(query, extra.items()):
            print(r, flush=True)
