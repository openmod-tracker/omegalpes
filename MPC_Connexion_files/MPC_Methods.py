#! usr/bin/env python3
#  -*- coding: utf-8 -*-

"""
**Description**
    This module includes the utils
        - To save results
        -
"""

import numpy as np
from scipy.optimize import Bounds, minimize

def identification_unit(fun, A, T_measurement, T_ext, k, cst_min, cst_max, identification_mode):

    if identification_mode == 'T_0':

        args = (A, T_measurement, T_ext, k)

        pb_len = len(cst_min)
        x0 = np.zeros(shape=pb_len)

        for i in range(pb_len):
            x0[i] = (cst_max[i] - cst_min[i]) / 2
        bounds = Bounds(cst_min, cst_max)

    elif identification_mode == 'T_end':

        args = (A, T_measurement, T_ext, k)

        pb_len = len(cst_min)
        x0 = np.zeros(shape=pb_len)

        for i in range(pb_len):
            x0[i] = (cst_max[i] - cst_min[i]) / 2
        bounds = Bounds(cst_min, cst_max)

    min_fun = minimize(fun=fun, x0=x0, bounds=bounds, args=args)


    return min_fun

def prediction_unit(measurements, prediction_mode, step, horizon):

    prediction = tuple()

    if prediction_mode == 'perfect':

        len_meas = len(measurements)
        for i in range(len_meas):
            temp_tup = (measurements[i][step:step + horizon],)
            prediction = prediction + temp_tup

    elif prediction_mode == 'naive':

        len_meas = len(measurements)
        for i in range(len_meas):
            if i % 2 == 0:

                step_data = measurements[i].copy()
                step_data = step_data[0:len(measurements[i])-1][::-1]
                new_signal_float = measurements[i + 1]
                if new_signal_float < 0:
                    new_signal = 0
                else:
                    new_signal = round(new_signal_float, 3)

                step_data.append(new_signal)
                step_data = step_data[::-1]
                temp_tup = (step_data,)
                prediction = prediction + temp_tup


    return prediction