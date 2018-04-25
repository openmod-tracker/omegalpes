# -*- coding: utf-8 -*-

"""
    This module includes the optimization elements
        - Quantity : related to the decision variable or parameter
        - Constraint : related to the constraints
        - Objective : related to the objective function
"""

import numpy as np
from pulp import *


class Quantity:
    """
    **Description**

        Class that defines what is a physical quantity.

    **Attributes**

        - name (str) : the name of the quantity
        - description (str) :  a description of the physical or mathematical meaning of the quantity
        - vtype (GRB) : the type, depending on gurobipy API ('B','C',...)
        - vlen (int) : size of the variable
        - unit (str) : unit of the quantity
        - opt (binary) :
            - True: this is an optimization variable
            - False: this is a constant
        - value (float, list, numpy.array, dict) : value (unused if opt=True)
        - ub, lb : upper and lower bounds
        - parent (Unit) : the quantity belongs to this unit

    **Examples**

        ::

            var0 = Quantity(name = 'STU1')
            var0
            <ClassDescription.Quantitie :      (name:'var0', value:0, opt:True, vlen:1)>

        How to initialize a past state of an optimization variable::

            var0 = Quantity(name = 'STU1', ps = {-1:0}, vlen = 10, opt = True)
            var0
            <microgrids.general.quantities.Quantitie :      (name:'STU1',
            value:{0: 0, 1: 0, 2: 0, 3: 0, 4: 0, 5: 0, 6: 0, 7: 0, 8: 0, 9: 0,
            -1: 0}, opt:{0: True, 1: True, 2: True, 3: True, 4: True, 5: True,
            6: True, 7: True, 8: True, 9: True, -1: False}, vlen:10)>

    .. note::
        Make sure that all the modifications on Quantities are made before
        adding the unit to the Model

    .. seealso::

        :class:`.Constraint`, :class:`.Objective`
    """

    def __init__(self, name="var0", opt=True, unit="s.u", vlen=None,
                 value=None, ps={}, description="", vtype=LpContinuous,
                 lb=None, ub=None, parent=None):

        self.name = name
        if vlen is None:
            try:
                vlen = len(value)
            except:
                vlen = 1

        if parent is None:
            print(('Warning : Parent argument of {0} is None'.format(self.name)))

        self.vlen = vlen
        self.description = description
        self.unit = unit
        self.lb = lb
        self.ub = ub
        self.vtype = vtype
        self.value = {}

        if not isinstance(vlen, int):
            raise TypeError('vlen should be of type int !')

        if isinstance(opt, bool):

            if isinstance(value, float) or isinstance(value, int):
                self.opt = opt
                self.value = value
                if vlen >= 2:
                    raise ValueError(
                        'value\'s size should be vlen, but it is actually a float')

            elif isinstance(value, list):
                self.opt = [opt for i in range(vlen)]
                if len(value) == vlen:
                    self.value = value
                else:
                    raise ValueError('value\'s size should be vlen')

            elif isinstance(value, np.ndarray):
                if opt:
                    self.opt = np.ones(value.shape, dtype=bool)
                else:
                    self.opt = np.zeros(value.shape, dtype=bool)
                if len(value) == vlen:
                    self.value = value
                else:
                    raise ValueError('value\'s size should be vlen')

            elif isinstance(value, dict):
                self.opt = dict([(i, opt) for i in list(value.keys())])
                self.value = value
                passed_i = np.array(list(value.keys()))

                if opt:
                    self.value.update({i: 0 for i in range(vlen)})
                    self.opt.update({i: True for i in range(vlen)})
                    self.opt.update({i: False for i in passed_i})
                else:
                    if not len(value) == vlen:
                        raise ValueError('value\'s size should be vlen')

            elif value is None:
                if not opt:
                    print ('Warning If the quantitie.opt == False, Quantitie.value could not be None. Value is requiered !')

                if vlen >= 2:
                    self.opt = {i: opt for i in range(vlen)}
                    self.value = {i: 0 for i in range(vlen)}
                    self.value.update(ps)
                    self.opt.update({i: False for i in list(ps.keys())})
                else:
                    self.opt = opt
                    self.value = 0

            else:
                raise TypeError('Unknown type for argument \'value\'')

        elif isinstance(opt, list) or isinstance(opt, dict) or isinstance(opt, np.ndarray):
            raise Exception('Not implemented yet...')

        else:
            raise TypeError('Unknown type for argument \'opt\'')

        self.parent = parent

    def __str__(self):
        return str(
            self.value)

    def __repr__(self):
        if isinstance(self.opt, bool):
            return '<microgrids.general.quantity.Quantity : (name:\'{0}\', ' \
                   'opt:{1}, vlen:{1})> \n'.format(self.name, self.opt, self.vlen)
        else:
            return '<microgrids.general.quantity.Quantity : (name:\'{0}\', ' \
                   'opt[0]:{1}, vlen:{1})> \n'.format(
                self.name, self.opt[0], self.vlen)

    def __float__(self):
        return float(self.value)


class Constraint:
    """
    Class that defines a constraint object, note that it can include many expressions
    (see examples).

    :param name: name of the constraint
    :param description: a description of the constraint
    :param active: False : non-active constraint, True:active
    :param exp: (list(str) or str) : expression or list of expressions of the constraint
    :param parent: (unit) : this constraint belongs to this unit

    **Examples**
        a sum::

            cst = Constraint(name='energyLimit', exp = \'quicksum([p[t] for t in range(TEND)]) < 10000\', description = 'constraint of energy limit')

        many constraints in a line::

            cst2 = Constraint(exp = 'p[t] <= pmax*u[t] for t in range(len(TEND))')

        desactivate/activate a Constraint::

            cst = Constraint(name='energyLimit', exp = \'quicksum([p[t] for t in range(TEND)]) < 10000\', description = 'constraint of energy limit')
            cst.active = False
            cst.active = True

    .. note::
        Make sure that all the modifications on Constraints are made before
        adding the unit to the Model (MGModel.addUnit()).

    """

    def __init__(self, exp, name='CST0', description='', active=True,
                 parent=None):
        self.name = name
        self.description = description
        self.exp = exp
        self.active = active
        self.parent = parent


class DynamicConstraint(Constraint):
    """
    Defining a constraint depending on the time.
        - Mandatory for PuLP
    """

    def __init__(self, exp_t, t_range='for t in time.I', name='DCST0', descritpion='',
                 active=True, parent=None):
        if t_range[0] == ' ':
            t_range = t_range[1:]
        exp = exp_t + ' ' + t_range
        Constraint.__init__(self, exp, name, descritpion, active, parent)
        self.exp_t = exp_t
        self.t_range = t_range


class ExternalConstraint(Constraint):
    """
    Defining a special type of constraint : the external constraint
        - This constraint does not translate a physical constraint
        - This constraint defines an external constraint, which could be relaxed

    """

    def __init__(self, exp, name='EQ0', description='', active=True, parent=None):
        Constraint.__init__(self, exp=exp, name=name, description=description, active=active,
                            parent=parent)


class Objective:
    """
     **Description**

     **Attributes**
          - name (str) :
          - description (str) :
          - active (bool) :
          - exp (str) :
          - coef (float) : weighted factor of the objective
          - parent (unit)
          - unit (str) : unit of the cost expression

     **Examples**

        Modification of the objective for the simple Thermal Unit::

            from microgrids.units.thermalunits import SimpleThermalUnit
            stu1 = SimpleThermalUnit(name='STU1', description = 'a simple thermal unit')
            stu1.cost.active = False  # this deactivate the default cost function
            stu1.cost2 = Objective(name = 'cost',
                exp = 'quicksum([{0}_c[0]*{0}_u[t] + {0}_c[1]*{0}_p[t] + {0}_c[2]*{0}_p[t]*{0}_p[t] for t in MG.I])'
                .format(stu1.name), parent = stu1)

        Adding a second objective function about CO2::

            stu1.CO2Obj = Objective(name = 'CO2Obj', exp = $An expression of C02 cost$, coef = $a weighted coef$,
            parent = stu1)

     .. note::
        Make sure that all the modifications on Objectives are made before
        adding the unit to the Model, otherwise, it won't be taken into account

     """

    def __init__(self, exp, name='OBJ0', description='', active=True, coef=1,
                 unit='s.u.', parent=None):
        self.name = name
        self.exp = exp
        self.description = description
        self.active = active
        self.coef = coef
        self.parent = parent
        self.unit = unit
