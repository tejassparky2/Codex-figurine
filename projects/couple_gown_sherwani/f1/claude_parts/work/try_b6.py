import sys, numpy as np, r6, crop, sp_edge, fxq
d = r6.load('out/t3/bride.npz')
for passes in ([[3.6,80]], [[3.6,200]], [[3.6,400]], [[4.5,200]], [[3.6,80],[3.6,200]], [[5,400]]):
    ft = {"id":"e","at":[-4.0,1.0,76.0],"labels":["gold","skin"],"passes":passes,"speck_mm2":0.15}
    dd, _ = crop.on_crop(d, ft["at"], 8.0, lambda s: sp_edge.run(s, ft, log=lambda *a: None)[0], log=lambda *a: None)
    print(passes, fxq.check({"bride": dd}, ["r6.B6", "r5.S4", "r6.B5", "r5.B3"]))
