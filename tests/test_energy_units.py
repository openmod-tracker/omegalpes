#! usr/bin/env python3
#  -*- coding: utf-8 -*-

""""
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
import random
from omegalpes.general.time import TimeUnit
from omegalpes.energy.units.energy_units import EnergyUnit


class TestSetEnergyLimitsOnTimePeriod(unittest.TestCase):
    def setUp(self):
        periods = random.randint(24, 6000)
        self.time = TimeUnit(periods=periods)
        self.emin = random.randint(1, 1000)
        self.emax = random.randint(self.emin, 2000)
        self.energy_unit = EnergyUnit(self.time, 'energy_unit')
        self.start = '2018-01-01 3:00:00'
        self.end = '2018-01-01 8:00:00'

    def test_empty_start(self):
        """
            Test if the period_index is time.I[0:end] when no empty start
        """
        self.energy_unit.set_energy_limits_on_time_period(e_min=self.emin,
                                                          e_max=self.emax,
                                                          end=self.end)
        time = self.time
        period_index = [0, 1, 2, 3, 4, 5, 6, 7]

        self.assertListEqual(list(eval(self.energy_unit.set_e_max.exp[42:52])),
                             period_index)

    def test_empty_end(self):
        """
            Test if the period_index is time.I[start:] when no empty end
        """
        self.energy_unit.set_energy_limits_on_time_period(e_min=self.emin,
                                                          e_max=self.emax,
                                                          start=self.start)
        time = self.time
        end = self.time.I[-1]
        period_index = list(range(3, end + 1))

        self.assertListEqual(list(eval(self.energy_unit.set_e_max.exp[42:52])),
                             period_index)

    def test_e_min_0(self):
        """
            Test if there is no min constraint added with e_min equals to 0
        """
        self.energy_unit.set_energy_limits_on_time_period(e_min=0)

        set_e_min = getattr(self.energy_unit, 'set_e_min')
        self.assertIsNone(set_e_min)

    def test_no_e_max(self):
        """
            Test if there is no max constraint added with e_max = None
        """
        self.energy_unit.set_energy_limits_on_time_period(e_max=None)

        set_e_max = getattr(self.energy_unit, 'set_e_max')
        self.assertIsNone(set_e_max)


class TestInitEnergyUnit(unittest.TestCase):
    def setUp(self):
        self.time = TimeUnit(periods=5)
        self.p_min = random.randint(1, 1000)
        self.p_max = random.randint(self.p_min, 2000)

    def test_p_lb_int_float(self):
        """
            Test if the expected lower bound is created for p with an int
            or a float
        """
        p_min = random.choice([self.p_min, self.p_min / 1])

        energy_unit = EnergyUnit(self.time, 'energy_unit', p_min=p_min)
        self.assertEqual(energy_unit.p.lb, 0)

    def test_p_lb_list(self):
        """
            Test if the expected lower bound is created for p with a list
        """
        p_min = [0, 5, -3, -9.0, 10]
        energy_unit = EnergyUnit(self.time, 'energy_unit', p_min=p_min)
        self.assertListEqual(energy_unit.p.lb, [0, 0, -3, -9.0, 0])

    def test_p_ub_int_float(self):
        """
            Test if the expected upper bound is created for p with an int
            or a float
        """
        p_max = random.choice([self.p_max, self.p_max / 1])

        energy_unit = EnergyUnit(self.time, 'energy_unit', p_max=p_max)
        self.assertEqual(energy_unit.p.ub, p_max)

    def test_p_ub_list(self):
        """
            Test if the expected upper bound is created for p with a list
        """
        p_max = [0, 5, -3, -9.0, 10]
        energy_unit = EnergyUnit(self.time, 'energy_unit', p_max=p_max)
        self.assertListEqual(energy_unit.p.ub, [0, 5, 0, 0, 10])
