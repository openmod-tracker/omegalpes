# -*- coding: utf-8 -*-
"""
** This python module contains the heat load forecasting model **
"""


def consumption_forecast(*args):
    p_in = []

    # Parameters from statistical study
    lin_reg = [[-305.302, 6983.887], [-255.487, 6315.663]]
    h_corr = [[0.89, 0.90, 0.90, 0.93, 0.96, 1.03, 1.16, 1.22, 1.22, 1.19, 1.13, 1.08, 1.05, 1.01, 1.00, 0.99, 0.99,
               0.98, 0.96, 0.93, 0.89, 0.85, 0.86, 0.86],
              [0.91, 0.93, 0.94, 0.96, 0.99, 1.06, 1.10, 1.14, 1.16, 1.13, 1.10, 1.07, 1.04, 1.01, 1.03, 0.99, 0.96,
               0.96, 0.95, 0.93, 0.91, 0.91, 0.91, 0.91]]

    # Initialisation
    nb_days = 7
    i = 0

    # Day(s) type(s) definition
    if args:
        day_type = [dt for dt in args]
    else:
        day_type = ['working', 'working', 'working', 'working', 'working', 'non_working', 'non_working']

    # Temperature profile forecast from a file : week_temperature_forecast
    T = read_temperature_profile("D:/09- Outil optimisation/02-Version_test/OpenSourceDeveloppement/ENIGMa/"
                                 "examples/load_forecast/w_temperature_forecast.txt")

    for day in range(nb_days):
        if day_type[day] == 'working':
            for h in range(24):
                p_in.append((lin_reg[0][0] * T[i] + lin_reg[0][1]) * h_corr[0][h])
                i += 1
        elif day_type[day] == 'non_working':
            for h in range(24):
                p_in.append((lin_reg[0][0] * T[i] + lin_reg[0][1]) * h_corr[1][h])
                i += 1

    return p_in


def read_temperature_profile(file_name):
    #file_name = 'w_temperature_forecast.txt'    # Temperature forecasts in a file
    temperature = open(file_name, "r")

    temp_profile = []
    for line in range(24*7+1):
        temp_profile.append(float(temperature.readline()))

    #temp_profile = [float(temperature.realine()) for line in range(24*7+1)]

    return temp_profile
