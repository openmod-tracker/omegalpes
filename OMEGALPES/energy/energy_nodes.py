#! usr/bin/env python3
#  -*- coding: utf-8 -*-

"""
Models for energy transmission between production, consumption, conversion and storage.
    - For simple network modeling, energy nodes could apply, with simple losses.
    - For more advanced and detailed modeling, energy networks will be applied.
"""

from .units.energy_units import EnergyUnit
from ..energy.io.poles import FlowPole
from ..general.optimisation.elements import Quantity, DynamicConstraint
from ..general.optimisation.units import Unit


class EnergyNode(Unit):
    """
    This class represents a energy EnergyNode
    """

    def __init__(self, time, name, energy_type=None):
        Unit.__init__(self, name=name, description='Energy Node')

        self.time = time
        self.energy_type = energy_type
        self._connected_units = []
        self._connected_nodes = []
        self._poles_list = []

    def connect_units(self, *units):
        """
        ** Description **
            Connecting all units to the energy node

        :param units: EnergyUnits connected to the EnergyNode
        :type units: list
        """

        for unit in units:
            self._connected_units.append(unit)
            if isinstance(unit, EnergyUnit):
                if unit.energy_type is None:
                    unit.energy_type = self.energy_type
                    self._poles_list.append(unit.poles[1])
                else:
                    if unit.energy_type != self.energy_type:
                        raise TypeError('You cannot connect an {0} EnergyUnit to a {1} EnergyNode.'
                                        .format(unit.energy_type, self.energy_type))
                    else:
                        self._poles_list.append(unit.poles[1])
            else:
                raise TypeError("The unit {0} to connect to an EnergyNode should be an "
                                "EnergyUnit and is {1}".format(unit.name, type(unit)))

    def get_flows(self):
        flows = []
        for pole in self._poles_list:
            flows.append(pole['p'])

        return flows

    def _set_power_balance(self):
        exp_t = ''

        for pole in self._poles_list:
            if not isinstance(pole, FlowPole):
                raise TypeError('Wrong Type of arguments,\
                arguments should be an FlowPole')
            if isinstance(pole[pole.flow], Quantity) and (pole.flow in pole):
                if pole[pole.direction] == 'in':
                    exp_t += '-' + pole[pole.flow].parent.name + \
                             '_' + pole[pole.flow].name + '[t]'
                elif pole[pole.direction] == 'out':
                    exp_t += '+' + pole[pole.flow].parent.name + \
                             '_' + pole[pole.flow].name + '[t]'
        exp_t += ' == 0'

        if exp_t[0] == '+':
            exp_t = exp_t[1:]

        self.power_balance = DynamicConstraint(exp_t=exp_t, name='power_balance')
