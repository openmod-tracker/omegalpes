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
from omegalpes.general.optimisation.units import Unit
from omegalpes.general.optimisation.elements import Quantity, Constraint, \
    Objective


class TestUnit(unittest.TestCase):
    def test_init(self):
        """ Test the initialisation with empty quantities, constraints and
        objectives """
        unit0 = Unit('test_name', 'test_description')

        self.assertIsInstance(unit0, Unit)

        self.assertIs('test_name', unit0.name)
        self.assertIs('test_description', unit0.description)

        self.assertListEqual(unit0._quantities_list, [])
        self.assertListEqual(unit0._constraints_list, [])
        self.assertListEqual(unit0._objectives_list, [])


class Teststr(unittest.TestCase):
    """ Test the __str__ method"""

    def test_return_empty_name(self):
        """ Test the return considering a unit with empty name and
        description """
        unit0 = Unit()
        self.assertEqual(unit0.__str__(), '<OMEGALPES.general.units.Unit: '
                                          '\nname: {0} \ndescription: {1}\n\n'
                                          'Optimization '
                                          'variables:\n\nConstants:'
                                          '\n\nConstraints:\n\nObjective:\n'
                         .format('U0', 'General unit'))

    def test_return(self):
        """ Test the return considering the name and the description """
        unit0 = Unit('test_name', 'test_description')
        self.assertEqual(unit0.__str__(), '<OMEGALPES.general.units.Unit: '
                                          '\nname: {0} \ndescription: {1}\n\n'
                                          'Optimization '
                                          'variables:\n\nConstants:'
                                          '\n\nConstraints:\n\nObjective:\n'
                         .format('test_name', 'test_description'))

    def test_optimised_quantity(self):
        """ Test the return considering a unit with a quantity which can be
        optimised """
        unit0 = Unit('N', 'D')
        unit0.optimised_quantity = Quantity(name="var0", opt=True)
        self.assertEqual(unit0.__str__(), '<OMEGALPES.general.units.Unit: '
                                          '\nname: N \ndescription: D\n\n'
                                          'Optimization variables:\nname: '
                                          'var0\n\nConstants:\n\n'
                                          'Constraints:\n\nObjective:\n')

    def test_constant_quantity(self):
        """ Test the return considering a unit with a quantity which is
        constant """
        unit0 = Unit('N', 'D')
        unit0.constant_quantity = Quantity(name="cst0", value=1)
        self.assertEqual(unit0.__str__(),
                         '<OMEGALPES.general.units.Unit: \nname: N '
                         '\ndescription: D\n\nOptimization '
                         'variables:\n\nConstants:\nname: cst0,'
                         '  value: 1\n\nConstraints:'
                         '\n\nObjective:\n')

    def test_dict_quantity(self):
        """ Test the return considering a unit with a quantity which is a
        dictionary """
        unit0 = Unit('N', 'D')
        unit0.constant_quantity = Quantity(name="cst0", value={1: 2})
        self.assertEqual(unit0.__str__(),
                         '<OMEGALPES.general.units.Unit: \nname: N '
                         '\ndescription: D\n\nOptimization '
                         'variables:\n\nConstants:\nname: cst0,'
                         '  value: {1: 2}\n\nConstraints:'
                         '\n\nObjective:\n')

    def test_constraint(self):
        """ Test the return considering a unit with a constraint """
        unit0 = Unit('N', 'D')
        unit0.constraint = Constraint(exp='p=1')
        self.assertEqual(unit0.__str__(),
                         '<OMEGALPES.general.units.Unit: \nname: N '
                         '\ndescription: D\n\nOptimization '
                         'variables:\n\nConstants:\n\nConstraints:\n[True] '
                         'name: CST0 exp: p=1'
                         '\n\nObjective:\n')

    def test_objective(self):
        """ Test the return considering a unit with an objective """
        unit0 = Unit('N', 'D')
        unit0.objective = Objective(exp='p')
        self.assertEqual(unit0.__str__(),
                         '<OMEGALPES.general.units.Unit: \nname: N '
                         '\ndescription: D\n\nOptimization '
                         'variables:\n\nConstants:\n\nConstraints:'
                         '\n\nObjective:\n[True]name: OBJ0 exp: p\n')


class Testrepr(unittest.TestCase):
    """ Test the __repr__ method"""

    def test_return(self):
        """ Test the return for a unit with a name """
        unit0 = Unit('test_name')
        self.assertEqual(unit0.__repr__(),
                         "<OMEGALPES.general.optimisation.units.Unit: "
                         "name:\'test_name\'>")

    def test_return_empty_name(self):
        """ Test the return for a unit without name """
        unit0 = Unit()
        self.assertEqual(unit0.__repr__(),
                         "<OMEGALPES.general.optimisation.units.Unit: "
                         "name:\'U0\'>")
