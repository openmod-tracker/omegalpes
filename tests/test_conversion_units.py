#! usr/bin/env python3
#  -*- coding: utf-8 -*-

"""
Unit tests for the module conversion_units.py, defining the conversion units
attributes, constraints and functions.
"""

import unittest
import pytest
from omegalpes.energy.units.conversion_units import *
from omegalpes.general.time import TimeUnit
from omegalpes.energy.units.consumption_units import ConsumptionUnit
from omegalpes.energy.units.production_units import ProductionUnit
from omegalpes.general.optimisation.elements import Quantity, DynamicConstraint
from omegalpes.general.optimisation.units import Unit


class TestWrongConversionUnit(unittest.TestCase):
    def setUp(self):
        self.pu = ProductionUnit(name='pu', time=TimeUnit(periods=4, dt=1))
        self.cons_u = ConsumptionUnit(name='cons_u', time=TimeUnit(periods=4,
                                                                   dt=1))

    def test_no_defined_prod_units(self):
        with self.assertRaises(IndexError):
            cu_p_index = ConversionUnit(name='cu_p_index',
                                        time=TimeUnit(periods=4, dt=1),
                                        cons_units=[self.cons_u])

    def test_no_list_prod_units(self):
        with self.assertRaises(TypeError):
            cu_p_type = ConversionUnit(name='cu_p_type',
                                       time=TimeUnit(periods=4, dt=1),
                                       prod_units=self.pu,
                                       cons_units=[self.cons_u])

    def test_wrong_prod_units(self):
        with self.assertRaises(TypeError):
            cu_wpu = ConversionUnit(time=TimeUnit(periods=4, dt=1),
                                    name='cu_wrong_pu',
                                    prod_units=[self.cons_u],
                                    cons_units=[self.cons_u], owner='Toto')

    def test_no_defined_cons_units(self):
        with self.assertRaises(IndexError):
            cu_c_index = ConversionUnit(name='cu_c_index',
                                        time=TimeUnit(periods=4, dt=1),
                                        prod_units=[self.pu])

    def test_no_list_cons_units(self):
        with self.assertRaises(TypeError):
            cu_c_type = ConversionUnit(name='cu_c_type',
                                       time=TimeUnit(periods=4, dt=1),
                                       prod_units=[self.pu],
                                       cons_units=self.cons_u)

    def test_wrong_cons_units(self):
        with self.assertRaises(TypeError):
            cu_wcu = ConversionUnit(time=TimeUnit(periods=4, dt=1),
                                    name='cu_wrong_cu', prod_units=[self.pu],
                                    cons_units=[self.pu], owner='Toto')


class TestConversionUnitAttributes(unittest.TestCase):
    def setUp(self):
        self.pu = ProductionUnit(name='pu', time=TimeUnit(periods=4, dt=1))
        self.cons_u = ConsumptionUnit(name='cons_u',
                                      time=TimeUnit(periods=4,
                                                    dt=1))
        self.cu = ConversionUnit(time=TimeUnit(periods=4, dt=1), name='cu',
                                 prod_units=[self.pu], cons_units=[
                self.cons_u], owner='Toto')

    def test_attributes(self):
        self.assertEqual(self.cu.owner, 'Toto')
        self.assertEqual(self.cu.prod_units, [self.pu])
        self.assertEqual(self.cu.cons_units, [self.cons_u])
        # self.assertEqual(self.cu.poles, {})


if __name__ == '__main__':
    pytest.main()
