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
from pulp import LpProblem, LpStatus, LpVariable, lpSum, LpAffineExpression
from ..optimisation.elements import Quantity
from ..optimisation.elements import Constraint, DynamicConstraint
from ..optimisation.elements import Objective
from ..optimisation.units import Unit
from ..time import TimeUnit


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
                newCst = unit.name + '_' + cst.name

                if newCst not in self.cst_list:
                    exp = getattr(cst, 'exp')

                    # Print the constraint expression
                    if self.verbose:
                        print(('Adding constraint : {0} , exp = {1}'.format(
                            newCst, exp)))

                    if isinstance(cst, DynamicConstraint):
                        loop_exp = "".join([cst.t_range, ':\n'
                                                         '\ttry:\n'
                                                         '\t\tself += {0}, '
                                                         ''.format(
                            cst.exp_t),
                                            '"{0}_{1}".format(newCst, t)\n'
                                            '\texcept TypeError:\n'
                                            '\t\tWarning("Possible error")'])
                        exec(loop_exp)

                    else:
                        try:
                            self += eval(
                                exp), newCst  # Add the constraint to the
                            # optimization model
                        except TypeError:
                            Warning('Possible error')

                    self.cst_list.append(newCst)

    def add_nodes(self, *nodes):
        units_list = []

        for node in nodes:
            if self.verbose:
                print((
                    '\n### Adding Node {0} to the model {1}'.format(node.name,
                                                                    self.name)))

            units_list += self.get_all_units(node) + [node]
            for unit in units_list:
                if unit not in self.units.values():
                    if self.verbose:
                        print(('\n### Adding Unit {0} to the model {1}'.format(
                            unit.name, self.name)))
                    self.add_var(unit)
                    self.units[unit.name] = unit

            for c_node in node._connected_nodes:
                if c_node not in nodes:
                    lg.warning((
                        "Warning : {0} is connected to the node {1}, but is "
                        "not in the list of nodes added "
                        "to the optimisation model.".format(c_node.name,
                                                            node.name)))

            node._set_power_balance()

        self.add_unit_cst_and_obj(nodes[0].time, *units_list)

        # Adding total objective to the optimisation model
        objective_affine_expression = LpAffineExpression(name='total_objective',
            e=self.obj_exp_list, constant=self.obj_constant)
        for lp_aff_exp in self.lp_aff_exp_list:
            objective_affine_expression.addInPlace(lp_aff_exp)

        self.objective = objective_affine_expression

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
                            'products '
                            'a * b * c, but only a * b and is actually {'
                            '0}'.format(
                                obj.exp))

                    try:
                        self.obj_exp_list.append((var, coeff))
                    except UnboundLocalError:
                        pass

                oldObjExp = self.objExp
                if oldObjExp == '':
                    newObjExp = str(obj.coef) + '*(' + obj.exp + ')'
                else:
                    newObjExp = oldObjExp + ' + ' + \
                                str(obj.coef) + '*(' + obj.exp + ')'
                if self.verbose:
                    print(('Adding objective : {0}'.format(
                        str(obj.coef) + '*(' + obj.exp + ')')))

                self.objExp = newObjExp

    def add_unit_cst_and_obj(self, time, *units):
        if not isinstance(time, TimeUnit):
            raise AttributeError(
                'The first argument should be a TimeUnit instance.')

        for unit in units:
            self.add_cst(time, unit)
            self.add_obj(time, unit)

    def add_var(self, unit):
        for key in list(unit.__dict__.keys()):
            q = getattr(unit, key)
            if isinstance(q, Quantity):
                newName = unit.name + '_' + q.name
                v = getattr(q, 'value')
                opt = getattr(q, 'opt')
                cat = getattr(q, 'vtype')

                if isinstance(v, dict):
                    if self.verbose:
                        print('Adding variable : {0}'.format(newName))
                    exec(newName + '={}')

                    if isinstance(q.lb, (int, float)) or q.lb is None:
                        if isinstance(q.ub, (int, float)) or q.ub is None:
                            cmd = newName + '= LpVariable.dicts(name="{0}", ' \
                                            'indexs=v.keys(), ' \
                                            'lowBound=q.lb, upBound=q.ub, ' \
                                            'cat=cat)'.format(
                                newName)

                        elif isinstance(q.ub, list):
                            cmd = newName + '= LpVariable.dicts(name="{0}", ' \
                                            'indexs=v.keys(), ' \
                                            'lowBound=q.lb, upBound=max(' \
                                            'q.ub), cat=cat)' \
                                .format(newName)
                            unit.set_ub = DynamicConstraint(
                                exp_t=newName + '[t] <= ' + str(q.ub) + '[t]',
                                name='set_ub', parent=unit)

                    elif isinstance(q.lb, list):
                        unit.set_lb = DynamicConstraint(
                            exp_t=newName + '[t] >= ' + str(q.lb) + '[t]',
                            name='set_lb', parent=unit)

                        if isinstance(q.ub, int) or isinstance(q.ub,
                                                               float) or q.ub\
                                is None:
                            cmd = newName + '= LpVariable.dicts(name="{0}", ' \
                                            'indexs=v.keys(), ' \
                                            'lowBound=min(q.lb), ' \
                                            'upBound=q.ub, cat=cat)' \
                                .format(newName)

                        elif isinstance(q.ub, list):
                            cmd = newName + '= LpVariable.dicts(name="{0}", ' \
                                            'indexs=v.keys(), ' \
                                            'lowBound=min(q.lb), upBound=max(' \
                                            'q.ub), cat=cat)' \
                                .format(newName)
                            unit.set_ub = DynamicConstraint(
                                exp_t=newName + '[t] <= ' + str(q.ub) + '[t]',
                                name='set_ub', parent=unit)
                    else:
                        cmd = ''

                    exec(cmd)

                elif isinstance(v, list):
                    if self.verbose:
                        print(('Adding variable : {0}'.format(newName)))
                    exec(newName + '=np.zeros(len(v))')

                    for i in range(len(opt)):
                        if opt[i]:
                            var_name = newName + '_{0}'.format(i)
                            cmd = '{0} = LpVariable(name="{0}", ' \
                                  'lowBound=q.lb, upBound=q.ub, ' \
                                  'cat=cat)'.format(var_name)
                            exec(cmd)
                            print(opt)
                            print(v)
                        else:
                            cmd = "{0}[i] = v[i]".format(newName)
                            exec(cmd)

                elif isinstance(v, np.ndarray):
                    exec(newName + '={}')
                    if v.ndim == 1:
                        for i in range(len(opt)):
                            if opt[i]:
                                if self.verbose:
                                    print(('Adding variable : {0}[{1}]'.format(
                                        newName, i)))
                                var_name = newName + '_{0}'.format(i)
                                cmd = '{0} = LpVariable(name="{0}", ' \
                                      'lowBound=q.lb, upBound=q.ub, ' \
                                      'cat=cat)'.format(var_name)
                                exec(cmd)
                            else:
                                if self.verbose:
                                    print(
                                        ('Adding constant : {0} == {1}'.format(
                                            newName + '[' + str(i) + ']',
                                            str(v[i]))))
                                cmd = newName + '[i] = v[i]'
                                exec(cmd)

                    elif v.ndim == 2:
                        for i in range(len(v)):
                            for j in range(len(v[i])):
                                if opt[i][j]:
                                    if self.verbose:
                                        print((
                                              'Adding variable : {0}[{1},'
                                              '{2}]'.format(
                                                  newName, i,
                                                  j)))
                                    var_name = newName + '_{0}_{1}'.format(i, j)
                                    cmd = '{0} = LpVariable(name="{0}", ' \
                                          'lowBound=q.lb, upBound=q.ub, ' \
                                          'cat=cat)' \
                                        .format(var_name)
                                    exec(cmd)
                                else:
                                    if self.verbose:
                                        print((
                                        'Adding constant : {0} == {1}'.format(
                                            newName + '[' + str(
                                                i) + ']' + '[' + str(j) + ']',
                                            str(v[i, j]))))
                                    cmd = newName + '[i,j] = v[i,j]'
                                    exec(cmd)

                    elif v.ndim == 3:
                        for i in range(len(v)):
                            for j in range(len(v[i])):
                                for k in range(len(v[i, j])):
                                    if opt[i, j, k]:
                                        if self.verbose:
                                            print((
                                            'Adding variable : {0}[{1},{2},'
                                            '{3}]'.format(
                                                newName, i, j, k)))
                                        var_name = newName + '_{0}_{1}_{' \
                                                             '2}'.format(
                                            i, j, k)
                                        cmd = '{0} = LpVariable(name= "{0}", ' \
                                              'lowBound=q.lb, upBound=q.ub, ' \
                                              'cat=cat)'.format(var_name)
                                        exec(cmd)

                                    else:
                                        if self.verbose:
                                            print((
                                            'Adding constant : {0} == {'
                                            '1}'.format(
                                                newName + '[' + str(
                                                    i) + ',' + str(
                                                    j) + ',' + str(
                                                    k) + ']',
                                                str(v[i, j, k]))))
                                        cmd = newName + \
                                              '[i, j, k] = v[i, j, k]'
                                        exec(cmd)

                elif isinstance(v, float) or isinstance(v, int):
                    if opt:
                        if self.verbose:
                            print(('Adding variable : {0}'.format(newName)))
                        var_name = newName
                        cmd = var_name + '= LpVariable(name="' + var_name + \
                              '", lowBound=q.lb, upBound=q.ub, cat=cat)'
                        exec(cmd)
                    else:
                        if self.verbose:
                            print((
                                  'Adding constant : {0} == {1}'
                                      .format(newName, str(v))))
                        cmd = newName + '= v'
                        exec(cmd)

                else:
                    raise TypeError(
                        'Value type of the quantity {0} of unit {1} is '
                        'unknown'.format(
                            getattr(unit, key).name, unit.name))

                globals()[newName] = eval(newName)

    def get_all_units(self, node):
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
                        for i in range(len(opt)):
                            if q.opt[i]:
                                q.value[i] = var_dict[
                                    "{0}_{1}_{2}".format(self.units[u].name,
                                                         q.name, i)].varValue
                    elif isinstance(v, np.ndarray):
                        if v.ndim == 1:
                            for i in range(len(opt)):
                                if q.opt[i]:
                                    exec('q.value[i] = self.variablesDict()["' +
                                         self.units[
                                             u].name + '_' + q.name + '_' + str(
                                        i) + '"].varValue')
                        elif v.ndim == 2:
                            for i in range(len(v)):
                                for j in range(len(v[i])):
                                    if q.opt[i, j]:
                                        q.value[i, j] = eval(
                                            'self.variablesDict()["' +
                                            self.units[
                                                u].name + '_' + q.name + '_'
                                            + str(
                                                i) + '_' + str(
                                                j) + '"].varValue')
                        elif v.ndim == 3:
                            for i in range(len(v)):
                                for j in range(len(v[i])):
                                    for k in range(len(v[i, j])):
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
            lg.warning("Your optimization failed with status : {0}.".format(
                LpStatus[self.status]))
