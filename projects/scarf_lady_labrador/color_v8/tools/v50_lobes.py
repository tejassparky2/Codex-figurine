"""neck wall under the right earlobe = skin up to the hair's serrated edge; hair notch under the left earlobe = black"""
SK, BK, WH, BL, YE, GR, CR, PK = range(8); K = 1040 / 500; w = (4, 3.3); A = (-43.1, -19.2, 115); B = (-25.1, -15.9, 118.3)
VIEWS = dict(r20=((6, -12), A, w, 130, K), r5c=((-65, 40), B, w, 130, K))
bx = lambda c, r: (c[0] - r, c[0] + r, c[1] - r, c[1] + r, c[2] - r, c[2] + r)
REG = [
 dict(name="lobeR", box=bx(A, 6), near=[(-42.6, -19, 114.6, 3)], only=[(BK, SK), (BL, SK)], frozen=(WH,), seeds={
  SK: dict(r20=[(200,100),(215,130),(180,140),(200,180),(250,170),(240,210),(260,250),(300,300),(205,220),(400,150),(100,100)]),
  BK: dict(r20=[(100,170),(150,190),(180,240),(60,200),(140,170)]), BL: dict(r20=[(190,300),(150,350),(250,350)])}),
 dict(name="lobeL", box=bx(B, 5), near=[(-24.6, -15.6, 119, 1.6)], only=[(SK, BK)], seeds={
  BK: dict(r5c=[(280,150),(275,190),(320,170),(270,230),(330,250)]), SK: dict(r5c=[(300,115),(200,200),(235,180),(260,100),(100,100),(230,280)])}),
]
