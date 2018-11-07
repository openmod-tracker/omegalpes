#! usr/bin/env python3
#  -*- coding: utf-8 -*-

"""
Unit tests for the module storage_units.py, defining the storage units
attributes, constraints and functions.
"""

import unittest
import pytest
from omegalpes.energy.units.storage_units import *
from omegalpes.general.time import TimeUnit
from pulp import LpBinary
from omegalpes.energy.units.energy_units import EnergyUnit
from omegalpes.general.optimisation.elements import DynamicConstraint, \
    ExternalConstraint, ExtDynConstraint
from omegalpes.general.optimisation.elements import Objective
from omegalpes.general.optimisation.elements import Quantity


class TestStorageUnitInit(unittest.TestCase):
    """ Check the initialisation of the StorageUnit class"""

    def setUp(self):
        self.su0 = StorageUnit(time=TimeUnit(periods=4, dt=1), capacity=10)

    def test_SOC_error(self):
        with self.assertRaises(ValueError):
            suErr = StorageUnit(time=TimeUnit(periods=24, dt=1),
                                soc_min=1e+3, soc_max=5e+2)

    def test_default_values_capacity(self):
        self.assertEqual(self.su0.capacity.name, 'capacity')
        self.assertEqual(self.su0.capacity.unit, 'kWh')
        self.assertEqual(self.su0.capacity.value, 10)  # set to 0 in Quantity
        self.assertEqual(self.su0.capacity.lb, 0)
        self.assertEqual(self.su0.capacity.vlen, 1)

    def test_default_values_energy(self):
        self.assertEqual(self.su0.e.name, 'e')
        self.assertEqual(self.su0.e.opt, {0: True, 1: True, 2: True, 3: True})
        self.assertEqual(self.su0.e.description, 'energy at t in the storage')
        self.assertEqual(self.su0.e.unit, 'kWh')
        self.assertEqual(self.su0.e.vlen, 4)
        self.assertEqual(self.su0.e.lb, 0)
        self.assertEqual(self.su0.e.ub, 10)

    def test_default_values_pc(self):
        self.assertEqual(self.su0.pc.name, 'pc')
        self.assertEqual(self.su0.pc.opt, {0: True, 1: True, 2: True, 3: True})
        self.assertEqual(self.su0.pc.unit, 'kW')
        self.assertEqual(self.su0.pc.vlen,4)
        self.assertEqual(self.su0.pc.lb, 0)
        self.assertEqual(self.su0.pc.ub, 1e+5)

    def test_default_values_pd(self):
        self.assertEqual(self.su0.pd.name, 'pd')
        self.assertEqual(self.su0.pd.opt, {0: True, 1: True, 2: True, 3: True})
        self.assertEqual(self.su0.pd.unit, 'kW')
        self.assertEqual(self.su0.pd.vlen, 4)
        self.assertEqual(self.su0.pd.lb, 0)
        self.assertEqual(self.su0.pd.ub, 1e+5)

    def test_default_values_uc(self):
        self.assertEqual(self.su0.uc.name, 'uc')
        self.assertEqual(self.su0.uc.vtype, LpBinary)
        self.assertEqual(self.su0.uc.vlen, 4)
        self.assertEqual(self.su0.uc.opt, {0: True, 1: True, 2: True, 3: True})
        self.assertEqual(self.su0.uc.description, 'binary variable 0:No '
                                                  'charging & 1:charging')


class TestSOCStorageUnits(unittest.TestCase):
    def setUp(self):
        self.suFloat = StorageUnit(name='suf', time=TimeUnit(periods=3, dt=1),
                                   soc_min=1.5, soc_max=1.5e+2)
        self.suList = StorageUnit(name='sul', time=TimeUnit(periods=24, dt=1),
                                  soc_min=[0, 1.5, 3], soc_max=[1e+2, 1.5e+2,
                                                                3e+2])

    def test_SOC_float(self):
        self.assertEqual(self.suFloat.set_soc_min.exp_t, '{0}_e[t] >= {1} * '
                                                         '{0}_capacity'.format(
                                                          'suf', 1.5))
        self.assertEqual(self.suFloat.set_soc_max.exp_t, '{0}_e[t] <= {1} * '
                                                         '{0}_capacity'.format(
                                                          'suf', 1.5e+2))

    def test_SOC_list(self):
        self.assertEqual(self.suList.set_soc_min.exp_t, '{0}_e[t] >= {1}[t] '
                                                        '* {0}_capacity'
                         .format('sul', [0, 1.5, 3]))
        self.assertEqual(self.suList.set_soc_max.exp_t, '{0}_e[t] <= {1}[t] * '
                                                        '{0}_capacity'.format(
                                                          'sul', [1e+2, 1.5e+2,
                                                                  3e+2]))


class TestSelfDisch(unittest.TestCase):
    def setUp(self):
        self.suSelf = StorageUnit(name='su_self', time=TimeUnit(periods=4,
                                                                dt=1),
                                  capacity=10,
                                  self_disch=1e-2)

    def test_calc_e(self):
        self.assertEqual(self.suSelf.calc_e.name, 'calc_e')
        self.assertEqual(self.suSelf.calc_e.t_range, 'for t in time.I[:-1]')
        self.assertEqual(self.suSelf.calc_e.exp_t, '{0}_e[t+1] - {0}_e[t] + '
                                                   '{1} * {0}_capacity + '
                                                   '({0}_pd[t]*1/{2} '
                                                   '- {0}_pc[t]*{3}) * '
                                                   'time.DT == 0'
                         .format('su_self', 1e-2, 1, 1))

    def test_wrong_self_disch_value(self):
        with self.assertRaises(ValueError):
            suWrongSelf=StorageUnit(time=TimeUnit(periods=4, dt=1),
                                    capacity=10, self_disch=1e+2)


class TestCalcP(unittest.TestCase):
    def setUp(self):
        self.suCalcP = StorageUnit(name='su_calcP', time=TimeUnit(periods=4,
                                                                  dt=1))

    def test_calc_p(self):
        self.assertEqual(self.suCalcP.calc_p.exp_t, '{0}_p[t] == {0}_pc[t] - '
                                                    '{0}_pd[t]'
                         .format('su_calcP'))
        self.assertEqual(self.suCalcP.calc_p.name, 'calc_p')
        self.assertEqual(self.suCalcP.calc_p.t_range, 'for t in time.I')


class TestOnOffStock(unittest.TestCase):
    def setUp(self):
        self.suoos = StorageUnit(name='su_oos', time=TimeUnit(periods=4, dt=1))

    def test_on_off_stock(self):
        self.assertEqual(self.suoos.on_off_stock.name, 'on_off_stock')
        self.assertEqual(self.suoos.on_off_stock.t_range, 'for t in time.I')
        self.assertEqual(self.suoos.on_off_stock.exp_t, '{0}_pc[t] + {0}_pd['
                                                        't] - {0}_u[t] * {1}'
                                                        ' >= 0'
                         .format('su_oos', 0.001))


class TestMaxCharging(unittest.TestCase):
    def setUp(self):
        self.sumc = StorageUnit(name='su_mc', time=TimeUnit(periods=4, dt=1))

    def test_max_charging(self):
        self.assertEqual(self.sumc.def_max_charging.name, 'def_max_charging')
        self.assertEqual(self.sumc.def_max_charging.t_range, 'for t in time.I')
        self.assertEqual(self.sumc.def_max_charging.exp_t, '{0}_pc[t] - '
                                                           '{0}_uc[t] * {1} '
                                                           '<= 0'
                         .format('su_mc', 1e+5))


# class TestMaxDischarging(unittest.TestCase):


if __name__ == '__main__':
    pytest.main()
