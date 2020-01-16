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

from ...general.optimisation.elements import Quantity, DynamicConstraint, \
    Objective

__docformat__ = "restructuredtext en"


class ExergyUnit:

    def __init__(self, time, name, energy_type=None, exergy_dest_f=None, t0=8,
                 t_heat=None):
        self.name = name
        self.exergy_dest_f = exergy_dest_f
        self.exergy = Quantity(name='exergy', description='Exergy content of '
                               'the energy flow interacting with this unit',
                               vlen=time.LEN, unit='kW', parent=self)

        if energy_type == 'Thermal':
            if t_heat is None:
                self.t_heat = Quantity(name='t_heat', description=
                                       'Temperature of the heat flow',
                                       lb=0, vlen=time.LEN, parent=self)
            else:
                if isinstance(t_heat, (int, float)):
                    self.t_heat = Quantity(name='t_heat', description=
                                           'Temperature of the heat flow',
                                           lb=0, value=t_heat,
                                           vlen=1, parent=self)
                elif isinstance(t_heat, list):
                    self.t_heat = Quantity(name='t_heat', description=
                                           'Temperature of the heat flow',
                                           lb=0, value=t_heat,
                                           vlen=time.LEN, parent=self)
                else:
                    raise ValueError('Wrong input of temperature value for the'
                                     ' unit named {0}'.format(name))

        if energy_type == 'Electrical':
            self.calc_exergy = DynamicConstraint(
                name='calc_exergy',
                exp_t='{0}_exergy[t] == {0}_p[t]*time.DT'.format(name),
                t_range='for t in time.I',
                parent=self)
        elif energy_type == 'Thermal':
            if isinstance(self.t_heat.value, (int, float)):
                self.calc_exergy = DynamicConstraint(
                    name='calc_exergy',
                    exp_t='{0}_exergy[t] == {0}_p[t] * '
                          '(1 -({1}+273.15)/({2}+273.15))*time.DT'
                          .format(name, t0, self.t_heat.value),
                    t_range='for t in time.I',
                    parent=self)
            elif isinstance(self.t_heat.value, list):
                if len(self.t_heat.value) != time.LEN:
                    raise IndexError('The temperature vector should be'
                                     ' the same size of the time '
                                     'vector.')
                else:
                    self.calc_exergy = DynamicConstraint(
                        name='calc_exergy',
                        exp_t='{0}_exergy[t] == {0}_p[t] * '
                              '(1 -({1}+273.15)/({0}_t_heat[t]+273.15))'
                              '*time.DT'
                              .format(name, t0),
                        t_range='for t in time.I',
                        parent=self)
            else:
                raise TypeError('Temperature should be an int, a float'
                                ' or a list.')
        else:
            raise TypeError('The type of energy is {0} but it should be '
                            'either Thermal or Electrical.'.format(energy_type))

    def minimize_exergy(self, weight=1):
        """ This is the main objective of any exergetic optimization."""
        if self.exergy_dest_f is not None:
            self.min_exergy = Objective(name='min_exergy',
                                             exp='lpSum({0}_exergy[t] '
                                                 'for t in time.I)'.
                                             format(self.name), weight=weight,
                                             parent=self)
        else:
            raise ValueError("You should specify a factor of exergy destruction"
                             "before trying to minimize exergy destruction.")

    def minimize_exergy_destruction(self, weight=1):
        """ This is the main objective of any exergetic optimization."""
        if self.exergy_dest_f is not None:
            self.min_exergy_dest = Objective(name='min_exergy_destruction',
                                             exp='lpSum({0}_exergy_dest[t] '
                                                 'for t in time.I)'.
                                             format(self.name), weight=weight,
                                             parent=self)
        else:
            raise ValueError("You should specify a factor of exergy destruction"
                             "before trying to minimize exergy destruction.")
