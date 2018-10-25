#! usr/bin/env python3
#  -*- coding: utf-8 -*-

import datetime
from pulp import LpContinuous

"""
    This module includes the optimization elements (decision variables,
    constraints and objectives) formulated in LP or MILP :

        - Quantity : related to the decision variable or parameter
        - Constraint : related to the optimization problem constraints
        - Objective : related to the objective function
"""


class Quantity:
    """"
    **Description**
        Class that defines what is a quantity.

    **Attributes**
        - name (str) : the name of the quantity

        - description (str) :  a description of the meaning of the quantity

        - vtype (PuLP) : the variable type, depending on PuLP :
                * LpBinary (binary variable)
                * LpInteger (integer variable)
                * LpContinuous (continuous variable)

        - vlen (int) : size of the variable

        - unit (str) : unit of the quantity

        - opt (binary) :
                * True: this is an optimization variable
                * False: this is a constant

        - value (float, list, dict) : value (unused if opt=True)

        - ub, lb : upper and lower bounds

        - parent (Unit) : the quantity belongs to this unit

    .. note::
        Make sure that all the modifications on Quantities are made before
        adding the unit to the Model
    """

    def __init__(self, name="var0", opt=True, unit="s.u", vlen=None,
                 value=None, ps=None, description="", vtype=LpContinuous,
                 lb=None, ub=None, parent=None):

        self.name = name
        if vlen is None:
            try:
                vlen = len(value)
            except TypeError:
                vlen = 1

        if parent is None:
            print(
                ('Warning : Parent argument of {0} is None'.format(self.name)))

        self.vlen = vlen
        self.description = description
        self.unit = unit
        self.lb = lb
        self.ub = ub
        self.vtype = vtype
        self.value = {}
        ps = ps or {}

        if not isinstance(vlen, int):
            raise TypeError('vlen should be of type int !')

        if isinstance(opt, bool):

            if isinstance(value, (int, float)):
                self.opt = opt
                if value:
                    self.opt = False
                if vlen <= 1:
                    self.value = value
                else:
                    raise ValueError(
                        'value\'s size is given as vlen = {0}, but the value '
                        'is actually a {1}'.format(vlen, type(value)))

            elif isinstance(value, list):
                if value:
                    self.opt = []
                    for i in range(vlen):
                        self.opt.append(False)
                if len(value) == vlen:
                    self.value = value
                else:
                    raise ValueError(
                        'value\'s size ({0}) should be vlen ({1})'.format(
                            len(value), vlen))

            elif isinstance(value, dict):
                if isinstance((list(value.values())[i]
                               for i in range(0, len(value))), float or int):
                    # At least one value of the dict is specified
                    self.opt = {}
                    self.opt.update({i: False for i in list(value.keys())})
                    print('At least one value is specified in the dict '
                          'value : the opt parameter is set as a dict of '
                          'False with the value keys')
                else:
                    self.opt = {}
                    self.opt.update({i: opt for i in list(value.keys())})
                if len(value) == vlen:
                    self.value = value
                else:
                    raise ValueError(
                        'value\'s size ({0}) should be vlen ({1})'.format(
                            len(value), vlen))

            elif value is None:
                if not opt:
                    print(
                        'Warning If the Quantity.opt == False, Quantity.value '
                        'could not be '
                        'None. Value is required !')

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

        elif isinstance(opt, (list, dict)):
            raise Exception('Not implemented yet...')

        else:
            raise TypeError('Unknown type for argument \'opt\'')

        self.parent = parent

    def __str__(self):
        return str(self.value)

    def __repr__(self):
        if isinstance(self.opt, bool):
            exp = '<OMEGALPES.general.optimisation.elements.Quantity : (' \
                  'name:\'{0}\', opt:{1}, vlen:{1})> \n'.format(self.name,
                                                                self.opt,
                                                                self.vlen)
        elif isinstance(self.opt, list):
            exp = '<OMEGALPES.general.optimisation.elements.Quantity : (' \
                  'name:\'{0}\', opt[0]:{1}, vlen:{2})> \n'.format(self.name,
                                                                   self.opt[0],
                                                                   self.vlen)

        elif isinstance(self.opt, dict):
            exp = '<OMEGALPES.general.optimisation.elements.Quantity : (' \
                  'name:\'{0}\', opt:{1}, vlen:{2})> \n'.format(self.name,
                                                            list(
                                                            self.opt.values()),
                                                            self.vlen)
        return exp

    def __float__(self):
        return float(self.value)


class Constraint:
    """
    **Description**
        Class that defines a constraint object

    **Attributes**
        - name: name of the constraint
        - description: a description of the constraint
        - active:
            * False = non-active constraint
            * True = active constraint
        - exp: (str) : expression of the constraint
        - parent: (unit) : this constraint belongs to this unit

    .. note::
        Make sure that all the modifications on Constraints are made before
        adding the unit to the Model (OptimisationModel.addUnit()).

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
    ** Description **
        Defining a constraint depending on the time.
            - NB : Mandatory for PuLP
    """

    def __init__(self, exp_t, t_range='for t in time.I', name='DCST0',
                 description='dynamic constraint', active=True, parent=None):
        """

        :param exp_t: constraint expression time-dependant (str)
        :param t_range: time range defining when the constraint is set (str)
        :param name: name of the constraint (str)
        :param description: description of the constraint (str)
        :param active: is the constraint activated or deactivated (bool)
        :param parent: unit containing the constraint
        """
        if t_range[0] == ' ':
            t_range = t_range[1:]
        exp = exp_t + ' ' + t_range

        Constraint.__init__(self, exp, name, description, active, parent)

        self.exp_t = exp_t
        self.t_range = t_range


class ExternalConstraint(Constraint):
    """
    ** Description **
        Defining a special type of constraint : the external constraint
            - This constraint does not translate a physical constraint
            - This constraint defines an external constraint, which could be
            relaxed

    """

    def __init__(self, exp, name='ExCST0', description='', active=True,
                 parent=None):
        Constraint.__init__(self, exp, name, description, active, parent)

    def deactivate_constraint(self):
        """
            An external constraint can be deactivated :
                - To compare scenarios
                - To try a less constrained problem
        """
        self.active = False


class ExtDynConstraint(DynamicConstraint, ExternalConstraint):
    """
    ** Description **
        Defining a constraint both external and dynamic
            see: DynamicConstraint, ExternalConstraint
    """

    def __init__(self, exp_t, t_range, name='EDCST0', active=True,
                 description='Non-physical and dynamic constraint',
                 parent=None):
        ExternalConstraint.__init__(self, exp='', name=name,
                                    description=description,
                                    active=active, parent=None)
        DynamicConstraint.__init__(self, exp_t=exp_t, t_range=t_range,
                                   name=name,
                                   description=description, active=active,
                                   parent=parent)


class HourlyDynamicConstraint(DynamicConstraint):
    """
    ** Description **
        Class that defines an dynamic contraint for a time range

        Ex : Constraint applying between 7am and 10pm

        ex_cst = HourlyDynamicConstraint(exp_t, time, init_h=7, final_h=22,
                                         name='ex_cst')

    **Attributes**
        - name (str) : name of the constraint
        - exp_t (str) : expression of the constraint
        - init_h (int) : hour of beginning of the constraint [0-23]
        - final_h (int) : hour of end of the constraint [1-24]
        - description (str) : description of the constraint
        - active (bool) : defines if the constraint is active or not
        - parent (Unit) : parent of the constraint
    """

    def __init__(self, exp_t, time, init_h: int = 0, final_h: int = 24,
                 name='HDCST0', description='hourly dynamic constraint',
                 active=True, parent=None):

        if init_h > final_h:
            raise ValueError('final_h {0} should be greater than init_h '
                             '{1}'.format(final_h, init_h))
        if final_h > 24:
            raise ValueError('final_h {} should be lower than '
                             '24'.format(final_h))

        index_list = []  # Initialize the list of index

        # For all days in the time periods, select the hour range
        for day in time.get_days:
            starting_date = datetime.datetime(year=day.year, month=day.month,
                                              day=day.day, hour=init_h)

            if final_h == 24:
                end = day + datetime.timedelta(days=1)

            else:
                end = datetime.datetime(year=day.year, month=day.month,
                                        day=day.day, hour=final_h)

            try:
                index_date = time.get_index_for_date_range(
                    starting_date=starting_date, end=end)
                index_list += index_date

            except ValueError:
                pass  # Exception when no values for the last day for instance

        t_range = 'for t in {}'.format(index_list)

        DynamicConstraint.__init__(self, exp_t, t_range=t_range, name=name,
                                   description=description, active=active,
                                   parent=parent)


class Objective:
    """
     **Description**
        Class that defines an optimisation objective

     **Attributes**
          - name (str) :
          - description (str) :
          - active (bool) :
          - exp (str) :
          - coef (float) : weighted factor of the objective
          - parent (unit)
          - unit (str) : unit of the cost expression

     .. note::
        Make sure that all the modifications on Objectives are made before
        adding the unit to the OptimisationModel, otherwise, it won't be taken
        into account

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
