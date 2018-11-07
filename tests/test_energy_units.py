#! usr/bin/env python3
#  -*- coding: utf-8 -*-

# __licence__ ==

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


