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

from omegalpes.energy.units.conversion_units import *
from omegalpes.energy.units.consumption_units import *
from omegalpes.energy.units.production_units import *
from omegalpes.general.optimisation.elements import Quantity, DynamicConstraint, \
    Objective, Constraint
from omegalpes.general.optimisation.core import OptObject
from omegalpes.energy.units.storage_units import StorageUnit

__docformat__ = "restructuredtext en"


class Exergy(OptObject):

    def __init__(self, time, energy_unit=None, exergy_eff=1, temp_ref=20,
                 temp_heat=None):
        OptObject.__init__(self, name='exergy', description="Exergy of the "
                           "flow", verbose=True)
        self.time = energy_unit.time
        self.exergy_eff = exergy_eff
        # energy_unit._set_optobject_as_attr(optobject=self,
        #                                    attribute_name='_exergy'
        #                                    )
        energy_unit.exergy = Quantity(name='exergy',
                                      description='Exergy content of the energy'
                                      ' flow interacting with this unit',
                                      vlen=self.time.LEN, unit='kW',
                                      parent=self)
        energy_unit.exergy_dest = Quantity(name='exergy_dest',
                                           description='Exergy destruction',
                                           vlen=self.time.LEN,
                                           unit='kW', parent=self)
        energy_unit.exd_tot = Quantity(name='exd_tot', unit='kWh', parent=self,
                                       description='total exergy destruction',
                                       vlen=1)
        energy_unit.calc_exd_tot = Constraint(name='calc_exd_tot', parent=self,
                                              exp='{0}_exd_tot == time.DT * '
                                                  'lpSum({0}_exergy_dest[t]'
                                                  ' for t in time.I)'
                                                  .format(energy_unit.name))

        """ Evaluate the energy type of the unit and calculate its exergy  
        content accordingly """

        if isinstance(energy_unit, (HeatPump,
                                    ElectricalToThermalConversionUnit)):
            energy_unit.calc_exergy = DynamicConstraint(
                name='calc_exergy',
                exp_t='{0}_exergy[t] == {0}_therm_prod_p[t] * '
                      '(1 -({1}+273.15)/({2}+273.15)) * time.DT'
                      .format(energy_unit.name, temp_ref,
                              temp_heat),
                t_range='for t in time.I',
                parent=self)
        elif isinstance(energy_unit, StorageUnit):
            energy_unit.calc_exergy = DynamicConstraint(
                name='calc_exergy',
                exp_t='{0}_exergy[t] == {0}_e[t] * '
                      '(1 -({1}+273.15)/({2}+273.15))*time.DT'
                      .format(energy_unit.name, temp_ref, temp_heat),
                t_range='for t in time.I',
                parent=self)
        else:
            if energy_unit.energy_type == 'Electrical':
                if temp_heat:
                    raise ValueError('Not possible to define a temperature for'
                                     ' electrical units such as the unit named'
                                     ' {0}'.format(energy_unit.name))
                else:
                    energy_unit.calc_exergy = DynamicConstraint(
                        name='calc_exergy',
                        exp_t='{0}_exergy[t] == {0}_p[t]*time.DT'.
                              format(energy_unit.name),
                        t_range='for t in time.I',
                        parent=self)
            elif energy_unit.energy_type == 'Thermal':
                if temp_heat is None:
                    raise ValueError('In exergy calculations for the unit '
                                     'named {0}, a temperature value '
                                     '(temp_heat) is required.'
                                     .format(energy_unit.name))
                else:
                    if isinstance(temp_heat, (int, float)):
                        energy_unit.temp_heat = Quantity(name='t_heat',
                                                description= 'Temperature of '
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
                        if len(energy_unit.temp_heat.value) != time.LEN:
                            raise IndexError('The temperature vector should be'
                                             ' the same size of the time '
                                             'vector.')
                        else:
                            energy_unit.temp_heat = Quantity(name='t_heat',
                                                    description='Temperature '
                                                                'of heat flow',
                                                    lb=0, value=temp_heat,
                                                    vlen=time.LEN, parent=self)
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
            else:
                """ Currently, this class can calculate the exergy or either
                thermal or electrical energy. """
                raise TypeError('In the unit named {0}, the type of energy is '
                                '{1} but it should be either Thermal or '
                                'Electrical.' .format(energy_unit.name,
                                                      energy_unit.energy_type))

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
        elif isinstance(energy_unit, HeatPump):
            exd_conv_unit = energy_unit.name + '_exergy_dest[t] == '
            exergy_balance = ''
            for cons in energy_unit.cons_units:
                exergy_balance += ' + ' + cons.name + '_exergy[t]'
            for prod in energy_unit.prod_units:
                exergy_balance += ' - ' + prod.name + '_exergy[t]'
            if exergy_balance[0] == ' + ':
                exergy_balance = exergy_balance[1:]
            exd_conv_unit += exergy_balance
            energy_unit.calc_exergy_dest = DynamicConstraint(
                name='calc_exergy_dest',
                exp_t=exd_conv_unit,
                t_range='for t in time.I', parent=self)
        else:
            if exergy_eff is None:
                raise ValueError("You should specify an exergy efficiency for "
                                 "unit named {0}.".format(energy_unit.name))
            else:
                if isinstance(exergy_eff, (int, float)):
                    # TODO : Check for exergy_eff > 0 in production units
                    # TODO : Calculus for Several and Imaginary units
                    if isinstance(energy_unit, (ConsumptionUnit,
                                                FixedConsumptionUnit,
                                                VariableConsumptionUnit)):
                        energy_unit.calc_exergy_dest = DynamicConstraint(
                            name='calc_exergy_dest',
                            exp_t='{0}_exergy_dest[t] == '
                                  '{0}_exergy[t] * (1 -{1})'
                                  .format(energy_unit.name, exergy_eff),
                            t_range='for t in time.I', parent=self)
                    elif isinstance(energy_unit, (ProductionUnit,
                                                  FixedProductionUnit,
                                                  VariableProductionUnit)):
                        energy_unit.calc_exergy_dest = DynamicConstraint(
                            name='calc_exergy_dest',
                            exp_t='{0}_exergy_dest[t] == '
                                  '{0}_exergy[t] * (1/{1}-1)'
                                  .format(energy_unit.name, exergy_eff),
                            t_range='for t in time.I', parent=self)
                    else:
                        energy_unit.calc_exergy_dest = DynamicConstraint(
                            name='calc_exergy_dest',
                            exp_t='{0}_exergy_dest[t] == '
                                  '{0}_exergy[t] * (1 -{1})'
                                  .format(energy_unit.name, exergy_eff),
                            t_range='for t in time.I', parent=self)

                elif isinstance(exergy_eff, list):
                    if len(exergy_eff) != time.LEN:
                        raise IndexError('The vector containing exergy '
                                         'efficiency values of the unit named'
                                         ' {0} should be the same length of '
                                         'the time vector.')
                    else:
                        if isinstance(energy_unit, (ConsumptionUnit,
                                                    FixedConsumptionUnit,
                                                    VariableConsumptionUnit)):
                            energy_unit.calc_exergy_dest = DynamicConstraint(
                                name='calc_exergy_dest',
                                exp_t='{0}_exergy_dest[t] == '
                                      '{0}_exergy[t] * (1 -{1}[t])'
                                      .format(energy_unit.name, exergy_eff),
                                t_range='for t in time.I', parent=self)
                        elif isinstance(energy_unit, (ProductionUnit,
                                                      FixedProductionUnit,
                                                      VariableProductionUnit)):
                            energy_unit.calc_exergy_dest = DynamicConstraint(
                                name='calc_exergy_dest',
                                exp_t='{0}_exergy_dest[t] == '
                                      '{0}_exergy[t] * (1/{1}[t]-1)'
                                      .format(energy_unit.name, exergy_eff),
                                t_range='for t in time.I', parent=self)
                        else:
                            energy_unit.calc_exergy_dest = DynamicConstraint(
                                name='calc_exergy_dest',
                                exp_t='{0}_exergy_dest[t] == '
                                      '{0}_exergy[t] * (1 -{1}[t])'
                                      .format(energy_unit.name, exergy_eff),
                                t_range='for t in time.I', parent=self)
                else:
                    raise TypeError('Exergy efficiency of the unit named {0} '
                                    'is a {1} but it should be an int, a float'
                                    ' or a list.'.format(energy_unit.name,
                                                         type(exergy_eff)))
