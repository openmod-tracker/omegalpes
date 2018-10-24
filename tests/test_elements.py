#! usr/bin/env python3
#  -*- coding: utf-8 -*-

import pytest
import unittest
from omegalpes.general.optimisation.elements import *
import numpy as np
from pulp import LpContinuous
from omegalpes.general.time import TimeUnit


class TestQuantityFloatValue(unittest.TestCase):
    def setUp(self):
        self.quant = Quantity(name="quant0", opt=True, unit="s.u", vlen=None,
                              value=54.6, ps={}, description="",
                              vtype=LpContinuous, lb=None, ub=None,
                              parent=None)

    def test_elements_opt(self):
        self.assertEqual(self.quant.opt, False)

    def test_elements_vlen(self):
        self.assertEqual(self.quant.vlen, 1)

    def test_elements_value(self):
        self.assertEqual(self.quant.value, 54.6)


class TestQuantityListValues(unittest.TestCase):
    def setUp(self):
        self.quant = Quantity(name="quant0", opt=True, unit="s.u", vlen=None,
                              value=[1, 4, 8, 10], ps={}, description="",
                              vtype=LpContinuous, lb=None, ub=None,
                              parent=None)

    def test_elements_opt(self):
        self.assertEqual(self.quant.opt, [False, False, False, False])

    def test_elements_vlen(self):
        self.assertEqual(self.quant.vlen, 4)

    def test_elements_value(self):
        self.assertEqual(self.quant.value, [1, 4, 8, 10])


class TestQuantityListNdArray(unittest.TestCase):
    def test_elements_opt_true(self):
        quant = Quantity(name="quant0", opt=True, unit="s.u", vlen=2,
                              value=np.ndarray((2, 4)), ps={}, description="",
                              vtype=LpContinuous, lb=None, ub=None,
                              parent=None)
        np.testing.assert_array_equal(quant.opt, np.ones(
            quant.value.shape, dtype=bool))
        np.testing.assert_array_almost_equal(quant.value, np.ndarray((2, 4)))

    def test_elements_opt_false(self):
        quant = Quantity(name="quant0", opt=False, unit="s.u", vlen=None,
                              value=np.ndarray((2, 4)), ps={}, description="",
                              vtype=LpContinuous, lb=None, ub=None,
                              parent=None)
        np.testing.assert_array_equal(quant.opt, np.zeros(
            quant.value.shape, dtype=bool))

    def test_elements_wrong_vlen(self):
        with self.assertRaises(ValueError):
            quant_bis= Quantity(name="quant0", opt=False, unit="s.u", vlen=8,
                              value=np.ndarray((2, 4)), ps={}, description="",
                              vtype=LpContinuous, lb=None, ub=None,
                              parent=None)


class TestQuantityDictValue(unittest.TestCase):
    def setUp(self):
        self.quant = Quantity(name="quant0", opt=True, unit="s.u", vlen=None,
                              value={"p1": 10, "p2": 12, "p3": 15},
                              ps={},
                              description="",
                              vtype=LpContinuous, lb=None, ub=None,
                              parent=None)

    def test_elements_value(self):
        self.assertDictEqual(self.quant.value, {'p1': 10, 'p2': 12, 'p3': 15,
                                                0: 0, 1: 0, 2: 0})

    def test_elements_opt(self):
        self.assertDictEqual(self.quant.opt, {'p1': False, 'p2': False, 'p3':
                                              False, 0: True, 1: True,
                                              2: True})

    def test_elements_wrong_vlen(self):
        with self.assertRaises(ValueError):
            quant_bis= Quantity(name="quant0", opt=False, unit="s.u", vlen=8,
                              value={"p1": 10, "p2": 12, "p3": 15}, ps={},
                                description="", vtype=LpContinuous, lb=None,
                                ub=None, parent=None)


class TestQuantityNoneValue(unittest.TestCase):
    def setUp(self):
        self.quant = Quantity(name="quant0", opt=True, unit="s.u", vlen=3,
                              value=None, ps={}, description="",
                              vtype=LpContinuous, lb=None, ub=None,
                              parent=None)
    def test_elements_none_value_vlen_above_two(self):
        self.assertDictEqual(self.quant.value, {0: 0, 1: 0, 2: 0})

    def test_elements_none_opt_vlen_above_two(self):
        self.assertDictEqual(self.quant.opt, {0: True, 1: True, 2: True})

    def test_element_none_value_null(self):
        quant_bis= Quantity(name="quant0", opt=False, unit="s.u", vlen=1,
                            value=None, ps={}, description="",
                            vtype=LpContinuous, lb=None, ub=None, parent=None)
        self.assertEqual(quant_bis.value, 0)


class TestQuantityWrongValue(unittest.TestCase):
    def test_elements_wrong_value(self):
        with self.assertRaises(TypeError):
            quant_bis = Quantity(name="quant0", opt=False, unit="s.u",
                                vlen=None, value="puissance", ps={},
                                description="", vtype=LpContinuous, lb=None,
                                ub=None, parent=None)


class TestQuantityOtherOptObjects(unittest.TestCase):
    def test_elements_other_opt_objects(self):
        with self.assertRaises(Exception):
            quant = Quantity(name="quant0", opt=[True, False], unit="s.u",
                                vlen=None, value="puissance", ps={},
                                description="", vtype=LpContinuous, lb=None,
                                ub=None, parent=None)


class TestQuantityWrongOptObjects(unittest.TestCase):
    def test_elements_other_opt_objects(self):
        with self.assertRaises(TypeError):
            quant = Quantity(name="quant0", opt="False", unit="s.u",
                                vlen=None, value="puissance", ps={},
                                description="", vtype=LpContinuous, lb=None,
                                ub=None, parent=None)


class TestQuantitySpecialMethodStr(unittest.TestCase):
    def setUp(self):
        self.quant_float = Quantity(name="quant0", opt=False, unit="s.u",
                                vlen=None, value=4800.5, ps={},
                                description="", vtype=LpContinuous, lb=None,
                                ub=None, parent=None)
        self.quant_list = Quantity(name="quant1", opt=False, unit="s.u",
                               vlen=None, value=[8, 12, 200], ps={},
                               description="", vtype=LpContinuous, lb=None,
                               ub=None, parent=None)
        self.quant_dict = Quantity(name="quant2", opt=False, unit="s.u",
                               vlen=None, value={"p1": 54, "p2": 420}, ps={},
                               description="", vtype=LpContinuous, lb=None,
                               ub=None, parent=None)

    def test_elements_str_float(self):
        self.assertEqual(str(self.quant_float), str(4800.5))

    def test_elements_str_list(self):
        self.assertEqual(str(self.quant_list), str([8, 12, 200]))

    def test_elements_str_dict(self):
        self.assertEqual(str(self.quant_dict), str({"p1": 54, "p2": 420}))


class TestQuantitySpecialMethodRepr(unittest.TestCase):
    def setUp(self):
        self.quant_bool = Quantity(name="quant0", opt=False, unit="s.u",
                                   vlen=None, value=4800.5, ps={},
                                   description="", vtype=LpContinuous, lb=None,
                                   ub=None, parent=None)
        # self.quant_list = Quantity(name="quant1", opt=[False, True],
        #                            unit="s.u", vlen=None, value=4800.5, ps={},
        #                            description="", vtype=LpContinuous, lb=None,
        #                            ub=None, parent=None)
        # self.quant_dict = Quantity(name="quant2", opt={"p1": False,
        #                                                "p2": True},
        #                            unit="s.u", vlen=None,
        #                            value={"p1": 54, "p2": 420}, ps={},
        #                            description="", vtype=LpContinuous, lb=None,
        #                            ub=None, parent=None)

    def test_elements_repr_bool(self):
        self.assertEqual(repr(self.quant_bool),
                         '<OMEGALPES.general.optimisation.elements.Quantity '
                         ': (name:\'{0}\', ' 'opt:{1}, vlen:{1})> \n'.format(
                          "quant0", False, 1))

    # def test_elements_repr_list(self):
    #     self.assertEqual(repr(self.quant_list),
    #                      '<OMEGALPES.general.optimisation.elements'
    #                      '.Quantity : (name:\'{0}\', opt[0]:{1}, '
    #                      'vlen:{1})> \n'.format("quant1", False, 2))

    # def test_elements_repr_dict(self):
    #     self.assertEqual(repr(self.quant_dict), str({"p1": 54, "p2": 420}))


class TestQuantitySpecialMethodFloat(unittest.TestCase):
    def setUp(self):
        self.quant_float = Quantity(name="quant0", opt=False, unit="s.u",
                                    vlen=None, value=4800.5, ps={},
                                    description="", vtype=LpContinuous,
                                    lb=None, ub=None, parent=None)
        self.quant_list = Quantity(name="quant1", opt=False, unit="s.u",
                                   vlen=None, value=[8, 12, 200], ps={},
                                   description="", vtype=LpContinuous, lb=None,
                                   ub=None, parent=None)
        self.quant_dict = Quantity(name="quant2", opt=False, unit="s.u",
                                   vlen=None, value={"p1": 54, "p2": 420},
                                   ps={},  description="",
                                   vtype=LpContinuous, lb=None, ub=None,
                                   parent=None)

    def test_elements_str_float(self):
        self.assertEqual(float(self.quant_float), float(4800.5))

    def test_elements_str_list(self):
        self.assertEqual(float(self.quant_list), float([8, 12, 200]))

    def test_elements_str_dict(self):
        self.assertEqual(float(self.quant_dict), float({"p1": 54, "p2": 420}))


class TestConstraint(unittest.TestCase):
    def test_elements_constr(self):
        constr = Constraint(exp='p[t]>pmin', name='CST0', description='Test '
                                                             'constraint',
                            active=True, parent=None)
        self.assertEqual(constr.name, 'CST0')
        self.assertEqual(constr.description, 'Test constraint')
        self.assertEqual(constr.exp, 'p[t]>pmin')
        self.assertEqual(constr.active, True)
        self.assertIsNone(constr.parent)


class TestDynamicConstraint(unittest.TestCase):
    def setUp(self):
        self.time = TimeUnit(periods=24, dt=1)
        self.dcons=DynamicConstraint('p[t]<pmax', t_range='for t in time.I['
                                                         ':-1]',
                                name='DCST0',
                                description='dynamic constraint',
                                active=True, parent=None)
    # def test_time_dconstr(self):

    def test_dconstr(self):
        self.assertEqual(self.dcons.exp_t, 'p[t]<pmax')
        self.assertEqual(self.dcons.t_range, 'for t in time.I[:-1]')


class TestExternalConstraint(unittest.TestCase):
    def test_deactivate_ext_cons(self):
        econs = ExternalConstraint(exp="T<Tmax", name='ExCST0',
                                   description='Temp constraint', active=True,
                                   parent=None)
        econs.deactivate_constraint()
        self.assertEqual(econs.active, False)


class TestObjective(unittest.TestCase):
    def test_objective(self):
        obj = Objective(exp='e', name='OBJ0', description='Test objective',
                        active=True, coef=1, unit='s.u.', parent=None)
        self.assertEqual(obj.name, 'OBJ0')
        self.assertEqual(obj.exp, 'e')
        self.assertEqual(obj.description, 'Test objective')
        self.assertEqual(obj.active, True)
        self.assertEqual(obj.coef, 1)
        self.assertIsNone(obj.parent)
        self.assertEqual(obj.unit, 's.u.')


if __name__ == '__main__':
    pytest.main()
