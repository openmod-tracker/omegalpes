import pickle
import math
import numpy as np
from scipy.optimize import LinearConstraint, Bounds, minimize
import matplotlib
from MPC_Connexion_files.Solar_tank_model import ballon_solaire_backup, UA_search_from_start, UA_search_from_start_T_end, UA_search_to_end

gr = (math.sqrt(5) + 1) / 2

def UA_search(UA, *args):
    # global A, T_0, T_measurement, T_ext, k

    T = list()
    T.append(args[1])

    error_list = list()
    error_list.append(0)

    horizon = len(args[0])

    for i in range(horizon):

        T.append(T[i-1] + args[0][i-1] - args[4] * UA*(T[i-1] - args[3]))
        error_list.append((T[i] - args[2][i])**2)

    return math.sqrt(sum(error_list)/horizon)

def UA_search_gss(UA):
    global A, T_0, T_measurement, T_ext, k

    T = list()
    T.append(T_0)

    error_list = list()
    error_list.append(0)

    horizon = len(A)

    for i in range(horizon):

        T.append(T[i-1] + A[i-1] - k*UA*(T[i-1] - T_ext))
        error_list.append((T[i] - T_measurement[i])**2)

    return math.sqrt(sum(error_list)/horizon)

def gss(f, a, b, tol=1e-5):
    '''
    golden section search
    to find the minimum of f on [a,b]
    f: a strictly unimodal function on [a,b]

    example:
    2.000009644875678

    '''
    c = b - (b - a) / gr
    d = a + (b - a) / gr
    while abs(c - d) > tol:
        if f(c) < f(d):
            b = d
        else:
            a = c

        # we recompute both c and d here to avoid loss of precision which may lead to incorrect results or infinite loop
        c = b - (b - a) / gr
        d = a + (b - a) / gr

    return (b + a) / 2

# SIMULATION PARAMETERS #
with  open("C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
           'rb') as file_:
    stored = pickle.load(file_)
    simu_time_step = stored['SIMU_TIME_STEP']
    optim_time_step = stored['OPTIM_STEP_TIME']
    real_load = stored['REAL_LOAD']
    real_production = stored['REAL_PROD']
    T_measurement = stored['T_MEASUREMENT']
    BACK_UP_POWER = stored['BACKUP_POWER']
    backup = stored['BACKUP_MEASUREMENT']
    volume = stored['VOLUME']
    UA_Dimosim = stored['THERMAL_LOSS_FACTOR']/1000
    step_load = stored['LOAD_PROFILE']
    step_production = stored['SOLAR_PRODUCTION']
    step_tank_temperature = stored['T_PROFILE']
    step_backup = stored['BACKUP_PROFILE']


rho_water = 1000.  # [kg/m3]
cp_water = 4186. /3600. # [kWh/kg.K]
horizon = float(len(backup))
T_ext = 20. + 273.15
energy2temperature = 1 / (rho_water * volume * cp_water)
dt = simu_time_step / 60
k = dt / (rho_water * volume * cp_water)
T_0 = T_measurement[0]
A = list()

for i in range(int(horizon)):
    def_a = k*(-real_load[i]+real_production[i]+backup[i]) * 1000
    A.append(def_a)

x0 = np.zeros(shape = 1)
dtype = type(horizon)
a = 2
b = 6
x0[0] = (b - a)/2
bounds = Bounds([a], [b])
args = (A, T_measurement, T_ext, k)
UA_search_gss(0)
# dim_test = UA_search(UA_Dimosim, args)
test = minimize(fun = UA_search_from_start, x0 = x0, bounds = bounds, args = args)
# error = Rb_min(test[0])
print('test')

test_2 = gss(f = UA_search_gss, a=a, b=b)
gss_test = UA_search_gss(test_2)
print('test')

error_list = list()
start = 1.9

for i in range(1000):

    error_list.append(UA_search_gss(start))
    start += 5/1000

print('test')

