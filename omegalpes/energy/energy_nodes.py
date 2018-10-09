#! usr/bin/env python3
#  -*- coding: utf-8 -*-

"""
** This module defines the energy nodes that will allow energy transmission
between the various energy units and conversion units **
The energy_node module includes the EnergyNode class for energy transmission
between production, consumption, conversion and storage. Defining several
energy nodes and exporting/importing energy between them can also allow for a
better demarcation of the energy system.
"""

from pulp import LpBinary
from .units.energy_units import EnergyUnit
from ..energy.io.poles import FlowPole, Epole
from ..general.optimisation.elements import Quantity, DynamicConstraint
from ..general.optimisation.units import Unit


class EnergyNode(Unit):
    """
    This class defines an energy node.
    """

    def __init__(self, time, name, energy_type=None):
        Unit.__init__(self, name=name, description='Energy Node')

        self.time = time
        self.energy_type = energy_type
        self._connected_units = []
        self._connected_nodes = []
        self._exports = []
        self._imports = []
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
                elif self.energy_type is None:
                    self.energy_type = unit.energy_type
                    self._poles_list.append(unit.poles[1])
                else:
                    if unit.energy_type != self.energy_type:
                        raise TypeError(
                            'You cannot connect an {0} EnergyUnit to a {1} '
                            'EnergyNode.'
                            .format(unit.energy_type, self.energy_type))
                    else:
                        self._poles_list.append(unit.poles[1])
            else:
                raise TypeError(
                    "The unit {0} to connect to an EnergyNode should be an "
                    "EnergyUnit and is {1}".format(unit.name, type(unit)))

    def get_flows(self):
        flows = []
        for pole in self._poles_list:
            flows.append(pole['p'])

        return flows

    def is_import_flow(self, flow):
        is_import = False

        for import_flow in self._imports:
            if import_flow == flow:
                is_import = True

        return is_import

    def is_export_flow(self, flow):
        is_export = False

        for export_flow in self._exports:
            if export_flow == flow:
                is_export = True

        return is_export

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

        setattr(self, 'power_balance', DynamicConstraint(exp_t=exp_t,
                                                         name='power_balance'))

    def export_to_node(self, node, export_min=1e-5, export_max=1e+5):
        if node.energy_type == self.energy_type:
            energy_export = Quantity(
                name='energy_export_to_{0}'.format(node.name), opt=True, lb=0,
                ub=export_max, vlen=self.time.LEN, parent=self)
            is_exporting = Quantity(
                name='is_exporting_to_{0}'.format(node.name),
                description='The node is exporting :1 or not :0',
                vtype=LpBinary, vlen=self.time.LEN, parent=self)

            setattr(self, 'energy_export_to_{0}'.format(node.name),
                    energy_export)
            setattr(self, 'is_exporting_to_{0}'.format(node.name), is_exporting)

            if isinstance(export_min, (int, float)):
                set_export_min = DynamicConstraint(
                    exp_t='{0}_is_exporting_to_{1}[t] * {2} <= '
                          '{0}_energy_export_to_{1}[t]'
                    .format(self.name, node.name, export_min),
                    name='set_export_min')
                setattr(self, 'set_export_min', set_export_min)

            if isinstance(export_max, (int, float)):
                set_export_max = DynamicConstraint(
                    exp_t='{0}_is_exporting_to_{1}[t] * {2} >= '
                          '{0}_energy_export_to_{1}[t]'
                    .format(self.name, node.name, export_max),
                    name='set_export_max')
                setattr(self, 'set_export_max', set_export_max)

            self._exports.append(energy_export)
            node._import_from_node(self, energy_export)

            # Save that the nodes are connected between them
            self._connected_nodes.append(node)
            node._connected_nodes.append(self)

            self._poles_list.append(Epole(p=energy_export, direction='in',
                                          energy_type=self.energy_type))

    def _import_from_node(self, node, energy_export):
        # Create energy import
        q_name = 'energy_import_from_{0}'.format(node.name)
        energy_import = Quantity(name=q_name, opt=True, lb=0,
                                 vlen=self.time.LEN, parent=self)
        setattr(self, q_name, energy_import)

        # Set the energy import equal to the energy export from the source node
        c_name = 'import_export_{0}_{1}'.format(node.name, self.name)
        import_export = DynamicConstraint(
            exp_t='{0}_energy_export_to_{1}[t] == {1}_energy_import_from_{0}[t]'
            .format(node.name, self.name), t_range='for t in time.I',
            name=c_name)
        setattr(self, c_name, import_export)

        self._imports.append(energy_export)
        self._poles_list.append(Epole(p=energy_export, direction='out',
                                      energy_type=self.energy_type))
