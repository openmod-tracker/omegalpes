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
import pandas as pd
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
                                      time=TimeUnit(periods=4, dt=1))
        self.cu = ConversionUnit(time=TimeUnit(periods=4, dt=1), name='cu',
                                 prod_units=[self.pu], cons_units=[
                self.cons_u], owner='Toto')

    def test_attributes(self):
        self.assertEqual(self.cu.owner, 'Toto')
        self.assertEqual(self.cu.prod_units, [self.pu])
        self.assertEqual(self.cu.cons_units, [self.cons_u])
        poles_dict = {}
        poles_dict[1] = self.pu.poles[1]
        poles_dict[2] = self.cons_u.poles[1]
        self.assertDictEqual(self.cu.poles, poles_dict)


class TestAddProdUnit(unittest.TestCase):
    def setUp(self):
        self.pu = ProductionUnit(name='pu', time=TimeUnit(periods=4, dt=1))
        self.pu2 = ProductionUnit(name='pu2', time=TimeUnit(periods=4, dt=1))

        self.cons_u = ConsumptionUnit(name='cons_u',
                                      time=TimeUnit(periods=4, dt=1))
        self.cu = ConversionUnit(time=TimeUnit(periods=4, dt=1), name='cu',
                                 prod_units=[self.pu], cons_units=[
                self.cons_u], owner='Toto')

    def test_add_prod_unit(self):
        self.cu._add_production_unit(self.pu2)
        poles_dict = {}
        poles_dict[1] = self.pu.poles[1]
        poles_dict[2] = self.cons_u.poles[1]
        poles_dict[3] = self.pu2.poles[1]
        self.assertEqual(self.cu.poles, poles_dict)
        self.assertEqual(self.cu.prod_units, [self.pu, self.pu2])


class TestAddConsUnit(unittest.TestCase):
    def setUp(self):
        self.pu = ProductionUnit(name='pu', time=TimeUnit(periods=4, dt=1))
        self.cons_u = ConsumptionUnit(name='cons_u',
                                      time=TimeUnit(periods=4, dt=1))
        self.cons_u2 = ConsumptionUnit(name='cons_u2',
                                      time=TimeUnit(periods=4, dt=1))
        self.cu = ConversionUnit(time=TimeUnit(periods=4, dt=1), name='cu',
                                 prod_units=[self.pu], cons_units=[
                self.cons_u], owner='Toto')

    def test_add_cons_unit(self):
        self.cu._add_consumption_unit(self.cons_u2)
        poles_dict = dict()
        poles_dict[1] = self.pu.poles[1]
        poles_dict[2] = self.cons_u.poles[1]
        poles_dict[3] = self.cons_u2.poles[1]
        self.assertEqual(self.cu.poles, poles_dict)
        self.assertEqual(self.cu.cons_units, [self.cons_u, self.cons_u2])


class TestElec2HeatConvUnit(unittest.TestCase):
    def setUp(self):
        self.tu = TimeUnit(periods=4, dt=1)
        self.e2h = ElectricalToHeatConversionUnit(time=self.tu, name='e2h',
                                                  owner='Toto')

    def test_h_prod_unit(self):
        self.assertIsInstance(self.e2h.heat_production_unit, ProductionUnit)
        self.assertEqual(self.e2h.heat_production_unit.time.DT, self.tu.DT)
        pd.testing.assert_index_equal(self.e2h.heat_production_unit.time.DATES,
                                      self.tu.DATES)
        self.assertEqual(self.e2h.heat_production_unit.name, 'e2h_heat_prod')
        self.assertEqual(self.e2h.heat_production_unit.p.value, {0: 0,
                                                                 1: 0, 2: 0,
                                                                 3: 0})
        self.assertEqual(self.e2h.heat_production_unit.energy_type, 'Heat')
        self.assertEqual(self.e2h.heat_production_unit.owner, 'Toto')

    def test_h_cons_unit(self):
        self.assertIsInstance(self.e2h.heat_consumption_unit, ConsumptionUnit)
        self.assertEqual(self.e2h.heat_consumption_unit.time.DT, self.tu.DT)
        pd.testing.assert_index_equal(self.e2h.heat_consumption_unit.time.DATES,
                                      self.tu.DATES)
        self.assertEqual(self.e2h.heat_consumption_unit.name, 'e2h_heat_cons')
        self.assertEqual(self.e2h.heat_consumption_unit.p.value, {0: 0,
                                                                  1: 0, 2: 0,
                                                                  3: 0})
        self.assertEqual(self.e2h.heat_consumption_unit.energy_type, 'Heat')
        self.assertEqual(self.e2h.heat_consumption_unit.owner, 'Toto')

    def test_e_cons_unit(self):
        self.assertIsInstance(self.e2h.elec_consumption_unit, ConsumptionUnit)
        self.assertEqual(self.e2h.elec_consumption_unit.time.DT, self.tu.DT)
        pd.testing.assert_index_equal(self.e2h.elec_consumption_unit.time.DATES,
                                      self.tu.DATES)
        self.assertEqual(self.e2h.elec_consumption_unit.name, 'e2h_elec_cons')
        self.assertEqual(self.e2h.elec_consumption_unit.p.value, {0: 0,
                                                                  1: 0, 2: 0,
                                                                  3: 0})
        self.assertEqual(self.e2h.elec_consumption_unit.energy_type,
                         'Electrical')
        self.assertEqual(self.e2h.elec_consumption_unit.owner, 'Toto')

    # def test_prod_cons_units(self):
    #     self.assertListEqual(self.e2h.prod_units, [ProductionUnit(self.tu,
    #                                                            'e2h_heat_prod',
    #                                         p=None, energy_type='Heat',
    #                                                p_min=None,
    #                                         p_max=1e+5, owner='Toto')])


class TestE2HRatioFloat(unittest.TestCase):
    def setUp(self):
        self.e2h_inf = ElectricalToHeatConversionUnit(time=TimeUnit(periods=4,
                                                                    dt=1),
                                                      name='e2h_inf',
                                                      elec_to_heat_ratio=0.5,
                                                      owner='Toto')
        self.e2h_sup = ElectricalToHeatConversionUnit(time=TimeUnit(periods=4,
                                                                    dt=1),
                                                      name='e2h_sup',
                                                      elec_to_heat_ratio=4,
                                                      owner='Toto')

    def test_conversion_constraint(self):
        self.assertIsInstance(self.e2h_inf.conversion, DynamicConstraint)
        self.assertEqual(self.e2h_inf.conversion.name, 'conversion')
        self.assertEqual(self.e2h_inf.conversion.t_range, 'for t in time.I')
        self.assertEqual(self.e2h_inf.conversion.exp_t, '{0}_p[t] == {1} * {2}_p[t]'
                         .format('e2h_inf_heat_prod', 0.5,
                                 'e2h_inf_elec_cons'))

    def test_power_flow_constraint(self):
        self.assertIsInstance(self.e2h_sup.power_flow, DynamicConstraint)
        self.assertEqual(self.e2h_sup.power_flow.name, 'power_flow')
        self.assertEqual(self.e2h_sup.power_flow.t_range, 'for t in time.I')
        self.assertEqual(self.e2h_sup.power_flow.exp_t, '{0}_p[t]*(1+{1}) =='
                                                        ' {2}_p[t] + {3}_p[t]'
                         .format('e2h_sup_heat_prod', 0, 'e2h_sup_heat_cons',
                                 'e2h_sup_elec_cons'))

    # TODO : e2h ratio <1, OU list, OU dict? Assertion et tests associés


class TestHeatPump(unittest.TestCase):
    def setUp(self):
        self.hp = HeatPump(time=TimeUnit(periods=4, dt=1), name='e2h_inf',
                           owner='Toto')

    def test_hp(self):
        self.assertIsInstance(self.hp.COP, Quantity)
        self.assertEqual(self.hp.COP.value, 3.)
        self.assertEqual(self.hp.COP.name, 'COP')
        self.assertEqual(self.hp.COP.opt, False)



if __name__ == '__main__':
    pytest.main()
