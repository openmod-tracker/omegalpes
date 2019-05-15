#! usr/bin/env python3
#  -*- coding: utf-8 -*-

""" Unit tests for exergy_unit module

..

    Copyright 2018 G2ELab / MAGE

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

import unittest
from omegalpes.general.time import TimeUnit
from omegalpes.energy.exergy.exergy_unit import ExergyUnit


class TestExergyUnit(unittest.TestCase):
    """ Check the initialisation of the ExergyUnit class"""

    def test_none_definition(self):
        """Asserting that certain variables are none at initialisation"""
        self.eu0 = ExergyUnit(time=TimeUnit(periods=24, dt=1), name='EU0')

        self.assertIsNone(self.eu0.energy_type, msg='energy_type is not none.')
        self.assertIsNone(self.eu0.t_heat)
        self.assertIsNone(self.eu0.exergy_dest_f)
        self.assertIsNone(self.eu0.exergy)

    def test_no_energy_type(self):
        """Asserting TypeError whenever the type of energy is not provided or
        not recognized"""
        with self.assertRaises(TypeError):
            self.no_type = ExergyUnit(time=TimeUnit(periods=24, dt=1),
                                      name='EU0', exergy_dest_f=1)

    def test_heat_without_temp(self):
        """Asserting TypeError when the type of energy is Heat but temperature
        is not provided"""
        with self.assertRaises(TypeError):
            self.no_temp = ExergyUnit(time=TimeUnit(periods=24, dt=1),
                                      name='EU0', exergy_dest_f=1,
                                      energy_type='Heat')

    def test_temp_wrong_format(self):
        """ Asserting TypeError when energy type is Heat but the temperature is
        not an int, nor a float, nor a list"""
        with self.assertRaises(TypeError):
            self.wrong_temp = ExergyUnit(time=TimeUnit(periods=24, dt=1),
                                         name='EU0', exergy_dest_f=1,
                                         energy_type='Heat', t_heat='Wrong')

    def test_temp_too_long(self):
        """Asserting IndexError whenever energy type is Heat and temperature
        is a vector, but this vector is longer than the time vector"""
        with self.assertRaises(IndexError):
            self.long_temp = ExergyUnit(time=TimeUnit(periods=2, dt=1),
                                        name='EU0', exergy_dest_f=1,
                                        energy_type='Heat', t_heat=[1, 2, 3])

    def test_temp_too_short(self):
        """Asserting IndexError whenever energy type is Heat and temperature
        is a vector, but this vector is shorter than the time vector"""
        with self.assertRaises(IndexError):
            self.short_temp = ExergyUnit(time=TimeUnit(periods=3, dt=1),
                                         name='EU0', exergy_dest_f=1,
                                         energy_type='Heat', t_heat=[20, 1])

    def test_elect_no_power(self):
        """Asserting TypeError whenever the power consumption is not provided
        """
        with self.assertRaises(TypeError):
            self.elect_no_power = ExergyUnit(time=TimeUnit(periods=24, dt=1),
                                             name='EU0', exergy_dest_f=1,
                                             energy_type='Electrical')

    def test_elect_power_string(self):
        """Asserting TypeError whenever the power consumption is provided as a
         string"""
        with self.assertRaises(TypeError):
            self.elect_p_string = ExergyUnit(time=TimeUnit(periods=24, dt=1),
                                             name='EU0', exergy_dest_f=1,
                                             energy_type='Electrical', p='No')

    # def test_elect_power_negative(self):
    #     """Asserting TypeError whenever the power consumption is negative"""
    #     with self.assertRaises(TypeError):
    #         self.elect_p_neg = ExergyUnit(time=TimeUnit(periods=1, dt=1),
    #                                       name='EU0', exergy_dest_f=1,
    #                                       energy_type='Electrical', p=-5)

    def test_elect_power_too_long(self):
        """Asserting IndexError whenever energy type is Electrical and power
        consumption is a vector which is shorter than the time vector"""
        with self.assertRaises(IndexError):
            self.elect_long_power = ExergyUnit(time=TimeUnit(periods=2, dt=1),
                                               name='EU0', exergy_dest_f=1,
                                               energy_type='Electrical',
                                               p=[1, 2, 3])

    def test_elect_power_too_short(self):
        """Asserting IndexError whenever energy type is Electrical and power
        consumption is a vector which is shorter than the time vector"""
        with self.assertRaises(IndexError):
            self.elect_short_power = ExergyUnit(time=TimeUnit(periods=4, dt=1),
                                                name='EU0', exergy_dest_f=1,
                                                energy_type='Electrical',
                                                p=[1, 2, 3])

    # def test_thermal_calculation(self):
    #     """Asserting proper calculation of thermal exergy"""
    #     self.th_ex = ExergyUnit(time=TimeUnit(periods=2, dt=1), name='EU0',
    #                             exergy_dest_f=1, energy_type='Heat',
    #                             p=100, t0=50, t_heat=100)
    #     # self.assertAlmostEqual(self.th_ex.exergy, 13.4)
    #
    #     print('Exergy = ', self.th_ex.exergy)
    #     print('Power = ', self.th_ex.p)
    #     print('Balance = ', self.th_ex.calc_exergy)


if __name__ == "__main__":
    unittest.main()
