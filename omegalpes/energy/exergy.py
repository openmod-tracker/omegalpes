#! usr/bin/env python3
#  -*- coding: utf-8 -*-

"""
** This module defines the basic exergy unit of OMEGALPES. This unit identifies
the type of energy entering or exiting an energy unit and calculates its exergy
content accordingly. **

Strictly, the exergy_unit is not a real, physical unit of any case study. It is
rather a virtual unit attached to some energy unit. Consequently, exergy_unit
should not be instantiated as a stand-alone unit, but rather initialised within
some energy unit, be it production, consumption, conversion or storage unit.

The 'complex' exergetic units (exergy_production_unit, exergy_consumption_unit,
exergy_conversion_unit and exergy_storage_unit) inherit from exergy_unit the
same way their energetic counterparts inherit from energy_unit. These 'complex'
exergetic units then calculate total exergy destruction and exergetic
efficiency of the energetic unit.

..

    Copyright 2018 G2Elab / MAGE

    Licensed under the Apache License, Version 2.0 (the "License");
    you may not use this file except in compliance with the License.
    You may obtain a copy of the License at

         http://www.apache.org/licenses/LICENSE-2.0

    Unless required by applicable law or agreed to in writing, software
    distributed under the License is distributed on an "AS IS" BASIS,
    WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
    See the License for the specific language governing permissions and
    limitations under the License.
"""

from omegalpes.energy.energy_types import *
from omegalpes.energy.units.conversion_units import *
from omegalpes.energy.units.production_units import *
from omegalpes.energy.units.storage_units import StorageUnit
from omegalpes.general.optimisation.core import OptObject
from omegalpes.general.optimisation.elements import Quantity, \
    DynamicConstraint, \
    Constraint

__docformat__ = "restructuredtext en"


class ElectricalExergy(OptObject):

    def __init__(self, energy_unit: EnergyUnit or list):
        OptObject.__init__(self, name='elect_exergy',
                           description="Exergy of an electrical flow",
                           verbose=True)

        if isinstance(energy_unit, list):
            for energy_unit in energy_unit:
                # TODO: Verify that all units within the list are EnergyUnits
                self._create_elec_exergy(energy_unit)
        else:
            if isinstance(energy_unit, EnergyUnit):
                self._create_elec_exergy(energy_unit)
            else:
                raise TypeError(
                    "You tried to evaluate electrical exergy on an "
                    "object that is not an EnergyUnit. Please "
                    "re-check your ElectricalExergy instantiations.")

    def _create_elec_exergy(self, energy_unit):

        if hasattr(energy_unit, 'exergy'):
            raise AttributeError(
                'You have already defined exergy for the unit '
                '{}'.format(energy_unit.name))
        else:
            _check_energy_type(energy_unit, elec)

            energy_unit.exergy = Quantity(name='exergy',
                                          description='Exergy content of the energy'
                                                      ' flow interacting with this unit',
                                          vlen=energy_unit.time.LEN, unit='kW',
                                          parent=energy_unit)

            if isinstance(energy_unit, StorageUnit):
                "In storage units, exergy is understood as the contained exergy."
                energy_unit.calc_exergy = DynamicConstraint(
                    name='calc_exergy',
                    exp_t='{0}_exergy[t] == {0}_e[t]*time.DT'
                        .format(energy_unit.name),
                    t_range='for t in time.I',
                    parent=self)
            else:
                energy_unit.calc_exergy = DynamicConstraint(
                    name='calc_exergy',
                    exp_t='{0}_exergy[t] == {0}_p[t]*time.DT'.
                        format(energy_unit.name),
                    t_range='for t in time.I',
                    parent=self)


class ThermalExergy(OptObject):

    def __init__(self, energy_unit: EnergyUnit or list,
                 temp_heat: int or float or list,
                 temp_ref=20):
        # TODO: Verify that the user gives temperature in degrees Celsius.
        # TODO: Perhaps force the user to enter a temp_ref instead of setting
        #  a default value
        OptObject.__init__(self, name='thermal_exergy',
                           description="Exergy of a thermal flow",
                           verbose=True)

        if isinstance(energy_unit, list):
            if isinstance(energy_unit, EnergyUnit):
                for energy_unit in energy_unit:
                    # TODO: Verify all objects within the list are EnergyUnit
                    self._create_th_exergy(energy_unit, temp_ref, temp_heat)
            else:
                raise TypeError("Exergy analysis can only be performed on "
                                "units of the type EnergyUnit.")

        else:
            if isinstance(energy_unit, EnergyUnit):
                # TODO: Verify that the object is an EnergyUnit
                self._create_th_exergy(energy_unit, temp_ref, temp_heat)
            else:
                raise TypeError("Exergy analysis can only be performed on "
                                "units of the type EnergyUnit.")

    def _create_th_exergy(self, energy_unit, temp_ref, temp_heat=None):

        if hasattr(energy_unit, 'exergy'):
            raise AttributeError(
                'You have already defined exergy for the unit '
                '{}'.format(energy_unit.name))
        else:
            _check_energy_type(energy_unit, thermal)

            energy_unit.exergy = Quantity(name='exergy',
                                          description='Exergy content of the energy'
                                                      ' flow interacting with this unit',
                                          vlen=energy_unit.time.LEN, unit='kW',
                                          parent=energy_unit)

            """ Calculate thermal exergy """

            if temp_heat is None:
                raise ValueError('In exergy calculations for the unit '
                                 'named {0}, a temperature value '
                                 '(temp_heat) is required.'
                                 .format(energy_unit.name))

            if energy_unit.energy_type is not 'Thermal':
                raise TypeError('Thermal exergy can only be evaluated for '
                                'thermal units. Your unit named {0} is a'
                                '{1} unit.'.format(energy_unit.name,
                                                   energy_unit.energy_type))
            else:
                if isinstance(energy_unit, StorageUnit):
                    "In storage units, the contained exergy is calculated."
                    energy_unit.calc_exergy = DynamicConstraint(
                        name='calc_exergy',
                        exp_t='{0}_exergy[t] == {0}_e[t] * '
                              '(1 -({1}+273.15)/({2}+273.15))*time.DT'
                            .format(energy_unit.name, temp_ref, temp_heat),
                        t_range='for t in time.I',
                        parent=self)

                else:
                    if isinstance(temp_heat, (int, float)):
                        energy_unit.temp_heat = Quantity(name='t_heat',
                                                         description='Temperature of '
                                                                     'the heat flow',
                                                         lb=0, value=temp_heat,
                                                         vlen=1, parent=self)
                        energy_unit.calc_exergy = DynamicConstraint(
                            name='calc_exergy',
                            exp_t='{0}_exergy[t] == {0}_p[t] * '
                                  '(1 -({1}+273.15)/({2}+273.15))*time.DT'
                                .format(energy_unit.name, temp_ref,
                                        energy_unit.temp_heat.value),
                            t_range='for t in time.I',
                            parent=self)
                    elif isinstance(temp_heat, list):
                        if len(temp_heat) != energy_unit.time.LEN:
                            raise IndexError('In the unit named {0}, the '
                                             'temperature vector should be'
                                             ' the same size of the time '
                                             'vector.'.format(
                                energy_unit.name))
                        else:
                            energy_unit.temp_heat = Quantity(name='t_heat',
                                                             description='Temperature '
                                                                         'of heat flow',
                                                             lb=0,
                                                             value=temp_heat,
                                                             vlen=energy_unit.time.LEN,
                                                             # unit=temp_unit,
                                                             parent=self)
                            energy_unit.calc_exergy = DynamicConstraint(
                                name='calc_exergy',
                                exp_t='{0}_exergy[t] == {0}_p[t] * '
                                      '(1 -({1}+273.15)/({0}_t_heat[t]+273.15))'
                                      '*time.DT'.format(energy_unit.name,
                                                        temp_ref),
                                t_range='for t in time.I',
                                parent=self)
                    else:
                        raise TypeError('In the unit named {0}, temperature '
                                        'should be an int, a float or a list.'
                                        .format(energy_unit.name))


def _check_energy_type(energy_unit, energy_type):
    if not energy_unit.energy_type:
        raise TypeError('Exergy can only be calculated for simple units, '
                        'and not for units made up of other units, such as'
                        ' your unit named {0}. Try calculating exergy in '
                        'the subunits of your unit named {0}'.
                        format(energy_unit.name))

    else:
        if energy_unit.energy_type is not energy_type:
            raise TypeError('Electrical exergy can only be evaluated for '
                            'electrical units. Your unit named {0} is a'
                            '{1} unit.'.format(energy_unit.name,
                                               energy_unit.energy_type))


class ExergyDestruction(OptObject):
    def __init__(self, energy_unit=None, exergy_eff=1, temp_ref=20,
                 temp_heat=None):
        # TODO: Allow calculations with a list of units
        OptObject.__init__(self, name='elec_exergy',
                           description="Exergy of an electrical flow",
                           verbose=True)

        if hasattr(energy_unit, 'exergy_dest'):
            raise AttributeError(
                'You have already calculated exergy destruction for the unit '
                '{}'.format(energy_unit.name))

        energy_unit.exergy_dest = Quantity(name='exergy_dest',
                                           description='Exergy destruction',
                                           vlen=energy_unit.time.LEN,
                                           unit='kW', parent=self)
        energy_unit.exd_tot = Quantity(name='exd_tot', unit='kWh', parent=self,
                                       description='total exergy destruction',
                                       vlen=1)
        energy_unit.calc_exd_tot = Constraint(name='calc_exd_tot', parent=self,
                                              exp='{0}_exd_tot == time.DT * '
                                                  'lpSum({0}_exergy_dest[t]'
                                                  ' for t in time.I)'
                                              .format(energy_unit.name))
        """ Calculate exergy destruction within this unit """

        if isinstance(energy_unit, StorageUnit):
            energy_unit.calc_exergy_dest = DynamicConstraint(
                name='calc_exergy_dest',
                exp_t='{0}_exergy_dest[t] == {0}_e[t] * {1} * '
                      '(1 -({2}+273.15)/({3}+273.15))*time.DT'
                    .format(energy_unit.name, energy_unit.self_disch_t,
                            temp_ref, temp_heat),
                t_range='for t in time.I',
                parent=self)

        elif isinstance(energy_unit, (ElectricalToThermalConversionUnit,
                                      HeatPump)):
            exd_conv_unit = energy_unit.name + '_exergy_dest[t] == '
            exergy_balance = ''
            for cons in energy_unit.cons_units:
                if hasattr(cons, 'exergy'):
                    exergy_balance += ' + ' + cons.name + '_exergy[t]'
                else:
                    raise AttributeError(
                        "You need to calculate exergy of subunit "
                        "{0} before calculating exergy destruction of"
                        " the unit named {1}.".format(cons.name,
                                                      energy_unit.name))
            for prod in energy_unit.prod_units:
                if hasattr(prod, 'exergy'):
                    exergy_balance += ' - ' + prod.name + '_exergy[t]'
                else:
                    raise AttributeError(
                        "You need to calculate exergy of subunit "
                        "{0} before calculating exergy destruction of"
                        " the unit named {1}.".format(prod.name,
                                                      energy_unit.name))
            if exergy_balance[0] == ' + ':
                exergy_balance = exergy_balance[1:]
            exd_conv_unit += exergy_balance
            energy_unit.calc_exergy_dest = DynamicConstraint(
                name='calc_exergy_dest',
                exp_t=exd_conv_unit,
                t_range='for t in time.I', parent=self)

        elif isinstance(energy_unit, (ConsumptionUnit,
                                      FixedConsumptionUnit,
                                      VariableConsumptionUnit)):
            if exergy_eff is None:
                raise ValueError("You should specify an exergy efficiency for "
                                 "unit named {0}.".format(energy_unit.name))

            elif isinstance(exergy_eff, (int, float)):
                energy_unit.calc_exergy_dest = DynamicConstraint(
                    name='calc_exergy_dest',
                    exp_t='{0}_exergy_dest[t] == '
                          '{0}_exergy[t] * (1 -{1})'
                        .format(energy_unit.name, exergy_eff),
                    t_range='for t in time.I', parent=self)

            elif isinstance(exergy_eff, list):
                if len(exergy_eff) != energy_unit.time.LEN:
                    raise IndexError('The vector containing exergy '
                                     'efficiency values of the unit named'
                                     ' {0} should be the same length of '
                                     'the time vector.')
                else:
                    energy_unit.calc_exergy_dest = DynamicConstraint(
                        name='calc_exergy_dest',
                        exp_t='{0}_exergy_dest[t] == '
                              '{0}_exergy[t] * (1 -{1}[t])'
                            .format(energy_unit.name, exergy_eff),
                        t_range='for t in time.I', parent=self)

            else:
                raise ValueError('Exergy efficiency of the unit named {0} '
                                 'is a {1} but it should be an int, a float'
                                 ' or a list.'.format(energy_unit.name,
                                                      type(exergy_eff)))

        elif isinstance(energy_unit, (ProductionUnit,
                                      FixedProductionUnit,
                                      VariableProductionUnit)):
            if exergy_eff is None:
                raise ValueError("You should specify an exergy efficiency for "
                                 "unit named {0}.".format(energy_unit.name))

            elif isinstance(exergy_eff, (int, float)):
                if exergy_eff == 0:
                    raise ValueError("Exergy efficiency of the unit "
                                     "named {0} has to be greater than 0.".format(
                        energy_unit.name))
                else:
                    energy_unit.calc_exergy_dest = DynamicConstraint(
                        name='calc_exergy_dest',
                        exp_t='{0}_exergy_dest[t] == '
                              '{0}_exergy[t] * (1/{1}-1)'
                            .format(energy_unit.name, exergy_eff),
                        t_range='for t in time.I', parent=self)

            elif isinstance(exergy_eff, list):
                if len(exergy_eff) != energy_unit.time.LEN:
                    raise IndexError('The vector containing exergy '
                                     'efficiency values of the unit named'
                                     ' {0} should be the same length of '
                                     'the time vector.')
                else:
                    for exergy_eff in exergy_eff:
                        if exergy_eff == 0:
                            raise ValueError("Exergy efficiency of the unit "
                                             "named {0} has to be greater than 0"
                                             "at each time step.".format(
                                energy_unit.name))

                    energy_unit.calc_exergy_dest = DynamicConstraint(
                        name='calc_exergy_dest',
                        exp_t='{0}_exergy_dest[t] == '
                              '{0}_exergy[t] * (1/{1}[t]-1)'
                            .format(energy_unit.name, exergy_eff),
                        t_range='for t in time.I', parent=self)
            else:
                raise TypeError('Exergy efficiency of the unit named {0} '
                                'is a {1} but it should be an int, a float'
                                ' or a list.'.format(energy_unit.name,
                                                     type(exergy_eff)))

        else:
            raise TypeError('Sorry, the type of the unit named {0}'
                            ' was not recognized for exergy '
                            'analysis.'.format(energy_unit.name))
