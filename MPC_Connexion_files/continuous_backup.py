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
from MPC_Connexion_files.Solar_tank_model import ballon_solaire_backup, print_results, UA_search_from_start, UA_search_from_start_T_end, UA_search_to_end
from MPC_Connexion_files.Solar_tank_model import ideal_water_tank
from MPC_Connexion_files.MPC_Methods import identification_unit, prediction_unit
from pulp import LpStatus
import time
import math
import pandas as pd

def dataexchange(step, varname, vartype, value, unit, obj_names, obj_indexes):
    return {'step': step, 'varname': varname,'vartype': vartype, 'unit': unit, 'value': value, 'obj_names': obj_names, 'obj_indexes': obj_indexes}

def receive(self):  # function for receiving the measurement data
    received = self.s.recv(10000)
    received = received.decode('utf-8')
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

    def __init__(self, tosend):  # at initialisation, connect to socket
        self.step = 0
        # socket creation and connection
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.connect(("127.0.0.1",50004))  # connect via localhost
        self.s = s  # add socket (s) to the instance (self) attributes
        # receive object identification message
        self.config = json.loads(receive(self))  # receive the configuration message from Dimosim
        self.nsteps = self.config['nsteps']  # get the number of time steps from the configuration message
        self.start = self.config['start']
        if self.config['timestep'] == "10min":
            self.freq = '10T'
            self.optim_time_step = 10
        del self.config['nsteps']
        del self.config['start']
        del self.config['timestep']
        # del self.config['nominal_backup'] # receive the configuration message from Dimosim
        # delete this since is it stored directly as an attribute
        print (self.config)  # for checking what arrived from Dimosim
        self.print_control_signals = True  # to print the control signals output before sending them
        self.print_measurement_signals = True  # to print measurement signals that come in from Dimosim
        self.print_time_steps = False  # the time step number can be printed
        # del self.config['energy2temp']
        # del self.config['Tmin']
        # del self.config['Tmax']
        # del self.config['T_ext']
        self.time = pd.date_range(start=self.start, periods=self.nsteps, freq=self.freq)
        self.statevariable = pd.DataFrame(data={"tank_temperature": np.zeros(self.nsteps)}, index=self.time)
        self.controlvariable = pd.DataFrame(data={"command_backup": np.zeros(self.nsteps)}, index=self.time)
        self.externalconditions = pd.DataFrame(data={"thermal_output_solar": np.zeros(self.nsteps)}, index=self.time)
        self.internalloads = pd.DataFrame(data={"draw_off_load": np.zeros(self.nsteps)}, index=self.time)
        tosend['backuppower'] = self.config['nominal_backup']
        del self.config['nominal_backup']
        tosend['energy2temp'] = self.config['energy2temp']
        del self.config['energy2temp']
        tosend['Emin'] = self.config['Tmin'] * tosend['energy2temp']
        tosend['Tmin'] = self.config['Tmin']
        del self.config['Tmin']
        tosend['Emax'] = self.config['Tmax'] * tosend['energy2temp']
        del self.config['Tmax']
        tosend['T_ext'] = self.config['T_ext']
        del self.config['T_ext']

    def do_step(self, tosend):  # this is called at each time step of the co-simulation
        step = self.step  # the external controller time step
        received = json.loads(receive(self))  # receive data from Dimosim by launching the "receive" function

        if self.print_control_signals or self.print_measurement_signals:  # print measurement input if print has been set to true
            print ('')
            print ('External controller input/output - Time step number: ', step)
            print ('==============================================================================================================')
        #     print ('---------------------------------------------------------------------------------------------------------------')
        # if self.print_measurement_signals:
        #     print ('MEASUREMENT received from DIMOSIM:')
        #     for obj in received.keys():
        #         for meas in received[obj].keys():
        #             print (obj+'.'+meas, ' : ', np.array(received[obj][meas]['value']).round(1), ' ', received[obj][meas]['unit'])
        #     print ('---------------------------------------------------------------------------------------------------------------')
        # if self.print_control_signals:
        #     print ('CONTROL SIGNALS sent to DIMOSIM:')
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

                alpha = tosend['alpha']
                optim_time_step = self.optim_time_step
                prediction_mode = tosend['PREDICTION']
                identification_mode = tosend['IDENTIFICATION']
                is_optimization_ready = tosend['OPTIMISATION_READY']
                BACK_UP_POWER = tosend['backuppower']
                energy2temperature = tosend['energy2temp']

                synchronizer = 1

                perfect_load = []
                perfect_prod = []

                inter_load = 0.
                inter_prod = 0.

                # if synchronizer < 1:
                #
                #     for i in range(len(perfect_load_simu)):
                #
                #         inv_sync = 1 / synchronizer
                #         modulo = i % inv_sync
                #
                #         if modulo != 0:
                #
                #             inter_load = inter_load + perfect_load_simu[i]
                #             inter_prod = inter_prod + perfect_prod_simu[i]
                #
                #         else:
                #
                #             inter_load = inter_load + perfect_load_simu[i]
                #             inter_prod = inter_prod + perfect_prod_simu[i]
                #
                #             perfect_load.append(inter_load)
                #             perfect_prod.append(inter_prod)
                #
                #             inter_load = 0.
                #             inter_prod = 0.

                # elif synchronizer == 1:
                #
                #     for i in range(len(perfect_load_simu)):
                #
                #         perfect_load.append(perfect_load_simu[i])
                #         perfect_prod.append(perfect_prod_simu[i])

                # else:
                #     for i in range(len(perfect_load_simu)):
                #         if i == 0:
                #             perfect_load.append(perfect_load_simu[i])
                #             perfect_prod.append(perfect_prod_simu[i])
                #         else:
                #             for j in range(int(synchronizer)):
                #                 previous_inter_load = perfect_load_simu[i-1]
                #                 perfect_load.append(previous_inter_load + (j + 1) * (perfect_load_simu[i] - previous_inter_load) / synchronizer)
                #                 previous_inter_prod = perfect_prod_simu[i - 1]
                #                 perfect_prod.append(previous_inter_prod + (j + 1) * (
                #                         perfect_prod_simu[i] - previous_inter_prod) / synchronizer)

                storage_min_temperature = 60 + 273.15  # K
                storage_max_temperature = 90 + 273.15  # K

                (storage_Emin, storage_Emax) = float(round(storage_min_temperature*energy2temperature,1)), \
                                               float(round(storage_max_temperature*energy2temperature,1))  # Storage

                if obj == 'DHWProduction':

                    init_time = tosend['initialization_time']
                    horizon = tosend['horizon']
                    temperature_loss = tosend['T_ext']
                    t_command = tosend['t_command']
                    indicator_mode = tosend['indicator']
                    estimation_time = tosend['estimation_time']

                    optimization_horizon = round(horizon * 60 / optim_time_step)
                    optim_t_command = round(t_command * 60 / optim_time_step, 1)
                    init_time = round(init_time * 60 / optim_time_step, 1)
                    estimation_time = int(estimation_time * 60 / optim_time_step)

                    if step < init_time:

                        # if synchronizer < 1:
                        #
                        #     tank_temperature_float = float(np.array(received[obj]['tank_temperature']['value']))
                        #     tank_temperature = round(tank_temperature_float,0)
                        #
                        #     thermal_loss_float = (tank_temperature_float - temperature_loss)*tank_loss_factor
                        #     thermal_loss = round(thermal_loss_float,0)
                        #
                        #     new_load_signal_float = float(np.array(received[obj]['draw_off_load']['value']))  # dummy command
                        #
                        #     if new_load_signal_float < 0:
                        #         new_load_signal = 0
                        #     else:
                        #         new_load_signal = round(new_load_signal_float, 0)
                        #
                        #     new_production_signal_float = float(np.array(received[obj]['thermal_output_solar']['value']))  # dummy command
                        #
                        #     if new_production_signal_float < 0:
                        #         new_production_signal = 0
                        #     else:
                        #         new_production_signal = round(new_production_signal_float, 0)
                        #
                        #     inv_sync = 1/synchronizer
                        #     modulo = step % inv_sync
                        #
                        #     if modulo != 0:
                        #
                        #         with  open(
                        #                 "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                        #                 'rb') as file_:
                        #
                        #             stored = pickle.load(file_)
                        #             inter_load = stored['INTER_LOAD']
                        #             inter_prod = stored['INTER_PROD']
                        #             inter_losses = stored['INTER_LOSS']
                        #
                        #         inter_load = inter_load + new_load_signal
                        #         inter_prod = inter_prod + new_production_signal
                        #         inter_losses = inter_losses + thermal_loss
                        #
                        #         with  open(
                        #                 "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                        #                 'rb') as file_:
                        #
                        #             stored = pickle.load(file_)
                        #             stored['INTER_LOAD'] = inter_load
                        #             stored['INTER_PROD'] = inter_prod
                        #             stored['INTER_LOSS'] = inter_losses
                        #
                        #         with  open(
                        #                 "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                        #                 'wb') as file_:
                        #
                        #             pickle.dump(stored, file_)
                        #
                        #     else:
                        #
                        #         with  open(
                        #                 "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                        #                 'rb') as file_:
                        #
                        #             stored = pickle.load(file_)
                        #             inter_load = stored['INTER_LOAD']
                        #             inter_prod = stored['INTER_PROD']
                        #             inter_losses = stored['INTER_LOSS']
                        #
                        #         new_load_signal = (inter_load + new_load_signal) * synchronizer
                        #         new_load_signal = round(new_load_signal, 0)
                        #
                        #         new_production_signal = (inter_prod + new_production_signal) * synchronizer
                        #         new_production_signal = round(new_production_signal, 0)
                        #
                        #         thermal_loss = (inter_losses + thermal_loss) * synchronizer
                        #         thermal_loss = round(thermal_loss, 0)
                        #
                        #         tank_temperature_float = float(np.array(received[obj]['tank_temperature']['value']))
                        #         tank_temperature = round(tank_temperature_float)
                        #
                        #         inter_load = 0.
                        #         inter_prod = 0.
                        #         inter_losses = 0.
                        #
                        #         with  open(
                        #                 "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                        #                 'rb') as file_:
                        #
                        #             stored = pickle.load(file_)
                        #             stored['LOAD_PROFILE'].append(new_load_signal)
                        #             stored['SOLAR_PRODUCTION'].append(new_production_signal)
                        #             stored['THERMAL_LOSS'].append(thermal_loss)
                        #             stored['STATE_OF_CHARGE'] = tank_temperature
                        #             stored['INTER_LOAD'] = inter_load
                        #             stored['INTER_PROD'] = inter_prod
                        #             stored['INTER_LOSS'] = inter_losses
                        #
                        #         with  open(
                        #                 "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                        #                 'wb') as file_:
                        #
                        #             pickle.dump(stored, file_)

                        if synchronizer == 1:

                            tank_temperature = float(np.array(received[obj]['tank_temperature']['value'])) + 273.15
                            tank_temperature = float(round(tank_temperature, 2))
                            self.statevariable['tank_temperature'][step] = tank_temperature

                            hysteresis = 5.

                            is_above = tank_temperature > (storage_min_temperature + hysteresis / 2.)
                            is_below = tank_temperature < (storage_min_temperature - hysteresis / 2.)

                            if step == 0:
                                new_signal = np.array(0.)
                            else:
                                rising = self.statevariable['tank_temperature'][step - 1] < tank_temperature
                                if rising:
                                    if is_above:
                                        new_signal = np.array(0.)
                                    else:
                                        new_signal = np.array(1.)
                                else:
                                    if is_below:
                                        new_signal = np.array(1.)
                                    else:
                                        new_signal = np.array(0.)

                            command2send[obj]['command_backup'] = dataexchange(step, 'command', 'command_backup',
                                                                               new_signal.tolist(), '-', obj_names,
                                                                               obj_indexes)

                            new_load_signal_float = float(
                                np.array(received[obj]['draw_off_load']['value']))/1000.  # dummy command

                            if new_load_signal_float < 0:

                                new_load_signal = 0.0

                            else:

                                new_load_signal = float(round(new_load_signal_float,3))

                            new_backup_signal_float = float(
                                np.array(received[obj]['command_backup']['value'])) * BACK_UP_POWER   # dummy command

                            if new_backup_signal_float < 0:

                                new_backup_signal = 0.0

                            else:

                                new_backup_signal = float(round(new_backup_signal_float,3))

                            new_production_signal_float = float(
                                np.array(received[obj]['thermal_output_solar']['value']))/1000.  # dummy command

                            if new_production_signal_float < 0:

                                new_production_signal = 0.0

                            else:

                                new_production_signal = float(round(new_production_signal_float,3))

                            self.internalloads['draw_off_load'][step] = new_load_signal
                            self.externalconditions['thermal_output_solar'][step] = new_production_signal
                            self.controlvariable['command_backup'][step] = new_backup_signal
                            tosend['STEP'] += 1

                        # else:
                        #
                        #     synchronizer = round(synchronizer)
                        #
                        #     with  open(
                        #                 "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                        #                 'rb') as file_:
                        #
                        #         stored = pickle.load(file_)
                        #         previous_inter_load = stored['INTER_LOAD']
                        #         previous_inter_prod = stored['INTER_PROD']
                        #         previous_thermal_loss = stored['INTER_LOSS']
                        #
                        #     tank_temperature_float = float(np.array(received[obj]['tank_temperature']['value']))
                        #     tank_temperature = round(tank_temperature_float, 0)
                        #
                        #     thermal_loss_float = (tank_temperature_float - temperature_loss) * tank_loss_factor
                        #     thermal_loss = round(thermal_loss_float, 0)
                        #
                        #     new_load_signal_float = float(
                        #             np.array(received[obj]['draw_off_load']['value']))  # dummy command
                        #
                        #     if new_load_signal_float < 0:
                        #         new_load_signal = 0.0
                        #     else:
                        #         new_load_signal = round(new_load_signal_float, 0)
                        #
                        #     new_production_signal_float = float(
                        #             np.array(received[obj]['thermal_output_solar']['value']))  # dummy command
                        #
                        #     if new_production_signal_float < 0:
                        #         new_production_signal = 0.0
                        #     else:
                        #         new_production_signal = round(new_production_signal_float, 0)
                        #
                        #     for i in range(int(synchronizer)):
                        #
                        #         inter_load = previous_inter_load + (i+1)*(new_load_signal-previous_inter_load)/synchronizer
                        #         inter_prod = previous_inter_prod + (i+1)*(new_production_signal-previous_inter_prod)/synchronizer
                        #         inter_losses = previous_thermal_loss + (i+1)*(thermal_loss - previous_thermal_loss)/synchronizer
                        #
                        #         with  open(
                        #                     "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                        #                     'rb') as file_:
                        #
                        #             stored = pickle.load(file_)
                        #             stored['LOAD_PROFILE'].append(inter_load)
                        #             stored['SOLAR_PRODUCTION'].append(inter_prod)
                        #             stored['THERMAL_LOSS'].append(inter_losses)
                        #             stored['INTER_LOAD'] = inter_load
                        #             stored['INTER_PROD'] = inter_prod
                        #             stored['INTER_LOSS'] = inter_losses
                        #
                        #         with  open(
                        #                     "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                        #                     'wb') as file_:
                        #
                        #             pickle.dump(stored, file_)

                    else:

                        # if synchronizer < 1:
                        #
                        #     tank_temperature_float = float(np.array(received[obj]['tank_temperature']['value']))
                        #     tank_temperature = round(tank_temperature_float, 0)
                        #
                        #     thermal_loss_float = (tank_temperature_float - temperature_loss) * tank_loss_factor
                        #     thermal_loss = round(thermal_loss_float, 0)
                        #
                        #     new_load_signal_float = float(
                        #         np.array(received[obj]['draw_off_load']['value']))  # dummy command
                        #
                        #     if new_load_signal_float < 0:
                        #         new_load_signal = 0
                        #     else:
                        #         new_load_signal = round(new_load_signal_float, 0)
                        #
                        #     new_production_signal_float = float(
                        #         np.array(received[obj]['thermal_output_solar']['value']))  # dummy command
                        #
                        #     if new_production_signal_float < 0:
                        #         new_production_signal = 0
                        #     else:
                        #         new_production_signal = round(new_production_signal_float, 0)
                        #
                        #     inv_sync = 1 / synchronizer
                        #     modulo = step % inv_sync
                        #
                        #     if modulo != 0:
                        #
                        #         with  open(
                        #                 "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                        #                 'rb') as file_:
                        #
                        #             stored = pickle.load(file_)
                        #             inter_load = stored['INTER_LOAD']
                        #             inter_prod = stored['INTER_PROD']
                        #             inter_losses = stored['INTER_LOSS']
                        #
                        #         inter_load = inter_load + new_load_signal
                        #         inter_prod = inter_prod + new_production_signal
                        #         inter_losses = inter_losses + thermal_loss
                        #
                        #         with  open("C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                        #                 'rb') as file_:
                        #
                        #             stored = pickle.load(file_)
                        #             stored['INTER_LOAD'] = inter_load
                        #             stored['INTER_PROD'] = inter_prod
                        #             stored['INTER_LOSS'] = inter_losses
                        #
                        #         with  open("C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                        #                 'wb') as file_:
                        #
                        #             pickle.dump(stored, file_)
                        #
                        #         new_signal = np.array(60.0)
                        #
                        #         command2send[obj]['set_point'] = dataexchange(step, 'set_point', 'temperature',
                        #                                                       new_signal.tolist(), 'degC',
                        #                                                       obj_names,
                        #                                                       obj_indexes)
                        #
                        #     else:
                        #
                        #         nb_step = round(horizon * 60 / optim_time_step)
                        #
                        #         with  open("C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                        #                 'rb') as file_:
                        #
                        #             stored = pickle.load(file_)
                        #             inter_load = stored['INTER_LOAD']
                        #             inter_prod = stored['INTER_PROD']
                        #             inter_losses = stored['INTER_LOSS']
                        #             step_load = stored['LOAD_PROFILE']
                        #             step_production = stored['SOLAR_PRODUCTION']
                        #             step_thermal_losses = stored['THERMAL_LOSS']
                        #             tank_temperature = stored['STATE_OF_CHARGE']
                        #
                        #         thermal_loss_float = (tank_temperature - temperature_loss) * tank_loss_factor
                        #         thermal_loss = round(thermal_loss_float)
                        #
                        #         thermal_loss = (inter_losses + thermal_loss) * synchronizer
                        #
                        #         new_load_signal = (inter_load + new_load_signal) * synchronizer
                        #         new_load_signal = round(new_load_signal)
                        #
                        #         new_production_signal = (inter_prod + new_production_signal) * synchronizer
                        #         new_production_signal = round(new_production_signal)
                        #
                        #         optim_load = step_load
                        #         optim_load[0] = new_load_signal
                        #
                        #         optim_production = step_production
                        #         optim_production[0] = new_production_signal
                        #
                        #         optim_losses = step_thermal_losses
                        #         optim_losses[0] = thermal_loss
                        #
                        #         storage_init_temperature = tank_temperature + 273.15
                        #         storage_Einit = rho_water * volume * cp_water * storage_init_temperature
                        #
                        #
                        #         start = time.time()
                        #
                        #         MODEL, TIME, LOAD, LOSS, PRODUCTION, STORAGE, BACK_UP, NODE \
                        #             = ballon_solaire_backup(load_profile=optim_load,
                        #                                     loss_profile=optim_losses,
                        #                                     production_p=optim_production,
                        #                                     back_up_power=BACK_UP_POWER,
                        #                                     emin_storage=storage_Emin,
                        #                                     emax_storage=storage_Emax,
                        #                                     einit_storage=storage_Einit,
                        #                                     horizon=optimization_horizon,
                        #                                     time_step=optim_time_step,
                        #                                     alpha = alpha,
                        #                                     u_load = u_load)
                        #         # print_results()
                        #
                        #         end = time.time()
                        #
                        #         new_signal_float = (STORAGE.e.value[1]) / rho_water / volume / cp_water - 273.15
                        #         is_backup = BACK_UP.p.value[0]
                        #
                        #         # # Save energy flows into a CSV file
                        #         # save_energy_flows(NODE, file_name=WORK_PATH + r'\results\storage_design')
                        #
                        #         if is_backup == 0:
                        #                 new_signal = 0
                        #         else:
                        #             if new_signal_float < 0:
                        #                 new_signal = 1
                        #             else:
                        #                 new_signal = np.array(is_backup)
                        #
                        #         newload = step_load[1:nb_step]
                        #         newload.append(new_load_signal)
                        #         newproduction = step_production[1:nb_step]
                        #         newproduction.append(new_production_signal)
                        #         new_losses = step_thermal_losses[1:nb_step]
                        #         new_losses.append(thermal_loss)
                        #
                        #         tank_temperature_float = float(np.array(received[obj]['tank_temperature']['value']))
                        #         tank_temperature = round(tank_temperature_float, 0)
                        #
                        #         stored['LOAD_PROFILE'] = newload
                        #         stored['SOLAR_PRODUCTION'] = newproduction
                        #         stored['STATE_OF_CHARGE'] = tank_temperature
                        #
                        #         command2send[obj]['command_backup'] = dataexchange(step, 'command', 'command_backup',
                        #                                                            new_signal.tolist(), '-', obj_names,
                        #                                                            obj_indexes)
                        #
                        #         with  open(
                        #                     "C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control/Database.txt",
                        #                     'wb') as file_:
                        #             pickle.dump(stored, file_)

                        if synchronizer == 1:

                            optim_step = tosend['STEP']
                            count_infeasible = tosend['COUNT_INFEASIBLE_PROCESS']
                            count_unbounded = tosend['COUNT_UNBOUNDED_PROCESS']
                            count_undefined = tosend['COUNT_UNDEFINED_PROCESS']
                            count_opti_notsolved = tosend['COUNT_NOTSOLVED_PROCESS_OPTI']
                            count_unopti_notsolved = tosend['COUNT_NOTSOLVED_PROCESS_UNOPTI']

                            count_command = optim_step % optim_t_command

                            if is_optimization_ready:

                                if count_command == 0:

                                    command_list = list()

                                    path = 'C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control'
                                    csv_name = '/7days_test.csv'
                                    df = pd.DataFrame.from_csv(path + csv_name, sep=';')

                                    column_names = df.columns.values

                                    column_names[0] = "Tirage d'eau chaude sanitaire"
                                    column_names[1] = "Production solaire d'eau chaude sanitaire"
                                    column_names[2] = "Temperature moyenne au sein du ballon d'eau chaude solaire"
                                    column_names[3] = "Apport thermique du back-up"

                                    perfect_load_simu = list(df["Tirage d'eau chaude sanitaire"].values)
                                    perfect_prod_simu = list(df["Tirage d'eau chaude sanitaire"].values)

                                    if prediction_mode == 'perfect':

                                        measurements = (perfect_load_simu, perfect_prod_simu)

                                        new_load_signal = float(
                                            np.array(received[obj]['draw_off_load']['value'])) / 1000.
                                        if new_load_signal < 0:
                                            new_load_signal = 0.0
                                        else:
                                            new_load_signal = float(round(new_load_signal, 3))

                                        new_backup_signal = float(
                                            np.array(received[obj]['command_backup']['value'])) \
                                                            * BACK_UP_POWER  # dummy command
                                        if new_backup_signal < 0:
                                            new_backup_signal = 0.0
                                        else:
                                            new_backup_signal = float(round(new_backup_signal, 3))

                                        new_production_signal = float(np.array(
                                            received[obj]['thermal_output_solar'][
                                                'value'])) / 1000.  # dummy command
                                        if new_production_signal < 0:
                                            new_production_signal = 0.0
                                        else:
                                            new_production_signal = float(round(new_production_signal, 3))

                                        new_temperature = float(
                                            np.array(received[obj]['tank_temperature']['value'])) + 273.15
                                        new_temperature = float(round(new_temperature, 2))

                                        self.statevariable['tank_temperature'][step] = new_temperature
                                        self.internalloads['draw_off_load'][step] = new_load_signal
                                        self.externalconditions['thermal_output_solar'][
                                            step] = new_production_signal
                                        self.controlvariable['command_backup'][step] = new_backup_signal

                                    elif prediction_mode == 'naive':

                                        new_load_signal = float(
                                            np.array(received[obj]['draw_off_load']['value'])) / 1000.
                                        if new_load_signal < 0:
                                            new_load_signal = 0.0
                                        else:
                                            new_load_signal = float(round(new_load_signal, 3))

                                        new_backup_signal = float(
                                            np.array(received[obj]['command_backup']['value'])) \
                                                            * BACK_UP_POWER  # dummy command
                                        if new_backup_signal < 0:
                                            new_backup_signal = 0.0
                                        else:
                                            new_backup_signal = float(round(new_backup_signal, 3))

                                        new_production_signal = float(np.array(
                                            received[obj]['thermal_output_solar'][
                                                'value'])) / 1000.  # dummy command
                                        if new_production_signal < 0:
                                            new_production_signal = 0.0
                                        else:
                                            new_production_signal = float(round(new_production_signal, 3))

                                        new_temperature = float(
                                            np.array(received[obj]['tank_temperature']['value'])) + 273.15
                                        new_temperature = float(round(new_temperature, 2))

                                        self.statevariable['tank_temperature'][step] = new_temperature
                                        self.internalloads['draw_off_load'][step] = new_load_signal
                                        self.externalconditions['thermal_output_solar'][step] = new_production_signal
                                        self.controlvariable['command_backup'][step] = new_backup_signal

                                        measurements = (self.internalloads,
                                                        new_load_signal,
                                                        self.externalconditions,
                                                        new_production_signal)

                                    prediction_result = prediction_unit(measurements, prediction_mode, step,
                                                                        optimization_horizon)

                                    optim_load = list(prediction_result["DHW_load"])
                                    optim_production = list(prediction_result["Solar_Production"])

                                    T_ext = int(temperature_loss - 0.15)
                                    cst_min = np.zeros(shape=1)
                                    cst_min[0] = 1. / 1000.
                                    cst_max = np.zeros(shape=1)
                                    cst_max[0] = 5. / 1000.

                                    A = list()

                                    k = optim_time_step / 60. / energy2temperature

                                    load_profile = self.internalloads["draw_off_load"].values[0: step]
                                    solar_profile = self.externalconditions["thermal_output_solar"].values[0: step]
                                    backup_profile = self.controlvariable["command_backup"].values[0: step]

                                    for i in range(estimation_time):
                                        def_a = -load_profile[-i - 1] + solar_profile[-i - 1] + backup_profile[-i - 1]
                                        A.append(k * def_a)

                                    A.reverse()

                                    iden_tank_temperature = self.statevariable['tank_temperature'][
                                                            step - estimation_time: step]

                                    if identification_mode == 'T_0':

                                        identification_result = identification_unit(UA_search_from_start, A,
                                                                                    iden_tank_temperature, T_ext, k,
                                                                                    cst_min, cst_max,
                                                                                    identification_mode)
                                        t_init = UA_search_from_start_T_end(identification_result.x[0],
                                                                            (A, iden_tank_temperature, T_ext, k))

                                    elif identification_mode == 'T_end':

                                        identification_result = identification_unit(UA_search_to_end, A,
                                                                                    iden_tank_temperature, T_ext, k,
                                                                                    cst_min, cst_max,
                                                                                    identification_mode)
                                        t_init = self.statevariable['tank_temperature'][step]

                                    identification_result = float(round(identification_result.x[0], 3))

                                    u_load = {}
                                    for i in range(len(optim_load)):
                                        if optim_load[i] > 0.:
                                            u_load[i] = 1
                                        else:
                                            u_load[i] = 0

                                    # tank_temperature = round(tank_temperature)

                                    storage_Einit = energy2temperature * t_init
                                    storage_Einit = float(round(storage_Einit, 1))

                                    energy2temp = float(round(1 / energy2temperature, 2))

                                    MODEL, TIME, LOAD, LOSS, PRODUCTION, STORAGE, BACK_UP, NODE \
                                        = ideal_water_tank(load_profile=optim_load,
                                                                       production_p=optim_production,
                                                                       back_up_power=BACK_UP_POWER,
                                                                       emin_storage=storage_Emin,
                                                                       emax_storage=storage_Emax,
                                                                       einit_storage=storage_Einit,
                                                                       external_temperature=int(T_ext),
                                                                       thermal_loss=identification_result,
                                                                       energy2temperature=energy2temp,
                                                                       horizon=optimization_horizon,
                                                                       time_step=optim_time_step,
                                                                       alpha=alpha,
                                                                       u_load=u_load,
                                                                       indicator_mode=indicator_mode,
                                                                       fracgap=0.1,
                                                                       sec_time='20')

                                    if LpStatus[MODEL.status] == 'Not Solved':
                                        for i in range(len(optim_load)):
                                            optim_load[i] = round(optim_load[i], 1)
                                            optim_production[i] = round(optim_production[i], 1)

                                        storage_Emax_Unopt = int(storage_Emax)
                                        energy2temp = float(round(1 / energy2temperature, 1))

                                        MODEL, TIME, LOAD, LOSS, PRODUCTION, STORAGE, BACK_UP, NODE \
                                            = ideal_water_tank(load_profile=optim_load,
                                                                           production_p=optim_production,
                                                                           back_up_power=int(BACK_UP_POWER),
                                                                           emin_storage=storage_Emin,
                                                                           emax_storage=storage_Emax_Unopt,
                                                                           einit_storage=storage_Einit,
                                                                           external_temperature=int(T_ext),
                                                                           thermal_loss=identification_result,
                                                                           energy2temperature=energy2temp,
                                                                           horizon=optimization_horizon,
                                                                           time_step=optim_time_step,
                                                                           alpha=alpha,
                                                                           u_load=u_load,
                                                                           indicator_mode=indicator_mode,
                                                                           fracgap=0.1,
                                                                           sec_time='20')

                                        if LpStatus[MODEL.status] != 'Optimal':
                                            # a affiner entre infeasible et not solved
                                            hysteresis = 5.

                                            is_above = new_temperature > (storage_min_temperature + hysteresis / 2.)
                                            is_below = new_temperature < (storage_min_temperature - hysteresis / 2.)

                                            if step == 0:
                                                new_signal = np.array(0.)
                                            else:
                                                rising = self.statevariable['tank_temperature'][
                                                             step - 1] < new_temperature
                                                if rising:
                                                    if is_above:
                                                        new_signal = np.array(0.)
                                                    else:
                                                        new_signal = np.array(1.)
                                                else:
                                                    if is_below:
                                                        new_signal = np.array(1.)
                                                    else:
                                                        new_signal = np.array(0.)
                                            optim_step -= 1
                                            count_unopti_notsolved += 1

                                        else:
                                            new_signal = np.array(BACK_UP.p.value[1] / BACK_UP_POWER)
                                            optim_step += 1
                                            count_opti_notsolved += 1

                                    elif LpStatus[MODEL.status] == 'Infeasible':
                                        new_signal = np.array(self.controlvariable['command_backup'][step -1])
                                        optim_step -= 1
                                        count_infeasible += 1

                                    elif LpStatus[MODEL.status] == 'Unbounded':
                                        hysteresis = 5.

                                        is_above = new_temperature > (storage_min_temperature + hysteresis / 2.)
                                        is_below = new_temperature < (storage_min_temperature - hysteresis / 2.)

                                        if step == 0:
                                            new_signal = np.array(0.)
                                        else:
                                            rising = self.statevariable['tank_temperature'][step - 1] < new_temperature
                                            if rising:
                                                if is_above:
                                                    new_signal = np.array(0.)
                                                else:
                                                    new_signal = np.array(1.)
                                            else:
                                                if is_below:
                                                    new_signal = np.array(1.)
                                                else:
                                                    new_signal = np.array(0.)
                                        optim_step -= 1
                                        count_unbounded += 1

                                    elif LpStatus[MODEL.status] == 'Undefined':
                                        hysteresis = 5.

                                        is_above = new_temperature > (storage_min_temperature + hysteresis / 2.)
                                        is_below = new_temperature < (storage_min_temperature - hysteresis / 2.)

                                        if step == 0:
                                            new_signal = np.array(0.)
                                        else:
                                            rising = self.statevariable['tank_temperature'][step - 1] < new_temperature
                                            if rising:
                                                if is_above:
                                                    new_signal = np.array(0.)
                                                else:
                                                    new_signal = np.array(1.)
                                            else:
                                                if is_below:
                                                    new_signal = np.array(1.)
                                                else:
                                                    new_signal = np.array(0.)
                                        optim_step -= 1
                                        count_undefined += 1

                                    else:

                                        for i in range(int(optim_t_command)):
                                            if BACK_UP.p.value[i + 1] / BACK_UP_POWER > 1.:
                                                command_list.append(1.0)
                                            else:
                                                command_list.append(BACK_UP.p.value[i + 1] / BACK_UP_POWER)

                                            # new_signal_backup = BACK_UP.p.value[0] / BACK_UP_POWER
                                        new_signal_float = command_list[int(count_command)]
                                        new_signal = np.array(new_signal_float)
                                        optim_step += 1

                                        tosend['COMMAND_LIST'] = command_list
                                    tosend['STEP'] = optim_step
                                    tosend['COUNT_INFEASIBLE_PROCESS'] = count_infeasible
                                    tosend['COUNT_UNBOUNDED_PROCESS'] = count_unbounded
                                    tosend['COUNT_UNDEFINED_PROCESS'] = count_undefined
                                    tosend['COUNT_NOTSOLVED_PROCESS_OPTI'] = count_opti_notsolved
                                    tosend['COUNT_NOTSOLVED_PROCESS_UNOPTI'] = count_unopti_notsolved

                                    command2send[obj]['command_backup'] = dataexchange(step, 'command',
                                                                                       'command_backup',
                                                                                       new_signal.tolist(), '-',
                                                                                       obj_names, obj_indexes)

                                else:
                                    tank_temperature = float(
                                        np.array(received[obj]['tank_temperature']['value'])) + 273.15
                                    tank_temperature = float(round(tank_temperature, 2))
                                    self.statevariable['tank_temperature'][step] = tank_temperature

                                    new_load_signal_float = float(
                                        np.array(received[obj]['draw_off_load']['value'])) / 1000.  # dummy command
                                    if new_load_signal_float < 0:
                                        new_load_signal = 0.0
                                    else:
                                        new_load_signal = float(round(new_load_signal_float, 3))

                                    new_backup_signal_float = float(np.array(
                                        received[obj]['command_backup']['value'])) * BACK_UP_POWER  # dummy command
                                    if new_backup_signal_float < 0:
                                        new_backup_signal = 0.0
                                    else:
                                        new_backup_signal = float(round(new_backup_signal_float, 3))

                                    new_production_signal_float = float(np.array(
                                        received[obj]['thermal_output_solar']['value'])) / 1000.  # dummy command
                                    if new_production_signal_float < 0:
                                        new_production_signal = 0.0
                                    else:
                                        new_production_signal = float(round(new_production_signal_float, 3))

                                    self.internalloads['draw_off_load'][step] = new_load_signal
                                    self.externalconditions['thermal_output_solar'][step] = new_production_signal
                                    self.controlvariable['command_backup'][step] = new_backup_signal
                                    tosend['STEP'] += 1

                                    command_list = tosend['COMMAND_LIST']
                                    new_signal_float = command_list[int(count_command)]
                                    new_signal = np.array(new_signal_float)

                                    command2send[obj]['command_backup'] = dataexchange(step, 'command',
                                                                                       'command_backup',
                                                                                       new_signal.tolist(), '-',
                                                                                       obj_names,
                                                                                       obj_indexes)



                            else:

                                is_between = round(optim_step/init_time)

                                if is_between == 1:
                                    if count_command == 0:

                                        is_optimization_ready = True
                                        tosend['OPTIMISATION_READY'] = is_optimization_ready

                                        command_list = list()

                                        path = 'C:/Users/brugeron/Dimosim/dimosim_on_branch/dimosim/tests/test_external_control'
                                        csv_name = '/7days_test.csv'
                                        df = pd.DataFrame.from_csv(path + csv_name, sep=';')

                                        column_names = df.columns.values

                                        column_names[0] = "Tirage d'eau chaude sanitaire"
                                        column_names[1] = "Production solaire d'eau chaude sanitaire"
                                        column_names[2] = "Temperature moyenne au sein du ballon d'eau chaude solaire"
                                        column_names[3] = "Apport thermique du back-up"

                                        perfect_load_simu = list(df["Tirage d'eau chaude sanitaire"].values)
                                        perfect_prod_simu = list(df["Tirage d'eau chaude sanitaire"].values)

                                        if prediction_mode == 'perfect':

                                            measurements = (perfect_load_simu, perfect_prod_simu)

                                            new_load_signal = float(
                                                np.array(received[obj]['draw_off_load']['value'])) / 1000.
                                            if new_load_signal < 0:
                                                new_load_signal = 0.0
                                            else:
                                                new_load_signal = float(round(new_load_signal, 3))

                                            new_backup_signal = float(
                                                np.array(received[obj]['command_backup']['value'])) \
                                                                * BACK_UP_POWER  # dummy command
                                            if new_backup_signal < 0:
                                                new_backup_signal = 0.0
                                            else:
                                                new_backup_signal = float(round(new_backup_signal, 3))

                                            new_production_signal = float(np.array(
                                                received[obj]['thermal_output_solar'][
                                                    'value'])) / 1000.  # dummy command
                                            if new_production_signal < 0:
                                                new_production_signal = 0.0
                                            else:
                                                new_production_signal = float(round(new_production_signal, 3))

                                            new_temperature = float(
                                                np.array(received[obj]['tank_temperature']['value'])) + 273.15
                                            new_temperature = float(round(new_temperature, 2))

                                            self.statevariable['tank_temperature'][step] = new_temperature
                                            self.internalloads['draw_off_load'][step] = new_load_signal
                                            self.externalconditions['thermal_output_solar'][
                                                step] = new_production_signal
                                            self.controlvariable['command_backup'][step] = new_backup_signal

                                        elif prediction_mode == 'naive':

                                            new_load_signal = float(
                                                np.array(received[obj]['draw_off_load']['value'])) / 1000.
                                            if new_load_signal < 0:
                                                new_load_signal = 0.0
                                            else:
                                                new_load_signal = float(round(new_load_signal, 3))

                                            new_backup_signal = float(
                                                np.array(received[obj]['command_backup']['value'])) \
                                                                * BACK_UP_POWER  # dummy command
                                            if new_backup_signal < 0:
                                                new_backup_signal = 0.0
                                            else:
                                                new_backup_signal = float(round(new_backup_signal, 3))

                                            new_production_signal = float(np.array(
                                                received[obj]['thermal_output_solar'][
                                                    'value'])) / 1000.  # dummy command
                                            if new_production_signal < 0:
                                                new_production_signal = 0.0
                                            else:
                                                new_production_signal = float(round(new_production_signal, 3))

                                            new_temperature = float(
                                                np.array(received[obj]['tank_temperature']['value'])) + 273.15
                                            new_temperature = float(round(new_temperature, 2))

                                            self.statevariable['tank_temperature'][step] = new_temperature
                                            self.internalloads['draw_off_load'][step] = new_load_signal
                                            self.externalconditions['thermal_output_solar'][
                                                step] = new_production_signal
                                            self.controlvariable['command_backup'][step] = new_backup_signal

                                            measurements = (self.internalloads,
                                                            new_load_signal,
                                                            self.externalconditions,
                                                            new_production_signal)

                                        prediction_result = prediction_unit(measurements, prediction_mode, step,
                                                                            optimization_horizon)

                                        optim_load = list(prediction_result["DHW_load"])
                                        optim_production = list(prediction_result["Solar_Production"])

                                        T_ext = int(temperature_loss - 0.15)
                                        cst_min = np.zeros(shape=1)
                                        cst_min[0] = 1. / 1000.
                                        cst_max = np.zeros(shape=1)
                                        cst_max[0] = 5. / 1000.

                                        A = list()

                                        k = optim_time_step / 60. / energy2temperature

                                        load_profile = self.internalloads["draw_off_load"].values[0: step]
                                        solar_profile = self.externalconditions["thermal_output_solar"].values[0: step]
                                        backup_profile = self.controlvariable["command_backup"].values[0: step]

                                        for i in range(estimation_time):
                                            def_a = -load_profile[-i - 1] + solar_profile[-i - 1] + backup_profile[
                                                -i - 1]
                                            A.append(k * def_a)

                                        A.reverse()

                                        iden_tank_temperature = self.statevariable['tank_temperature'][
                                                                step - estimation_time: step]

                                        if identification_mode == 'T_0':

                                            identification_result = identification_unit(UA_search_from_start, A,
                                                                                        iden_tank_temperature, T_ext, k,
                                                                                        cst_min, cst_max,
                                                                                        identification_mode)
                                            t_init = UA_search_from_start_T_end(identification_result.x[0],
                                                                                (A, iden_tank_temperature, T_ext, k))

                                        elif identification_mode == 'T_end':

                                            identification_result = identification_unit(UA_search_to_end, A,
                                                                                        iden_tank_temperature, T_ext, k,
                                                                                        cst_min, cst_max,
                                                                                        identification_mode)
                                            t_init = self.statevariable['tank_temperature'][step]

                                        identification_result = float(round(identification_result.x[0], 3))

                                        u_load = {}
                                        for i in range(len(optim_load)):
                                            if optim_load[i] > 0.:
                                                u_load[i] = 1
                                            else:
                                                u_load[i] = 0

                                        # tank_temperature = round(tank_temperature)

                                        storage_Einit = energy2temperature * t_init
                                        storage_Einit = float(round(storage_Einit, 1))

                                        energy2temp = float(round(1 / energy2temperature, 2))

                                        MODEL, TIME, LOAD, LOSS, PRODUCTION, STORAGE, BACK_UP, NODE \
                                            = ideal_water_tank(load_profile=optim_load,
                                                                           production_p=optim_production,
                                                                           back_up_power=BACK_UP_POWER,
                                                                           emin_storage=storage_Emin,
                                                                           emax_storage=storage_Emax,
                                                                           einit_storage=storage_Einit,
                                                                           external_temperature=int(T_ext),
                                                                           thermal_loss=identification_result,
                                                                           energy2temperature=energy2temp,
                                                                           horizon=optimization_horizon,
                                                                           time_step=optim_time_step,
                                                                           alpha=alpha,
                                                                           u_load=u_load,
                                                                           indicator_mode=indicator_mode,
                                                                           fracgap=0.1,
                                                                           sec_time='20')

                                        if LpStatus[MODEL.status] == 'Not Solved':
                                            for i in range(len(optim_load)):
                                                optim_load[i] = round(optim_load[i], 1)
                                                optim_production[i] = round(optim_production[i], 1)

                                            storage_Emax_Unopt = int(storage_Emax)
                                            energy2temp = float(round(1 / energy2temperature, 1))

                                            MODEL, TIME, LOAD, LOSS, PRODUCTION, STORAGE, BACK_UP, NODE \
                                                = ideal_water_tank(load_profile=optim_load,
                                                                               production_p=optim_production,
                                                                               back_up_power=int(BACK_UP_POWER),
                                                                               emin_storage=storage_Emin,
                                                                               emax_storage=storage_Emax_Unopt,
                                                                               einit_storage=storage_Einit,
                                                                               external_temperature=int(T_ext),
                                                                               thermal_loss=identification_result,
                                                                               energy2temperature=energy2temp,
                                                                               horizon=optimization_horizon,
                                                                               time_step=optim_time_step,
                                                                               alpha=alpha,
                                                                               u_load=u_load,
                                                                               indicator_mode=indicator_mode,
                                                                               fracgap=0.1,
                                                                               sec_time='20')

                                            if LpStatus[MODEL.status] != 'Optimal':
                                                # a affiner entre infeasible et not solved
                                                hysteresis = 5.

                                                is_above = new_temperature > (storage_min_temperature + hysteresis / 2.)
                                                is_below = new_temperature < (storage_min_temperature - hysteresis / 2.)

                                                if step == 0:
                                                    new_signal = np.array(0.)
                                                else:
                                                    rising = self.statevariable['tank_temperature'][
                                                                 step - 1] < new_temperature
                                                    if rising:
                                                        if is_above:
                                                            new_signal = np.array(0.)
                                                        else:
                                                            new_signal = np.array(1.)
                                                    else:
                                                        if is_below:
                                                            new_signal = np.array(1.)
                                                        else:
                                                            new_signal = np.array(0.)
                                                optim_step -= 1
                                                count_unopti_notsolved += 1

                                            else:
                                                new_signal = np.array(BACK_UP.p.value[1] / BACK_UP_POWER)
                                                optim_step += 1
                                                count_opti_notsolved += 1

                                        elif LpStatus[MODEL.status] == 'Infeasible':
                                            hysteresis = 5.

                                            is_above = new_temperature > (storage_min_temperature + hysteresis / 2.)
                                            is_below = new_temperature < (storage_min_temperature - hysteresis / 2.)

                                            if step == 0:
                                                new_signal = np.array(0.)
                                            else:
                                                rising = self.statevariable['tank_temperature'][
                                                             step - 1] < new_temperature
                                                if rising:
                                                    if is_above:
                                                        new_signal = np.array(0.)
                                                    else:
                                                        new_signal = np.array(1.)
                                                else:
                                                    if is_below:
                                                        new_signal = np.array(1.)
                                                    else:
                                                        new_signal = np.array(0.)
                                            optim_step -= 1
                                            count_infeasible += 1

                                        elif LpStatus[MODEL.status] == 'Unbounded':
                                            hysteresis = 5.

                                            is_above = new_temperature > (storage_min_temperature + hysteresis / 2.)
                                            is_below = new_temperature < (storage_min_temperature - hysteresis / 2.)

                                            if step == 0:
                                                new_signal = np.array(0.)
                                            else:
                                                rising = self.statevariable['tank_temperature'][
                                                             step - 1] < new_temperature
                                                if rising:
                                                    if is_above:
                                                        new_signal = np.array(0.)
                                                    else:
                                                        new_signal = np.array(1.)
                                                else:
                                                    if is_below:
                                                        new_signal = np.array(1.)
                                                    else:
                                                        new_signal = np.array(0.)
                                            optim_step -= 1
                                            count_unbounded += 1

                                        elif LpStatus[MODEL.status] == 'Undefined':
                                            hysteresis = 5.

                                            is_above = new_temperature > (storage_min_temperature + hysteresis / 2.)
                                            is_below = new_temperature < (storage_min_temperature - hysteresis / 2.)

                                            if step == 0:
                                                new_signal = np.array(0.)
                                            else:
                                                rising = self.statevariable['tank_temperature'][
                                                             step - 1] < new_temperature
                                                if rising:
                                                    if is_above:
                                                        new_signal = np.array(0.)
                                                    else:
                                                        new_signal = np.array(1.)
                                                else:
                                                    if is_below:
                                                        new_signal = np.array(1.)
                                                    else:
                                                        new_signal = np.array(0.)
                                            optim_step -= 1
                                            count_undefined += 1

                                        else:

                                            for i in range(int(optim_t_command)):
                                                if BACK_UP.p.value[i + 1] / BACK_UP_POWER > 1.:
                                                    command_list.append(1.0)
                                                else:
                                                    command_list.append(BACK_UP.p.value[i + 1] / BACK_UP_POWER)

                                                # new_signal_backup = BACK_UP.p.value[0] / BACK_UP_POWER
                                            new_signal_float = command_list[int(count_command)]
                                            new_signal = np.array(new_signal_float)
                                            optim_step += 1

                                            tosend['COMMAND_LIST'] = command_list
                                        tosend['STEP'] = optim_step
                                        tosend['COUNT_INFEASIBLE_PROCESS'] = count_infeasible
                                        tosend['COUNT_UNBOUNDED_PROCESS'] = count_unbounded
                                        tosend['COUNT_UNDEFINED_PROCESS'] = count_undefined
                                        tosend['COUNT_NOTSOLVED_PROCESS_OPTI'] = count_opti_notsolved
                                        tosend['COUNT_NOTSOLVED_PROCESS_UNOPTI'] = count_unopti_notsolved

                                        command2send[obj]['command_backup'] = dataexchange(step, 'command',
                                                                                           'command_backup',
                                                                                           new_signal.tolist(), '-',
                                                                                           obj_names, obj_indexes)

                                    else:

                                        tank_temperature = float(
                                            np.array(received[obj]['tank_temperature']['value'])) + 273.15
                                        tank_temperature = float(round(tank_temperature, 2))
                                        self.statevariable['tank_temperature'][step] = tank_temperature

                                        hysteresis = 5.

                                        is_above = tank_temperature > (storage_min_temperature + hysteresis / 2.)
                                        is_below = tank_temperature < (storage_min_temperature - hysteresis / 2.)

                                        if step == 0:
                                            new_signal = np.array(0.)
                                        else:
                                            rising = self.statevariable['tank_temperature'][step - 1] < tank_temperature
                                            if rising:
                                                if is_above:
                                                    new_signal = np.array(0.)
                                                else:
                                                    new_signal = np.array(1.)
                                            else:
                                                if is_below:
                                                    new_signal = np.array(1.)
                                                else:
                                                    new_signal = np.array(0.)

                                        command2send[obj]['command_backup'] = dataexchange(step, 'command',
                                                                                           'command_backup',
                                                                                           new_signal.tolist(), '-',
                                                                                           obj_names,
                                                                                           obj_indexes)

                                        new_load_signal_float = float(
                                            np.array(received[obj]['draw_off_load']['value'])) / 1000.  # dummy command
                                        if new_load_signal_float < 0:
                                            new_load_signal = 0.0
                                        else:
                                            new_load_signal = float(round(new_load_signal_float, 3))

                                        new_backup_signal_float = float(np.array(
                                            received[obj]['command_backup']['value'])) * BACK_UP_POWER  # dummy command
                                        if new_backup_signal_float < 0:
                                            new_backup_signal = 0.0
                                        else:
                                            new_backup_signal = float(round(new_backup_signal_float, 3))

                                        new_production_signal_float = float(np.array(
                                            received[obj]['thermal_output_solar']['value'])) / 1000.  # dummy command
                                        if new_production_signal_float < 0:
                                            new_production_signal = 0.0
                                        else:
                                            new_production_signal = float(round(new_production_signal_float, 3))

                                        self.internalloads['draw_off_load'][step] = new_load_signal
                                        self.externalconditions['thermal_output_solar'][step] = new_production_signal
                                        self.controlvariable['command_backup'][step] = new_backup_signal
                                        tosend['STEP'] += 1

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
    tosend = dict()

    tosend['horizon'] = 24
    tosend['initialization_time'] = 48
    tosend['estimation_time'] = 48
    tosend['t_command'] = 1./6.
    tosend['alpha'] = 0.8
    # tosend['fracgap'] = 0.1
    # tosend['time_delay'] = '20'
    # tosend['optim_frequency'] = 1. / 6.
    tosend['COUNT_INFEASIBLE_PROCESS'] = 0
    tosend['COUNT_UNBOUNDED_PROCESS'] = 0
    tosend['COUNT_UNDEFINED_PROCESS'] = 0
    tosend['COUNT_NOTSOLVED_PROCESS_OPTI'] = 0
    tosend['COUNT_NOTSOLVED_PROCESS_UNOPTI'] = 0
    tosend['COMMAND_LIST'] = list()
    tosend['STEP'] = 0
    tosend['PREDICTION'] = 'naive'
    tosend['IDENTIFICATION'] = 'T_end'
    tosend['indicator'] = 'availability'
    tosend['OPTIMISATION_READY'] = False

    sock = ClientObject(tosend)  # generate client object
    run = True  # while run is True, the loop continues
    i = 0  # for checking the number of time steps
    while run is True:  # run the client
        sock.do_step(tosend)  # call the "do_step" function above
        if i == sock.nsteps-1:  # at the llast time step set run to false to stop the loop
            run = False
        i += 1  # update time step counter
    print ('simulation finished')
    del sock  # delete the client object
    #raw_input('Press Enter to exit from Client Window ... ')

    with open('continuous_backup.txt', 'wb') as file_:
        pickle.dump(tosend, file_)
