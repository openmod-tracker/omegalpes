#! usr/bin/env python3
#  -*- coding: utf-8 -*-

"""
    This module includes the optimization model formulated in LP or MILP :
        * Inheriting from LpProblem (from PuLp package)
        * Used to build the lp file :
            ~ Adding all optimization variables with bounds
            ~ Adding all optimization constraints
            ~ Adding all objectives
"""

import logging as lg

import numpy as np
from pulp import LpProblem, LpStatus, LpAffineExpression, LpVariable, lpSum

from ..optimisation.elements import Constraint, DynamicConstraint
from ..optimisation.elements import Objective
from ..optimisation.elements import Quantity
from ..optimisation.units import Unit
from ..time import TimeUnit

from ...energy.energy_nodes import EnergyNode


class OptimisationModel(LpProblem):
    """
    ** Description **
        This module includes the optimization model formulated in LP or MILP
        - based on the package PuLP (LpProblem)
    **

    """

    def __init__(self, name='optimisation_model'):
        """

        :param name: Name of your optimisation model (str)
        """
        LpProblem.__init__(self, name)
        self.verbose = 1
        self.objExp = ''
        self._units_to_add = []
        self.units = {}
        self.noOverlap = False

        self.cst_list = []
        self.lp_aff_exp_list = []
        self.obj_exp_list = []
        self.obj_constant = 0

    def add_cst(self, time, unit):
        """
        :param time: Time unit to set time parameters
        :type time: OMEGALPES.general.time.TimeUnit
        :param unit: General unit with constraint to add to the model
        :type unit: OMEGALPES.general.optimisation.units.Unit
        """
        for key in list(unit.__dict__.keys()):
            cst = getattr(unit, key)
            if isinstance(cst, Constraint) and cst.active:
                new_cst = unit.name + '_' + cst.name

                if new_cst not in self.cst_list:
                    exp = getattr(cst, 'exp')

                    # Print the constraint expression
                    if self.verbose:
                        print('Adding constraint : {0} , exp = {1}'
                              .format(new_cst, exp))

                    if isinstance(cst, DynamicConstraint):
                        loop_exp = "".join([cst.t_range, ':\n'
                                                         '\ttry:\n'
                                                         '\t\tself += {0}, '
                                                         ''.format(cst.exp_t),
                                            '"{0}_{1}".format(new_cst, t)\n'
                                            '\texcept TypeError:\n'
                                            '\t\tWarning("Possible error")'])
                        exec(loop_exp)

                    else:
                        try:
                            self += eval(exp), new_cst  # Add the constraint to
                            # the optimization model
                        except TypeError:
                            Warning('Possible error')

                    self.cst_list.append(new_cst)

    def add_nodes(self, *nodes):
        units_list = []

        for node in nodes:
            # Printing that the node is added to the optimization model
            if self.verbose:
                print_elem_add(elem=node, model=self)

            # Getting all units connected to the node
            units_list += get_all_units(node) + [node]

            #
            for unit in units_list:
                if unit not in self.units.values():
                    # Printing that the unit is added to the optimization model
                    if self.verbose:
                        print_elem_add(elem=unit, model=self)

                    self.add_var(unit)
                    self.units[unit.name] = unit

            # Checking if connected nodes are in the nodes' list
            for c_node in node._connected_nodes:
                check_nodes(c_node, node, nodes)

            node._set_power_balance()

        self.add_unit_cst_and_obj(nodes[0].time, *units_list)

        # Adding total objective to the optimisation model
        self.objective = create_objective(obj_exp_list=self.obj_exp_list,
                                          obj_constant=self.obj_constant,
                                          lp_aff_exp_list=self.lp_aff_exp_list)

    def add_obj(self, time, unit):
        """

        :param time:
        :type time:
        :param unit:
        :type unit:
        """
        for key in list(unit.__dict__.keys()):
            obj = getattr(unit, key)
            if isinstance(obj, Objective) and obj.active:
                obj_exp = getattr(obj, 'exp')
                sum_split = obj_exp.split('+')  # Split the objective by sums

                for e in sum_split:
                    multi_split = e.split(
                        '*')  # Split the objective by products
                    if len(multi_split) == 1:
                        if isinstance(eval(multi_split[0]), (int, float)):
                            self.obj_constant += eval(multi_split[0])
                        elif isinstance(eval(multi_split[0]),
                                        LpAffineExpression):
                            self.lp_aff_exp_list.append(eval(multi_split[0]))
                        else:
                            coeff = 1
                            var = eval(multi_split[0])
                    elif len(multi_split) == 2:
                        if isinstance(eval(multi_split[0]), (int, float)):
                            if isinstance(eval(multi_split[1]),
                                          LpAffineExpression):
                                self.lp_aff_exp_list.append(
                                    eval(multi_split[1]))
                            else:
                                coeff = eval(multi_split[0])
                                var = eval(multi_split[1])
                        elif isinstance(eval(multi_split[1]), (int, float)):
                            if isinstance(eval(multi_split[0]),
                                          LpAffineExpression):
                                self.lp_aff_exp_list.append(
                                    eval(multi_split[0]))
                            else:
                                coeff = eval(multi_split[1])
                                var = eval(multi_split[0])
                        else:
                            pass
                    else:
                        raise AttributeError(
                            'In your objective, exp should not have multiple '
                            'products a * b * c, but only a * b and is '
                            'actually {0}'.format(obj.exp))

                    try:
                        self.obj_exp_list.append((var, coeff))
                    except UnboundLocalError:
                        pass

                old_obj_exp = self.objExp
                if old_obj_exp == '':
                    new_obje_exp = str(obj.coef) + '*(' + obj.exp + ')'
                else:
                    new_obje_exp = old_obj_exp + ' + ' + \
                                   str(obj.coef) + '*(' + obj.exp + ')'
                if self.verbose:
                    print(('Adding objective : {0}'.format(
                        str(obj.coef) + '*(' + obj.exp + ')')))

                self.objExp = new_obje_exp

    def add_unit_cst_and_obj(self, time, *units):
        """ Adding the constraints and objectives of the unit list."""
        if not isinstance(time, TimeUnit):
            raise AttributeError(
                'The first argument should be a TimeUnit instance.')

        for unit in units:
            self.add_cst(time, unit)
            self.add_obj(time, unit)

    def add_var(self, unit):
        """ Adding the decision variables of the unit. """
        for key in list(unit.__dict__.keys()):
            q = getattr(unit, key)
            if isinstance(q, Quantity):
                new_name = unit.name + '_' + q.name
                v = getattr(q, 'value')
                opt = getattr(q, 'opt')

                if isinstance(v, dict):
                    if self.verbose:
                        print('Adding variable : {0}'.format(new_name))

                    exec(new_name + '={}')

                    if isinstance(q.lb, (int, float)) or q.lb is None:
                        if isinstance(q.ub, (int, float)) or q.ub is None:
                            cmd = new_name + '= LpVariable.dicts(name="{0}", ' \
                                             'indexs=v.keys(), ' \
                                             'lowBound=q.lb, upBound=q.ub, ' \
                                             'cat=q.vtype)'.format(new_name)

                        elif isinstance(q.ub, list):
                            cmd = new_name + '= LpVariable.dicts(name="{0}", ' \
                                             'indexs=v.keys(), ' \
                                             'lowBound=q.lb, upBound=max(' \
                                             'q.ub), cat=q.vtype)' \
                                .format(new_name)
                            unit.set_ub = DynamicConstraint(
                                exp_t=new_name + '[t] <= ' + str(q.ub) + '[t]',
                                name='set_ub', parent=unit)

                    elif isinstance(q.lb, list):
                        unit.set_lb = DynamicConstraint(
                            exp_t=new_name + '[t] >= ' + str(q.lb) + '[t]',
                            name='set_lb', parent=unit)

                        if isinstance(q.ub, int) or isinstance(q.ub,
                                                               float) or q.ub \
                                is None:
                            cmd = new_name + '= LpVariable.dicts(name="{0}", ' \
                                             'indexs=v.keys(), ' \
                                             'lowBound=min(q.lb), ' \
                                             'upBound=q.ub, ' \
                                             'cat=q.vtype)'.format(new_name)

                        elif isinstance(q.ub, list):
                            cmd = new_name + '= LpVariable.dicts(name="{0}", ' \
                                             'indexs=v.keys(), ' \
                                             'lowBound=min(q.lb), ' \
                                             'upBound=max(q.ub), cat=q.vtype)' \
                                .format(new_name)
                            unit.set_ub = DynamicConstraint(
                                exp_t=new_name + '[t] <= ' + str(q.ub) + '[t]',
                                name='set_ub', parent=unit)
                    else:
                        cmd = ''

                    exec(cmd)

                elif isinstance(v, list):
                    if self.verbose:
                        print(('Adding variable : {0}'.format(new_name)))
                    exec(new_name + '=np.zeros(len(v))')

                    for i in range(len(opt)):
                        if opt[i]:
                            var_name = new_name + '_{0}'.format(i)
                            cmd = '{0} = LpVariable(name="{0}", ' \
                                  'lowBound=q.lb, upBound=q.ub, ' \
                                  'cat=q.vtype)'.format(var_name)
                            exec(cmd)
                            print(opt)
                            print(v)
                        else:
                            cmd = "{0}[i] = v[i]".format(new_name)
                            exec(cmd)

                elif isinstance(v, np.ndarray):
                    exec(new_name + '={}')
                    if v.ndim == 1:
                        for i in range(len(opt)):
                            if opt[i]:
                                if self.verbose:
                                    print(('Adding variable : {0}[{1}]'.format(
                                        new_name, i)))
                                var_name = new_name + '_{0}'.format(i)
                                cmd = '{0} = LpVariable(name="{0}", ' \
                                      'lowBound=q.lb, upBound=q.ub, ' \
                                      'cat=q.vtype)'.format(var_name)
                                exec(cmd)
                            else:
                                if self.verbose:
                                    print(
                                        'Adding constant : {0} == {1}'.format(
                                            new_name + '[' + str(i) + ']',
                                            str(v[i])))
                                cmd = new_name + '[i] = v[i]'
                                exec(cmd)

                    elif v.ndim == 2:
                        for i in range(len(v)):
                            for j in range(len(v[i])):
                                if opt[i][j]:
                                    if self.verbose:
                                        print((
                                            'Adding variable : {0}[{1},'
                                            '{2}]'.format(new_name, i, j)))
                                    var_name = new_name + '_{0}_{1}'.format(i,
                                                                            j)
                                    cmd = '{0} = LpVariable(name="{0}", ' \
                                          'lowBound=q.lb, upBound=q.ub, ' \
                                          'cat=q.vtype)' \
                                        .format(var_name)
                                    exec(cmd)
                                else:
                                    if self.verbose:
                                        print((
                                            'Adding constant : {0} == {'
                                            '1}'.format(new_name +
                                                        '[' + str(i) + ']' +
                                                        '[' + str(j) + ']',
                                                        str(v[i, j]))))
                                    cmd = new_name + '[i,j] = v[i,j]'
                                    exec(cmd)

                    elif v.ndim == 3:
                        for i in range(len(v)):
                            for j in range(len(v[i])):
                                for k in range(len(v[i, j])):
                                    if opt[i, j, k]:
                                        if self.verbose:
                                            print(('Adding variable : {0}[{1},'
                                                   '{2}, {3}]'.format(new_name,
                                                                      i, j, k)))
                                        var_name = new_name + '_{0}_{1}_{2}' \
                                            .format(i, j, k)
                                        cmd = '{0} = LpVariable(name= "{0}", ' \
                                              'lowBound=q.lb, upBound=q.ub, ' \
                                              'cat=q.vtype)'.format(var_name)
                                        exec(cmd)

                                    else:
                                        if self.verbose:
                                            print('Adding constant : {0} == {1}'
                                                  .format(new_name +
                                                          '[' + str(i) + ','
                                                          + str(j) + ',' +
                                                          str(k) + ']',
                                                          str(v[i, j, k])))
                                        cmd = new_name + '[i, j, k] = ' \
                                                         'v[i, j, k]'
                                        exec(cmd)

                elif isinstance(v, float) or isinstance(v, int):
                    if opt:
                        if self.verbose:
                            print(('Adding variable : {0}'.format(new_name)))
                        var_name = new_name
                        cmd = var_name + '= LpVariable(name="' + var_name + \
                              '", lowBound=q.lb, upBound=q.ub, ' \
                              'cat=q.vtype)'
                        exec(cmd)
                    else:
                        if self.verbose:
                            print((
                                'Adding constant : {0} == {1}'.format(new_name,
                                                                      str(v))))
                        cmd = new_name + '= v'
                        exec(cmd)

                else:
                    raise TypeError(
                        'Value type of the quantity {0} of unit {1} is '
                        'unknown'.format(getattr(unit, key).name, unit.name))

                globals()[new_name] = eval(new_name)

    def update_units(self):
        """

        """
        var_dict = self.variablesDict()
        for u in list(self.units.keys()):
            print("Updating unit : {0}".format(self.units[u].name))
            for key in list(self.units[u].__dict__.keys()):
                q = getattr(self.units[u], key)
                if isinstance(q, Quantity):
                    print("\tQuantity : {0}".format(q.name))
                    v = getattr(q, 'value')
                    opt = getattr(q, 'opt')
                    if isinstance(v, (float, int)) and q.opt:
                        q.value = var_dict["{0}_{1}".format(self.units[u].name,
                                                            q.name)].varValue
                    elif isinstance(v, list):
                        for i, _ in enumerate(opt):
                            if q.opt[i]:
                                q.value[i] = var_dict[
                                    "{0}_{1}_{2}".format(self.units[u].name,
                                                         q.name, i)].varValue
                    elif isinstance(v, np.ndarray):
                        if v.ndim == 1:
                            for i, _ in enumerate(opt):
                                if q.opt[i]:
                                    exec('q.value[i] = self.variablesDict()["' +
                                         self.units[u].name + '_' + q.name +
                                         '_' + str(i) + '"].varValue')
                        elif v.ndim == 2:
                            for i, _ in enumerate(v):
                                for j, _ in enumerate(v[i]):
                                    if q.opt[i, j]:
                                        q.value[i, j] = eval(
                                            'self.variablesDict()["' +
                                            self.units[u].name + '_' + q.name
                                            + '_' + str(i) + '_' + str(j) +
                                            '"].varValue')
                        elif v.ndim == 3:
                            for i, _ in enumerate(v):
                                for j, _ in enumerate(v[i]):
                                    for k, _ in enumerate(v[i, j]):
                                        if q.opt[i, j, k]:
                                            q.value[i, j, k] = eval(
                                                'self.variableDict()["' +
                                                self.units[u].name + '_' +
                                                q.name + '_' + str(i) + '_' +
                                                str(j) + '_' + str(k) +
                                                '"].varValue')
                    elif isinstance(v, dict):
                        for i in list(v.keys()):
                            if q.opt[i]:
                                try:
                                    q.value[i] = var_dict[
                                        "{0}_{1}_{2}".format(self.units[u].name,
                                                             q.name,
                                                             i)].varValue
                                except KeyError:
                                    pass

    def solve_and_update(self, solver=None):
        """

        :param solver:
        :type solver:
        """
        print("\n - - - - - RUN OPTIMIZATION - - - - - ")
        if solver is None:
            self.solve(solver=solver, use_mps=False)
        else:
            self.solve(solver=solver)

        if LpStatus[self.status] == 'Optimal':
            print("\n - - - - - UPDATE RESULTS - - - - - ")
            self.update_units()
        else:
            lg.warning("Your optimization failed with status : %s.",
                       LpStatus[self.status])


def check_nodes(c_node, node, nodes):
    if c_node not in nodes:
        lg.warning((
            "Warning : %s is connected to the node %s, but "
            "is not in the list of nodes added to the "
            "optimisation model.", c_node.name, node.name))


def create_objective(obj_exp_list, obj_constant, lp_aff_exp_list):
    objective_affine_expression = LpAffineExpression(name='total_objective',
                                                     e=obj_exp_list,
                                                     constant=obj_constant)

    for lp_aff_exp in lp_aff_exp_list:
        objective_affine_expression.addInPlace(lp_aff_exp)

    return objective_affine_expression


def get_all_units(node):
    units_list = node._connected_units
    for u in units_list:
        try:
            parent = getattr(u, 'parent')
            if isinstance(parent, Unit) and parent not in units_list:
                units_list.append(parent)
        except AttributeError:
            pass

        try:
            for key in list(u.__dict__.keys()):
                child = getattr(u, key)
                if isinstance(child, Unit) and child not in units_list:
                    units_list.append(child)
        except AttributeError:
            pass

    return units_list


def print_elem_add(elem, model):
    if isinstance(elem, EnergyNode):
        print('\n### Adding Node {0} to the model {1}'.format(elem.name,
                                                              model.name))
    elif isinstance(elem, Unit):
        print('\n### Adding Unit {0} to the model {1}'.format(elem.name,
                                                              model.name))
    else:
        lg.warning("The element %s cannot be printed.", elem)
