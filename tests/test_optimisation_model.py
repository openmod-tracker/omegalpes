#! usr/bin/env python3
#  -*- coding: utf-8 -*-

# __licence__ ==

import unittest
import random

from pulp import LpBinary, LpContinuous, LpInteger, LpVariable
from omegalpes.general.optimisation.model import OptimisationModel
from omegalpes.general.optimisation.model import check_if_unit_could_have_parent
from omegalpes.general.optimisation.elements import Constraint, \
    DynamicConstraint, Quantity, Objective
from omegalpes.general.optimisation.units import Unit
from omegalpes.general.time import TimeUnit


class TestAddUnitParent(unittest.TestCase):
    def test_parent_unit_added(self):
        """
        Check if the parent of the unit is added to the units_list when the
        parent of the unit is a Unit.
        """
        model = OptimisationModel()

        unit_1 = Unit('U1')
        unit_2 = Unit('U2')
        setattr(unit_1, 'parent', unit_2)

        model._add_unit_parent(unit_1)

        self.assertIn(unit_2, model.units_list)

    def test_if_no_parent(self):
        """ Check if the list is still empty when the unit gets no parent """
        model = OptimisationModel()

        unit_1 = Unit('U1')
        model._add_unit_parent(unit_1)

        self.assertListEqual(model.units_list, [])

    def test_parent_not_added_if_not_unit(self):
        """ Check if the parent is not added to the units_list when the
        parent is not a Unit. """
        model = OptimisationModel()

        unit_1 = Unit('U1')
        parent = object()
        setattr(unit_1, 'parent', parent)

        model._add_unit_parent(unit_1)

        self.assertNotIn(parent, model.units_list)


class TestAddQuantity(unittest.TestCase):

    def test_ub_list(self):
        """ Check that an dynamic constraint 'set_ub' is added to the parent """
        model = OptimisationModel()

        q_name = ''
        q_val = random.choice([0, [0, 0], {0: 0}])
        q_type = random.choice([LpContinuous, LpInteger, LpBinary])
        q_lb = None
        q_ub = [1, 2]
        if isinstance(q_val, int):
            q_opt = False
        elif isinstance(q_val, list):
            q_opt = [False, False]
        else:
            q_opt = {0: False}
        parent = Unit(name='unit_parent')

        model._add_quantity(q_name=q_name, q_val=q_val, q_type=q_type,
                            q_lb=q_lb, q_ub=q_ub, q_opt=q_opt, parent=parent)

        self.assertIsInstance(parent.set_ub, DynamicConstraint)

    def test_lb_list(self):
        """ Check that an dynamic constraint 'set_lb' is added to the parent """
        model = OptimisationModel()

        q_name = ''
        q_val = random.choice([0, [0, 0], {0: 0}])
        q_type = random.choice([LpContinuous, LpInteger, LpBinary])
        q_lb = [1, 2]
        q_ub = None
        if isinstance(q_val, int):
            q_opt = False
        elif isinstance(q_val, list):
            q_opt = [False, False]
        else:
            q_opt = {0: False}
        parent = Unit(name='unit_parent')

        model._add_quantity(q_name=q_name, q_val=q_val, q_type=q_type,
                            q_lb=q_lb, q_ub=q_ub, q_opt=q_opt, parent=parent)

        self.assertIsInstance(parent.set_lb, DynamicConstraint)

    def test_dict_qval(self):
        """ Check that the quantity is created as LpVariable"""
        model = OptimisationModel()

        q_name = 'ex_name'
        q_val = {'first': None, 'second': None, 'third': None}
        q_type = random.choice([LpContinuous, LpInteger, LpBinary])
        q_lb = None
        q_ub = None
        q_opt = None
        parent = Unit(name='unit_parent')

        model._add_quantity(q_name=q_name, q_val=q_val, q_type=q_type,
                            q_lb=q_lb, q_ub=q_ub, q_opt=q_opt, parent=parent)

        # Import the model module in order to get the global variables
        import omegalpes.general.optimisation.model as mod
        q_var = eval('mod.' + q_name)

        for key in q_val.keys():
            self.assertIsInstance(q_var[key], LpVariable)

    def test_list_qval_with_opt(self):
        """ Check that the quantity is created and is a LpVariable when
        opt=True """
        model = OptimisationModel()

        q_name = 'ex_name'
        q_val = [1, 2, 3]
        q_type = random.choice([LpContinuous, LpInteger, LpBinary])
        q_lb = None
        q_ub = None
        q_opt = [True] * 3
        parent = Unit(name='unit_parent')

        model._add_quantity(q_name=q_name, q_val=q_val, q_type=q_type,
                            q_lb=q_lb, q_ub=q_ub, q_opt=q_opt, parent=parent)

        # Import the model module in order to get the global variables
        import omegalpes.general.optimisation.model as mod

        for ind, _ in enumerate(q_val):
            q_var = eval('mod.' + q_name + '_{}'.format(ind))
            self.assertIsInstance(q_var, LpVariable)

    def test_list_qval_without_opt(self):
        """ Check that the quantity is created and is equals the value of the
        list when opt=False """
        model = OptimisationModel()

        q_name = 'ex_name'
        q_val = [1, 2, 3]
        q_type = random.choice([LpContinuous, LpInteger, LpBinary])
        q_lb = None
        q_ub = None
        q_opt = [False] * 3
        parent = Unit(name='unit_parent')

        model._add_quantity(q_name=q_name, q_val=q_val, q_type=q_type,
                            q_lb=q_lb, q_ub=q_ub, q_opt=q_opt, parent=parent)

        # Import the model module in order to get the global variables
        import omegalpes.general.optimisation.model as mod

        q_var = eval('mod.' + q_name)
        self.assertListEqual(q_var, q_val)

    def test_int_float_qval_with_opt(self):
        """ Check that the quantity is created as LpVariable when opt=True"""
        model = OptimisationModel()

        q_name = 'ex_name'
        q_int = random.randint(1, 50000)
        q_float = float(q_int)
        q_val = random.choice([q_int, q_float])
        q_type = random.choice([LpContinuous, LpInteger, LpBinary])
        q_lb = None
        q_ub = None
        q_opt = True
        parent = Unit(name='unit_parent')

        model._add_quantity(q_name=q_name, q_val=q_val, q_type=q_type,
                            q_lb=q_lb, q_ub=q_ub, q_opt=q_opt, parent=parent)

        # Import the model module in order to get the global variables
        import omegalpes.general.optimisation.model as mod
        q_var = eval('mod.' + q_name)

        self.assertIsInstance(q_var, LpVariable)

    def test_int_float_qval_without_opt(self):
        """ Check that the quantity is created and equals the q_val when
        opt=False """
        model = OptimisationModel()

        q_name = 'ex_name'
        q_int = random.randint(1, 50000)
        q_float = float(q_int)
        q_val = random.choice([q_int, q_float])
        q_type = random.choice([LpContinuous, LpInteger, LpBinary])
        q_lb = None
        q_ub = None
        q_opt = False
        parent = Unit(name='unit_parent')

        model._add_quantity(q_name=q_name, q_val=q_val, q_type=q_type,
                            q_lb=q_lb, q_ub=q_ub, q_opt=q_opt, parent=parent)

        # Import the model module in order to get the global variables
        import omegalpes.general.optimisation.model as mod
        q_var = eval('mod.' + q_name)

        self.assertEqual(q_val, q_var)

    def test_wrong_type_qval(self):
        """ Check if TypeError is raised when q_val is not an int, a float,
        a list or a dictionary """
        model = OptimisationModel()

        q_name = ''
        q_val = object()
        q_type = random.choice([LpContinuous, LpInteger, LpBinary])
        q_lb = None
        q_ub = None
        q_opt = None
        parent = Unit(name='unit_parent')

        with self.assertRaises(TypeError):
            model._add_quantity(q_name=q_name, q_val=q_val, q_type=q_type,
                                q_lb=q_lb, q_ub=q_ub, q_opt=q_opt,
                                parent=parent)


class TestAddQuantities(unittest.TestCase):

    def test_no_parent_for_quantity(self):
        """ Check that ValueError is raised when there is a try to add a
        quantity with parent=None to the quantities_list through
        model._add_quantities() """

        model = OptimisationModel()
        model.quantities_list = [Quantity(parent=None)]

        with self.assertRaises(ValueError):
            model._add_quantities()


class TestAddUnitAttributes(unittest.TestCase):

    def test_add_all_children(self):
        """ Check if all Unit objects contained as attributes in a Unit are
        added to the units_list of the model """
        model = OptimisationModel()

        unit_1 = Unit('U1')
        unit_2 = Unit('U2')
        unit_3 = Unit('U3')
        setattr(unit_1, 'U2', unit_2)
        setattr(unit_1, 'U3', unit_3)

        model._add_unit_attributes(unit_1)

        self.assertListEqual([unit_2, unit_3], model.units_list)

    def test_add_all_quantities(self):
        """ Check if all Quantity objects contained as attributes in a Unit
        are added to the quantities_list of the model """
        model = OptimisationModel()

        unit = Unit()
        quantity_1 = Quantity('Q1')
        quantity_2 = Quantity('Q2')
        setattr(unit, 'Q1', quantity_1)
        setattr(unit, 'Q2', quantity_2)

        model._add_unit_attributes(unit)

        self.assertListEqual([quantity_1, quantity_2], model.quantities_list)

    def test_add_all_constraints(self):
        """ Check if all Constraint objects contained as attributes in a Unit
        are added to the cosntraints_list of the model """
        model = OptimisationModel()

        unit = Unit()
        constraint_1 = Constraint(exp='exp1')
        constraint_2 = Constraint(exp='exp2')
        setattr(unit, 'C1', constraint_1)
        setattr(unit, 'C2', constraint_2)

        model._add_unit_attributes(unit)

        self.assertListEqual([constraint_1, constraint_2],
                             model.constraints_list)

    def test_add_all_objectives(self):
        """ Check if all Objective objects contained as attributes in a Unit
        are added to the objective_list of the model """
        model = OptimisationModel()

        unit = Unit()
        objective_1 = Objective('O1')
        objective_2 = Objective('O2')
        setattr(unit, 'O1', objective_1)
        setattr(unit, 'O2', objective_2)

        model._add_unit_attributes(unit)

        self.assertListEqual([objective_1, objective_2], model.objectives_list)

    def test_quantity_parent(self):
        """ Check if the parent of the Quantity object contained as attribute
        in a Unit is this Unit """
        model = OptimisationModel()

        unit = Unit()
        quantity = Quantity('Q')
        setattr(unit, 'Q', quantity)

        model._add_unit_attributes(unit)

        self.assertEqual(unit, quantity.parent)

    def test_constraint_parent(self):
        """ Check if the parent of the Constraint object contained as
        attribute in a Unit is this Unit """
        model = OptimisationModel()

        unit = Unit()
        constraint = Constraint(exp='exp')
        setattr(unit, 'Cst', constraint)

        model._add_unit_attributes(unit)

        self.assertEqual(unit, constraint.parent)

    def test_objective_parent(self):
        """ Check if the parent of the Objective object contained as attribute
        in a Unit is this Unit """
        model = OptimisationModel()

        unit = Unit()
        objective = Objective(exp='exp')
        setattr(unit, 'Obj', objective)

        model._add_unit_attributes(unit)

        self.assertEqual(unit, objective.parent)


class TestGetAllUnits(unittest.TestCase):

    def test_all_units_in_list_no_parent(self):
        """ Check if all units are in self.units_list when the unit with no
        parent is added first when parent are not explicitly defined """
        model = OptimisationModel()

        unit_1 = Unit('U1')
        unit_2 = Unit('U2')
        unit_3 = Unit('U3')
        unit_4 = Unit('U4')
        unit_5 = Unit('U5')
        unit_6 = Unit('U6')
        unit_7 = Unit('U7')

        # The unit 4 is the parent of units 1, 2 and 3
        setattr(unit_4, 'U1', unit_1)
        setattr(unit_4, 'U2', unit_2)
        setattr(unit_4, 'U3', unit_3)

        # The unit 1 is the parent of the unit 5, which is parent of the unit 7
        setattr(unit_1, 'U5', unit_5)
        setattr(unit_5, 'U7', unit_7)

        # The unit 2 is the parent of the unit 6
        setattr(unit_2, 'U6', unit_6)

        # Initialize the units list with the higher unit in possession : unit4
        model.units_list = [unit_4]

        model._get_all_units()

        for unit in [unit_1, unit_2, unit_3, unit_4, unit_5, unit_6, unit_7]:
            self.assertIn(unit, model.units_list)

    def test_all_units_in_list_with_parents(self):
        """ Check if all units are in self.units_list when the unit when the
        parents are correctly defined for each unit """
        model = OptimisationModel()

        unit_1 = Unit('U1')
        unit_2 = Unit('U2')
        unit_3 = Unit('U3')
        unit_4 = Unit('U4')
        unit_5 = Unit('U5')
        unit_6 = Unit('U6')
        unit_7 = Unit('U7')

        all_units = [unit_1, unit_2, unit_3, unit_4, unit_5, unit_6, unit_7]

        # The unit 4 is the parent of units 1, 2 and 3
        setattr(unit_4, 'U1', unit_1)
        setattr(unit_1, 'parent', unit_4)
        setattr(unit_4, 'U2', unit_2)
        setattr(unit_2, 'parent', unit_4)
        setattr(unit_4, 'U3', unit_3)
        setattr(unit_3, 'parent', unit_4)

        # The unit 1 is the parent of the unit 5, which is parent of the unit 7
        setattr(unit_1, 'U5', unit_5)
        setattr(unit_5, 'parent', unit_1)
        setattr(unit_5, 'U7', unit_7)
        setattr(unit_7, 'parent', unit_5)

        # The unit 2 is the parent of the unit 6
        setattr(unit_2, 'U6', unit_6)
        setattr(unit_6, 'parent', unit_2)

        # Initialize the units list with any unit
        model.units_list = [random.choice(all_units)]

        print(model.units_list)

        model._get_all_units()

        for unit in all_units:
            self.assertIn(unit, model.units_list)


class TestCheckIfUnitCouldHaveParent(unittest.TestCase):

    def test_warning(self):
        """ Check if a Warning is raised when there is a suspicion that a
        Unit with no parent as attribute is contained in an other Unit """
        unit_1 = Unit('U1')
        unit_2 = Unit('U2')

        # The unit 2 is the parent of units 1 but it's not declared as parent
        setattr(unit_2, 'U1', unit_1)

        with self.assertWarns(Warning):
            check_if_unit_could_have_parent(unit_1)

    def test_no_warning(self):
        """ Check if no Warning is raised when there is no suspicion that a
        Unit with no parent as attribute is contained in an other Unit """

        unit_1 = Unit('U1')
        unit_2 = Unit('U2')

        # The unit 2 is the child of the unit 1
        setattr(unit_1, 'U2', unit_2)

        check_if_unit_could_have_parent(unit_1)


class TestAddConstraints(unittest.TestCase):
    def setUp(self):
        self.model = OptimisationModel()
        self.periods = random.randint(1, 6000)
        self.time = TimeUnit(periods=self.periods)

        self.unit = Unit(name='unit')

    def test_add_constraint(self):
        """ Check if the Constraint is added to the dictionary of
        constraints by looking at the key. """

        constraint = random.choice([Constraint(name='cst_name',
                                               exp='x <= 4',
                                               parent=self.unit),
                                    DynamicConstraint(name='cst_name',
                                                      exp_t='x <= 4',
                                                      parent=self.unit)])

        self.model._add_quantity(q_name='x', q_val=0, q_type=LpContinuous,
                                 q_lb=None, q_ub=None, q_opt=True,
                                 parent=self.unit)

        self.model.constraints_list = [constraint]
        self.model._add_constraints(self.time)

        if isinstance(constraint, DynamicConstraint):
            for t in range(self.periods):
                self.assertIn('unit_cst_name_' + str(t),
                              self.model.constraints.keys())

        else:
            self.assertIn('unit_cst_name', self.model.constraints.keys())


class TestAddObjectives(unittest.TestCase):
    def setUp(self):
        self.model = OptimisationModel()
        periods = random.randint(1, 6000)
        self.time = TimeUnit(periods=periods)

        self.unit = Unit(name='unit')

    def test_add_objective(self):
        """ Check that all objective are added to the model with their
        weights taken into account to create the optimisation expression """

        obj_1 = Objective(exp='2.50 * x', coef=3, parent=self.unit)
        obj_2 = Objective(exp='3 * x - 5', coef=2, parent=self.unit)

        self.model._add_quantity(q_name='x', q_val=0, q_type=LpContinuous,
                                 q_lb=None, q_ub=None, q_opt=True,
                                 parent=self.unit)

        self.model.objectives_list = [obj_1, obj_2]
        self.model._add_objectives(self.time)

        self.assertEqual('13.5*x - 10.0', str(self.model.objective))
