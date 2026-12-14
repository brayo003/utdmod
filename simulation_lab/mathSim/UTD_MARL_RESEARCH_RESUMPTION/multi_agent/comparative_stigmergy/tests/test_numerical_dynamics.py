"""
tests/test_numerical_dynamics.py
================================
Numerical validation of the continuous-field baselines (Models A and B).  Verifies SEPARATELY
(check.txt correction #5):

  (a) stability bound  D <= (1 - rho)/4   (NOT the naive D <= 0.25);
  (b) non-negativity of the field under deposition;
  (c) mass loss through evaporation;
  (d) mass conservation under diffusion with reflecting (Neumann) boundaries;
  (e) correct behaviour under combined deposition + diffusion + evaporation.
"""
from __future__ import annotations

import _path  # noqa: F401
import numpy as np

import cstig_common as C
from virtual_pheromone import VirtualPheromone
from environmental_stigmergy import EnvironmentalStigmergy
from _diffusion import stability_bound, von_neumann_laplacian


def run() -> dict:
    checks = []

    def chk(name, cond, detail=""):
        checks.append({"check": name, "pass": bool(cond), "detail": str(detail)})

    # (a) stability bound -----------------------------------------------------
    rho = 0.05
    bound = stability_bound(rho)
    chk("stability_bound_formula", abs(bound - (1 - rho) / 4) < 1e-15, bound)
    # naive D<=0.25 is INSUFFICIENT once rho>0
    try:
        VirtualPheromone(rho=rho, D=0.25)
        chk("reject_unstable_D025_rho005", False, "constructor accepted unstable D")
    except ValueError as e:
        chk("reject_unstable_D025_rho005", True, str(e))
    # rho=0 special case: D=0.25 is exactly the bound and must be accepted
    try:
        VirtualPheromone(rho=0.0, D=0.25)
        chk("accept_D025_rho0", True)
    except ValueError as e:
        chk("accept_D025_rho0", False, str(e))
    # marginal bound accepted
    try:
        VirtualPheromone(rho=rho, D=bound)
        chk("accept_marginal_bound", True)
    except ValueError as e:
        chk("accept_marginal_bound", False, str(e))

    # (b) non-negativity under repeated deposition at the marginal bound ------
    A = VirtualPheromone(rho=0.2, D=stability_bound(0.2))
    A.reset(seed=0, grid_size=(12, 12))
    rng = np.random.RandomState(0)
    for _ in range(50):
        x, y = int(rng.randint(0, 12)), int(rng.randint(0, 12))
        A.deposit(0, (x, y), C.HARVEST, 0.1)
        A.evolve()
    chk("nonnegativity_marginal", bool(A.P.min() >= 0.0), float(A.P.min()))

    # (c) mass loss through evaporation (D = 0) -------------------------------
    rho = 0.3
    B = VirtualPheromone(rho=rho, D=0.0)
    B.reset(seed=0, grid_size=(12, 12))
    B.deposit(0, (5, 5), C.HARVEST, 0.1)   # q = 1.0
    B.evolve()                             # mass = 1.0 (deposit enters at full strength)
    m1 = float(B.P.sum())
    for _ in range(5):
        B.evolve()
    m2 = float(B.P.sum())
    chk("mass_after_first_deposit", abs(m1 - 1.0) < 1e-12, m1)
    chk("mass_loss_rate", abs(m2 - (1 - rho) ** 5) < 1e-12, (m2, (1 - rho) ** 5))

    # (d) conservation under diffusion with reflecting boundaries (rho = 0) ---
    Dv = 0.2
    Cc = VirtualPheromone(rho=0.0, D=Dv)
    Cc.reset(seed=0, grid_size=(12, 12))
    Cc.deposit(0, (0, 0), C.HARVEST, 0.1)   # corner: exercises the reflecting boundary
    Cc.evolve()
    m0 = float(Cc.P.sum())
    lap_sum = float(von_neumann_laplacian(Cc.P).sum())
    for _ in range(20):
        Cc.evolve()
    m1 = float(Cc.P.sum())
    chk("laplacian_sums_to_zero", abs(lap_sum) < 1e-9, lap_sum)
    chk("diffusion_conserves_mass", abs(m1 - m0) < 1e-9, (m0, m1))

    # (e) combined deposition + diffusion + evaporation ----------------------
    Dd = VirtualPheromone(rho=0.05, D=0.2)
    Dd.reset(seed=0, grid_size=(12, 12))
    for _ in range(200):
        Dd.deposit(0, (6, 6), C.HARVEST, 0.1)   # repeatedly at one cell
        Dd.evolve()
    chk("combined_nonneg", bool(Dd.P.min() >= 0.0), float(Dd.P.min()))
    # fixed point of P = (1-rho)P + q  =>  P* = q/rho = 20
    chk("combined_bounded", bool(Dd.P.max() < 25.0), float(Dd.P.max()))

    # Model B reuses the same machinery: two fields, same bounds --------------
    Bm = EnvironmentalStigmergy(rho=0.05, D=0.2)
    Bm.reset(seed=0, grid_size=(12, 12))
    for _ in range(50):
        Bm.deposit(0, (6, 6), C.HARVEST, 0.1)
        Bm.deposit(1, (3, 3), C.REST, 0.0)
        Bm.evolve()
    chk("B_Tplus_nonneg", bool(Bm.Tp.min() >= 0.0), float(Bm.Tp.min()))
    chk("B_Tminus_nonneg", bool(Bm.Tn.min() >= 0.0), float(Bm.Tn.min()))
    chk("B_Tplus_deposited_harvest", bool(Bm.Tp[6, 6] > 0.0), float(Bm.Tp[6, 6]))
    chk("B_Tminus_deposited_occupation", bool(Bm.Tn[3, 3] > 0.0), float(Bm.Tn[3, 3]))

    return {"name": "test_numerical_dynamics", "checks": checks,
            "passed": all(c["pass"] for c in checks)}


if __name__ == "__main__":
    import json
    print(json.dumps(run(), indent=2))
