#! usr/bin/env python3
#  -*- coding: utf-8 -*-

"""
Unit tests for the module conversion_units.py, defining the conversion units
attributes, constraints and functions.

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
from omegalpes.energy.units.conversion_units import *
from omegalpes.general.time import TimeUnit
from omegalpes.energy.units.consumption_units import ConsumptionUnit
from omegalpes.energy.units.production_units import ProductionUnit
import pandas as pd
from omegalpes.general.optimisation.elements import Quantity, DynamicConstraint


class TestWrongConversionUnit(unittest.TestCase):
    def setUp(self):
        self.pu = ProductionUnit(name='pu', time=TimeUnit(periods=4, dt=1))
        self.cons_u = ConsumptionUnit(name='cons_u', time=TimeUnit(periods=4,
                                                                   dt=1))

    def test_no_defined_prod_units(self):
        """Asserting an error is raised when no production unit is defined"""
        with self.assertRaises(IndexError):
            cu_p_index = ConversionUnit(name='cu_p_index',
                                        time=TimeUnit(periods=4, dt=1),
                                        cons_units=[self.cons_u])

    def test_no_list_prod_units(self):
        """Asserting an error is raised when no list of production unit is
        defined"""
        with self.assertRaises(TypeError):
            cu_p_type = ConversionUnit(name='cu_p_type',
                                       time=TimeUnit(periods=4, dt=1),
                                       prod_units=self.pu,
                                       cons_units=[self.cons_u])

    def test_wrong_prod_units(self):
        """Asserting an error is raised when the objects in the list of
        production units are not production units"""
        with self.assertRaises(TypeError):
            cu_wpu = ConversionUnit(time=TimeUnit(periods=4, dt=1),
                                    name='cu_wrong_pu',
                                    prod_units=[self.cons_u],
                                    cons_units=[self.cons_u], operator='Toto')

    def test_no_defined_cons_units(self):
        """Asserting an error is raised when no consumption unit is defined"""
        with self.assertRaises(IndexError):
            cu_c_index = ConversionUnit(name='cu_c_index',
                                        time=TimeUnit(periods=4, dt=1),
                                        prod_units=[self.pu])

    def test_no_list_cons_units(self):
        """Asserting an error is raised when no consumption unit is defined"""
        with self.assertRaises(TypeError):
            cu_c_type = ConversionUnit(name='cu_c_type',
                                       time=TimeUnit(periods=4, dt=1),
                                       prod_units=[self.pu],
                                       cons_units=self.cons_u)

    def test_wrong_cons_units(self):
        """Asserting an error is raised when the objects in the list of
        consumption units are not consumption units"""
        with self.assertRaises(TypeError):
            cu_wcu = ConversionUnit(time=TimeUnit(periods=4, dt=1),
                                    name='cu_wrong_cu', prod_units=[self.pu],
                                    cons_units=[self.pu], operator='Toto')


class TestConversionUnitAttributes(unittest.TestCase):
    def setUp(self):
        self.pu = ProductionUnit(name='pu', time=TimeUnit(periods=4, dt=1))
        self.cons_u = ConsumptionUnit(name='cons_u',
                                      time=TimeUnit(periods=4, dt=1))
        self.cu = ConversionUnit(time=TimeUnit(periods=4, dt=1), name='cu',
                                 prod_units=[self.pu], cons_units=[
                self.cons_u], operator='Toto')

    def test_attributes(self):
        """Checking the attributes of the conversion unit are properly set :
        - operator,
        - prod_units
        - cons_units
        - poles
        """
        self.assertEqual(self.cu.operator, 'Toto')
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
                self.cons_u], operator='Toto')

    def test_add_prod_unit(self):
        """Checking the method add_prod_unit"""
        self.cu._add_production_unit(self.pu2)
        poles_dict = dict()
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
                self.cons_u], operator='Toto')

    def test_add_cons_unit(self):
        """Checking the method add_cons_unit"""
        self.cu._add_consumption_unit(self.cons_u2)
        poles_dict = dict()
        poles_dict[1] = self.pu.poles[1]
        poles_dict[2] = self.cons_u.poles[1]
        poles_dict[3] = self.cons_u2.poles[1]
        self.assertEqual(self.cu.poles, poles_dict)
        self.assertEqual(self.cu.cons_units, [self.cons_u, self.cons_u2])


class TestElec2ThermalConvUnit(unittest.TestCase):
    def setUp(self):
        self.tu = TimeUnit(periods=4, dt=1)
        self.e2h = ElectricalToThermalConversionUnit(time=self.tu, name='e2h',
                                                     operator='Toto')

    def test_h_prod_unit(self):
        """Checking the thermal_production_unit is properly defined"""
        self.assertIsInstance(self.e2h.thermal_production_unit, ProductionUnit)
        self.assertEqual(self.e2h.thermal_production_unit.time.DT, self.tu.DT)
        pd.testing.assert_index_equal(
            self.e2h.thermal_production_unit.time.DATES,
            self.tu.DATES)
        self.assertEqual(self.e2h.thermal_production_unit.name,
                         'e2h_therm_prod')
        self.assertEqual(self.e2h.thermal_production_unit.p.value, {0: 0,
                                                                    1: 0, 2: 0,
                                                                    3: 0})
        self.assertEqual(self.e2h.thermal_production_unit.energy_type,
                         'Thermal')
        self.assertEqual(self.e2h.thermal_production_unit.operator, 'Toto')

    def test_e_cons_unit(self):
        """Checking the elec_consumption_unit is properly defined"""
        self.assertIsInstance(self.e2h.elec_consumption_unit, ConsumptionUnit)
        self.assertEqual(self.e2h.elec_consumption_unit.time.DT, self.tu.DT)
        pd.testing.assert_index_equal(
            self.e2h.elec_consumption_unit.time.DATES,
            self.tu.DATES)
        self.assertEqual(self.e2h.elec_consumption_unit.name, 'e2h_elec_cons')
        self.assertEqual(self.e2h.elec_consumption_unit.p.value, {0: 0,
                                                                  1: 0, 2: 0,
                                                                  3: 0})
        self.assertEqual(self.e2h.elec_consumption_unit.energy_type,
                         'Electrical')
        self.assertEqual(self.e2h.elec_consumption_unit.operator, 'Toto')


class TestE2HRatioFloat(unittest.TestCase):
    def setUp(self):
        self.e2h = ElectricalToThermalConversionUnit(time=TimeUnit(periods=4,
                                                                   dt=1),
                                                     name='e2h_inf',
                                                     elec_to_therm_ratio=0.5,
                                                     operator='Toto')

    def test_conversion_constraint(self):
        """Checking the conversion constraint"""
        self.assertIsInstance(self.e2h.conversion, DynamicConstraint)
        self.assertEqual(self.e2h.conversion.name, 'conversion')
        self.assertEqual(self.e2h.conversion.t_range, 'for t in time.I')
        self.assertEqual(self.e2h.conversion.exp_t,
                         '{0}_p[t] == {1} * {2}_p[t]'
                         .format('e2h_inf_therm_prod', 0.5,
                                 'e2h_inf_elec_cons'))

    def test_e2hr_sup(self):
        """Asserting an error is raised when the elec_to_therm ratio value is
        over 1"""
        with self.assertRaises(ValueError):
            e2h_sup = ElectricalToThermalConversionUnit(time=TimeUnit(periods=4,
                                                                      dt=1),
                                                        name='e2h_sup',
                                                        elec_to_therm_ratio=4,
                                                        operator='Toto')


class TestE2HRatioList(unittest.TestCase):
    def setUp(self):
        self.e2hr_list = [0.8, 0.5, 0.5, 1]
        self.e2h = ElectricalToThermalConversionUnit(time=TimeUnit(periods=4,
                                                                   dt=1),
                                                     name='e2h_inf',
                                                     elec_to_therm_ratio=
                                                     self.e2hr_list,
                                                     operator='Toto')

    def test_conversion_constraint(self):
        """Checking the conversion constraint with a list elec_to_therm_ratio"""
        self.assertIsInstance(self.e2h.conversion, DynamicConstraint)
        self.assertEqual(self.e2h.conversion.name, 'conversion')
        self.assertEqual(self.e2h.conversion.t_range, 'for t in time.I')
        self.assertEqual(self.e2h.conversion.exp_t,
                         '{0}_p[t] == {1}[t] * {2}_p[t]'
                         .format('e2h_inf_therm_prod', self.e2hr_list,
                                 'e2h_inf_elec_cons'))

    def test_e2hr_sup(self):
        """Asserting an error is raised when at least one element of the
        elec_to_therm_ratio list is over 1"""
        with self.assertRaises(ValueError):
            e2h_sup = ElectricalToThermalConversionUnit(time=TimeUnit(periods=4,
                                                                      dt=1),
                                                        name='e2h_sup',
                                                        elec_to_therm_ratio=[
                                                            0.5, 0.8, 1.2, 1],
                                                        operator='Toto')

    def test_e2hr_sup_dict(self):
        """Asserting an error is raised when at least one element of the
        elec_to_therm_ratio dict is over 1"""
        with self.assertRaises(ValueError):
            e2h_sup = ElectricalToThermalConversionUnit(time=TimeUnit(periods=4,
                                                                      dt=1),
                                                        name='e2h_sup',
                                                        elec_to_therm_ratio=
                                                        {1: 0.5, 2: 0.8, 3: 1.2,
                                                         4: 1},
                                                        operator='Toto')

    def test_e2hr_too_long(self):
        """Asserting an error is raised when the elec_to_therm_ratio list is
        longer than the studied time period"""
        with self.assertRaises(IndexError):
            e2h_long = ElectricalToThermalConversionUnit(time=TimeUnit(
                periods=4, dt=1), name='e2h_long',
                elec_to_therm_ratio=[0.5, 0.8, 1, 0.2, 1],
                operator='Toto')

    def test_e2hr_wrong_type(self):
        """Asserting an error is raised when the elec_to_therm_ratio is a
        string"""
        with self.assertRaises(TypeError):
            e2h_wrong = ElectricalToThermalConversionUnit(
                time=TimeUnit(periods=4,
                              dt=1),
                name='e2h_wrong',
                elec_to_therm_ratio=
                                                       'lala',
                operator='Toto')


class TestHeatPump(unittest.TestCase):
    def setUp(self):
        self.tu = TimeUnit(periods=4, dt=1)
        self.hp = HeatPump(time=self.tu, name='hp', operator='Toto')

    def test_h_prod_unit(self):
        """Checking the thermal_production_unit of the heat pump is properly
        set"""
        self.assertIsInstance(self.hp.thermal_production_unit, ProductionUnit)
        self.assertEqual(self.hp.thermal_production_unit.time.DT, self.tu.DT)
        pd.testing.assert_index_equal(
            self.hp.thermal_production_unit.time.DATES,
            self.tu.DATES)
        self.assertEqual(self.hp.thermal_production_unit.name,
                         'hp_therm_prod')
        self.assertEqual(self.hp.thermal_production_unit.p.value, {0: 0,
                                                                   1: 0, 2: 0,
                                                                   3: 0})
        self.assertEqual(self.hp.thermal_production_unit.energy_type, 'Thermal')
        self.assertEqual(self.hp.thermal_production_unit.operator, 'Toto')

    def test_h_cons_unit(self):
        """Checking the thermal_consumption_unit of the heat pump is properly
        set"""
        self.assertIsInstance(self.hp.thermal_consumption_unit, ConsumptionUnit)
        self.assertEqual(self.hp.thermal_consumption_unit.time.DT, self.tu.DT)
        pd.testing.assert_index_equal(
            self.hp.thermal_consumption_unit.time.DATES,
            self.tu.DATES)
        self.assertEqual(self.hp.thermal_consumption_unit.name, 'hp_therm_cons')
        self.assertEqual(self.hp.thermal_consumption_unit.p.value, {0: 0,
                                                                    1: 0, 2: 0,
                                                                    3: 0})
        self.assertEqual(self.hp.thermal_consumption_unit.energy_type,
                         'Thermal')
        self.assertEqual(self.hp.thermal_consumption_unit.operator, 'Toto')

    def test_e_cons_unit(self):
        """Checking the elec_consumption_unit of the heat pump is properly
        set"""
        self.assertIsInstance(self.hp.elec_consumption_unit, ConsumptionUnit)
        self.assertEqual(self.hp.elec_consumption_unit.time.DT, self.tu.DT)
        pd.testing.assert_index_equal(
            self.hp.elec_consumption_unit.time.DATES,
            self.tu.DATES)
        self.assertEqual(self.hp.elec_consumption_unit.name, 'hp_elec_cons')
        self.assertEqual(self.hp.elec_consumption_unit.p.value, {0: 0,
                                                                 1: 0, 2: 0,
                                                                 3: 0})
        self.assertEqual(self.hp.elec_consumption_unit.energy_type,
                         'Electrical')
        self.assertEqual(self.hp.elec_consumption_unit.operator, 'Toto')

    def test_hp_COP(self):
        """Checking the heat pump COP Quantity is properly set"""
        self.assertIsInstance(self.hp.COP, Quantity)
        self.assertEqual(self.hp.COP.value, 3.)
        self.assertEqual(self.hp.COP.name, 'COP')
        self.assertEqual(self.hp.COP.opt, False)


class TestCOPFloat(unittest.TestCase):
    def setUp(self):
        self.hp_sup = HeatPump(time=TimeUnit(periods=4, dt=1), name='hp_sup',
                               cop=4, operator='Toto')

    def test_conversion_constraint(self):
        """Checking the conversion constraint of the heat pump is properly
        set"""
        self.assertIsInstance(self.hp_sup.conversion, DynamicConstraint)
        self.assertEqual(self.hp_sup.conversion.name, 'conversion')
        self.assertEqual(self.hp_sup.conversion.t_range, 'for t in time.I')
        self.assertEqual(self.hp_sup.conversion.exp_t,
                         '{0}_p[t] == {1} * {2}_p[t]'
                         .format('hp_sup_therm_prod', 4,
                                 'hp_sup_elec_cons'))

    def test_wrong_cop_value(self):
        """Asserting an error is raised when the COP value is below 1"""
        with self.assertRaises(ValueError):
            hp_inf = HeatPump(time=TimeUnit(periods=4, dt=1), name='hp_inf',
                              cop=0.5, operator='Toto')

    def test_power_flow_constraint(self):
        """Checking the power flow constraint is properly set in the heat
        pump"""
        self.assertIsInstance(self.hp_sup.power_flow, DynamicConstraint)
        self.assertEqual(self.hp_sup.power_flow.name, 'power_flow')
        self.assertEqual(self.hp_sup.power_flow.t_range, 'for t in time.I')
        self.assertEqual(self.hp_sup.power_flow.exp_t, '{0}_p[t]*(1+{1}) =='
                                                       ' {2}_p[t] + {3}_p[t]'
                         .format('hp_sup_therm_prod', 0,
                                 'hp_sup_therm_cons',
                                 'hp_sup_elec_cons'))


class TestCOPList(unittest.TestCase):
    def setUp(self):
        self.cop_list = [4, 3.5, 3.2, 3]
        self.hp = HeatPump(time=TimeUnit(periods=4, dt=1), name='hp',
                           cop=self.cop_list, operator='Toto')

    def test_conversion_constraint(self):
        """Checking the conversion constraint is properly set with a COP
        list"""
        self.assertIsInstance(self.hp.conversion, DynamicConstraint)
        self.assertEqual(self.hp.conversion.name, 'conversion')
        self.assertEqual(self.hp.conversion.t_range, 'for t in time.I')
        self.assertEqual(self.hp.conversion.exp_t,
                         '{0}_p[t] == {1}[t] * {2}_p[t]'
                         .format('hp_therm_prod', self.cop_list,
                                 'hp_elec_cons'))

    def test_cop_inf(self):
        """Asserting an error is raised when at least one value of the COP
        list is below 1"""
        with self.assertRaises(ValueError):
            hp_inf = HeatPump(time=TimeUnit(periods=4, dt=1), name='hp_inf',
                              cop=[4, 0.5, 3, 1], operator='Toto')

    def test_cop_inf_dict(self):
        """Asserting an error is raised when at least one value of the COP
        dict is below 1"""
        with self.assertRaises(ValueError):
            hp_inf = HeatPump(time=TimeUnit(periods=4, dt=1), name='hp_inf',
                              cop={1: 4, 2: 0.5, 3: 1.2, 4: 1}, operator='Toto')

    def test_cop_too_long(self):
        """Asserting an error is raised when the cop list is too long
        compared to the studied period"""
        with self.assertRaises(IndexError):
            hp_long = HeatPump(time=TimeUnit(periods=4, dt=1), name='hp_long',
                               cop=[4.5, 1.8, 1, 8, 1], operator='Toto')

    def test_cop_wrong_type(self):
        """Asserting an error is raised when the cop value is set to a
        string"""
        with self.assertRaises(TypeError):
            hp_wrong = HeatPump(time=TimeUnit(periods=4, dt=1),
                                name='hp_wrong', cop='lala', operator='Toto')
