#! usr/bin/env python3
#  -*- coding: utf-8 -*-

import logging as lg

import numpy as np
from pulp import *

from .optim_elements import Quantity, Constraint, DynamicConstraint, Objective
from .time import TimeUnit
from .units import Unit
from ..energy.io.poles import FluxPole
from ..general.utils import draw_pareto

"""
    This module includes the optimization model formulated in LP or MILP
        - based on the package PuLP (LpProblem)
"""


class OptimisationModel(LpProblem):

    def __init__(self, name='optim_model'):
        """

        :param name: Name of your optimisation problem
        :type name:
        :return:
        :rtype:
        """
        LpProblem.__init__(self, name)
        self.verbose = 1
        self.objExp = ''
        self.units = {}

    def __setattr__(self, nameAtt, valAtt):
        """

        :param nameAtt:
        :type nameAtt:
        :param valAtt:
        :type valAtt:
        :return:
        :rtype:
        """
        object.__setattr__(self, nameAtt, valAtt)

    def addVar(self, unit):
        """

        :param unit:
        :type unit:
        """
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
                        if isinstance(q.ub, int) or isinstance(q.ub, float) or q.ub is None:
                            cmd = newName + '= LpVariable.dicts(name="{0}", indexs=v.keys(), lowBound=q.lb, ' \
                                            'upBound=q.ub, cat=cat)'.format(newName)
                        elif isinstance(q.ub, list):
                            cmd = newName + '= LpVariable.dicts(name="{0}", indexs=v.keys(), lowBound=q.lb, ' \
                                            'upBound=max(q.ub), cat=cat)'.format(newName)
                    elif isinstance(q.lb, list):
                        if isinstance(q.ub, int) or isinstance(q.ub, float) or q.ub is None:
                            cmd = newName + '= LpVariable.dicts(name="{0}", indexs=v.keys(), lowBound=min(q.lb), ' \
                                            'upBound=q.ub, cat=cat)'.format(newName)
                        elif isinstance(q.ub, list):
                            cmd = newName + '= LpVariable.dicts(name="{0}", indexs=v.keys(), lowBound=min(q.lb), ' \
                                            'upBound=max(q.ub), cat=cat)'.format(newName)
                    exec(cmd)

                elif isinstance(v, list):
                    if self.verbose:
                        print(('Adding variable : {0}'.format(newName)))
                    exec(newName + '=np.zeros(len(v))')

                    for i in range(len(opt)):
                        if opt[i]:
                            var_name = newName + '_{0}'.format(i)

                            if isinstance(q.lb, (int, float)) or q.lb is None:
                                if isinstance(q.ub, (int, float)) or q.ub is None:
                                    cmd = '{0} = LpVariable(name="{0}", lowBound=q.lb, upBound=q.ub, cat=cat)' \
                                        .format(var_name)

                                elif isinstance(q.ub, list):
                                    cmd = '{0} = LpVariable(name="{0}", lowBound=q.lb, upBound=max(q.ub), cat=cat)' \
                                        .format(var_name)
                                exec(cmd)

                            elif isinstance(q.lb, list):
                                if isinstance(q.ub, int) or isinstance(q.ub, float):
                                    cmd = '{0} = LpVariable(name="{0}", lowBound=min(q.lb), upBound=q.ub, cat=cat)' \
                                        .format(var_name)
                                elif isinstance(q.ub, list):
                                    cmd = '{0} = LpVariable(name="{0}", lowBound=min(q.lb), upBound=max(q.ub), ' \
                                          'cat=cat)'.format(var_name)
                                exec(cmd)

                        else:
                            cmd = "{0}[i] = v[i]".format(newName)
                            exec(cmd)

                elif isinstance(v, np.ndarray):
                    exec(newName + '={}')
                    if v.ndim == 1:
                        for i in range(len(opt)):
                            if opt[i]:
                                if self.verbose:
                                    print(('Adding variable : {0}[{1}]'.format(newName, i)))
                                var_name = newName + '_{0}'.format(i)
                                cmd_1 = '{0} = LpVariable(name="{0}", lowBound=q.lb, upBound=q.ub, cat=cat)' \
                                    .format(var_name)
                                exec(cmd_1)
                                cmd = '{0}[i] = LpProblem.addVariable(self,' + var_name + ')'.format(newName)
                                exec(cmd)
                            else:
                                if self.verbose:
                                    print(('Adding constant : {0} == {1}'.format(newName + '[' + str(i) + ']',
                                                                                 str(v[i]))))
                                cmd = newName + '[i] = v[i]'
                                exec(cmd)

                    elif v.ndim == 2:
                        for i in range(len(v)):
                            for j in range(len(v[i])):
                                if opt[i][j]:
                                    if self.verbose:
                                        print(('Adding variable : {0}[{1},{2}]'.format(newName, i, j)))
                                    var_name = newName + '_{0}_{1}'.format(i, j)
                                    cmd = '{0} = LpVariable(name="{0}", lowBound=q.lb, upBound=q.ub, cat=cat)' \
                                        .format(var_name)
                                    exec(cmd)
                                else:
                                    if self.verbose:
                                        print(('Adding constant : {0} == {1}'.format(
                                            newName + '[' + str(i) + ']' + '[' + str(j) + ']', str(v[i, j]))))
                                    cmd = newName + '[i,j] = v[i,j]'
                                    exec(cmd)

                    elif v.ndim == 3:
                        for i in range(len(v)):
                            for j in range(len(v[i])):
                                for k in range(len(v[i, j])):
                                    if opt[i, j, k]:
                                        if self.verbose:
                                            print(('Adding variable : {0}[{1},{2},{3}]'.format(newName, i, j, k)))
                                        var_name = newName + '_{0}_{1}_{2}'.format(i, j, k)
                                        cmd = '{0} = LpVariable(name= "{0}", lowBound=q.lb, upBound=q.ub, ' \
                                              'cat=cat)'.format(var_name)
                                        exec(cmd)

                                    else:
                                        if self.verbose:
                                            print(('Adding constant : {0} == {1}'.format(
                                                newName + '[' + str(i) + ',' + str(j) + ',' + str(k) + ']',
                                                str(v[i, j, k]))))
                                        cmd = newName + \
                                              '[i, j, k] = v[i, j, k]'
                                        exec(cmd)

                elif isinstance(v, float) or isinstance(v, int):
                    if opt:
                        if self.verbose:
                            print(('Adding variable : {0}'.format(newName)))
                        var_name = newName
                        cmd = var_name + '= LpVariable(name="' + var_name + '", lowBound=q.lb, upBound=q.ub, cat=cat)'
                        exec(cmd)
                    else:
                        if self.verbose:
                            print(('Adding constant : {0} == {1}'.format(newName, str(v))))
                        cmd = newName + '= v'
                        exec(cmd)

                else:
                    raise TypeError('Value type of the quantity {0} of unit {1} is unknown'.format(
                        getattr(unit, key).name, unit.name))

                # Adaptation when the bounds are lists (dynamic)
                if isinstance(q.lb, list):
                    time = q.parent.time
                    exp_t = '{0}[t] >= {1}[t]'.format(newName, q.lb)
                    newCst = unit.name + '_' + q.name + '_min'

                    if self.verbose:
                        print(('Adding constraint :' + newCst + ', exp = {0}'.format(exp_t)))

                    for t in time.I:
                        try:
                            self += exp_t, "{0}_{1}".format(newCst, t)
                        except TypeError:
                            Warning('Possible error')

                    q.lb = min(q.lb)

                if isinstance(q.ub, list):
                    time = q.parent.time
                    exp_t = '{0}[t] <= {1}[t]'.format(newName, q.ub)
                    newCst = unit.name + '_' + q.name + '_max'

                    if self.verbose:
                        print(('Adding constraint :' + newCst + ', exp = {0}'.format(exp_t)))

                    for t in time.I:
                        try:
                            self += exp_t, "{0}_{1}".format(newCst, t)
                        except TypeError:
                            Warning('Possible error')

                    q.ub = max(q.ub)

                globals()[newName] = eval(newName)

    def addCst(self, time, unit):
        """

        :param time:
        :type time:
        :param unit:
        :type unit:
        :return:
        :rtype:
        """
        for key in list(unit.__dict__.keys()):
            cst = getattr(unit, key)
            if isinstance(cst, Constraint) and cst.active:
                newCst = unit.name + '_' + cst.name
                exp = getattr(cst, 'exp')

                # Print the constraint expression
                if self.verbose:
                    print(('Adding constraint : {0} , exp = {1}'.format(newCst, exp)))

                if isinstance(cst, DynamicConstraint):
                    loop_exp = cst.t_range + ':\n'
                    loop_exp += '\ttry:\n'
                    loop_exp += '\t\tself += {0}, '.format(cst.exp_t) + "'{0}_{1}'.format(newCst, t)\n"
                    loop_exp += '\texcept TypeError:\n'
                    loop_exp += "\t\t Warning('Possible error')"
                    exec(loop_exp)

                else:
                    try:
                        self += eval(exp), newCst  # Add the constraint to the optimization model
                    except TypeError:
                        Warning('Possible error')

    def addObj(self, time, unit):
        """

        :param time:
        :type time:
        :param unit:
        :type unit:
        """
        for key in list(unit.__dict__.keys()):
            obj = getattr(unit, key)
            if isinstance(obj, Objective) and obj.active:
                oldObjExp = self.objExp
                if oldObjExp == '':
                    newObjExp = str(obj.coef) + '*(' + obj.exp + ')'
                else:
                    newObjExp = oldObjExp + ' + ' + \
                                str(obj.coef) + '*(' + obj.exp + ')'
                if self.verbose:
                    print(('Adding objective : {0}'.format(str(obj.coef) + '*(' + obj.exp + ')')))
                cmd = 'self.setObjective(LpAffineExpression(e=' + newObjExp + ', name="obj_name"))'
                exec(cmd)
                self.objExp = newObjExp

    def addUnit(self, time, *units):
        """

        :param time:
        :type time:
        :param units:
        :type units:
        """
        if not isinstance(time, TimeUnit):
            raise AttributeError('The first argument should be a TimeUnit instance.')

        for unit in units:
            if self.verbose:
                print(('\n### Adding Unit {0} to the model {1}'.format(unit.name, self.name)))
            self.addSubUnit(time, unit)
            self.addVar(unit)
            self.addCst(time, unit)
            self.addObj(time, unit)
            self.units[unit.name] = unit

    def addSubUnit(self, time, unit):
        """

        :param time:
        :type time:
        :param unit:
        :type unit:
        """
        for key in list(unit.__dict__.keys()):
            sub = getattr(unit, key)
            if isinstance(sub, Unit):
                self.addVar(sub)
                self.addCst(time, sub)
                self.addObj(time, sub)
                self.units[sub.name] = sub

    def addNode(self, time, *nodes):
        # TODO : function to check
        """

        :param time:
        :type time:
        :param nodes:
        :type nodes:
        """
        for node in nodes:
            for unit in node._connected_units:
                if unit not in list(self.units.values()):  # If unit not already in the model
                    self.addUnit(time, unit)  # Adding units to the model

            self.addUnit(time, node)
            self.addFluxConnection(time, '{0}_connection'.format(node.name), False, *node._poles_list)

            for c_node in node._connected_nodes:
                if c_node not in nodes:
                    lg.warning((
                               "Warning : {0} is connected to the node {1}, but is not in the list of nodes added "
                               "to the optimisation model.".format(c_node.name, node.name)))

    def addFluxConnection(self, time, name, excess, *argv):
        """
            Adding a Flux connexion.
            This function adds a constraint to the model that fixes the sum of all
            flux quantities to be null.
            Arguments argv* should be poles heriting from a flux pole.

            :param time:
            :type time:
            :param name:
            :type name:
            :param excess:
            :type excess:
            :param argv:
            :type argv:
            :return:
            :rtype:
        """
        if not isinstance(excess, bool):
            raise TypeError('''argument excess of the addFluxConnection
            method should be a bool''')
        exp_f = ''
        tmp_unit = Unit(name=name, description='abstract unit in order to \
        add connexion constraints to the model')

        if excess:
            tmp_unit.p_exc = Quantity(name='f_exc',
                                      description='excess flux',
                                      opt=True, vlen=time.LEN,
                                      lb=0, ub=1e100)
            tmp_unit.p_fault = Quantity(name='f_fault',
                                        description='deficit flux',
                                        opt=True, vlen=time.LEN,
                                        lb=0, ub=1e100)

            exp_f += name + '_f_exc[t] -' + name + '_f_fault[t]'

            tmp_unit.cost = Objective(name='excess_cost',
                                      exp='lpSum(['
                                          + name + '_f_exc[t]*1e3 + ' + name
                                          + '_f_fault[t]*1e3 for t in time.I])')

        for pole in argv:
            if not isinstance(pole, FluxPole):
                raise TypeError('Wrong Type of arguments,\
                arguments should be an FluxPole')
            if isinstance(pole[pole.flux], Quantity) and (pole.flux in pole):
                if pole[pole.sens] == 'in':
                    exp_f += '-' + pole[pole.flux].parent.name + \
                             '_' + pole[pole.flux].name + '[t]'
                elif pole[pole.sens] == 'out':
                    exp_f += '+' + pole[pole.flux].parent.name + \
                             '_' + pole[pole.flux].name + '[t]'

        exp_f += '==0'

        if exp_f[0] == '+':
            exp_f = exp_f[1:]
        tmp_unit._setattr('', DynamicConstraint(name='balance', exp_t=exp_f, t_range='for t in time.I'))

        self.addUnit(time, tmp_unit)
        return tmp_unit

    def solve_and_update(self, solver=None):
        """

        :param solver:
        :type solver:
        """
        print("\n - - - - - RUN OPTIMIZATION - - - - - ")
        self.solve(solver=solver)

        if LpStatus[self.status] == 'Optimal':
            print("\n - - - - - UPDATE RESULTS - - - - - ")
            self.updateUnits()
        else:
            lg.warning("Your optimization failed with status : {0}.".format(LpStatus[self.status]))

    def _run_multi_objectives(self, obj_1='', obj_2='', solver=None):
        """

        :param obj_1:
        :type obj_1:
        :param obj_2:
        :type obj_2:
        :param solver:
        :type solver:
        """
        nb_intervals = 5

        # Solve the problem for objective 1 to get the minimal value of obj_1
        print('\tLooking for minimal value for objective 1.')
        exec('self.setObjective(LpAffineExpression(e={0}, name="obj_name"))'.format(obj_1))
        self.solve(solver)
        obj_1_min = value(getattr(self, 'objective'))
        print('\tMinimal value for objective 1 found = {0}.'.format(obj_1_min))

        # Solve the problem for - (objective 1) to get the maximal value of obj_1
        print('\n\tLooking for maximal value for objective 1.')
        exec('self.setObjective(LpAffineExpression(e=-{0}, name="obj_name"))'.format(obj_1))
        self.solve(solver)
        obj_1_max = - value(getattr(self, 'objective'))
        print('\tMaximal value for objective 1 found = {0}.'.format(obj_1_max))

        # Solve the problem for objective 2 to get the minimal value of obj_2
        print('\n\tLooking for minimal value for objective 2.')
        exec('self.setObjective(LpAffineExpression(e={0}, name="obj_name"))'.format(obj_2))
        self.solve(solver)
        obj_2_min = value(getattr(self, 'objective'))
        print('\tMinimal value for objective 2 found = {0}.'.format(obj_2_min))

        # Solve the problem for - (objective 2) to get the maximal value of obj_2
        print('\n\tLooking for maximal value for objective 2.')
        exec('self.setObjective(LpAffineExpression(e=-{0}, name="obj_name"))'.format(obj_2))
        self.solve(solver)
        obj_2_max = - value(getattr(self, 'objective'))
        print('\tMaximal value for objective 2 found = {0}.'.format(obj_2_max))

        obj_1_values = []
        obj_2_values = []

        for alpha in range(nb_intervals + 1):
            print("\t\nRun for alpha = {0}".format(alpha))
            alpha /= nb_intervals * 100
            obj_exp = "{0} * ({1} - {2})/({3} - {2}) + (1 - {0}) * ({4} - {5})/({6} - {5})" \
                .format(alpha, obj_1, obj_1_min, obj_1_max, obj_2, obj_2_min, obj_2_max)
            exec('self.setObjective(LpAffineExpression(e=-{0}, name="obj_name"))'.format(obj_exp))
            self.solve_and_update(solver)

            obj_1_values.append(eval('value({0})'.format(obj_1)))
            obj_2_values.append(eval('value({0})'.format(obj_2)))

        print(obj_1_values)
        print(obj_1_min, obj_1_max)
        print("\n")
        print(obj_2_values)
        print(obj_2_min, obj_2_max)

        draw_pareto(obj_1_values, obj_2_values)

    def solve_multi_objectives_and_update(self, obj_1='', obj_2='', solver=None):
        """

        :param obj_1:
        :type obj_1:
        :param obj_2:
        :type obj_2:
        :param solver:
        :type solver:
        """
        print("\n - - - - - RUN MULTI-OBJECTIVES OPTIMIZATION - - - - - ")
        self._run_multi_objectives(obj_1=obj_1, obj_2=obj_2, solver=solver)

        if LpStatus[self.status] == 'Optimal':
            print("\n - - - - - UPDATE RESULTS - - - - - ")
            self.updateUnits()
        else:
            lg.warning("Your optimization failed with status : {0}.".format(LpStatus[self.status]))

    def updateUnits(self):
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
                        q.value = var_dict["{0}_{1}".format(self.units[u].name, q.name)].varValue
                    elif isinstance(v, list):
                        for i in range(len(opt)):
                            if q.opt[i]:
                                q.value[i] = var_dict[
                                    "{0}_{1}_{2}".format(self.units[u].name, q.name, i)].varValue
                    elif isinstance(v, np.ndarray):
                        if v.ndim == 1:
                            for i in range(len(opt)):
                                if q.opt[i]:
                                    exec('q.value[i] = self.variablesDict()["' + self.units[
                                        u].name + '_' + q.name + '_' + str(
                                        i) + '"].varValue')
                        elif v.ndim == 2:
                            for i in range(len(v)):
                                for j in range(len(v[i])):
                                    if q.opt[i, j]:
                                        q.value[i, j] = eval(
                                            'self.variablesDict()["' + self.units[
                                                u].name + '_' + q.name + '_' + str(
                                                i) + '_' + str(j) + '"].varValue')
                        elif v.ndim == 3:
                            for i in range(len(v)):
                                for j in range(len(v[i])):
                                    for k in range(len(v[i, j])):
                                        if q.opt[i, j, k]:
                                            q.value[i, j, k] = eval(
                                                'self.variableDict()["' + self.units[
                                                    u].name + '_' + q.name + '_' + str(
                                                    i) + '_' + str(j) + '_' + str(
                                                    k) + '"].varValue')
                    elif isinstance(v, dict):
                        for i in list(v.keys()):
                            if q.opt[i]:
                                try:
                                    q.value[i] = var_dict["{0}_{1}_{2}".format(self.units[u].name, q.name, i)].varValue
                                except:
                                    KeyError
