# -*- coding: utf-8 -*-

"""
Models for energy transmission between production, consumption, conversion and storage.
    - For simple network modeling, energy nodes could apply, with simple losses.
    - For more advanced and detailed modeling, energy networks will be applied.
"""

from pulp import LpBinary

from .units.consumption_units import ConsumptionUnit
from .units.conversion_units import ConversionUnit
from .units.energy_units import EnergyUnit
from .units.production_units import ProductionUnit
from .units.storage_units import StorageUnit
from ..energy.io.poles import Epole
from ..general.optim_elements import Quantity, Constraint, DynamicConstraint
from ..general.units import Unit


class EnergyNode(Unit):
    """ This class represents a energy EnergyNode """

    # TODO : Check the function and update

    def __init__(self, time, name, energy_type=None):
        Unit.__init__(self, name=name, description='Energy Node')
        self.time = time
        self._energy_type = energy_type
        self._losses = 0
        self.flux = []
        self._production_flux = []
        self._imports = []
        self._exports = []
        self._model = []
        self.CO2_emission = []
        self._connected_units = []
        self._poles_list = []
        self._connected_nodes = []

    def _add_model(self, model):
        """Adding a model into the parameters"""
        self._model = model

    def add_losses(self, losses):
        """Adding energy losses to the EnergyNode
        :param losses: value of energy losses into the energy node
        """
        self._losses = Quantity(name='losses', opt=False, value=[losses] * self.time.LEN, parent=self)
        self._poles.list.append(Epole(p=self._losses, sens='in', energy_type=self._energy_type))

    def connect_units(self, *units):
        """Connecting all units to the energy node
        :param units: list of units connected to the energy node
        """

        # self._connected_units + units

        for unit in units:
            self._connected_units.append(unit)
            if isinstance(unit, EnergyUnit):
                if unit.energy_type is None:
                    unit.energy_type = self._energy_type
                # if unit not in self._model.units.values():  # If unit not already in the model
                #     self._model.addUnit(unit.time, unit)    # Adding units to the model

                # Connection to the node
                if unit.energy_type == self._energy_type:
                    self._poles_list.append(unit.poles[1])
                    if isinstance(unit, StorageUnit):
                        self.flux.append(unit.p)
                    elif isinstance(unit, ProductionUnit):
                        self.flux.append(unit.p_out)
                        self._production_flux.append(unit.p_out)
                    elif isinstance(unit, ConsumptionUnit):
                        self.flux.append(unit.p_in)
                elif isinstance(unit, ConversionUnit):
                    if self._energy_type == unit.energy_type[0]:
                        self._poles_list.append(unit.poles[1])
                        self.flux.append(unit.p_out)
                        self._production_flux.append(unit.p_out)
                    elif self._energy_type == unit.energy_type[1]:
                        self._poles_list.append(unit.poles[2])
                        self.flux.append(unit.p_in)
            else:
                raise TypeError("The unit {0} to connect to an EnergyNode should be an EnergyUnit and is {1}"
                                .format(unit.name, type(unit)))

    def export_to_node(self, node, export_min=None, export_max=None):
        if node._energy_type == self._energy_type:
            energy_export = Quantity(name='energy_export_to_{0}'.format(node.name), opt=True, lb=0,
                                     ub=export_max, vlen=self.time.LEN, parent=self)
            is_exporting = Quantity(name='is_exporting_to_{0}'.format(node.name),
                                    description='The node is exporting :1 or not :0',
                                    vtype=LpBinary, vlen=self.time.LEN, parent=self)

            setattr(self, 'energy_export_to_{0}'.format(node.name), energy_export)
            setattr(self, 'is_exporting_to_{0}'.format(node.name), is_exporting)

            if isinstance(export_min, (int, float)) or export_min is None:
                if export_min is None:
                    export_min = 1e-12
                set_export_min = DynamicConstraint(exp_t='{0}_is_exporting_to_{1}[t] * {2} <= '
                                                         '{0}_energy_export_to_{1}[t]'
                                                   .format(self.name, node.name, export_min),
                                                   name='set_export_min')
                setattr(self, 'set_export_min', set_export_min)

            if isinstance(export_max, (int, float)) or export_max is None:
                if export_max is None:
                    export_max = 1e+12
                set_export_max = DynamicConstraint(exp_t='{0}_is_exporting_to_{1}[t] * {2} >= '
                                                         '{0}_energy_export_to_{1}[t]'
                                                   .format(self.name, node.name, export_max),
                                                   name='set_export_max')
                setattr(self, 'set_export_max', set_export_max)

            self._exports.append(energy_export)

            node._import_from_node(self, energy_export)

            # Save that the nodes are connected between them
            self._connected_nodes.append(node)
            node._connected_nodes.append(self)

            self._poles_list.append(Epole(p=energy_export, sens='in', energy_type=node._energy_type))

    def _import_from_node(self, node, energy_export):
        # time = node.time

        # Create energy import
        q_name = 'energy_import_from_{0}'.format(node.name)
        energy_import = Quantity(name=q_name, opt=True, lb=0, vlen=self.time.LEN, parent=self)
        setattr(self, q_name, energy_import)

        # Set the energy import equal to the energy export from the source node
        c_name = 'import_export_{0}_{1}'.format(node.name, self.name)
        import_export = DynamicConstraint(exp_t='{0}_energy_export_to_{1}[t] == {1}_energy_import_from_{0}[t]'
                                          .format(node.name, self.name), t_range='for t in time.I', name=c_name)
        setattr(self, c_name, import_export)

        self._imports.append(energy_import)
        # self._imports.append(energy_export)

        # self._poles.list.append(Epole(p=energy_import, sens='out', energy_type=node._energy_type))
        self._poles_list.append(Epole(p=energy_export, sens='out', energy_type=self._energy_type))

    def calc_energy_flux(self, model):
        # self._model.addVar(self)
        model.addFluxConnection(time=self.time, name='{0}_flows'.format(self.name), excess=False, *self._poles.list)

    def connect_to_node(self, node):
        """ Connect an EnergyNode to an other EnergyNode
        with bilateral flux"""
        self.export_excess_to_node(node)
        node.export_excess_to_node(self)

    def add_operation_priorities(self, *units):
        for unit in units:
            if not isinstance(unit, EnergyUnit):
                raise TypeError("The unit should be EnergyUnit.")

        for i in range(len(units) - 1):
            name = 'operating_priority_{0}'.format(i)
            operating_priority = Constraint(name=name, exp='{0}_u[t] >= {1}_u[t] for t in time.I'.
                                            format(units[i].name, units[i + 1].name))
            setattr(self, name, operating_priority)

