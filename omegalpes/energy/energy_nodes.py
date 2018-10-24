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
from typing import List

from pulp import LpBinary
from .io.poles import Epole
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
                    self.add_pole(unit.poles[1])
                elif self.energy_type is None:
                    self.energy_type = unit.energy_type
                    self.add_pole(unit.poles[1])
                else:
                    if unit.energy_type != self.energy_type:
                        raise TypeError(
                            'You cannot connect an {0} EnergyUnit to a {1} '
                            'EnergyNode.'
                            .format(unit.energy_type, self.energy_type))
                    else:
                        self.add_pole(unit.poles[1])
            else:
                raise TypeError(
                    "The unit {0} to connect to an EnergyNode should be an "
                    "EnergyUnit and is {1}".format(unit.name, type(unit)))

    @property
    def get_connected_units(self):
        """ Return the list of connected units in the EnergyNode """
        return self._connected_units

    @property
    def get_exports(self):
        """ Return the list of exports from the EnergyNode """
        return self._exports

    @property
    def get_imports(self):
        """ Return the list of imports to the EnergyNode """
        return self._imports

    @property
    def get_poles_list(self):
        """ Return the list of energy poles in the EnergyNode """
        return self._poles_list

    @property
    def get_flows(self) -> List[Quantity]:
        """ Get all the power flows of the energy node
        :rtype: list
        :return: list of power flows
        """
        return [pole['p'] for pole in self.get_poles_list]

    def add_pole(self, pole: Epole) -> None:
        """ Add an energy pole to the poles_list
        :param pole: Epole
        """
        assert isinstance(pole, Epole)
        self._poles_list.append(pole)

    def add_export(self, e_export):
        """ Add an export to the export_list """
        assert isinstance(e_export, Quantity)
        self._exports.append(e_export)

    def add_import(self, e_import):
        """ Add an import to the import_list """
        assert isinstance(e_import, Quantity)
        self._imports.append(e_import)

    def add_connected_node(self, node):
        """ Add an EnergyNode to the connected_nodes list """
        assert isinstance(node, EnergyNode)
        self._connected_nodes.append(node)

    def is_import_flow(self, flow):
        """ Get if the power flow is an import or not"""
        is_import = False

        for import_flow in self._imports:
            if import_flow == flow:
                is_import = True

        return is_import

    def is_export_flow(self, flow):
        """ Get if the power flow is an export or not"""
        is_export = False

        for export_flow in self._exports:
            if export_flow == flow:
                is_export = True

        return is_export

    def set_power_balance(self):
        """ Set the power balance equation for the EnergyNode """
        exp_t = ''

        for pole in self.get_poles_list:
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
        """ Add an export of power from the node to another node """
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

            self.add_export(energy_export)
            node._import_from_node(self, energy_export)

            # Save that the nodes are connected between them
            self.add_connected_node(node)
            node.add_connected_node(self)

            self.add_pole(Epole(p=energy_export, direction='in',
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

        self.add_import(energy_export)
        self.add_pole(Epole(p=energy_export, direction='out',
                            energy_type=self.energy_type))
