#! usr/bin/env python3
#  -*- coding: utf-8 -*-

"""
** This module defines the consumption units**

 The consumption_units module defines various classes of consumption units,
 from generic to specific ones.

 It includes :
    - ConsumptionUnit : simple consumption unit. It inherits from EnergyUnit,
      its power flow direction is always 'in'.
    - FixedConsumptionUnit :  consumption with a fixed load profile. It
      inherits from ConsumptionUnit.
    - VariableConsumptionUnit : consumption unit allowing for a variation of
      power between pmin et pmax. It inherits from ConsumptionUnit.

  """

from .energy_units import EnergyUnit
from ...general.optimisation.elements import Objective, Quantity, \
    DynamicConstraint


class ConsumptionUnit(EnergyUnit):
    """
    **Description**
        Simple Consumption unit

    **Attributes**

        * p : instantaneous power demand (kW)
        * pmax : maximal instantaneous power demand (kW)
        * pmin : minimal instantaneous power demand (kW)
        * energy_type : type of energy ('Electrical', 'Heat', ...)
        * owner : stakeholder how owns the consumption unit
    """

    def __init__(self, time, name='CU1', p_min=1e-5, p_max=1e+5, p=None,
                 energy_type=None, consumption_cost=None, owner=None):
        EnergyUnit.__init__(self, time, name, flow_direction='in', p=p,
                            p_min=p_min, e_min=0,
                            p_max=p_max, energy_type=energy_type, owner=owner)

        if consumption_cost is not None:
            # Adding a consumption cost
            self.calc_consumption_cost(consumption_cost)

    def calc_consumption_cost(self, op_tariff):
        self.consumption_cost = Quantity(name='consumption_cost',
                                         description='Dynamic cost for the '
                                                     'consumption of the '
                                                     'ConsumptionUnit',
                                         vlen=self.time.LEN, parent=self)

        if isinstance(op_tariff, (int, float)):
            self.calc_consumption_cost = DynamicConstraint(
                name='calc_consumption_cost',
                exp_t='{0}_consumption_cost[t] == {1} * '
                      '{0}_p[t] * time.DT'.format(self.name,
                                                  op_tariff),
                t_range='for t in time.I', parent=self)
        elif isinstance(op_tariff, list):
            if len(op_tariff) != self.time.LEN:
                raise IndexError(
                    "Your consumption cost should be the size of the time "
                    "period : {}.".format(self.time.LEN))
            else:
                self.calc_consumption_cost = DynamicConstraint(
                    name='calc_consumption_cost',
                    exp_t='{0}_consumption_cost[t] == {1}[t] * '
                          '{0}_p[t] * time.DT'.format(self.name,
                                                      op_tariff),
                    t_range='for t in time.I', parent=self)

    # OBJECTIVES#
    def minimize_consumption(self, coef=1):
        """
        :param coef: Weight coefficient for the objective
        """
        self.min_consumption = Objective(name='min_consumption',
                                         exp='lpSum({0}_p[t] for t in time.I)'
                                         .format(self.name), coef=coef,
                                         parent=self)

    def maximize_consumption(self, coef=1):
        """
        :param coef: Weight coefficient for the objective
        """
        self.max_consumption = Objective(name='max_consumption',
                                         exp='-lpSum({0}_p[t] for t in time.I)'
                                         .format(self.name), coef=coef,
                                         parent=self)

    def minimize_consumption_cost(self, coef=1):
        """

        :param coef: Weight coefficient for the objective
        """
        self.min_consumption_cost = Objective(
            name='min_consumption_cost',
            exp='lpSum({0}_consumption_cost[t] for t in time.I)'
                .format(self.name), coef=coef, parent=self)


class FixedConsumptionUnit(ConsumptionUnit):
    """
    **Description**

        Consumption with a fixed load profile.

    **Attributes**

        * p : instantaneous power demand known by advance (kW)
        * energy_type : type of energy ('Electrical', 'Heat', ...)
        * owner : stakeholder how owns the consumption unit

    """

    def __init__(self, time, name='FCU1', p=None, energy_type=None,
                 consumption_cost=None, owner=None):
        ConsumptionUnit.__init__(self, time=time, name=name, p=p,
                                 energy_type=energy_type,
                                 consumption_cost=consumption_cost, owner=owner)

        if p is None:
            raise ValueError("You have to define the load profile (p) for the "
                             "FixedConsumptionUnit !")


class VariableConsumptionUnit(ConsumptionUnit):
    """
    **Description**

        Consumption unit with a variation of power between pmin et pmax.

    **Attributes**

        * pmax : maximal instantaneous power demand (kW)
        * pmin : minimal instantaneous power demand (kW)
        * energy_type : type of energy ('Electrical', 'Heat', ...)
        * owner : stakeholder how owns the consumption unit

    """

    def __init__(self, time, name='VCU1', pmin=1e-5, pmax=1e+5,
                 energy_type=None, consumption_cost=None, owner=None):
        ConsumptionUnit.__init__(self, time=time, name=name, p_min=pmin,
                                 p_max=pmax, energy_type=energy_type,
                                 consumption_cost=consumption_cost, owner=owner)
