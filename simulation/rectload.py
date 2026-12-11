"""
rectload.py -- a rectifier (power-electronic) load for ANDES (Final processes FP-12,
21 Oct 2026).

The sweep's loads are constant power (decision A2.10-a): right for a PFC front end
that regulates its DC link, but ANDES 1.10's PQ converts to impedance below vmin
ONLY in the power flow.  In the time domain a constant-power load keeps demanding
full power at any voltage -- unphysical below the front end's current limit, and
unsolvable at a faulted bus (FP-7).

PQR is PQ with the front end's low-voltage behaviour in the time-domain equation:

    v >> Vbrk :  P -> Ppf                     constant power (the PFC regulates the DC link)
    v << Vbrk :  P -> Ppf * (v / Vbrk)**2     falling to zero at zero volts

written as one smooth curve, x = v / Vbrk,

    P = Ppf * g(x) / g(x0),   g(x) = x**2 / (1 + x**12)**(1/6)

normalised to the initial voltage, so the operating point is exact; near nominal
P ~ v**0.03 (constant power within 0.1 % over 0.95-1.05 pu).  A smooth curve, not a
switch: a discrete limiter changes state only between steps, so at a fault instant
the first Newton iterate still sees constant power at 0.05 pu and diverges (tried).

and the same for Q.  Below the break the front end cannot hold its input power: the
PFC reaches its current limit, and as the AC peak falls under the DC-link voltage the
rectifier stops conducting and the PSU runs on its hold-up capacitance -- input power
goes to ZERO at zero volts, not to a constant current (a constant-current load at a
faulted bus is as unsolvable as a constant-power one: measured in FP-7).  PSS/E's
PQBRAK treatment has the same shape (constant MVA above the break, an elliptical
current characteristic reaching zero at 0 V below it); the square law is the simplest
continuous form of it and equals ANDES's own power-flow pq2z conversion.  Vbrk is the
PQ's own `vmin` parameter, set per device: 0.70 pu for the rectifier tiers (the
ITIC / SEMI F47 70 % no-interruption boundary).

NOT modelled: the DC-link hold-up (10-20 ms -- below the 1/30 s step) and PSU
dropout below its undervoltage lockout (that is the GPU undervoltage element in the
relay loop, 0.70 pu / 0.5 s, which already removes half the fleet).

register() must run before the first andes.System() is built.
"""
import sys
import types


def _make_class():
    from andes.models.static.pq import PQ

    class PQR(PQ):
        """PQ load with a constant-power -> constant-current break at vmin (FP-12)."""

        def __init__(self, system=None, config=None):
            PQ.__init__(self, system, config)
            self.a.e_str = ("u * Indicator(dae_t < 0) * "
                            "(p0 * vcmp_zi + Rlb * vcmp_zl * v**2 + Rub * vcmp_zu * v**2) + "
                            "u * Indicator(dae_t >= 0) * "
                            "(p2p * Ppf * (v / vmin)**2 / (1 + (v / vmin)**12)**(1 / 6) / ((v0 / vmin)**2 / (1 + (v0 / vmin)**12)**(1 / 6)) "
                            "+ p2i * Ipeq * v + p2z * Req * v**2)")
            self.v.e_str = ("u * Indicator(dae_t < 0) * "
                            "(q0 * vcmp_zi + Xlb * vcmp_zl * v**2 + Xub * vcmp_zu * v**2) + "
                            "u * Indicator(dae_t >= 0) * "
                            "(q2q * Qpf * (v / vmin)**2 / (1 + (v / vmin)**12)**(1 / 6) / ((v0 / vmin)**2 / (1 + (v0 / vmin)**12)**(1 / 6)) "
                            "+ q2i * Iqeq * v + q2z * Xeq * v**2)")

    return PQR


_REGISTERED = False


def register():
    """Make PQR loadable by andes.System.  Idempotent."""
    global _REGISTERED
    if _REGISTERED:
        return
    import andes.models as M
    modname = "andes.models.rectload_fp12"
    if modname not in sys.modules:
        mod = types.ModuleType(modname)
        mod.PQR = _make_class()
        sys.modules[modname] = mod
        import andes.models
        setattr(andes.models, "rectload_fp12", mod)
    if not any(m == "rectload_fp12" for m, _ in M.file_classes):
        M.file_classes.append(("rectload_fp12", ["PQR"]))
    _REGISTERED = True
    _ensure_code()


def _ensure_code():
    """Generate PQR's numerical code ahead of the first System.  When ANDES
    generates a missing model's code on the fly, the first System built in that
    process fails (KeyError in store_sparse_pattern; measured 21 Oct) and only
    later ones work -- in a parallel sweep that is a lost run per worker.  So the
    code is generated here, in a child process, before any System exists."""
    import os, subprocess
    from andes.utils.paths import get_pycode_path
    if os.path.isfile(os.path.join(get_pycode_path(), "PQR.py")):
        return
    here = os.path.dirname(os.path.abspath(__file__))
    code = ("import sys; sys.path.insert(0, %r); import rectload; rectload._REGISTERED = True; "
            "import andes.models as M; M.file_classes.append(('rectload_fp12', ['PQR'])); "
            "import types, andes; mod = types.ModuleType('andes.models.rectload_fp12'); "
            "mod.PQR = rectload._make_class(); sys.modules['andes.models.rectload_fp12'] = mod; "
            "setattr(andes.models, 'rectload_fp12', mod); "
            "andes.prepare(incremental=True, models=['PQR'])" % here)
    subprocess.run([sys.executable, "-c", code], check=False,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
