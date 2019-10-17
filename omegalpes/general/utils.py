#! usr/bin/env python3
#  -*- coding: utf-8 -*-

"""
**Description**
    This module includes the utils
        - To save results
        - To define easily absolute value for quantity

..

    Copyright 2018 G2Elab / MAGE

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

import csv
import pandas as pd
from pulp import LpBinary, LpContinuous
from .optimisation.elements import Quantity
from .optimisation.elements import Constraint, \
    DynamicConstraint
import numpy as np

__docformat__ = "restructuredtext en"


def save_energy_flows(*nodes, file_name=None, sep='\t', decimal_sep='.'):
    if decimal_sep != '.' and decimal_sep != ',':
        raise ValueError("The decimal separator should be either a dot "
                         "or a comma but is {0}".format(decimal_sep))
    if file_name is None:
        file_name = 'energy_flows_results.csv'
    else:
        file_name += '.csv'

    time = getattr(nodes[0], 'time')

    energy_flows = [
        ['date'] + [date.to_pydatetime() for date in time.DATES] + ['hour']]
    for node in nodes:
        for energy_flow in node.get_flows:
            v = getattr(energy_flow, 'value')
            parent = getattr(energy_flow, 'parent')
            name = getattr(parent, 'name')

            if isinstance(v, list):
                # Using european format
                if decimal_sep == ',':
                    v_euro = [str(el).replace('.', ',')
                              if isinstance(el, float) else el for el in v]
                    energy_flows.append([name] + v_euro)
                else:
                    energy_flows.append([name] + v)
            elif isinstance(v, dict):
                if decimal_sep == ',':
                    v_values_euro = [str(el).replace('.', ',')
                                     if isinstance(el, float) else el for el
                                     in list(v.values())]
                    energy_flows.append([name] + v_values_euro)
                else:
                    energy_flows.append([name] + list(v.values()))
            else:
                pass

    with open(file_name, 'w', newline='') as f:
        writer = csv.writer(f, delimiter=sep)
        writer.writerows(zip(*energy_flows))


def select_csv_file_between_dates(file_path=None, start='DD/MM/YYYY HH:MM',
                                  end='DD/MM/YYYY HH:MM', v_cols=[],
                                  sep=';'):
    # Read CSV file from path and store into dataframe df
    if not v_cols:
        df = pd.read_csv(file_path, sep=sep, usecols=[0, 1], header=0,
                         names=['date', 'value'])
    else:
        df = pd.read_csv(file_path, sep=sep, usecols=range(len(v_cols) + 1),
                         header=0, names=['date'] + v_cols)

    # Ensure that the 'date' column is at the format datetime
    df['date'] = pd.to_datetime(df['date'], dayfirst=True)

    # Set the date as index
    df = df.set_index(['date'])
    df.sort_index()

    # Convert start and end into the format datetime
    start = pd.to_datetime(start, dayfirst=True)
    end = pd.to_datetime(end, dayfirst=True)

    # Select from start to end
    selected_df = df.loc[start: end]

    if not v_cols:
        return selected_df['value']
    else:
        return selected_df.loc[:, v_cols]


def def_abs_value(quantity, q_min, q_max):
    """

    :param quantity: Quantity whose absolute value is wanted
    :param q_min: Minimal value of the quantity (negative value)
    :param q_max: Maximal value of the quantity (positive value)

    :return: A new Quantity whose values equal absolute values of the
        initial Quantity
    """

    if q_max <= 0:
        raise ValueError('If q_max <= 0, the absolute value of your quantity '
                         'is -1 * quantity.')
    if q_min >= 0:
        raise ValueError('If q_min >= 0, the absolute value of your quantity '
                         'is your quantity.')

    q_name = getattr(quantity, 'name')
    q_len = getattr(quantity, 'vlen')
    parent = getattr(quantity, 'parent')

    abs_value = Quantity(name='{}_abs'.format(q_name), opt=True, lb=0,
                         ub=q_max, vlen=q_len, parent=parent)
    value_pos = Quantity(name='{}_pos'.format(q_name), opt=True, lb=0, ub=q_max,
                         vlen=q_len, parent=parent)
    value_neg = Quantity(name='{}_neg'.format(q_name), opt=True, lb=0,
                         ub=-q_min, vlen=q_len, parent=parent)
    is_pos = Quantity(name='is_{}_pos'.format(q_name), opt=True, vtype=LpBinary,
                      vlen=q_len, parent=parent)

    setattr(parent, '{}_abs'.format(q_name), abs_value)
    setattr(parent, '{}_pos'.format(q_name), value_pos)
    setattr(parent, '{}_neg'.format(q_name), value_neg)
    setattr(parent, 'is_{}_pos'.format(q_name), is_pos)

    if q_len == 1:
        set_decomp = Constraint(
            exp='{0}_{1} == {0}_{1}_pos - {0}_{1}_neg'.format(parent.name,
                                                              q_name),
            name='set_{}_decomp'.format(q_name), parent=parent)

        set_if_pos = Constraint(
            exp='{0}_{1}_pos <= {2} * {0}_is_{1}_pos'.format(parent.name,
                                                             q_name, q_max),
            name='set_if_{}_pos'.format(q_name), parent=parent)

        set_if_neg = Constraint(
            exp='{0}_{1}_neg <= {2} * ({0}_is_{1}_pos - 1)'.format(parent.name,
                                                                   q_name,
                                                                   q_min),
            name='set_if_{}_neg'.format(q_name), parent=parent)
        set_abs = Constraint(
            exp='{0}_{1}_abs == {0}_{1}_pos + {0}_{1}_neg'.format(parent.name,
                                                                  q_name),
            name='set_{}_abs'.format(q_name), parent=parent)

    elif q_len > 1:
        set_decomp = DynamicConstraint(
            exp_t='{0}_{1}[t] == {0}_{1}_pos[t] - {0}_{1}_neg[t]'.format(
                parent.name, q_name),
            name='set_{}_decomp'.format(q_name), parent=parent)

        set_if_pos = DynamicConstraint(
            exp_t='{0}_{1}_pos[t] <= {2} * {0}_is_{1}_pos[t]'.format(
                parent.name, q_name, q_max),
            name='set_if_{}_pos'.format(q_name), parent=parent)

        set_if_neg = DynamicConstraint(
            exp_t='{0}_{1}_neg[t] <= {2} * ({0}_is_{1}_pos[t] - 1)'.format(
                parent.name, q_name, q_min),
            name='set_if_{}_neg'.format(q_name), parent=parent)

        set_abs = DynamicConstraint(
            exp_t='{0}_{1}_abs[t] == {0}_{1}_pos[t] + {0}_{1}_neg[t]'.format(
                parent.name, q_name),
            name='set_{}_abs'.format(q_name), parent=parent)

    setattr(parent, 'set_{}_decomp'.format(q_name), set_decomp)
    setattr(parent, 'set_if_{}_pos'.format(q_name), set_if_pos)
    setattr(parent, 'set_if_{}_neg'.format(q_name), set_if_neg)
    setattr(parent, 'set_{}_abs'.format(q_name), set_abs)

    return abs_value


def linearize_square(quantity, nd):
    time = quantity.parent.time

    q_min = quantity.lb
    q_max = quantity.ub
    vlen = quantity.vlen
    square_max = q_max * q_max
    q_name = getattr(quantity, 'name')
    q_len = getattr(quantity, 'vlen')
    parent = getattr(quantity, 'parent')

    square_name = 'square_' + q_name

    setattr(parent, square_name, Quantity(name=square_name, value=None, vtype = LpContinuous,
                                      lb=0., ub=1., vlen=vlen, parent=parent))

    list_w = []
    list_u = []

    if vlen == 1:
        square_quantity = set_untemporal_equations(parent, q_name, square_name, q_min, q_max, nd, vlen, list_w, list_u)
    else:
        square_quantity = set_temporal_equations(parent, q_name, square_name, q_min, q_max, nd, vlen, list_w, list_u)

    return square_quantity


def set_temporal_equations(parent, q_name, square_name, q_min, q_max, nd, vlen, list_w, list_u):
    for i in range(nd):

        w_name = q_name + '_w_' + str(i)
        w_temp = Quantity(name=w_name, vtype=LpContinuous,
                          lb=0, ub=1, vlen=vlen, parent=parent)
        list_w.append(parent.name + '_' + w_name)
        setattr(parent, w_name, w_temp)
        u_name = q_name + '_u_' + str(i)
        u_temp = Quantity(name=u_name, vtype=LpBinary,
                          vlen=vlen, parent=parent)
        list_u.append(parent.name + '_' + u_name)
        setattr(parent, u_name, u_temp)
        cst_name = 'def_cst_uw_' + q_name + '_' + str(i)
        if i == 0:
            setattr(parent, cst_name, DynamicConstraint(name=cst_name,
                                                        exp_t='{0}_{1}_u_{2}[t] >= {0}_{1}_w_{2}[t]'.format(parent.name,
                                                                                                            q_name,
                                                                                                            str(i)),
                                                        t_range='for t in time.I',
                                                        parent=parent))
        elif i == nd - 1:
            setattr(parent, cst_name, DynamicConstraint(name=cst_name,
                                                        exp_t='{0}_{1}_u_{3}[t] >= {0}_{1}_w_{2}[t]'.format(parent.name,
                                                                                                            q_name,
                                                                                                            str(i),
                                                                                                            str(i - 1)),
                                                        t_range='for t in time.I',
                                                        parent=parent))
        else:
            setattr(parent, cst_name, DynamicConstraint(name=cst_name,
                                                        exp_t='{0}_{1}_u_{2}[t] + {0}_{1}_u_{3}[t] >= {0}_{1}_w_{2}[t]'.format(
                                                            parent.name, q_name, str(i), str(i - 1)),
                                                        t_range='for t in time.I',
                                                        parent=parent))
        # parent.list_cst.append(cst_temp)

    Q = list(np.linspace(q_min, q_max, nd))
    setattr(parent, q_name + '_Q', Quantity(name=q_name + '_Q', value=Q, opt=False, vlen=len(Q), parent=parent))

    for t in range(vlen):
        exp1 = 'lpSum(eval({0}[i])[{2}] for i in range({1})) == 1'.format(list_u, nd - 1, t)
        setattr(parent, 'def_square_1_' + q_name + '_' + str(t),
                Constraint(name='def_square_1_' + q_name + '_' + str(t),
                           exp=exp1,
                           parent=parent))
        exp2 = 'lpSum(eval({0}[i])[{2}] for i in range({1})) == 1'.format(list_w, nd, t)
        setattr(parent, 'def_square_2_' + q_name + '_' + str(t),
                Constraint(name='def_square_2_' + q_name + '_' + str(t),
                           exp=exp2,
                           parent=parent))

        exp3 = 'lpSum(eval({2}[i])[{4}]*{0}_{1}_Q[i] for i in range({3})) == {0}_{1}[{4}]'.format(parent.name, q_name,
                                                                                                  list_w, nd, t)
        setattr(parent, 'def_square_3_' + q_name + '_' + str(t),
                Constraint(name='def_square_3_' + q_name + '_' + str(t),
                           exp=exp3,
                           parent=parent))
        exp4 = 'lpSum(eval({2}[i])[{5}]*{0}_{1}_Q[i]*{0}_{1}_Q[i] for i in range({3}))== {0}_{4}[{5}]'.format(
            parent.name, q_name, list_w, nd,
            square_name, t)
        setattr(parent, 'def_square_4_' + q_name + '_' + str(t),
                Constraint(name='def_square_4_' + q_name + '_' + str(t),
                           exp=exp4,
                           parent=parent))
    return getattr(parent, 'square_' + q_name)


def set_untemporal_equations(parent, q_name, square_name, q_min, q_max, nd, vlen, list_w, list_u):

    for i in range(nd):

        w_name = q_name + '_w_' + str(i)
        w_temp = Quantity(name=w_name, vtype=LpContinuous,
                          lb=0, ub=1, vlen=vlen, parent=parent)
        list_w.append(parent.name + '_' + w_name)
        setattr(parent, w_name, w_temp)
        u_name = q_name + '_u_' + str(i)
        u_temp = Quantity(name=u_name, vtype=LpBinary,
                          vlen=vlen, parent=parent)
        list_u.append(parent.name + '_' + u_name)
        setattr(parent, u_name, u_temp)
        cst_name = 'def_cst_uw_' + q_name + '_' + str(i)
        if i == 0:
            setattr(parent, cst_name, Constraint(name=cst_name,
                                                 exp='{0}_{1}_u_{2} >= {0}_{1}_w_{2}'.format(parent.name,
                                                                                             q_name,
                                                                                             str(i)),
                                                 parent=parent))
        elif i == nd - 1:
            setattr(parent, cst_name, Constraint(name=cst_name,
                                                        exp='{0}_{1}_u_{3} >= {0}_{1}_w_{2}'.format(parent.name,
                                                                                                            q_name,
                                                                                                            str(i),
                                                                                                            str(i - 1)),
                                                        parent=parent))
        else:
            setattr(parent, cst_name, Constraint(name=cst_name,
                                                 exp='{0}_{1}_u_{2} + {0}_{1}_u_{3} >= {0}_{1}_w_{2}'.format(
                                                            parent.name, q_name, str(i), str(i - 1)),
                                                 parent=parent))
        # parent.list_cst.append(cst_temp)

    Q = list(np.linspace(q_min, q_max, nd))
    setattr(parent, q_name + '_Q', Quantity(name=q_name + '_Q', value=Q, opt=False, vlen=len(Q), parent=parent))

    exp1 = 'lpSum(eval({0}[i]) for i in range({1})) == 1'.format(list_u, nd - 1)
    setattr(parent, 'def_square_1_' + q_name,
            Constraint(name='def_square_1_' + q_name,
                       exp=exp1,
                       parent=parent))
    exp2 = 'lpSum(eval({0}[i]) for i in range({1})) == 1'.format(list_w, nd)
    setattr(parent, 'def_square_2_' + q_name,
            Constraint(name='def_square_2_' + q_name,
                       exp=exp2,
                       parent=parent))

    exp3 = 'lpSum(eval({2}[i])*{0}_{1}_Q[i] for i in range({3})) == {0}_{1}'.format(parent.name, q_name,
                                                                                              list_w, nd)
    setattr(parent, 'def_square_3_' + q_name,
            Constraint(name='def_square_3_' + q_name,
                       exp=exp3,
                       parent=parent))
    exp4 = 'lpSum(eval({2}[i])*{0}_{1}_Q[i]*{0}_{1}_Q[i] for i in range({3}))== {0}_{4}'.format(
        parent.name, q_name, list_w, nd,
        square_name)
    setattr(parent, 'def_square_4_' + q_name,
            Constraint(name='def_square_4_' + q_name,
                       exp=exp4,
                       parent=parent))
    return getattr(parent, 'square_' + q_name)


def linearize_product(x, y, nd):
    time = x.parent.time

    x_parent = x.parent
    y_parent = y.parent

    x_name = x.name
    y_name = y.name

    x_min = x.lb
    x_max = x.ub

    y_min = y.lb
    y_max = y.ub

    z_ub = y_max * x_max
    z_lb = y_min * x_min

    setattr(x_parent, x_name + '_x_normalize', Quantity(name=x_name + '_x_normalize',
                                    lb=0., ub=1., vlen=x.vlen, parent=x_parent))

    if x.vlen == 1:
        def_x_normalize = Constraint(name='def_x_normalize_' + x_name,
                                     exp='{0}_{1}_x_normalize == ({0}_{1} - {2})/({3}-{2})'.format(
                                         x_parent.name,
                                         x_name,
                                         x_min,
                                         x_max))
        setattr(x_parent, 'def_x_normalize_' + x_name, def_x_normalize)

    else:
        def_x_normalize = DynamicConstraint(name='def_x_normalize_' + x_name,
                                            exp_t='{0}_{1}_x_normalize[t] == ({0}_{1}[t] - {2})/({3}-{2})'.format(
                                                x_parent.name,
                                                x_name, x_min,
                                                x_max),
                                            t_range = "for t in time.I")
        setattr(x_parent, 'def_x_normalize_' + x_name, def_x_normalize)

    setattr(y_parent, y_name + '_y_normalize', Quantity(name=y_name + '_y_normalize',
                                    lb=0., ub=1., vlen=y.vlen, parent=y_parent))

    if y.vlen == 1:
        def_y_normalize = Constraint(name='def_y_normalize_' + y_name,
                                     exp='{0}_{1}_y_normalize == ({0}_{1} - {2})/({3}-{2})'.format(
                                                y_parent.name, y_name, y_min, y_max))
        setattr(y_parent, 'def_y_normalize_' + y_name, def_y_normalize)

    else:
        def_y_normalize = DynamicConstraint(name='def_y_normalize_' + y_name,
                                            exp_t='{0}_{1}_y_normalize[t] == ({0}_{1}[t] - {2})/({3}-{2})'.format(
                                                y_parent.name, y_name, y_min, y_max),
                                            t_range = "for t in time.I")
        setattr(y_parent, 'def_y_normalize_' + y_name, def_y_normalize)

    z_vlen = 0.

    if x.vlen == 1:
        if y.vlen == 1:
            z_vlen = y.vlen
        else:
            z_vlen = y.vlen
    else:
        z_vlen = x.vlen

    setattr(x_parent, 'z_normalize_' + x_name + y_name, Quantity(name='z_normalize_' + x_name + y_name,
                                                                 lb=0, ub=1, vlen=z_vlen, parent=x_parent))

    setattr(x_parent, 'z_product_' + x_name + y_name, Quantity(name='z_product_' + x_name + y_name,
                                  lb= z_lb, ub= z_ub, vlen=z_vlen, parent=x_parent))

    setattr(x_parent, x_name + '_a', Quantity(name=x_name + '_a', lb=0, ub=1, vlen=z_vlen, parent=x_parent))

    if x.vlen == 1:
        if y.vlen == 1:
            def_a = Constraint(name='def_a',
                               exp='{0}_{2}_a ==  0.5 * ({0}_{2}_x_normalize + {1}_{3}_y_normalize)'.format(x_parent.name,
                                                                                                            y_parent.name,
                                                                                                            x_name,
                                                                                                            y_name))
            setattr(x_parent, 'def_a', def_a)

        else:
            def_a = DynamicConstraint(name='def_a',
                                      exp_t='{0}_{2}_a[t] ==  0.5 * ({0}_{2}_x_normalize + {1}_{3}_y_normalize[t])'.format(x_parent.name,
                                                                                                                        y_parent.name,
                                                                                                                        x_name,
                                                                                                                        y_name),
                                      t_range = "for t in time.I")
            setattr(x_parent, 'def_a', def_a)
    else:
        if y.vlen == 1:
            def_a = DynamicConstraint(name='def_a',
                                      exp_t='{0}_{2}_a[t] ==  0.5 * ({0}_{2}_x_normalize[t] + {1}_{3}_y_normalize)'.format(x_parent.name,
                                                                                                                        y_parent.name,
                                                                                                                        x_name,
                                                                                                                        y_name),
                                      t_range = "for t in time.I")
            setattr(x_parent, 'def_a', def_a)
        else:
            def_a = DynamicConstraint(name='def_a',
                                      exp_t='{0}_{2}_a[t] ==  0.5 * ({0}_{2}_x_normalize[t] + {1}_{3}_y_normalize[t])'.format(x_parent.name,
                                                                                                                           y_parent.name,
                                                                                                                           x_name,
                                                                                                                           y_name),
                                      t_range = "for t in time.I")
            setattr(x_parent, 'def_a', def_a)

    setattr(y_parent, y_name + '_b', Quantity(name=y_name + '_b', lb=-0.5, ub=0.5, vlen=z_vlen, parent=y_parent))

    if x.vlen == 1:
        if y.vlen == 1:
            def_b = Constraint(name='def_b',
                               exp='{1}_{3}_b ==  0.5 * ({0}_{2}_x_normalize - {1}_{3}_y_normalize)'.format(x_parent.name,
                                                                                                            y_parent.name,
                                                                                                            x_name,
                                                                                                            y_name))
        else:
            def_b = DynamicConstraint(name='def_b',
                                      exp_t='{1}_{3}_b[t] ==  0.5 * ({0}_{2}_x_normalize - {1}_{3}_y_normalize[t])'.format(x_parent.name,
                                                                                                                           y_parent.name,
                                                                                                                           x_name,
                                                                                                                           y_name),
                                      t_range = "for t in time.I")
    else:
        if y.vlen == 1:
            def_b = DynamicConstraint(name='def_b',
                                      exp_t='{1}_{3}_b[t] ==  0.5 * ({0}_{2}_x_normalize[t] - {1}_{3}_y_normalize)'.format(x_parent.name,
                                                                                                                           y_parent.name,
                                                                                                                           x_name,
                                                                                                                           y_name),
                                      t_range = "for t in time.I")
        else:
            def_b = DynamicConstraint(name='def_b',
                                      exp_t='{1}_{3}_b[t] ==  0.5 * ({0}_{2}_x_normalize[t] - {1}_{3}_y_normalize[t])'.format(x_parent.name,
                                                                                                                              y_parent.name,
                                                                                                                              x_name,
                                                                                                                              y_name),
                                      t_range = "for t in time.I")

    setattr(y_parent, 'def_b', def_b)

    temp_square = linearize_square(getattr(x_parent, x_name + '_a'), nd)
    setattr(x_parent, temp_square.name , temp_square)
    temp_square =  linearize_square(getattr(y_parent, y_name + '_b'), nd)
    setattr(y_parent, temp_square.name, temp_square)

    if z_vlen == 1:
        exp_norm = '{0}_z_normalize_{2}{3} == {0}_square_{2}_a - {1}_square_{3}_b'.format(x_parent.name,
                                                                           y_parent.name,
            x_name,
            y_name,)
        setattr(x_parent,
                'def_product_normalize' + x_name + y_name,
                Constraint(name='def_product_normalize' + x_name + y_name,
                           exp=exp_norm,
                           parent=x_parent))
    else:
        ' '
        exp_norm = '{0}_z_normalize_{2}{3}[t] == {0}_square_{2}_a[t] - {1}_square_{3}_b[t]'.format(x_parent.name,
                                                                                    y_parent.name,
            x_name,
            y_name,
                                                                                                   )
        setattr(x_parent,
                'def_product_normalize' + x_name + y_name,
                DynamicConstraint(name='def_product_normalize',
                                  exp_t=exp_norm,
                                  t_range='for t in time.I',
                                  parent=x_parent))

    delta_x = x_max - x_min
    delta_y = y_max - y_min

    if z_vlen == 1:
        exp_prod = '{0}_z_product_{2}{3} == {0}_z_normalize_{2}{3}*{4}*{5} + {0}_{2}*{7} + {1}_{3}*{6} - {6}*{7}'.format(
            x_parent.name,
            y_parent.name,
            x_name,
            y_name,
            delta_x,
            delta_y,
            x_min,
            y_min)

        setattr(x_parent,
                'def_product' + x_name + y_name,
                Constraint(name='def_product' + x_name + y_name,
                           exp=exp_prod,
                           parent=x_parent))
    else:
        if x.vlen == 1:
            exp_prod = '{0}_z_product_{2}{3}[t] == {0}_z_normalize_{2}{3}[t]*{4}*{5} + {0}_{2}*{7} + {1}_{3}[t]*{6} - {6}*{7}'.format(
                x_parent.name,
                y_parent.name,
                x_name,
                y_name,
                delta_x,
                delta_y,
                x_min,
                y_min)
            setattr(x_parent, 'def_product_' + x_name + y_name, DynamicConstraint(name='def_product_' + x_name + y_name,
                                                                                  exp_t=exp_prod,
                                                                                  t_range='for t in time.I',
                                                                                  parent=x_parent))
        elif y.vlen == 1:

            exp_prod = '{0}_z_product_{2}{3}[t] == {0}_z_normalize_{2}{3}[t]*{4}*{5} + {0}_{2}[t]*{7} + {1}_{3}*{6} - {6}*{7}'.format(
                x_parent.name,
                y_parent.name,
                x_name,
                y_name,
                delta_x,
                delta_y,
                x_min,
                y_min)
            setattr(x_parent, 'def_product_' + x_name + y_name, DynamicConstraint(name='def_product_' + x_name + y_name,
                                                                                  exp_t=exp_prod,
                                                                                  t_range='for t in time.I',
                                                                                  parent=x_parent))
        else:
            exp_prod = '{0}_z_product_{2}{3}[t] == {0}_z_normalize_{2}{3}[t]*{4}*{5} + {0}_{2}[t]*{7} + {1}_{3}[t]*{6} - {6}*{7}'.format(
                x_parent.name,
                y_parent.name,
                x_name,
                y_name,
                delta_x,
                delta_y,
                x_min,
                y_min)
            setattr(x_parent, 'def_product_' + x_name + y_name, DynamicConstraint(name='def_product_' + x_name + y_name,
                                                                                  exp_t=exp_prod,
                                                                                  t_range='for t in time.I',
                                                                                  parent=x_parent))

    return getattr(x_parent, 'z_product_' + x_name + y_name)

