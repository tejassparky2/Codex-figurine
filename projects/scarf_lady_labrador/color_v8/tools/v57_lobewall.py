"""the wall behind the left earlobe is one smooth piece of hair: a ragged skin patch on it becomes black, the lobe and the jaw stay skin"""
SK, BK, WH, BL, YE, GR, CR, PK = range(8); B = (-24.2, -15.7, 120.6); K = 1.92
VIEWS = dict(u1=((-53, 16), B, (2.4, 1.8), 400, K))
REG = [dict(name="wallL", box=(-30, -18, -21, -9, 117, 125), near=[(-24.2, -15.0, 121.0, 2.6)], only=[(SK, BK)], frozen=(WH,), seeds={
  BK: dict(u1=[(456,182),(502,285),(433,262),(570,211),(490,399),(638,251),(775,228),(428,148),(450,340)]),
  SK: dict(u1=[(456,114),(638,146),(787,131),(342,68),(684,68),(376,228),(376,399),(340,560),(520,120)])})]
