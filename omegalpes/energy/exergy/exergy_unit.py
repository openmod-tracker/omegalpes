#! usr/bin/env python3
#  -*- coding: utf-8 -*-

"""
** This module defines the basic exergy unit of OMEGALPES. This unit identifies
the type of energy entering or exiting an energy unit and calculates its exergy
content accordingly. **

Strictly, the exergy_unit is not a real, physical unit of any case study. It is
rather a virtual unit attached to some energy unit. Consequently, exergy_unit
should not be initialised as a stand-alone unit, but rather initialised within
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

from ...general.optimisation.elements import Quantity, DynamicConstraint
from ...general.optimisation.units import Unit

__docformat__ = "restructuredtext en"


class ExergyUnit(Unit):

    def __init__(self, time, name, p=None, energy_type=None, t0=20,
                 t_heat=None, exergy_dest_f=None):
        Unit.__init__(self, name=name, description='Exergy unit')

        self.time = time
        self.name = name
        self.p = p
        self.energy_type = energy_type
        self.t0 = t0
        self.t_heat = t_heat
        self.exergy_dest_f = exergy_dest_f
        self.exergy = Quantity(name='exergy', description='Exergy content of'
                               'the energy flow interacting with this unit',
                               lb=0, parent=self)

        """ Calculates the exergy of the energy flow """
        if exergy_dest_f is None:
            self.exergy = None
        else:
            if energy_type == 'Heat':
                if t_heat is None:
                    raise TypeError('You have to provide a temperature value'
                                    'to calculate exergy of a Heat flow.')
                else:
                    if isinstance(t_heat, (int, float)):
                        self.calc_exergy = DynamicConstraint(
                                name='calc_exergy',
                                exp_t='{0}_exergy[t] == {0}_p[t] * '
                                      '(1 -({1}+273.15)/({2}+273.15)) * '
                                      'time.DT'.format(self.name, t0, t_heat),
                                t_range='for t in time.I',
                                parent=self)
                    elif isinstance(t_heat, list):
                        if len(t_heat) != self.time.LEN:
                            raise IndexError('The temperature vector should be'
                                             'the same size of the time vector.'
                                             )
                        else:
                            self.calc_exergy = DynamicConstraint(
                                name='calc_exergy',
                                exp_t='{0}_exergy[t] == {0}_p[t] * '
                                      '(1 -({1}+273.15)/({2}[t]+273.15)) * '
                                      'time.DT'.format(self.name, t0, t_heat),
                                t_range='for t in time.I',
                                parent=self)
                    else:
                        raise TypeError('Temperature should be an int, a float'
                                        ' or a list.')
            elif energy_type == 'Electrical':
                if isinstance(self.p, (int, float)):
                    self.calc_exergy = DynamicConstraint(
                            name='calc_exergy',
                            exp_t='{0}_exergy[t] == {0}_p * '
                                  'time.DT'.format(self.name),
                            t_range='for t in time.I', parent=self)
                elif isinstance(self.p, list):
                    if len(self.p) != self.time.LEN:
                        raise IndexError("The power vector should be the same "
                                         "size of the time vector.")
                    else:
                        self.calc_exergy = DynamicConstraint(
                                name='calc_exergy',
                                exp_t='{0}_exergy[t] == {0}_p[t] * '
                                      'time.DT'.format(self.name),
                                t_range='for t in time.I', parent=self)
                else:
                    raise TypeError('Power consumption should be an int, a '
                                    'float or a list.')
            else:
                raise TypeError('The type of energy is {0} but it should be '
                                'either Heat or Electrical.'.format(
                                                             self.energy_type))
