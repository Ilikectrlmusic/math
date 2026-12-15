"""Recheck each first torque rounded to a common grid, with reduced nominal gain."""
from verify_finite import Q,certify,DictReader,json,Path

def check():
    assert __debug__
    cfg=json.loads(Path("results/design.json").read_text())
    with open("results/schedules.csv") as f: rows=list(DictReader(f))
    # Test labels with large corrections first. All labels required on success.
    rows.sort(key=lambda row:(-int(row['box'].split('_')[1]),row['label']))
    for bits in range(42,49):
        step=Q(1,2**bits)
        nominal=Q(5,2)*step
        try:
            st=certify(cfg,rows,bits,nominal)
            print('PASS',bits,st,flush=True)
            break
        except AssertionError as exc:
            print('REJECT',bits,str(exc)[:180],flush=True)
    else:raise AssertionError('No full certificate')
if __name__=="__main__":check()
