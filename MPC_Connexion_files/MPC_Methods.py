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

        predictions = dict()

        predicted_solar_production = measurements[1].copy()[step-1:step + horizon-1]
        predicted_DHW_load = measurements[0].copy()[step-1:step+horizon-1]

        predictions["Solar_Production"] = predicted_solar_production
        predictions["DHW_load"] = predicted_DHW_load

    elif prediction_mode == 'naive':

        predictions = dict()

        predicted_solar_production = measurements[2]["thermal_output_solar"][step - horizon: step].copy()
        predicted_solar_production[0] = predicted_solar_production[-1]
        predicted_DHW_load = measurements[0]["draw_off_load"][step - horizon: step].copy()
        predicted_DHW_load[0] = predicted_DHW_load[-1]

        predictions["Solar_Production"] = predicted_solar_production
        predictions["DHW_load"] = predicted_DHW_load

    return predictions