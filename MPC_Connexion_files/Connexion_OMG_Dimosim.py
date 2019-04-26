"""
Each variable to be send has this format defined in the dataexchange dictionnary:
- time step
- variable name
- variable type
- unit
- value
"""

#-------------------------------------------------------------------------------
# Socket client
# authours: Peter Riederer and Patrick Pollet - CSTB
# date: 17/03/2017
#-------------------------------------------------------------------------------

import socket
import random
import json
import os
import numpy as np
import pickle
import time
from examples.Solar_tank_model import ballon_solaire_backup, print_results, UA_search_from_start, UA_search_from_start_T_end, UA_search_to_end
from omegalpes.general.utils import save_energy_flows, identification_unit, prediction_unit
from pulp import LpStatus
import time
import math

def dataexchange(step, varname, vartype, value, unit, obj_names, obj_indexes):
    return {'step': step, 'varname': varname,'vartype': vartype, 'unit': unit, 'value': value, 'obj_names': obj_names, 'obj_indexes': obj_indexes}

def receive(self):  # function for receiving the measurement data
    received = self.s.recv(10000)
    return received

def send(self, tosend):  # function for sending the control actions
    self.s.sendall(tosend.encode('utf-8'))
    return 'sent'

def UA_min(UA):
    global A, energy_0, energy_measurement, E_ext

    E = list()
    E.append(energy_0)

    error_list = list()
    error_list.append(0)

    for i in range(len(A)-1):

        E.append(E[i-1] + A[i-1] - UA*(E[i-1] - E_ext))
        error_list.append((E[i] - energy_measurement[i])**2)

    return math.sqrt(sum(error_list)/len(A))

class ClientObject():

    def __init__(self):  # at initialisation, connect to socket
        self.step = 0
        # socket creation and connection
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.connect(("127.0.0.1",50005))  # connect via localhost
        self.s = s  # add socket (s) to the instance (self) attributes
        # receive object identification message
        self.config = json.loads(receive(self))  # receive the configuration message from Dimosim
        self.nsteps = self.config['nsteps']  # get the number of time steps from the configuration message
        del self.config['nsteps']  # delete this since is it stored directly as an attribute
        print (self.config)  # for checking what arrived from Dimosim
        self.print_control_signals = True  # to print the control signals output before sending them
        self.print_measurement_signals = True  # to print measurement signals that come in from Dimosim
        self.print_time_steps = False  # the time step number can be printed

    def do_step(self):  # this is called at each time step of the co-simulation
        step = self.step  # the external controller time step
        received = json.loads(receive(self))  # receive data from Dimosim by launching the "receive" function

        if self.print_control_signals or self.print_measurement_signals:  # print measurement input if print has been set to true
            print ('')
            print ('External controller input/output - Time step number: ', step)
            # print ('=============================================================================================================='
            print ('---------------------------------------------------------------------------------------------------------------')
        if self.print_measurement_signals:
            print ('MEASUREMENT received from DIMOSIM:')
            for obj in received.keys():
                for meas in received[obj].keys():
                    print (obj+'.'+meas, ' : ', np.array(received[obj][meas]['value']).round(1), ' ', received[obj][meas]['unit'])
            print ('---------------------------------------------------------------------------------------------------------------')
        if self.print_control_signals:
            print ('CONTROL SIGNALS sent to DIMOSIM:')
        # set new control actions
        command2send = {}  # empy dictionary in which the control signals will be stored

        for obj in self.config.keys():  # go through all keys of the controller configuration message (this is what has been declared to be controlled in Dimosim)

            if 'obj' not in command2send.keys():  # each obj has to be added as key to the "command2send" dictionary
                command2send[obj] = {}  # first time in this object, we set it to empty

            for ctrl_signal in self.config[obj].keys():  # for each object (eg. ThermalZone), several control signals might be defined (eg. ThermalZone)
                # get the size of the array that is asked for in Dimosim: eg. the number of Generators that have to be controlled
                nobjs = self.config[obj][ctrl_signal]['array_size']
                obj_names = self.config[obj][ctrl_signal]['obj_names']
                obj_indexes = self.config[obj][ctrl_signal]['obj_indexes']
                start_time = time.time()

                # Recovery of the DIMOSIM time step
                with  open(
                        "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                        'rb') as file_:

                    stored = pickle.load(file_)
                    simu_time_step = stored['SIMU_TIME_STEP']
                    optim_time_step = stored['OPTIM_STEP_TIME']
                    perfect_load_simu = stored['REAL_LOAD']
                    perfect_prod_simu = stored['REAL_PROD']
                    BACK_UP_POWER = stored['BACKUP_POWER'] / 1000
                    volume = stored['VOLUME']
                    alpha = stored['ALPHA']
                    prediction_mode = stored['PREDICTION']
                    identification_mode = stored['IDENTIFICATION']
                    is_optimization_ready = stored['OPTIMISATION_READY']

                rho_water = 1000  # kg/m3
                cp_water = 4186 / 3600  /1000 # [kWh/kg.K]

                # OPTIMIZATION PARAMETERS #
                # WORK_PATH = os.getcwd()

                k = optim_time_step / 60 / (rho_water*volume*cp_water)

                synchronizer = simu_time_step/optim_time_step

                perfect_load = []
                perfect_prod = []

                inter_load = 0.
                inter_prod = 0.

                if synchronizer < 1:

                    for i in range(len(perfect_load_simu)):

                        inv_sync = 1 / synchronizer
                        modulo = i % inv_sync

                        if modulo != 0:

                            inter_load = inter_load + perfect_load_simu[i]
                            inter_prod = inter_prod + perfect_prod_simu[i]

                        else:

                            inter_load = inter_load + perfect_load_simu[i]
                            inter_prod = inter_prod + perfect_prod_simu[i]

                            perfect_load.append(inter_load)
                            perfect_prod.append(inter_prod)

                            inter_load = 0.
                            inter_prod = 0.

                elif synchronizer == 1:

                    for i in range(len(perfect_load_simu)):

                        perfect_load.append(perfect_load_simu[i])
                        perfect_prod.append(perfect_prod_simu[i])

                else:
                    for i in range(len(perfect_load_simu)):
                        if i == 0:
                            perfect_load.append(perfect_load_simu[i])
                            perfect_prod.append(perfect_prod_simu[i])
                        else:
                            for j in range(int(synchronizer)):
                                previous_inter_load = perfect_load_simu[i-1]
                                perfect_load.append(previous_inter_load + (j + 1) * (perfect_load_simu[i] - previous_inter_load) / synchronizer)
                                previous_inter_prod = perfect_prod_simu[i - 1]
                                perfect_prod.append(previous_inter_prod + (j + 1) * (
                                        perfect_prod_simu[i] - previous_inter_prod) / synchronizer)

                storage_min_temperature = 60 + 273.15  # K
                storage_max_temperature = 90 + 273.15  # K

                (storage_Emin, storage_Emax) = round(storage_min_temperature*rho_water*cp_water*volume, 3), \
                                               round(storage_max_temperature*rho_water*cp_water*volume, 3)  # Storage

                if obj == 'DHWProduction':

                    with  open(
                            "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                            'rb') as file_:

                        stored = pickle.load(file_)
                        horizon = stored['HORIZON']
                        tank_loss_factor = stored['THERMAL_LOSS_FACTOR']
                        temperature_loss = stored['TEMPERATURE_LOSS']
                        t_command = stored['T_COMMAND']
                        indicator_mode = stored['INDICATOR']
                        simulation_horizon = round(horizon*60/simu_time_step)
                        optimization_horizon = round(horizon*60/optim_time_step)
                        optim_t_command = round(t_command*60/optim_time_step,1)

                    if step < simulation_horizon:

                        # Sending of basic command
                        new_backup_signal_float = float(np.array(received[obj]['command_backup']['value']))
                        new_signal = np.array(new_backup_signal_float)
                        command2send[obj]['command_backup'] = dataexchange(step, 'command', 'command_backup',
                                                                           new_signal.tolist(), '-', obj_names,
                                                                           obj_indexes)

                        if synchronizer < 1:

                            tank_temperature_float = float(np.array(received[obj]['tank_temperature']['value']))
                            tank_temperature = round(tank_temperature_float,0)

                            thermal_loss_float = (tank_temperature_float - temperature_loss)*tank_loss_factor
                            thermal_loss = round(thermal_loss_float,0)

                            new_load_signal_float = float(np.array(received[obj]['draw_off_load']['value']))  # dummy command

                            if new_load_signal_float < 0:
                                new_load_signal = 0
                            else:
                                new_load_signal = round(new_load_signal_float, 0)

                            new_production_signal_float = float(np.array(received[obj]['thermal_output_solar']['value']))  # dummy command

                            if new_production_signal_float < 0:
                                new_production_signal = 0
                            else:
                                new_production_signal = round(new_production_signal_float, 0)

                            inv_sync = 1/synchronizer
                            modulo = step % inv_sync

                            if modulo != 0:

                                with  open(
                                        "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                                        'rb') as file_:

                                    stored = pickle.load(file_)
                                    inter_load = stored['INTER_LOAD']
                                    inter_prod = stored['INTER_PROD']
                                    inter_losses = stored['INTER_LOSS']

                                inter_load = inter_load + new_load_signal
                                inter_prod = inter_prod + new_production_signal
                                inter_losses = inter_losses + thermal_loss

                                with  open(
                                        "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                                        'rb') as file_:

                                    stored = pickle.load(file_)
                                    stored['INTER_LOAD'] = inter_load
                                    stored['INTER_PROD'] = inter_prod
                                    stored['INTER_LOSS'] = inter_losses

                                with  open(
                                        "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                                        'wb') as file_:

                                    pickle.dump(stored, file_)

                            else:

                                with  open(
                                        "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                                        'rb') as file_:

                                    stored = pickle.load(file_)
                                    inter_load = stored['INTER_LOAD']
                                    inter_prod = stored['INTER_PROD']
                                    inter_losses = stored['INTER_LOSS']

                                new_load_signal = (inter_load + new_load_signal) * synchronizer
                                new_load_signal = round(new_load_signal, 0)

                                new_production_signal = (inter_prod + new_production_signal) * synchronizer
                                new_production_signal = round(new_production_signal, 0)

                                thermal_loss = (inter_losses + thermal_loss) * synchronizer
                                thermal_loss = round(thermal_loss, 0)

                                tank_temperature_float = float(np.array(received[obj]['tank_temperature']['value']))
                                tank_temperature = round(tank_temperature_float)

                                inter_load = 0.
                                inter_prod = 0.
                                inter_losses = 0.

                                with  open(
                                        "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                                        'rb') as file_:

                                    stored = pickle.load(file_)
                                    stored['LOAD_PROFILE'].append(new_load_signal)
                                    stored['SOLAR_PRODUCTION'].append(new_production_signal)
                                    stored['THERMAL_LOSS'].append(thermal_loss)
                                    stored['STATE_OF_CHARGE'] = tank_temperature
                                    stored['INTER_LOAD'] = inter_load
                                    stored['INTER_PROD'] = inter_prod
                                    stored['INTER_LOSS'] = inter_losses

                                with  open(
                                        "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                                        'wb') as file_:

                                    pickle.dump(stored, file_)

                        elif synchronizer == 1:

                            tank_temperature = float(np.array(received[obj]['tank_temperature']['value'])) + 273.15
                            tank_temperature = round(tank_temperature, 3)

                            new_load_signal_float = float(
                                np.array(received[obj]['draw_off_load']['value']))  # dummy command

                            if new_load_signal_float < 0:

                                new_load_signal = 0.0

                            else:

                                new_load_signal = round(new_load_signal_float/1000, 3)

                            new_backup_signal_float = float(
                                np.array(received[obj]['command_backup']['value'])) * BACK_UP_POWER  # dummy command

                            if new_backup_signal_float < 0:

                                new_backup_signal = 0.0

                            else:

                                new_backup_signal = round(new_backup_signal_float, 3)

                            new_production_signal_float = float(
                                np.array(received[obj]['thermal_output_solar']['value']))  # dummy command

                            if new_production_signal_float < 0:

                                new_production_signal = 0.0

                            else:

                                new_production_signal = round(new_production_signal_float/1000, 3)

                            with  open(
                                    "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                                    'rb') as file_:

                                stored = pickle.load(file_)
                                stored['LOAD_PROFILE'].append(new_load_signal)
                                stored['SOLAR_PRODUCTION'].append(new_production_signal)
                                stored['T_PROFILE'].append(tank_temperature)
                                stored['BACKUP_PROFILE'].append(new_backup_signal)
                                stored['STEP'] = step

                            with  open(
                                    "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                                    'wb') as file_:

                                pickle.dump(stored, file_)

                        else:

                            synchronizer = round(synchronizer)

                            with  open(
                                        "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                                        'rb') as file_:

                                stored = pickle.load(file_)
                                previous_inter_load = stored['INTER_LOAD']
                                previous_inter_prod = stored['INTER_PROD']
                                previous_thermal_loss = stored['INTER_LOSS']

                            tank_temperature_float = float(np.array(received[obj]['tank_temperature']['value']))
                            tank_temperature = round(tank_temperature_float, 0)

                            thermal_loss_float = (tank_temperature_float - temperature_loss) * tank_loss_factor
                            thermal_loss = round(thermal_loss_float, 0)

                            new_load_signal_float = float(
                                    np.array(received[obj]['draw_off_load']['value']))  # dummy command

                            if new_load_signal_float < 0:
                                new_load_signal = 0.0
                            else:
                                new_load_signal = round(new_load_signal_float, 0)

                            new_production_signal_float = float(
                                    np.array(received[obj]['thermal_output_solar']['value']))  # dummy command

                            if new_production_signal_float < 0:
                                new_production_signal = 0.0
                            else:
                                new_production_signal = round(new_production_signal_float, 0)

                            for i in range(int(synchronizer)):

                                inter_load = previous_inter_load + (i+1)*(new_load_signal-previous_inter_load)/synchronizer
                                inter_prod = previous_inter_prod + (i+1)*(new_production_signal-previous_inter_prod)/synchronizer
                                inter_losses = previous_thermal_loss + (i+1)*(thermal_loss - previous_thermal_loss)/synchronizer

                                with  open(
                                            "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                                            'rb') as file_:

                                    stored = pickle.load(file_)
                                    stored['LOAD_PROFILE'].append(inter_load)
                                    stored['SOLAR_PRODUCTION'].append(inter_prod)
                                    stored['THERMAL_LOSS'].append(inter_losses)
                                    stored['INTER_LOAD'] = inter_load
                                    stored['INTER_PROD'] = inter_prod
                                    stored['INTER_LOSS'] = inter_losses

                                with  open(
                                            "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                                            'wb') as file_:

                                    pickle.dump(stored, file_)

                    else:

                        if synchronizer < 1:

                            tank_temperature_float = float(np.array(received[obj]['tank_temperature']['value']))
                            tank_temperature = round(tank_temperature_float, 0)

                            thermal_loss_float = (tank_temperature_float - temperature_loss) * tank_loss_factor
                            thermal_loss = round(thermal_loss_float, 0)

                            new_load_signal_float = float(
                                np.array(received[obj]['draw_off_load']['value']))  # dummy command

                            if new_load_signal_float < 0:
                                new_load_signal = 0
                            else:
                                new_load_signal = round(new_load_signal_float, 0)

                            new_production_signal_float = float(
                                np.array(received[obj]['thermal_output_solar']['value']))  # dummy command

                            if new_production_signal_float < 0:
                                new_production_signal = 0
                            else:
                                new_production_signal = round(new_production_signal_float, 0)

                            inv_sync = 1 / synchronizer
                            modulo = step % inv_sync

                            if modulo != 0:

                                with  open(
                                        "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                                        'rb') as file_:

                                    stored = pickle.load(file_)
                                    inter_load = stored['INTER_LOAD']
                                    inter_prod = stored['INTER_PROD']
                                    inter_losses = stored['INTER_LOSS']

                                inter_load = inter_load + new_load_signal
                                inter_prod = inter_prod + new_production_signal
                                inter_losses = inter_losses + thermal_loss

                                with  open("C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                                        'rb') as file_:

                                    stored = pickle.load(file_)
                                    stored['INTER_LOAD'] = inter_load
                                    stored['INTER_PROD'] = inter_prod
                                    stored['INTER_LOSS'] = inter_losses

                                with  open("C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                                        'wb') as file_:

                                    pickle.dump(stored, file_)

                                new_signal = np.array(60.0)

                                command2send[obj]['set_point'] = dataexchange(step, 'set_point', 'temperature',
                                                                              new_signal.tolist(), 'degC',
                                                                              obj_names,
                                                                              obj_indexes)

                            else:

                                nb_step = round(horizon * 60 / optim_time_step)

                                with  open("C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                                        'rb') as file_:

                                    stored = pickle.load(file_)
                                    inter_load = stored['INTER_LOAD']
                                    inter_prod = stored['INTER_PROD']
                                    inter_losses = stored['INTER_LOSS']
                                    step_load = stored['LOAD_PROFILE']
                                    step_production = stored['SOLAR_PRODUCTION']
                                    step_thermal_losses = stored['THERMAL_LOSS']
                                    tank_temperature = stored['STATE_OF_CHARGE']

                                thermal_loss_float = (tank_temperature - temperature_loss) * tank_loss_factor
                                thermal_loss = round(thermal_loss_float)

                                thermal_loss = (inter_losses + thermal_loss) * synchronizer

                                new_load_signal = (inter_load + new_load_signal) * synchronizer
                                new_load_signal = round(new_load_signal)

                                new_production_signal = (inter_prod + new_production_signal) * synchronizer
                                new_production_signal = round(new_production_signal)

                                optim_load = step_load
                                optim_load[0] = new_load_signal

                                optim_production = step_production
                                optim_production[0] = new_production_signal

                                optim_losses = step_thermal_losses
                                optim_losses[0] = thermal_loss

                                storage_init_temperature = tank_temperature + 273.15
                                storage_Einit = rho_water * volume * cp_water * storage_init_temperature


                                start = time.time()

                                MODEL, TIME, LOAD, LOSS, PRODUCTION, STORAGE, BACK_UP, NODE \
                                    = ballon_solaire_backup(load_profile=optim_load,
                                                            loss_profile=optim_losses,
                                                            production_p=optim_production,
                                                            back_up_power=BACK_UP_POWER,
                                                            emin_storage=storage_Emin,
                                                            emax_storage=storage_Emax,
                                                            einit_storage=storage_Einit,
                                                            horizon=optimization_horizon,
                                                            time_step=optim_time_step,
                                                            alpha = alpha,
                                                            u_load = u_load)
                                # print_results()

                                end = time.time()

                                new_signal_float = (STORAGE.e.value[1]) / rho_water / volume / cp_water - 273.15
                                is_backup = BACK_UP.p.value[0]

                                # # Save energy flows into a CSV file
                                # save_energy_flows(NODE, file_name=WORK_PATH + r'\results\storage_design')

                                if is_backup == 0:
                                        new_signal = 0
                                else:
                                    if new_signal_float < 0:
                                        new_signal = 1
                                    else:
                                        new_signal = np.array(is_backup)

                                newload = step_load[1:nb_step]
                                newload.append(new_load_signal)
                                newproduction = step_production[1:nb_step]
                                newproduction.append(new_production_signal)
                                new_losses = step_thermal_losses[1:nb_step]
                                new_losses.append(thermal_loss)

                                tank_temperature_float = float(np.array(received[obj]['tank_temperature']['value']))
                                tank_temperature = round(tank_temperature_float, 0)

                                stored['LOAD_PROFILE'] = newload
                                stored['SOLAR_PRODUCTION'] = newproduction
                                stored['STATE_OF_CHARGE'] = tank_temperature

                                command2send[obj]['command_backup'] = dataexchange(step, 'command', 'command_backup',
                                                                                   new_signal.tolist(), '-', obj_names,
                                                                                   obj_indexes)

                                with  open(
                                            "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                                            'wb') as file_:
                                    pickle.dump(stored, file_)

                        elif synchronizer == 1:

                            with  open(
                                    "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                                    'rb') as file_:

                                optim_step = stored['STEP'] + 1
                                count_unopt_process = stored['COUNT_UNOPTIMAL_PROCESS']

                            count_command = optim_step % optim_t_command

                            if is_optimization_ready:

                                if count_command == 0:

                                    command_list = list()

                                    with  open("C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                                               'rb') as file_:

                                        stored = pickle.load(file_)
                                        step_load = stored['LOAD_PROFILE']
                                        step_production = stored['SOLAR_PRODUCTION']
                                        step_tank_temperature = stored['T_PROFILE']
                                        step_backup = stored['BACKUP_PROFILE']

                                    if prediction_mode == 'perfect':

                                        measurements = (perfect_load_simu, perfect_prod_simu)

                                    elif prediction_mode == 'naive':

                                        new_load_signal = float(np.array(received[obj]['draw_off_load']['value']))
                                        if new_load_signal < 0:
                                            new_load_signal = 0.0
                                        else:
                                            new_load_signal = round(new_load_signal/1000, 3)

                                        new_backup_signal = float(np.array(received[obj]['command_backup']['value'])) \
                                                                  * BACK_UP_POWER  # dummy command
                                        if new_backup_signal < 0:
                                            new_backup_signal = 0.0
                                        else:
                                            new_backup_signal = round(new_backup_signal/1000, 3)

                                        new_production_signal = float(np.array(received[obj]['thermal_output_solar']['value']))  # dummy command
                                        if new_production_signal < 0:
                                            new_production_signal = 0.0
                                        else:
                                            new_production_signal = round(new_production_signal/1000, 3)

                                        new_temperature = float(np.array(received[obj]['tank_temperature']['value'])) + 273.15
                                        new_temperature = round(new_temperature, 3)

                                        newload = step_load.copy()
                                        newload = newload[1:optimization_horizon]
                                        newload.append(new_load_signal)
                                        newproduction = step_production.copy()
                                        newproduction = newproduction[1:optimization_horizon]
                                        newproduction.append(new_production_signal)
                                        new_tank_temperature = step_tank_temperature.copy()
                                        new_tank_temperature = new_tank_temperature[1:optimization_horizon]
                                        new_tank_temperature.append(new_temperature)
                                        newbackup = step_backup.copy()
                                        newbackup = newbackup[1:optimization_horizon]
                                        newbackup.append(new_backup_signal)

                                        stored['LOAD_PROFILE'] = newload
                                        stored['SOLAR_PRODUCTION'] = newproduction
                                        stored['T_PROFILE'] = new_tank_temperature
                                        stored['BACKUP_PROFILE'] = newbackup

                                        measurements = (step_load,
                                                        new_load_signal,
                                                        step_production,
                                                        new_production_signal)

                                    prediction_result = prediction_unit(measurements, prediction_mode, step,
                                                                        optimization_horizon)

                                    optim_load = prediction_result[0]
                                    optim_production = prediction_result[1]

                                    T_ext = temperature_loss + 273.15
                                    cst_min = np.zeros(shape=1)
                                    cst_min[0] = 2 / 1000
                                    cst_max = np.zeros(shape=1)
                                    cst_max[0] = 6 / 1000

                                    A = list()

                                    for i in range(optimization_horizon):
                                        def_a = k * (-step_load[i] + step_production[i] + step_backup[i])
                                        A.append(def_a)

                                    if identification_mode == 'T_0':

                                        identification_result = identification_unit(UA_search_from_start, A, step_tank_temperature, T_ext, k, cst_min, cst_max, identification_mode)
                                        t_init = UA_search_from_start_T_end(identification_result.x[0], (A, step_tank_temperature, T_ext, k))

                                    elif identification_mode == 'T_end':

                                        identification_result = identification_unit(UA_search_to_end, A, step_tank_temperature, T_ext, k,
                                                                                    cst_min, cst_max, identification_mode)
                                        t_init = step_tank_temperature[-1]

                                    identification_result = round(identification_result.x[0], 3)

                                    u_load = {}
                                    for i in range(len(optim_load)):
                                        if optim_load[i] > 0.:
                                            u_load[i] = 1
                                        else:
                                            u_load[i] = 0

                                    # tank_temperature = round(tank_temperature)

                                    storage_Einit = rho_water * volume * cp_water * t_init
                                    storage_Einit = round(storage_Einit, 3)

                                    energy2temperature = round(1/(rho_water*volume*cp_water), 3)

                                    MODEL, TIME, LOAD, LOSS, PRODUCTION, STORAGE, BACK_UP, NODE \
                                        = ballon_solaire_backup(load_profile=optim_load,
                                                                production_p=optim_production,
                                                                back_up_power=2.,
                                                                emin_storage=storage_Emin,
                                                                emax_storage=storage_Emax,
                                                                einit_storage=storage_Einit,
                                                                external_temperature=T_ext,
                                                                thermal_loss=identification_result,
                                                                energy2temperature=energy2temperature,
                                                                horizon=optimization_horizon,
                                                                time_step=optim_time_step,
                                                                alpha=alpha,
                                                                u_load=u_load,
                                                                indicator_mode = indicator_mode)

                                    if LpStatus[MODEL.status] != 'Optimal':
                                        new_signal = np.array(new_backup_signal)
                                        optim_step -= 1
                                        count_unopt_process += 1
                                    else:

                                        for i in range(int(optim_t_command)):

                                            command_list.append(BACK_UP.p.value[i+1] / BACK_UP_POWER)

                                            # new_signal_backup = BACK_UP.p.value[0] / BACK_UP_POWER
                                        new_signal_float = command_list[int(count_command)]
                                        new_signal = np.array(new_signal_float)

                                        # Save energy flows into a CSV file
                                        # save_energy_flows(NODE, file_name=WORK_PATH + r'\results\storage_design')

                                        # if new_signal_backup == 0:
                                        #     new_signal = np.array(new_signal_backup)
                                        # else:
                                        #     if new_signal_float < 0:
                                        #         new_signal = np.array(60.)
                                        #     else:
                                        #         new_signal = np.array(new_signal_float)

                                        # new_signal_backup = 60.
                                        # new_signal = np.array(new_signal_backup)

                                        stored['COMMAND_LIST'] = command_list
                                    stored['STEP'] = optim_step
                                    stored['COUNT_UNOPTIMAL_PROCESS'] = count_unopt_process

                                    with  open(
                                            "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                                            'wb') as file_:

                                        pickle.dump(stored, file_)

                                    command2send[obj]['command_backup'] = dataexchange(step, 'command',
                                                                                           'command_backup',
                                                                                           new_signal.tolist(), '-',
                                                                                           obj_names, obj_indexes)

                                else:

                                    with  open("C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                                               'rb') as file_:

                                        stored = pickle.load(file_)
                                        step_load = stored['LOAD_PROFILE']
                                        step_production = stored['SOLAR_PRODUCTION']
                                        step_tank_temperature = stored['T_PROFILE']
                                        step_backup = stored['BACKUP_PROFILE']
                                        command_list = stored['COMMAND_LIST']

                                    if prediction_mode == 'naive':

                                        new_load_signal = float(np.array(received[obj]['draw_off_load']['value']))
                                        if new_load_signal < 0:
                                            new_load_signal = 0
                                        else:
                                            new_load_signal = round(new_load_signal/1000, 3)

                                        new_backup_signal = float(np.array(received[obj]['command_backup']['value'])) \
                                                            * BACK_UP_POWER  # dummy command
                                        if new_backup_signal < 0:
                                            new_backup_signal = 0
                                        else:
                                            new_backup_signal = round(new_backup_signal, 3)

                                        new_production_signal = float(
                                            np.array(received[obj]['thermal_output_solar']['value']))  # dummy command
                                        if new_production_signal < 0:
                                            new_production_signal = 0
                                        else:
                                            new_production_signal = round(new_production_signal/1000, 3)

                                        new_temperature = float(np.array(received[obj]['tank_temperature']['value'])) + 273.15
                                        new_temperature = round(new_temperature, 3)

                                        newload = step_load[1:optimization_horizon]
                                        newload.append(new_load_signal)
                                        newproduction = step_production[1:optimization_horizon]
                                        newproduction.append(new_production_signal)
                                        new_tank_temperature = step_tank_temperature[1:optimization_horizon]
                                        new_tank_temperature.append(new_temperature)
                                        newbackup = step_backup[1:optimization_horizon]
                                        newbackup.append(new_backup_signal)

                                        stored['LOAD_PROFILE'] = newload
                                        stored['SOLAR_PRODUCTION'] = newproduction
                                        stored['T_PROFILE'] = new_tank_temperature
                                        stored['BACKUP_PROFILE'] = newbackup
                                        stored['STEP'] = optim_step

                                    new_signal = np.array(command_list[int(count_command)])

                                    command2send[obj]['command_backup'] = dataexchange(step, 'command', 'command_backup',
                                                                                       new_signal.tolist(), '-', obj_names,
                                                                                       obj_indexes)

                                    with  open(
                                            "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                                            'wb') as file_:

                                        pickle.dump(stored, file_)

                            else:

                                is_between = int(step/optimization_horizon)

                                if is_between == 1:
                                    if count_command == 0:

                                        is_optimization_ready = True
                                        command_list = list()

                                        with  open(
                                                "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                                                'rb') as file_:

                                            stored = pickle.load(file_)
                                            step_load = stored['LOAD_PROFILE']
                                            step_production = stored['SOLAR_PRODUCTION']
                                            step_tank_temperature = stored['T_PROFILE']
                                            step_backup = stored['BACKUP_PROFILE']

                                        if prediction_mode == 'perfect':

                                            measurements = (perfect_load_simu, perfect_prod_simu)

                                        elif prediction_mode == 'naive':

                                            new_load_signal = float(np.array(received[obj]['draw_off_load']['value']))
                                            if new_load_signal < 0:
                                                new_load_signal = 0.0
                                            else:
                                                new_load_signal = round(new_load_signal / 1000, 3)

                                            new_backup_signal = float(
                                                np.array(received[obj]['command_backup']['value'])) \
                                                                * BACK_UP_POWER  # dummy command
                                            if new_backup_signal < 0:
                                                new_backup_signal = 0.0
                                            else:
                                                new_backup_signal = round(new_backup_signal / 1000, 3)

                                            new_production_signal = float(np.array(
                                                received[obj]['thermal_output_solar']['value']))  # dummy command
                                            if new_production_signal < 0:
                                                new_production_signal = 0.0
                                            else:
                                                new_production_signal = round(new_production_signal / 1000, 3)

                                            new_temperature = float(
                                                np.array(received[obj]['tank_temperature']['value'])) + 273.15
                                            new_temperature = round(new_temperature, 3)

                                            newload = step_load.copy()
                                            newload = newload[1:optimization_horizon]
                                            newload.append(new_load_signal)
                                            newproduction = step_production.copy()
                                            newproduction = newproduction[1:optimization_horizon]
                                            newproduction.append(new_production_signal)
                                            new_tank_temperature = step_tank_temperature.copy()
                                            new_tank_temperature = new_tank_temperature[1:optimization_horizon]
                                            new_tank_temperature.append(new_temperature)
                                            newbackup = step_backup.copy()
                                            newbackup = newbackup[1:optimization_horizon]
                                            newbackup.append(new_backup_signal)

                                            stored['LOAD_PROFILE'] = newload
                                            stored['SOLAR_PRODUCTION'] = newproduction
                                            stored['T_PROFILE'] = new_tank_temperature
                                            stored['BACKUP_PROFILE'] = newbackup
                                            stored['OPTIMISATION_READY'] = is_optimization_ready

                                            measurements = (step_load,
                                                            new_load_signal,
                                                            step_production,
                                                            new_production_signal)

                                        prediction_result = prediction_unit(measurements, prediction_mode, step,
                                                                            optimization_horizon)

                                        optim_load = prediction_result[0]
                                        optim_production = prediction_result[1]

                                        T_ext = temperature_loss + 273.15
                                        cst_min = np.zeros(shape=1)
                                        cst_min[0] = 2 / 1000
                                        cst_max = np.zeros(shape=1)
                                        cst_max[0] = 6 / 1000

                                        A = list()

                                        for i in range(optimization_horizon):
                                            def_a = k * (-step_load[i] + step_production[i] + step_backup[i])
                                            A.append(def_a)

                                        if identification_mode == 'T_0':

                                            identification_result = identification_unit(UA_search_from_start, A,
                                                                                        step_tank_temperature, T_ext, k,
                                                                                        cst_min, cst_max,
                                                                                        identification_mode)
                                            t_init = UA_search_from_start_T_end(identification_result.x[0],
                                                                                (A, step_tank_temperature, T_ext, k))

                                        elif identification_mode == 'T_end':

                                            identification_result = identification_unit(UA_search_to_end, A,
                                                                                        step_tank_temperature, T_ext, k,
                                                                                        cst_min, cst_max,
                                                                                        identification_mode)
                                            t_init = step_tank_temperature[-1]

                                        identification_result = round(identification_result.x[0], 3)

                                        u_load = {}
                                        for i in range(len(optim_load)):
                                            if optim_load[i] > 0.:
                                                u_load[i] = 1
                                            else:
                                                u_load[i] = 0

                                        # tank_temperature = round(tank_temperature)

                                        storage_Einit = rho_water * volume * cp_water * t_init
                                        storage_Einit = round(storage_Einit, 3)

                                        energy2temperature = round(1 / (rho_water * volume * cp_water), 3)

                                        MODEL, TIME, LOAD, LOSS, PRODUCTION, STORAGE, BACK_UP, NODE \
                                            = ballon_solaire_backup(load_profile=optim_load,
                                                                    production_p=optim_production,
                                                                    back_up_power=2.,
                                                                    emin_storage=storage_Emin,
                                                                    emax_storage=storage_Emax,
                                                                    einit_storage=storage_Einit,
                                                                    external_temperature=T_ext,
                                                                    thermal_loss=identification_result,
                                                                    energy2temperature=energy2temperature,
                                                                    horizon=optimization_horizon,
                                                                    time_step=optim_time_step,
                                                                    alpha=alpha,
                                                                    u_load=u_load,
                                                                    indicator_mode=indicator_mode)

                                        if LpStatus[MODEL.status] != 'Optimal':
                                            new_signal = np.array(new_backup_signal)
                                            optim_step -= 1
                                        else:

                                            for i in range(int(optim_t_command)):
                                                command_list.append(BACK_UP.p.value[i + 1] / BACK_UP_POWER)

                                                # new_signal_backup = BACK_UP.p.value[0] / BACK_UP_POWER
                                            new_signal_float = command_list[int(count_command)]
                                            new_signal = np.array(new_signal_float)

                                            stored['COMMAND_LIST'] = command_list
                                        stored['STEP'] = optim_step

                                        with  open(
                                                "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                                                'wb') as file_:

                                            pickle.dump(stored, file_)

                                        command2send[obj]['command_backup'] = dataexchange(step, 'command',
                                                                                           'command_backup',
                                                                                           new_signal.tolist(), '-',
                                                                                           obj_names, obj_indexes)

                                    else:

                                        with  open(
                                                "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                                                'rb') as file_:

                                            stored = pickle.load(file_)
                                            step_load = stored['LOAD_PROFILE']
                                            step_production = stored['SOLAR_PRODUCTION']
                                            step_tank_temperature = stored['T_PROFILE']
                                            step_backup = stored['BACKUP_PROFILE']

                                        new_load_signal = float(np.array(received[obj]['draw_off_load']['value']))
                                        if new_load_signal < 0:
                                            new_load_signal = 0
                                        else:
                                            new_load_signal = round(new_load_signal / 1000, 3)

                                        new_backup_signal = float(
                                            np.array(received[obj]['command_backup']['value'])) \
                                                            * BACK_UP_POWER  # dummy command
                                        if new_backup_signal < 0:
                                            new_backup_signal = 0
                                        else:
                                            new_backup_signal = round(new_backup_signal, 3)

                                        new_production_signal = float(
                                            np.array(
                                                received[obj]['thermal_output_solar']['value']))  # dummy command
                                        if new_production_signal < 0:
                                            new_production_signal = 0
                                        else:
                                            new_production_signal = round(new_production_signal / 1000, 3)

                                        new_temperature = float(
                                            np.array(received[obj]['tank_temperature']['value'])) + 273.15
                                        new_temperature = round(new_temperature, 3)

                                        newload = step_load[1:optimization_horizon]
                                        newload.append(new_load_signal)
                                        newproduction = step_production[1:optimization_horizon]
                                        newproduction.append(new_production_signal)
                                        new_tank_temperature = step_tank_temperature[1:optimization_horizon]
                                        new_tank_temperature.append(new_temperature)
                                        newbackup = step_backup[1:optimization_horizon]
                                        newbackup.append(new_backup_signal)

                                        stored['LOAD_PROFILE'] = newload
                                        stored['SOLAR_PRODUCTION'] = newproduction
                                        stored['T_PROFILE'] = new_tank_temperature
                                        stored['BACKUP_PROFILE'] = newbackup
                                        stored['STEP'] = optim_step

                                        with  open(
                                                "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                                                'wb') as file_:

                                            pickle.dump(stored, file_)

                                        new_signal = np.array(new_backup_signal)
                                        command2send[obj]['command_backup'] = dataexchange(step, 'command',
                                                                                           'command_backup',
                                                                                           new_signal.tolist(), '-',
                                                                                           obj_names,
                                                                                           obj_indexes)


                        else:

                            with  open(
                                        "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                                        'rb') as file_:

                                    stored = pickle.load(file_)
                                    step_load = stored['LOAD_PROFILE']
                                    step_production = stored['SOLAR_PRODUCTION']
                                    step_thermal_losses = stored['THERMAL_LOSS']
                                    tank_temperature = stored['STATE_OF_CHARGE']

                            thermal_loss_float = (tank_temperature - temperature_loss) * tank_loss_factor
                            thermal_loss = round(thermal_loss_float, 0)

                            synchronizer = round(synchronizer)

                            new_load_signal_float = float(
                                np.array(received[obj]['draw_off_load']['value']))  # dummy command

                            if new_load_signal_float < 0:
                                new_load_signal = 0
                            else:
                                new_load_signal = round(new_load_signal_float, 0)

                            new_production_signal_float = float(
                                np.array(received[obj]['thermal_output_solar']['value']))  # dummy command

                            if new_production_signal_float < 0:
                                new_production_signal = 0
                            else:
                                new_production_signal = round(new_production_signal_float, 0)

                            optim_load = step_load
                            optim_production = step_production
                            optim_losses = step_thermal_losses


                            for i in range(int(synchronizer)):

                                optim_load[i] = optim_load[optimization_horizon-1] + (i + 1) * (new_load_signal - optim_load[optimization_horizon-1]) / synchronizer
                                optim_production[i] = optim_production[optimization_horizon-1] + (i + 1) * (new_production_signal - optim_production[optimization_horizon-1]) / synchronizer
                                optim_losses[i] = optim_losses[optimization_horizon-1] + (i + 1) * (thermal_loss - optim_losses[optimization_horizon-1]) / synchronizer

                            # Test of a perfect prevision in order to see the efficiency of the MPC method
                            limit_break = len(perfect_load)
                            if step + optimization_horizon > limit_break:

                                optim_load = perfect_load_simu[step:limit_break]
                                optim_production = perfect_prod_simu[step:limit_break]

                                for i in range(step + optimization_horizon - limit_break):
                                    optim_production.append(perfect_load_simu[limit_break - optimization_horizon + i])
                                    optim_load.append(perfect_load_simu[limit_break - optimization_horizon + i])

                            else:
                                optim_load = perfect_load_simu[step-1:step + optimization_horizon-1]
                                optim_production = perfect_prod_simu[step-1:step + optimization_horizon-1]

                            storage_init_temperature = tank_temperature + 273.15
                            storage_Einit = rho_water * volume * cp_water * storage_init_temperature

                            MODEL, TIME, LOAD, LOSS, PRODUCTION, STORAGE, BACK_UP, NODE \
                                = ballon_solaire_backup(load_profile=optim_load,
                                                        loss_profile=optim_losses,
                                                        production_p=optim_production,
                                                        back_up_power=BACK_UP_POWER,
                                                        emin_storage=storage_Emin,
                                                        emax_storage=storage_Emax,
                                                        einit_storage=storage_Einit,
                                                        horizon=optimization_horizon,
                                                        time_step=optim_time_step)
                            # print_results()

                            new_signal_float = (STORAGE.e.value[1]) / rho_water / volume / cp_water - 273.15
                            is_backup = BACK_UP.p.value[0]


                            if is_backup == 0:

                                new_signal = np.array(storage_min_temperature - 273.15)

                            else:

                                if new_signal_float < 0:

                                    new_signal = np.array(storage_min_temperature - 273.15)

                                else:

                                    new_signal = np.array(new_signal_float)

                            # new_horizon = new_horizon*synchronizer
                            newload = step_load[synchronizer : optimization_horizon]
                            newproduction = step_production[synchronizer : optimization_horizon]
                            newlosses = step_thermal_losses[synchronizer : optimization_horizon]

                            for i in range(synchronizer):

                                inter_load = step_load[optimization_horizon-1] + (i+1)*(new_load_signal-step_load[optimization_horizon-1])/synchronizer
                                inter_prod = step_production[optimization_horizon-1] + (i+1)*(new_production_signal-step_production[optimization_horizon-1])/synchronizer
                                inter_losses = step_thermal_losses[optimization_horizon-1] + (i+1)*(thermal_loss - step_thermal_losses[optimization_horizon-1])/synchronizer

                                with  open(
                                            "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                                            'rb') as file_:

                                    stored = pickle.load(file_)
                                    newload.append(inter_load)
                                    newproduction.append(inter_prod)
                                    newlosses.append(inter_losses)
                                    stored['INTER_LOAD'] = inter_load
                                    stored['INTER_PROD'] = inter_prod
                                    stored['INTER_LOSS'] = inter_losses

                                with  open(
                                            "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                                            'wb') as file_:

                                    pickle.dump(stored, file_)

                            tank_temperature_float = float(np.array(received[obj]['tank_temperature']['value']))
                            tank_temperature = round(tank_temperature_float)

                            stored['LOAD_PROFILE'] = newload
                            stored['SOLAR_PRODUCTION'] = newproduction
                            stored['STATE_OF_CHARGE'] = tank_temperature

                            command2send[obj]['command_backup'] = dataexchange(step, 'command', 'command_backup', new_signal.tolist(), '-', obj_names, obj_indexes)

                else:
                    new_signal = np.array([0])

                if self.print_control_signals:
                    try:
                        print (obj+'.'+ctrl_signal, ' : ', new_signal.round(1))
                    except:
                        print (obj+'.'+ctrl_signal, ' : ', new_signal)

        sent = send(self, json.dumps(command2send))
        if self.print_time_steps:
            print ('Current time step: ', step)
        if self.print_control_signals or self.print_measurement_signals:
            print ('==============================================================================================================')
        self.step += 1

if __name__ == '__main__':
    sock = ClientObject()  # generate client object
    run = True  # while run is True, the loop continues
    i = 0  # for checking the number of time steps
    while run is True:  # run the client
        sock.do_step()  # call the "do_step" function above
        if i == sock.nsteps-1:  # at the llast time step set run to false to stop the loop
            run = False
        i += 1  # update time step counter
    print ('simulation finished')
    del sock  # delete the client object
    #raw_input('Press Enter to exit from Client Window ... ')
