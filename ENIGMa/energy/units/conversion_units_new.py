# -*- coding: utf-8 -*-

from pulp import *

from ...general.units import Unit
from ...general.optim_elements import Quantity, Constraint, DynamicConstraint, Objective
from ...energy.units.consumption_units import ConsumptionUnit
from ...energy.units.production_units import ProductionUnit


class ConversionUnit(Unit):
    def __init__(self, time, name, prod_units=[], cons_units=[], owner=None):
        Unit.__init__(self, name=name, description='Conversion unit')

        self.time = time
        self.owner = owner  # Owner of the conversion unit
        self.prod_units = []    # Initialize an empty list for the production units
        self.cons_units = []    # Initialize an empty list for the consumption units
        self.poles = {}  # Initialize an empty dictionary for the poles

        # A conversion unit is created with at least a production unit and a consumption unit
        if not prod_units:
            raise IndexError('You have to fill at least a production unit.')
        else:
            for prod_unit in prod_units:
                # prod_units should only contain ProductionUnit
                if not isinstance(prod_unit, ProductionUnit):
                    raise TypeError('The elements in prod_units have to be the type "ProductionUnit".')
                else:
                    self._add_production_unit(prod_unit)

        if not cons_units:
            raise IndexError('You have to fill at least a consumption unit.')
        else:
            for cons_unit in cons_units:
                # cons_units should only contain ConsumptionUnit
                if not isinstance(cons_unit, ConsumptionUnit):
                    raise TypeError('The elements in cons_units have to be the type "ConsumptionUnit".')
                else:
                    self._add_consumption_unit(cons_unit)

    def _add_production_unit(self, prod_unit):
        if prod_unit not in self.prod_units:
            self._quantitiesList += prod_unit.getQuantitiesList()
            self._constraintsList += prod_unit.getConstraintsList()
            self._objectivesList += prod_unit.getObjectivesList()

            poles_nb = len(self.poles)
            self.poles[poles_nb + 1] = prod_unit.poles[1]
            self.prod_units.append(prod_unit)

    def _add_consumption_unit(self, cons_unit):
        if cons_unit not in self.cons_units:
            self._quantitiesList += cons_unit.getQuantitiesList()
            self._constraintsList += cons_unit.getConstraintsList()
            self._objectivesList += cons_unit.getObjectivesList()

            poles_nb = len(self.poles)
            self.poles[poles_nb + 1] = cons_unit.poles[1]
            self.cons_units.append(cons_unit)


class ElectricalToHeatConversionUnit(ConsumptionUnit):
    def __init__(self, time, name, pmin_in_elec, pmax_in_elec, p_in_elec, pmin_in_heat, pmax_in_heat, p_in_heat,
                 pmin_out, pmax_out, p_out, elec_to_heat_ratio=1, owner=None):

        heat_production_unit = ProductionUnit(time, name + '_heat_prod', p_out, 'Heat',
                                              pmin_out, pmax_out, owner=owner)
        heat_consumption_unit = ConsumptionUnit(time, name + '_heat_cons', pmin_in_heat, pmax_in_heat, p_in_heat,
                                                'Heat', owner=owner)
        elec_consumption_unit = ConsumptionUnit(time, name + '_elec_cons', pmin_in_elec, pmax_in_elec, p_in_elec,
                                                'Electrical', owner=owner)

        ConversionUnit.__init__(self, time, name, prod_units=[heat_production_unit],
                                cons_units=[heat_consumption_unit, elec_consumption_unit], owner=owner)

        self.power_flow = DynamicConstraint(exp_t='{0}_p_out[t] == {1}_p_in[t] + {2}_p_in[t]'
                                            .format(heat_production_unit.name, heat_consumption_unit.name,
                                                    elec_consumption_unit.name), t_range='for t in time.I',
                                            name='power_flow', parent=self)
        if isinstance(elec_to_heat_ratio, int) or isinstance(elec_to_heat_ratio, float):
            self.conversion = DynamicConstraint(exp_t='{0}_p_out[t] == {1} * {2}_p_in[t]'.format(heat_production_unit,
                                                                                             elec_to_heat_ratio,
                                                                                             elec_consumption_unit),
                                            t_range='for t in time.I', name='conversion', parent=self)
        elif len(elec_to_heat_ratio) == self.time_length:
            self.conversion = DynamicConstraint(exp_t='{0}_p_out[t] == {1}[t] * {2}_p_in[t]'.format(heat_production_unit,
                                                                                             elec_to_heat_ratio,
                                                                                             elec_consumption_unit),
                                                 t_range='for t in time.I', name='conversion', parent=self)
        else:
            raise IndexError("Electricity to heat ratio should be a mean value or a vector for each time period !")

class HeatPump(ElectricalToHeatConversionUnit):
    def __init__(self, time, name, pmin_in_elec, pmax_in_elec, p_in_elec, pmin_in_heat, pmax_in_heat, p_in_heat,
                 pmin_out, pmax_out, p_out, COP=3., owner=None):
        ElectricalToHeatConversionUnit.__init__(self, time, name, pmin_in_elec, pmax_in_elec, p_in_elec, pmin_in_heat, pmax_in_heat, p_in_heat,
                 pmin_out, pmax_out, p_out, elec_to_heat_ratio=COP, owner=owner)
        # Energy conversion between consumption and production
        self.COP = Quantity(name='COP', opt=False, value=COP, parent=self)
        #TODO : intégrer un terme de pertes?
        # self.losses = Quantity(name='losses', opt=True, value=None, parent=self)
        #p_out : puissance de la chaleur de sortie, p_in_e : puissance élec entrante, p_in_h: puissance chaleur entrante

        # # Definition of the conversion balance between the electricity and heat inputs, the heat output and the losses
        # self.conversion_balance = DynamicConstraint(name='conversion_balance', exp_t='{0}_p_out[t] == {0}_p_in_e[t]+'
        #                                                                              '{0}_p_in_h[t]-{0}_losses[t]'
        #                                             .format(self.name), t_range='for t in time.I')