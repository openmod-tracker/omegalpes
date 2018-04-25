# -*- coding: utf-8 -*-

"""
    Description to fill
"""


class FluxPole(dict):
    """
    Interface for basics flux poles
    """

    def __init__(self, flux='flux', sens='sens'):
        self.flux = flux
        self.sens = sens


class EffortPole(dict):
    """
    **Interface for basics effort poles**
    """

    def __init__(self, effort='effort'):
        self.effort = effort


class Interface_FE_pole(EffortPole, FluxPole):
    """
    **Interface for basics flux-effort poles**
    """

    def __init__(self, flux='flux', effort='effort', sens='sens'):
        EffortPole.__init__(self, effort)
        FluxPole.__init__(self, flux, sens)


class Epole(FluxPole):
    """
    **Definition of an energetic pole, power and power
    flow direction convention 'in' or 'out'**
    """

    def __init__(self, p, sens, energy_type=None):
        FluxPole.__init__(self, flux='p', sens='sens')
        self.energy_type = energy_type
        self.update({self.flux: p, self.sens: sens})


class Tpole(Interface_FE_pole):
    """
    **Definition of a thermal pole, heat flow, temperature and heat
    flow direction convention 'in' or 'out'**
    """

    def __init__(self, q, t, sens):
        Interface_FE_pole.__init__(self, flux='q', effort='t', sens='sens')
        self.update({self.flux: q, self.effort: t, self.sens: sens})
