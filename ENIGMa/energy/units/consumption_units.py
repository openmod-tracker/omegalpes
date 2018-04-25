# -*- coding: utf-8 -*-

from pulp import *
import numpy as np

from ...general.optim_elements import Quantity, Constraint
from .energy_units import EnergyUnit
from ...energy.io.poles import Epole


class ConsumptionUnit(EnergyUnit):
    """
    **Descrption**

        Simple Consumption unit

    **Attributs**

        * p : instantaneous power demand (kW)
        * pmax : maximal instantaneous power demand (kW)
        * pmin : minimal instantaneous power demand (kW)
        * energy_type : type of energy ('Electrical', 'Heat', ...)
        * owner : stakeholder how owns the consumption unit
        * Peq : equivalent operating power during a day for a daily step

    """

    def __init__(self, time, name='SCU1', pmin=0, pmax=None, p=None, energy_type=None, owner=None, Peq=None):
        EnergyUnit.__init__(self, time, name, energy_type=energy_type, pmin_in=pmin, pmax_in=pmax, pmin_out=0,
                            pmax_out=0, p_in=p, p_out=None, owner=owner, Peq_in=Peq, Peq_out=None)

        self.poles = {1: Epole(self.p_in, 'in', energy_type)}


class FixedConsumptionUnit(ConsumptionUnit):
    """
    **Description**

        Consumption with a fixed load profile.

    **Attributs**

        * p : instantaneous power demand known by advance (kW)
        * energy_type : type of energy ('Electrical', 'Heat', ...)
        * owner : stakeholder how owns the consumption unit

    """

    def __init__(self, time, name='FCU1', p=None, energy_type=None, owner=None):
        ConsumptionUnit.__init__(self, time=time, name=name, energy_type=energy_type, p=p, owner=owner)

        if not p:
            raise ValueError("You have to define the load profile (p) for the FixedConsumptionUnit !")


class VariableConsumptionUnit(ConsumptionUnit):
    """
    **Description**

        Consumption unit with a variation of power between pmin et pmax.

    **Attributs**

        * pmax : maximal instantaneous power demand (kW)
        * pmin : minimal instantaneous power demand (kW)
        * energy_type : type of energy ('Electrical', 'Heat', ...)
        * owner : stakeholder how owns the consumption unit
        * Peq : equivalent operating power during a day for a daily step

    """
    def __init__(self, time, name='VCU1', pmin=0, pmax=None, energy_type=None, owner=None, Peq=None):
        ConsumptionUnit.__init__(self, time=time, name=name, pmin=pmin, pmax=pmax, energy_type=energy_type,
                                 owner=owner, Peq=Peq)
