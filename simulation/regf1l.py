"""
regf1l.py -- a current-limited REGF1 for ANDES (Final processes FP-3, 17 Oct 2026).

ANDES's REGF1 (EPRI generic grid-forming droop model) has no current limit:
the outer voltage PI produces Idref / Iqref without bound (c2_1_former.py
note 5).  The project therefore enforced 1.2 pu as a VERDICT after the run,
which is optimistic about what happens once a real unit reaches its limit.

REGF1L is REGF1 with the outer PI outputs bounded, P (d-axis) priority:

    |Idref| <= Imax                         (d axis first: real power)
    |Iqref| <= sqrt(Imax^2 - Idref^2)       (q axis gets what is left)

Imax = ILIM_DEV * Sn / system-MVA, i.e. the device limit expressed on the
system base that REGF1's currents use (Pe = vd*Id + vq*Iq on the system base).
Both PIs use anti-windup hard limits, so the integrators stop at the limit
instead of winding up.  Everything else -- droop, power-limit PI, inner current
loop, the c2_1_former anti-windup tracking and secondary restoration that act
on PIplim_xi -- is inherited unchanged.

Once the limit binds the unit is a current source, not a voltage source: in a
constant-power island it can no longer hold voltage, and only load shedding
can reduce what it is asked to carry.  That is the physical consequence the
verdict used to stand in for.

register() must run before the first andes.System() is built; ANDES then
generates REGF1L's numerical code once (autogen of a stale/missing model).
"""
import sys
import types

ILIM_DEV_DEFAULT = 1.2   # pu of the device's own rating (C2.1, D-1)


def _make_class():
    from andes.models.renewable.regf1 import (REGF1Data, REGF1Model, REGF1Primary,
                                              REGFInnerPIModel)
    from andes.core import NumParam, ConstService
    from andes.core.service import VarService
    from andes.core.block import PIAWHardLimit
    from andes.core.var import AliasAlgeb

    class REGF1LData(REGF1Data):
        def __init__(self):
            REGF1Data.__init__(self)
            self.Ilim = NumParam(default=ILIM_DEV_DEFAULT, tex_name='I_{lim}',
                                 info='current magnitude limit, pu of the device rating',
                                 non_negative=True)

    class REGFOuterPILimited:
        def __init__(self):
            # device limit on the system base (currents in REGF1 are system-base)
            self.Imax = ConstService(v_str='Ilim * Sn / sys_mva', tex_name='I_{max}')
            self.Imaxn = ConstService(v_str='-Ilim * Sn / sys_mva', tex_name='-I_{max}')
            self.PIvd = PIAWHardLimit(u='vref2 - vd', kp=self.KPv, ki=self.KIv,
                                      aw_lower=self.Imaxn, aw_upper=self.Imax,
                                      lower=self.Imaxn, upper=self.Imax,
                                      x0='Id0')
            # the q axis gets what the d axis leaves (P priority)
            self.Iqmax = VarService(v_str='sqrt(Abs(Imax**2 - PIvd_y**2)) + 1e-6',
                                    tex_name='I_{qmax}')
            self.Iqmaxn = VarService(v_str='-sqrt(Abs(Imax**2 - PIvd_y**2)) - 1e-6',
                                     tex_name='-I_{qmax}')
            self.PIvq = PIAWHardLimit(u='-vq', kp=self.KPv, ki=self.KIv,
                                      aw_lower=self.Iqmaxn, aw_upper=self.Iqmax,
                                      lower=self.Iqmaxn, upper=self.Iqmax,
                                      x0='Iq0')
            self.Idref = AliasAlgeb(self.PIvd_y)
            self.Iqref = AliasAlgeb(self.PIvq_y)

    class REGF1L(REGF1LData, REGF1Model, REGF1Primary,
                 REGFOuterPILimited, REGFInnerPIModel):
        """REGF1 with a d-priority current-magnitude limit on the outer PI outputs."""

        def __init__(self, system, config):
            REGF1LData.__init__(self)
            REGF1Model.__init__(self, system, config)
            REGF1Primary.__init__(self)
            REGFOuterPILimited.__init__(self)
            REGFInnerPIModel.__init__(self)

    return REGF1L


_REGISTERED = False


def register():
    """Make REGF1L loadable by andes.System.  Idempotent."""
    global _REGISTERED
    if _REGISTERED:
        return
    import andes.models as M
    modname = "andes.models.regf1l_fp3"
    if modname not in sys.modules:
        mod = types.ModuleType(modname)
        mod.REGF1L = _make_class()
        sys.modules[modname] = mod
        import andes.models
        setattr(andes.models, "regf1l_fp3", mod)
    if not any(m == "regf1l_fp3" for m, _ in M.file_classes):
        M.file_classes.append(("regf1l_fp3", ["REGF1L"]))
    _REGISTERED = True
