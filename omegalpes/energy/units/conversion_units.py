#! usr/bin/env python3
#  -*- coding: utf-8 -*-

"""
** This module defines the conversion units, with at least a production unit
and a consumption unit and using one or
several energy types**

 The conversion_units module defines various classes of conversion units,
 from generic to specific ones. It includes :
    - ConversionUnit : simple conversion unit. It inherits from Unit.
    - ElectricalToHeatConversionUnit : Electrical to heat Conversion unit with
 an electricity consumption and a heat
 production and consumption. It inherits from ConversionUnit
    - HeatPump : Simple Heat Pump with a theoretical coefficient of performance
 COP. It inherits from ElectricalToHeatConversionUnit, and its COP is the
 electrical to heat ratio.

 """

from .consumption_units import ConsumptionUnit
from .production_units import ProductionUnit
from ...general.optimisation.elements import Quantity, DynamicConstraint
from ...general.optimisation.units import Unit


class ConversionUnit(Unit):
    """
    **Description**
        Simple Conversion unit

    **Attributes**

        * prod_units : list for the production units
        * cons_units : list for the consumption units
        * owner : stakeholder how owns the consumption unit
    """

    def __init__(self, time, name, prod_units=None, cons_units=None,
                 owner=None):
        Unit.__init__(self, name=name, description='Conversion unit')

        self.time = time
        self.owner = owner  # Owner of the conversion unit
        self.prod_units = []  # Initialize an empty list for the
        # production units
        self.cons_units = []  # Initialize an empty list for the consumption
        # units
        self.poles = {}  # Initialize an empty dictionary for the poles

        # A conversion unit is created with at least a production unit and a
        # consumption unit
        if not prod_units:
            raise IndexError('You have to fill at least a production unit.')
        elif not isinstance(prod_units, list):
            raise TypeError('prod_units should be a list.')
        else:
            for prod_unit in prod_units:
                # prod_units should only contain ProductionUnit
                if not isinstance(prod_unit, ProductionUnit):
                    raise TypeError(
                        'The elements in prod_units have to be the type '
                        '"ProductionUnit".')
                else:
                    self._add_production_unit(prod_unit)

        if not cons_units:
            raise IndexError('You have to fill at least a consumption unit.')
        elif not isinstance(cons_units, list):
            raise TypeError('cons_units should be a list.')
        else:
            for cons_unit in cons_units:
                # cons_units should only contain ConsumptionUnit
                if not isinstance(cons_unit, ConsumptionUnit):
                    raise TypeError(
                        'The elements in cons_units have to be the type '
                        '"ConsumptionUnit".')
                else:
                    self._add_consumption_unit(cons_unit)

    def _add_production_unit(self, prod_unit):
        """

        :param prod_unit:
        """
        if prod_unit not in self.prod_units:
            poles_nb = len(self.poles)
            self.poles[poles_nb + 1] = prod_unit.poles[1]
            self.prod_units.append(prod_unit)
            prod_unit.parent = self

    def _add_consumption_unit(self, cons_unit):
        """

        :param cons_unit:
        """
        if cons_unit not in self.cons_units:
            poles_nb = len(self.poles)
            self.poles[poles_nb + 1] = cons_unit.poles[1]
            self.cons_units.append(cons_unit)
            cons_unit.parent = self


class ElectricalToHeatConversionUnit(ConversionUnit):
    """
    **Description**
        Electrical to heat Conversion unit with an electricity consumption
        and a heat production

    **Attributes**

        * pmin_in_elec : minimal incoming electrical power
        * pmax_in_elec : maximal incoming electrical power
        * p_in_elec : power input for the electrical consumption unit
        * pmin_out_heat : minimal power output (heat)
        * pmax_out_heat : maximal power output (heat
        * p_out_heat : power output
        * elec_to_heat ratio : electricity to heat ratio <=1
        * losses : losses as a percentage of p_out_heat
    """

    def __init__(self, time, name, pmin_in_elec=1e-5, pmax_in_elec=1e+5,
                 p_in_elec=None, pmin_out_heat=1e-5, pmax_out_heat=1e+5,
                 p_out_heat=None, elec_to_heat_ratio=1, losses=0, owner=None):

        self.heat_production_unit = ProductionUnit(time, name + '_heat_prod',
                                                   p=p_out_heat,
                                                   energy_type='Heat',
                                                   p_min=pmin_out_heat,
                                                   p_max=pmax_out_heat,
                                                   owner=owner)

        self.elec_consumption_unit = ConsumptionUnit(time, name + '_elec_cons',
                                                     p_min=pmin_in_elec,
                                                     p_max=pmax_in_elec,
                                                     p=p_in_elec,
                                                     energy_type='Electrical',
                                                     owner=owner)

        ConversionUnit.__init__(self, time, name,
                                prod_units=[self.heat_production_unit],
                                cons_units=[self.elec_consumption_unit],
                                owner=owner)

        if isinstance(elec_to_heat_ratio, (int, float)):
            if elec_to_heat_ratio <= 1:
                self.conversion = DynamicConstraint(
                    exp_t='{0}_p[t] == {1} * {2}_p[t]'.format(
                        self.heat_production_unit.name,
                        elec_to_heat_ratio,
                        self.elec_consumption_unit.name),
                    t_range='for t in time.I', name='conversion', parent=self)
            else:
                raise ValueError('The elec_to_heat_ratio should be lower '
                                 'than 1 (heat_production<elec_consumption)')

        elif isinstance(elec_to_heat_ratio, list):
            if len(elec_to_heat_ratio) == self.time.LEN:
                if all(e <= 1 for e in elec_to_heat_ratio):
                    self.conversion = DynamicConstraint(
                        exp_t='{0}_p[t] == {1}[t] * {2}_p[t]'.format(
                            self.heat_production_unit.name,
                            elec_to_heat_ratio,
                            self.elec_consumption_unit.name),
                        t_range='for t in time.I', name='conversion',
                        parent=self)
                else:
                    raise ValueError('The elec_to_heat_ratio values should be '
                                     'lower than 1 (heat_production<elec_'
                                     'consumption)')
            else:
                raise IndexError('The length of the elec_to_heat_ratio '
                                 'vector should be of the same length as the '
                                 'TimeUnit of the studied period')

        elif isinstance(elec_to_heat_ratio, dict):
            if len(elec_to_heat_ratio) == self.time.LEN:
                if all(e <= 1 for e in elec_to_heat_ratio.values()):
                    self.conversion = DynamicConstraint(
                        exp_t='{0}_p[t] == {1}[t] * {2}_p[t]'.format(
                            self.heat_production_unit.name,
                            elec_to_heat_ratio,
                            self.elec_consumption_unit.name),
                        t_range='for t in time.I', name='conversion',
                        parent=self)
                else:
                    raise ValueError('The elec_to_heat_ratio values should be '
                                     'lower than 1 (heat_production<elec_'
                                     'consumption)')
            else:
                raise IndexError('The length of the elec_to_heat_ratio '
                                 'dictionary should be of the same length as '
                                 'the TimeUnit of the studied period')
        else:
            raise TypeError(
                "Electricity to heat ratio should be a mean value or a "
                "vector (list or dict) for each time period !")


class HeatPump(ConversionUnit):
    """
    **Description**
        Electrical to heat Conversion unit with an electricity consumption
        and a heat production and consumption

    **Attributes**

        * pmin_in_elec : minimal incoming electrical power
        * pmax_in_elec : maximal incoming electrical power
        * p_in_elec : power input for the electrical consumption unit
        * pmin_in_heat : minimal incoming thermal power
        * pmax_in_heat : maximal incoming thermal power
        * p_in_heat : power input for the heat consumption unit
        * pmin_out_heat : minimal power output (heat)
        * pmax_out_heat : maximal power output (heat
        * p_out_heat : power output
        * COP : Coefficient Of Performance of the Heat Pump (electricity to
        heat ratio >1)
        * losses : losses as a percentage of Pheat produced (p_out)
    """

    def __init__(self, time, name, pmin_in_elec=1e-5, pmax_in_elec=1e+5,
                 p_in_elec=None, pmin_in_heat=1e-5, pmax_in_heat=1e+5,
                 p_in_heat=None, pmin_out_heat=1e-5, pmax_out_heat=1e+5,
                 p_out_heat=None, cop=3, losses=0, owner=None):

        self.heat_production_unit = ProductionUnit(time, name + '_heat_prod',
                                                   p=p_out_heat,
                                                   energy_type='Heat',
                                                   p_min=pmin_out_heat,
                                                   p_max=pmax_out_heat,
                                                   owner=owner)
        self.heat_consumption_unit = ConsumptionUnit(time, name + '_heat_cons',
                                                     p_min=pmin_in_heat,
                                                     p_max=pmax_in_heat,
                                                     p=p_in_heat,
                                                     energy_type='Heat',
                                                     owner=owner)
        self.elec_consumption_unit = ConsumptionUnit(time, name + '_elec_cons',
                                                     p_min=pmin_in_elec,
                                                     p_max=pmax_in_elec,
                                                     p=p_in_elec,
                                                     energy_type='Electrical',
                                                     owner=owner)

        self.COP = Quantity(name='COP', opt=False, value=cop, parent=self)

        ConversionUnit.__init__(self, time, name,
                                prod_units=[self.heat_production_unit],
                                cons_units=[self.heat_consumption_unit,
                                            self.elec_consumption_unit],
                                owner=owner)

        if isinstance(self.COP.value, (int, float)):
            if self.COP.value >= 1:
                self.conversion = DynamicConstraint(
                    exp_t='{0}_p[t] == {1} * {2}_p[t]'.format(
                        self.heat_production_unit.name,
                        self.COP.value,
                        self.elec_consumption_unit.name),
                    t_range='for t in time.I', name='conversion', parent=self)

                self.power_flow = DynamicConstraint(
                    exp_t='{0}_p[t]*(1+{1}) == {2}_p[t] + {3}_p[t]'
                        .format(self.heat_production_unit.name, losses,
                                self.heat_consumption_unit.name,
                                self.elec_consumption_unit.name),
                    t_range='for t in time.I',
                    name='power_flow', parent=self)
            else:
                raise ValueError("The COP value should be greater than 1")

        elif isinstance(self.COP.value, list):
            if len(self.COP.value) == self.time.LEN:
                if all(c >= 1 for c in self.COP.value):
                    self.conversion = DynamicConstraint(
                        exp_t='{0}_p[t] == {1}[t] * {2}_p[t]'.format(
                            self.heat_production_unit.name,
                            self.COP.value,
                            self.elec_consumption_unit.name),
                        t_range='for t in time.I', name='conversion',
                        parent=self)
                    self.power_flow = DynamicConstraint(
                        exp_t='{0}_p[t]*(1+{1}) == {2}_p[t] + {3}_p[t]'
                               .format(self.heat_production_unit.name, losses,
                                    self.heat_consumption_unit.name,
                                    self.elec_consumption_unit.name),
                        t_range='for t in time.I',
                        name='power_flow', parent=self)
                else:
                    raise ValueError("The COP values should be greater than 1")
            else:
                raise IndexError("The COP should have the same length as the "
                                 "studied time period")

        elif isinstance(self.COP.value, dict):
            if len(self.COP.value) == self.time.LEN:
                if all(c >= 1 for c in self.COP.value.values()):
                    self.conversion = DynamicConstraint(
                        exp_t='{0}_p[t] == {1}[t] * {2}_p[t]'.format(
                            self.heat_production_unit.name,
                            self.COP.value,
                            self.elec_consumption_unit.name),
                        t_range='for t in time.I', name='conversion',
                        parent=self)
                    self.power_flow = DynamicConstraint(
                        exp_t='{0}_p[t]*(1+{1}) == {2}_p[t] + {3}_p[t]'
                               .format(self.heat_production_unit.name, losses,
                                    self.heat_consumption_unit.name,
                                    self.elec_consumption_unit.name),
                        t_range='for t in time.I',
                        name='power_flow', parent=self)
                else:
                    raise ValueError("The COP values should be greater than 1")
            else:
                raise IndexError("The COP should have the same length as the "
                                 "studied time period")
        else:
            raise TypeError(
                "The assigned cop should be a mean value or a vector "
                "(dict or list) over the studied time period !")
