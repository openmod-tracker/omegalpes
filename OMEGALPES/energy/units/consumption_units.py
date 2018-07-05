#! usr/bin/env python3
#  -*- coding: utf-8 -*-

"""
Description to complete
"""

from .energy_units import EnergyUnit


class ConsumptionUnit(EnergyUnit):
    """
    **Description**
        Simple Consumption unit

    **Attributs**

        * p : instantaneous power demand (kW)
        * pmax : maximal instantaneous power demand (kW)
        * pmin : minimal instantaneous power demand (kW)
        * energy_type : type of energy ('Electrical', 'Heat', ...)
        * owner : stakeholder how owns the consumption unit
    """

    def __init__(self, time, name='CU1', p_min=0, p_max=None, p=None,
                 energy_type=None, owner=None):
        EnergyUnit.__init__(self, time, name, flow_direction='in', p=p, p_min=p_min,
                            p_max=p_max, energy_type=energy_type, owner=owner)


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
        ConsumptionUnit.__init__(self, time=time, name=name, p=p,
                                 energy_type=energy_type, owner=owner)

        if p is None:
            raise ValueError("You have to define the load profile (p) for the "
                             "FixedConsumptionUnit !")


class VariableConsumptionUnit(ConsumptionUnit):
    """
    **Description**

        Consumption unit with a variation of power between pmin et pmax.

    **Attributs**

        * pmax : maximal instantaneous power demand (kW)
        * pmin : minimal instantaneous power demand (kW)
        * energy_type : type of energy ('Electrical', 'Heat', ...)
        * owner : stakeholder how owns the consumption unit

    """

    def __init__(self, time, name='VCU1', pmin=0, pmax=None,
                 energy_type=None, owner=None):
        ConsumptionUnit.__init__(self, time=time, name=name, p_min=pmin, p_max=pmax,
                                 energy_type=energy_type, owner=owner)
