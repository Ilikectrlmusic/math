"""One-device minimax residual for known zero first probe, no communication."""
def local_change(alpha,q):
    # Equalize 2*alpha+q*D and -(2*alpha+D) without using the hidden gain.
    return -4*alpha/(1+q)

