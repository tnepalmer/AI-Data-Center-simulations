#!/usr/bin/env python3
"""
cooling_model.py
================
LEGACY (R-18, Track R, 24 Oct 2026): nothing in the live pipeline imports this file,
and it models chillers the A1.3 liquid-cooled design does not have.  Kept for the
record; it is not a core model file.

Sprint 3b — coolant thermal model with GPU throttle feedback.

This module sits alongside the ANDES electrical simulation and tracks the
coolant temperature state that ANDES doesn't model.  It provides:

  * `CoolantModel`  — first-order coolant-temperature ODE integrator with
                      realistic thermal mass, GPU heat input, and chiller
                      heat removal coupled to chiller electrical power.
  * `compute_trajectory()` — given a time array, GPU power trace, and
                              chiller power trace, returns coolant
                              temperature over time.
  * `compute_throttle_command()` — given coolant temperature, returns the
                                    GPU throttle factor in [0, 1] that a
                                    real data-centre control system would
                                    apply.
  * `find_throttle_event()`     — single-event simplification used by
                                   Sprint 3b's iterative coupling: returns
                                   the time when coolant first crosses the
                                   throttle-start threshold and the steady
                                   throttle command after that point.

Physics
───────
  Coolant heat balance:
      C_th · dT/dt = Q_GPU_in − Q_chiller_out

      Q_GPU_in    = (1 − η_GPU)  · P_GPU_electrical
      Q_chiller_out = COP_chiller · P_chiller_electrical

  Here Q is in MW thermal, P is in MW electrical, and C_th is the coolant
  loop's thermal mass in MJ/K.  η_GPU is the GPU compute efficiency
  (low — modern AI chips dump > 95% of input as heat).  COP_chiller is the
  coefficient of performance for the chiller (typically 4–6 for a
  data-centre chilled-water plant).

  Throttle response (linear ramp between two coolant-temperature thresholds):
      throttle(T) = clamp(0, (T_full − T) / (T_full − T_start), 1)
      P_GPU_actual = P_GPU_nominal · throttle(T)

Defaults are tuned so the SCRAM scenario produces a realistic 5–15 second
window before the throttle engages.  All values are in the source so they
can be tuned without modifying the integration logic.

Usage in Sprint 3b
──────────────────
  cool = CoolantModel()
  T_traj = cool.compute_trajectory(t, gpu_mw, chiller_mw)
  t_throttle, throttle_pct = cool.find_throttle_event(t, T_traj)
  if t_throttle is not None:
      # apply GPU throttle in the next ANDES run as a PQ Alter at t_throttle
      ...
"""

from dataclasses import dataclass, field
from typing import Optional, Tuple
import numpy as np


@dataclass
class CoolantModel:
    """
    First-order coolant-temperature model for an AI data-centre cooling
    loop, with linear GPU throttle response above a temperature threshold.
    """
    # Thermal mass of the coolant loop in MJ/K.  Sized so that, with
    # zero chiller and full GPU heat, coolant warms 5 K in ~30 s.
    # That gives a defensible buffer against transient chiller loss
    # without making the model so sluggish the throttle never engages.
    c_thermal_mj_per_k: float = 1420.0

    # GPU compute efficiency (fraction of electrical power that's NOT heat)
    # Modern AI accelerators are very poor on this metric — a B200/H100
    # in production workloads dumps ~95% as heat.
    eta_gpu: float = 0.05

    # Chiller coefficient of performance (heat removed / electrical input)
    # Modern centrifugal chiller in a data centre is COP ~4–6 at design
    # condition; degrades at off-design.  Using a conservative midpoint.
    cop_chiller: float = 4.5

    # Coolant temperature thresholds (°C).  Real data centres throttle
    # well before equipment damage thresholds — these are operator-set
    # safe values.
    t_initial_c: float = 35.0
    t_throttle_start_c: float = 40.0
    t_full_throttle_c: float = 45.0

    # Throttle hysteresis: once engaged, throttle doesn't reset until
    # coolant drops below this temperature.  Prevents chattering.
    t_throttle_release_c: float = 39.0

    def compute_trajectory(
        self,
        t: np.ndarray,
        gpu_mw: np.ndarray,
        chiller_mw: np.ndarray,
        t_initial: Optional[float] = None,
    ) -> np.ndarray:
        """
        Integrate the coolant temperature ODE forward over the time array.

        Inputs are 1-D arrays of equal length; gpu_mw and chiller_mw are
        electrical power in MW at each timestep.

        Returns coolant temperature in °C.
        """
        n = len(t)
        T = np.empty(n, dtype=float)
        T[0] = t_initial if t_initial is not None else self.t_initial_c

        for i in range(1, n):
            dt = float(t[i] - t[i - 1])
            q_in_mw  = (1.0 - self.eta_gpu) * float(gpu_mw[i - 1])
            q_out_mw = self.cop_chiller     * float(chiller_mw[i - 1])
            net_mj_per_s = q_in_mw - q_out_mw          # MW = MJ/s
            dTdt = net_mj_per_s / self.c_thermal_mj_per_k
            T[i] = T[i - 1] + dTdt * dt

        return T

    def compute_throttle(self, T: np.ndarray) -> np.ndarray:
        """
        Linear-ramp throttle between t_throttle_start and t_full_throttle.

        Returns array in [0, 1] where 1 = full GPU power, 0 = full off.
        Hysteresis is NOT applied here — that's a control-loop concern;
        for the open-loop trajectory analysis we just take the static
        throttle curve.
        """
        T = np.asarray(T, dtype=float)
        # below threshold: full power
        # above full-throttle: zero
        # linear ramp between
        throttle = np.clip(
            (self.t_full_throttle_c - T) /
            (self.t_full_throttle_c - self.t_throttle_start_c),
            0.0, 1.0,
        )
        return throttle

    def find_throttle_event(
        self,
        t: np.ndarray,
        T: np.ndarray,
    ) -> Tuple[Optional[float], Optional[float]]:
        """
        Find the first time when coolant crosses the throttle-start
        threshold, and what throttle factor steady state would land at.

        Returns (t_event, throttle_at_event) or (None, None) if coolant
        never crosses the threshold.

        Used by the iterative coupling in Sprint 3b: pre-compute a single
        throttle event, schedule it as a PQ Alter in ANDES, re-run.
        """
        T = np.asarray(T, dtype=float)
        # Find first crossing above t_throttle_start
        above = np.where(T >= self.t_throttle_start_c)[0]
        if len(above) == 0:
            return None, None
        i_event = int(above[0])
        t_event = float(t[i_event])
        # Steady-state throttle: assume coolant settles at the worst-case
        # (max) of the trajectory after the event, so use the throttle
        # corresponding to that.
        T_max = float(T[i_event:].max())
        throttle = float(np.clip(
            (self.t_full_throttle_c - T_max) /
            (self.t_full_throttle_c - self.t_throttle_start_c),
            0.0, 1.0,
        ))
        return t_event, throttle


def gpu_throttle_to_shed_mw(
    gpu_mw_nominal: float,
    throttle: float,
) -> float:
    """
    Convert a throttle factor (0–1) to an equivalent shed amount in MW.

    A throttle of 0.4 means GPU runs at 40% of nominal, so we've shed
    0.6 × nominal MW.
    """
    throttle = float(np.clip(throttle, 0.0, 1.0))
    return gpu_mw_nominal * (1.0 - throttle)


# ─────────────────────────────────────────────────────────────────────────
# Smoke test
# ─────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    cool = CoolantModel()
    # 70-second simulation, 1-second timestep
    t = np.arange(0, 70.0 + 1e-9, 1.0)
    n = len(t)

    # Nominal pre-event: 160 MW GPU, 60 MW chiller.  Steady state should
    # show coolant cooling slightly because chiller × COP > GPU × heat.
    gpu = np.full(n, 160.0)
    chl = np.full(n, 60.0)

    # SCRAM at t=10: chiller drops to 30% over 4 min lag (v11 cooling
    # tau).  GPU stays at 160 (no shed) for this test.
    # Approximation: chiller power decays exponentially toward 30% of
    # nominal with tau = 240 s starting at t=10.
    tau = 240.0
    for i, ti in enumerate(t):
        if ti >= 10.0:
            target = 0.30 * 60.0
            chl[i] = target + (60.0 - target) * np.exp(-(ti - 10.0) / tau)

    T_traj = cool.compute_trajectory(t, gpu, chl)
    t_event, thr = cool.find_throttle_event(t, T_traj)

    print(f"T_initial: {T_traj[0]:.1f} °C")
    print(f"T_max:     {T_traj.max():.1f} °C   at t={t[T_traj.argmax()]:.1f} s")
    print(f"T_final:   {T_traj[-1]:.1f} °C   at t={t[-1]:.1f} s")
    if t_event is not None:
        print(f"Throttle event: t={t_event:.1f} s  →  {thr*100:.0f}% of nominal "
              f"(shed {(1-thr)*160:.0f} MW)")
    else:
        print("Throttle never engages.")
