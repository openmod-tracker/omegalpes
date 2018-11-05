#! usr/bin/env python3
#  -*- coding: utf-8 -*-

# __licence__ ==

""" Unit tests for consumption_units module"""

import unittest
from omegalpes.general.time import TimeUnit
from omegalpes.energy.units.consumption_units import ConsumptionUnit, \
    FixedConsumptionUnit


class TestInitConsumptionUnit(unittest.TestCase):
    """ Check the initialisation of the ConsumptionUnit class"""

    def test_none_definition(self):
        """ Check if the objectives are none at the initialisation """
        cu0 = ConsumptionUnit(time=TimeUnit(periods=24, dt=1), name='CU0')

        self.assertIsNone(cu0.max_consumption)
        self.assertIsNone(cu0.min_consumption)
        self.assertIsNone(cu0.min_consumption_cost)


class TestDefConsumptionCostCalc(unittest.TestCase):
    """ Check the _def_consumption_cost_calc method """

    def test_none_consumption_cost_calc(self):
        """ check if the consumption_cost is none """
        cu0 = ConsumptionUnit(time=TimeUnit(periods=24, dt=1), name='CU0')
        self.assertIsNone(cu0.consumption_cost)

    def test_int_consumption_cost_calc(self):
        """ check the cost calculation if consumption_cost is an int """
        cu_cost_int = ConsumptionUnit(time=TimeUnit(periods=24, dt=1),
                                      consumption_cost=3, name='CU0')
        self.assertEqual(cu_cost_int.calc_consumption_cost.exp,
                         'CU0_consumption_cost[t] == 3 * CU0_p[t] * time.DT '
                         'for t in time.I')

    def test_float_consumption_cost_calc(self):
        """ check the cost calculation if consumption_cost is a float """
        cu_cost_float = ConsumptionUnit(time=TimeUnit(periods=24, dt=1),
                                        consumption_cost=3.5, name='CU0')
        self.assertEqual(cu_cost_float.calc_consumption_cost.exp,
                         'CU0_consumption_cost[t] == 3.5 * CU0_p[t] * time.DT '
                         'for t in time.I')

    def test_list_consumption_cost_calc(self):
        """ check the cost calculation if consumption_cost is a list
        First an incomplete list considering the time of the study
        Then a complete list
        """
        with self.assertRaises(IndexError):
            ConsumptionUnit(time=TimeUnit(periods=24, dt=1), name='CU0',
                            consumption_cost=[1, 2])

        cu_cost_float = ConsumptionUnit(time=TimeUnit(periods=2, dt=1),
                                        consumption_cost=[0, 1], name='CU0')
        self.assertEqual(cu_cost_float.calc_consumption_cost.exp,
                         'CU0_consumption_cost[t] == [0, 1][t] * CU0_p[t] * '
                         'time.DT for t in time.I')

    def test_dict_consumption_cost_calc(self):
        """ check no cost calculation if consumption_cost is a dictionary """
        with self.assertRaises(TypeError):
            ConsumptionUnit(time=TimeUnit(periods=24, dt=1), name='CU0',
                            consumption_cost={0: 1})


class TestMinimizeConsumption(unittest.TestCase):
    """ Check the minimize_consumption method """

    def setUp(self):
        self.cu0 = ConsumptionUnit(TimeUnit(periods=24, dt=1), name='CU0')
        self.cu0.minimize_consumption()

    def test_minimize_consumption_name(self):
        """ Check the name of the min_consumption objective """
        self.assertIs(self.cu0.min_consumption.name,
                      'min_consumption')

    def test_minimize_consumption_expression(self):
        """ Check the expression of the min_consumption objective """
        self.assertEqual(self.cu0.min_consumption.exp,
                         'lpSum(CU0_p[t] for t in time.I)')


class TestMaximizeConsumption(unittest.TestCase):
    """ Check the maximize_consumption method """

    def setUp(self):
        self.cu0 = ConsumptionUnit(TimeUnit(periods=24, dt=1), name='CU0')
        self.cu0.maximize_consumption()

    def test_minimize_consumption_name(self):
        """ Check the name of the max_consumption objective """
        self.assertIs(self.cu0.max_consumption.name,
                      'max_consumption')

    def test_minimize_consumption_expression(self):
        """ Check the expression of the max_consumption objective """
        self.assertEqual(self.cu0.max_consumption.exp,
                         '-lpSum(CU0_p[t] for t in time.I)')


class TestMinimizeConsumptionCost(unittest.TestCase):
    """ Check the minimize_consumption_cost method """

    def setUp(self):
        self.cu0 = ConsumptionUnit(TimeUnit(periods=24, dt=1), name='CU0')
        self.cu0.minimize_consumption_cost()

    def test_minimize_consumption_name(self):
        """ Check the name of the min_consumption_cost objective """
        self.assertIs(self.cu0.min_consumption_cost.name,
                      'min_consumption_cost')

    def test_minimize_consumption_expression(self):
        """ Check the expression of the min_consumption_cost objective """
        self.assertEqual(self.cu0.min_consumption_cost.exp,
                         'lpSum(CU0_consumption_cost[t] for t in time.I)')


class TestFixedConsumptionUnit(unittest.TestCase):
    """ Check the FixedConsumptionUnit class """

    def test_variable_consumption_none_p(self):
        """ Check if it raises an error if no energy profile is done for a
        FixedConsumptionUnit """
        with self.assertRaises(ValueError):
            FixedConsumptionUnit(TimeUnit(periods=24, dt=1))
