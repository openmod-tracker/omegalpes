#! usr/bin/env python3
#  -*- coding: utf-8 -*-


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
        self.units = {}
        self.noOverlap = False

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
                exp = getattr(cst, 'exp')

                # Print the constraint expression
                if self.verbose:
                    print(('Adding constraint : {0} , exp = {1}'.format(newCst, exp)))

                if isinstance(cst, DynamicConstraint):
                    loop_exp = cst.t_range + ':\n'
                    loop_exp += '\ttry:\n'
                    loop_exp += '\t\tself += {0}, '.format(cst.exp_t) \
                                + "'{0}_{1}'.format(newCst, t)\n"
                    loop_exp += '\texcept TypeError:\n'
                    loop_exp += "\t\t Warning('Possible error')"
                    exec(loop_exp)

                else:
                    try:
                        self += eval(exp), newCst  # Add the constraint to the optimization model
                    except TypeError:
                        Warning('Possible error')

    def add_nodes(self, *nodes):
        for node in nodes:
            if self.verbose:
                print(('\n### Adding Node {0} to the model {1}'.format(node.name, self.name)))

            self.add_unit_var(*node._connected_units)
            self.add_unit_cst_and_obj(node.time, *node._connected_units)

            node._set_power_balance()
            self.add_unit(node.time, node)

            for c_node in node._connected_nodes:
                if c_node not in nodes:
                    lg.warning((
                        "Warning : {0} is connected to the node {1}, but is not in the list of nodes added "
                        "to the optimisation model.".format(c_node.name, node.name)))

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

    def add_parent_unit_var(self, unit):
        try:
            parent = unit._parent

            # Add all sub-units for the parent unit
            for key in list(parent.__dict__.keys()):
                sub = getattr(parent, key)
                if isinstance(sub, Unit):
                    if sub not in self.units.values() and sub != unit:
                        if self.verbose:
                            print(('\n### Adding Unit {0} to the model {1}'.format(sub.name, self.name)))
                        self.add_var(sub)
                        self.units[sub.name] = sub

            # Then add the parent
            if isinstance(parent, Unit):
                if parent not in self.units.values():
                    if self.verbose:
                        print(('\n### Adding Unit {0} to the model {1}'.format(parent.name, self.name)))
                    self.add_var(parent)
                    self.units[parent.name] = parent

        except AttributeError:
            pass

    def add_parent_cst_and_obj(self, time, unit):
        if not isinstance(time, TimeUnit):
            raise AttributeError('The first argument should be a TimeUnit instance.')
        try:
            parent = unit._parent

            # Add all sub-units for the parent unit
            for key in list(parent.__dict__.keys()):
                sub = getattr(parent, key)
                if isinstance(sub, Unit):
                    self.add_cst(time, sub)
                    self.add_obj(time, sub)

            # Then add the parent
            if isinstance(parent, Unit):
                self.add_cst(time, parent)
                self.add_obj(time, parent)

        except AttributeError:
            pass

    def add_unit_var(self, *units):
        for unit in units:
            if unit not in self.units.values():
                if self.verbose:
                    print(('\n### Adding Unit {0} to the model {1}'.format(unit.name, self.name)))
                self.add_parent_unit_var(unit)
                self.add_var(unit)
                self.units[unit.name] = unit

    def add_unit_cst_and_obj(self, time, *units):
        if not isinstance(time, TimeUnit):
            raise AttributeError('The first argument should be a TimeUnit instance.')

        for unit in units:
            self.add_parent_cst_and_obj(time, unit)
            self.add_cst(time, unit)
            self.add_obj(time, unit)

    def add_unit(self, time, *units):
        if not isinstance(time, TimeUnit):
            raise AttributeError('The first argument should be a TimeUnit instance.')

        for unit in units:
            if self.verbose:
                print(('\n### Adding Unit {0} to the model {1}'.format(unit.name, self.name)))
            if unit not in self.units.values():
                self.add_var(unit)
                self.add_cst(time, unit)
                self.add_obj(time, unit)
                self.units[unit.name] = unit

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
                            cmd = newName + '= LpVariable.dicts(name="{0}", indexs=v.keys(), ' \
                                            'lowBound=q.lb, upBound=q.ub, cat=cat)'.format(newName)

                        elif isinstance(q.ub, list):
                            cmd = newName + '= LpVariable.dicts(name="{0}", indexs=v.keys(), ' \
                                            'lowBound=q.lb, upBound=max(q.ub), cat=cat)' \
                                .format(newName)
                            unit.ub = DynamicConstraint(exp_t=newName + '[t] <= ' + q.ub + '[t]',
                                                        name='ub', parent=unit)

                    elif isinstance(q.lb, list):
                        unit.lb = DynamicConstraint(exp_t=newName + '[t] >= ' + q.lb + '[t]',
                                                    name='lb', parent=unit)

                        if isinstance(q.ub, int) or isinstance(q.ub, float) or q.ub is None:
                            cmd = newName + '= LpVariable.dicts(name="{0}", indexs=v.keys(), ' \
                                            'lowBound=min(q.lb), upBound=q.ub, cat=cat)' \
                                .format(newName)

                        elif isinstance(q.ub, list):
                            cmd = newName + '= LpVariable.dicts(name="{0}", indexs=v.keys(), ' \
                                            'lowBound=min(q.lb), upBound=max(q.ub), cat=cat)' \
                                .format(newName)
                            unit.ub = DynamicConstraint(exp_t=newName + '[t] <= ' + q.ub + '[t]',
                                                        name='ub', parent=unit)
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
                            cmd = '{0} = LpVariable(name="{0}", lowBound=q.lb, upBound=q.ub, ' \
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
                                    print(('Adding variable : {0}[{1}]'.format(newName, i)))
                                var_name = newName + '_{0}'.format(i)
                                cmd = '{0} = LpVariable(name="{0}", lowBound=q.lb, upBound=q.ub, ' \
                                      'cat=cat)'.format(var_name)
                                exec(cmd)
                            else:
                                if self.verbose:
                                    print(('Adding constant : {0} == {1}'.format(
                                        newName + '[' + str(i) + ']',
                                        str(v[i]))))
                                cmd = newName + '[i] = v[i]'
                                exec(cmd)

                    elif v.ndim == 2:
                        for i in range(len(v)):
                            for j in range(len(v[i])):
                                if opt[i][j]:
                                    if self.verbose:
                                        print(('Adding variable : {0}[{1},{2}]'.format(newName, i,
                                                                                       j)))
                                    var_name = newName + '_{0}_{1}'.format(i, j)
                                    cmd = '{0} = LpVariable(name="{0}", lowBound=q.lb, upBound=q.ub, cat=cat)' \
                                        .format(var_name)
                                    exec(cmd)
                                else:
                                    if self.verbose:
                                        print(('Adding constant : {0} == {1}'.format(
                                            newName + '[' + str(i) + ']' + '[' + str(j) + ']',
                                            str(v[i, j]))))
                                    cmd = newName + '[i,j] = v[i,j]'
                                    exec(cmd)

                    elif v.ndim == 3:
                        for i in range(len(v)):
                            for j in range(len(v[i])):
                                for k in range(len(v[i, j])):
                                    if opt[i, j, k]:
                                        if self.verbose:
                                            print(('Adding variable : {0}[{1},{2},{3}]'.format(
                                                newName, i, j, k)))
                                        var_name = newName + '_{0}_{1}_{2}'.format(i, j, k)
                                        cmd = '{0} = LpVariable(name= "{0}", lowBound=q.lb, upBound=q.ub, ' \
                                              'cat=cat)'.format(var_name)
                                        exec(cmd)

                                    else:
                                        if self.verbose:
                                            print(('Adding constant : {0} == {1}'.format(
                                                newName + '[' + str(i) + ',' + str(j) + ',' + str(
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
                        cmd = var_name + '= LpVariable(name="' + var_name + '", lowBound=q.lb, ' \
                                                                            'upBound=q.ub, cat=cat)'
                        exec(cmd)
                    else:
                        if self.verbose:
                            print(('Adding constant : {0} == {1}'.format(newName, str(v))))
                        cmd = newName + '= v'
                        exec(cmd)

                else:
                    raise TypeError('Value type of the quantity {0} of unit {1} is unknown'.format(
                        getattr(unit, key).name, unit.name))

                globals()[newName] = eval(newName)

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
                                    q.value[i] = var_dict[
                                        "{0}_{1}_{2}".format(self.units[u].name, q.name,
                                                             i)].varValue
                                except KeyError:
                                    pass

    def solve_and_update(self, solver=None):
        """

        :param solver:
        :type solver:
        """
        print("\n - - - - - RUN OPTIMIZATION - - - - - ")
        self.solve(solver=solver)

        if LpStatus[self.status] == 'Optimal':
            print("\n - - - - - UPDATE RESULTS - - - - - ")
            self.update_units()
        else:
            lg.warning("Your optimization failed with status : {0}.".format(LpStatus[self.status]))
