# -*- coding: utf-8 -*-

from pulp import *

from .energy_units import EnergyUnit
from ...energy.io.poles import Epole
from ...general.optim_elements import Quantity, ExternalConstraint, Objective, DynamicConstraint


class StorageUnit(EnergyUnit):
    """
    **Description**

        Class Simple Storage : Simplest storage class.

    **Attributes**
        - name
        - description
        - quantities
            * p : instantaneous power of the storage unit (charge - discharge) (kW)
            * e  : storage energy (kWh)
            * e0 : initial storage energy (kWh)
            * eF : final storage energy (kWh)
            * u  : binary variable indicating whether the storage is  working or not
            * uc : binary variable indicating whether the storage is charging or not
            * emax : storage capacity (kWh)
            * emin : storage minimal capacity (kWh)
            * pcmax : maximal storage charging power (kW)
            * pdmax : maximal storage discharge power (kW)
            * eff_c : charge efficiency of storage;
            * eff_d : discharge efficiency of storage;
    """

    def __init__(self, time, name='StU1', emin=0, emax=None, owner=None, e0=None, eF=None, eff_c=1, eff_d=1,
                 energy_type=None, pc_min=0, pc_max=None, pd_min=0, pd_max=None):

        EnergyUnit.__init__(self, time=time, name=name, energy_type=energy_type, owner=owner,
                            pmin_in=pc_min, pmax_in=pc_max, pmin_out=pd_min, pmax_out=pd_max)

        # DECISION VARIABLES AND PARAMETERS
        self.p = Quantity(name='p', opt=True, description='power of the storage unit', unit='kW',
                          lb=-pd_max, ub=pc_max, vlen=time.LEN, parent=self)

        self.e = Quantity(name='e', opt=True, description='energy at t', unit='kWh',
                          vlen=time.LEN, lb=emin, ub=emax, parent=self)

        self.emin = Quantity(name='emin', opt=False, value=emin, description='minimal energy', unit='kWh',
                             lb=0, parent=self)
        self.emax = Quantity(name='emax', opt=False, value=emax, description='storage capacity', unit='kWh',
                             lb=0, parent=self)

        self.u = Quantity(name='u', opt=True, vlen=time.LEN, vtype=LpBinary, parent=self,
                          description='indicates whether the storage is working:1 or not:0')
        self.uc = Quantity(name="uc", vtype=LpBinary, vlen=time.LEN, opt=True,
                           description='binary variable 0:No charging & 1:charging', parent=self)

        self.poles = {1: Epole(self.p, 'in', energy_type)}

        # CONSTRAINTS
        # --- Physical constraints ---
        #  Capacity of the storage system
        self.capacity = DynamicConstraint(name='capacity', exp_t='{0}_e[t] <= {0}_emax'.format(self.name),
                                          t_range='for t in time.I', parent=self)

        # Relation power/energy
        self.soc = DynamicConstraint(name='soc',
                                     exp_t='{0}_e[t+1] - {0}_e[t] + ({0}_p_out[t]*1/{1} - {0}_p_in[t]*{2})*time.DT == 0'
                                     .format(self.name, eff_d, eff_c), t_range=' for t in time.I[:-1]', parent=self)

        # Limits to avoid charging and discharging at the same time
        self.def_limCh = DynamicConstraint(name='def_limCh', exp_t='{0}_p_in[t] - {0}_uc[t]*{1} <= 0'
                                           .format(self.name, pc_max), t_range='for t in time.I', parent=self)
        self.def_limDch = DynamicConstraint(name='def_limDch', exp_t='{0}_p_out[t] - (1 - {0}_uc[t])*{1} <= 0'
                                            .format(self.name, pd_max),t_range='for t in time.I', parent=self)

        # The power of the storage unit is the power in (charge) minus the power out (discharge)
        self.def_p = DynamicConstraint(name='def_p', exp_t='{0}_p_in[t] - {0}_p_out[t] == {0}_p[t]'.format(self.name),
                                       t_range='for t in time.I', parent=self)

        # Define what it means for the storage to be working (u=1) or not (u=0)
        self.onoff1 = DynamicConstraint(
            name='onoff1', exp_t='{0}_p[t] - {0}_u[t]*{1} <= 0'.format(self.name, pc_max),
            t_range='for t in time.I', parent=self)
        self.onoff2 = DynamicConstraint(
            name='onoff2', exp_t='{0}_p[t] + {0}_u[t]*{1} >= 0'.format(self.name, pd_max),
            t_range='for t in time.I', parent=self)
        self.onoff3 = DynamicConstraint(
            name='onoff3', exp_t='{0}_p_in[t] + {0}_p_out[t] - {0}_u[t] >= 0'.format(self.name),
            t_range='for t in time.I', parent=self)

        # --- External constraints ---
        # Set the state of charge for t=0
        if e0 is not None:
            self.eCst0 = ExternalConstraint(name='eCst0', exp='{0}_e[0] == {1}'.format(self.name, e0), parent=self)

            if eF is None:
                eF = e0

        # Set the state of charge for t=t_end
        if eF is not None:
            self.eCstF = ExternalConstraint(name='eCstF', exp='{0}_e[time.I[-1]] == {1}'.format(self.name, eF),
                                            parent=self)

        # Cycling
        self.cycling = ExternalConstraint(name='cycling', exp='{0}_e[0] == {0}_e[time.I[-1]]'.format(self.name),
                                          parent=self)

    # OBJECTIVES
    def minimize_capacity(self):
        self.emax.opt = True
        self.min_capacity = Objective(name='min_capacity', exp='{0}_emax'.format(self.name))

class ThermalStorage(StorageUnit):
    """
    **Description**

        Class ThermalStorage : class defining a heat storage, inheriting from StorageUnit.

    **Attributes**
        - name
        - description
        - quantities

    """

    def __init__(self, time, name, emin=0, emax=None, owner=None, e0=None, eF=None, eff_c=1, eff_d=1,
                 pc_min=0, pc_max=None, pd_min=0, pd_max=None, SOC_min=0.1):
        StorageUnit.__init__(self, time, name=name, emin=emin, emax=emax, owner=owner, e0=e0, eF=eF, eff_c=eff_c,
                             eff_d=eff_d, energy_type='Heat', pc_min=pc_min, pc_max=pc_max, pd_min=pd_min,
                             pd_max=pd_max)

        # The state of charge always has to be more than SOC_min
        self.set_SOC_min = DynamicConstraint(name='set_SOC_min',
                                             exp_t='{0}_e[t] >= {1} * {0}_emax'.format(self.name, SOC_min),
                                             t_range='for t in time.I', parent=self)


class ThermoclineStorage(StorageUnit):
    """
    **Description**

        Class ThermoclineStorage : class defining a thermocline heat storage, inheriting from StorageUnit.

    **Attributes**
        - name
        - description
        - quantities
            * high_SOC : maximum State Of Charge
            * Tcyc : Cycling time period (hours)
    """

    def __init__(self, time, name, emin=0, emax=None, owner=None, e0=None, eF=None, eff_c=1, eff_d=1,
                 pc_min=0, pc_max=None, pd_min=0, pd_max=None, SOC_min=0.2, Tcycl=120):
        StorageUnit.__init__(self, time, name=name, emin=emin, emax=emax, owner=owner, e0=e0, eF=eF, eff_c=eff_c,
                             eff_d=eff_d, energy_type='Heat', pc_min=pc_min, pc_max=pc_max, pd_min=pd_min,
                             pd_max=pd_max)

        # DECISION VARIABLES AND PARAMETERS
        # Creation of quantities needed for the Thermocline model
        self.is_SOC_max = Quantity(name='is_SOC_max', opt=True, vlen=time.LEN, vtype=LpBinary,
                                   description='indicates if the storage is fully charged 0:No 1:Yes',
                                   parent=self)

        # CONSTRAINTS
        # Thermocline constraints for charge and discharge
        # Set when we are at the maximal state of charge (SOC_max) or not
        epsilon = 1.

        self.def_is_SOC_max_inf = DynamicConstraint(name='def_is_SOC_max_inf',
                                                    exp_t='{0}_emax * {0}_is_SOC_max[t] >= ({0}_e[t] - {0}_emax + {1})'.
                                                    format(self.name, epsilon), t_range='for t in time.I',
                                                    parent=self)

        self.def_is_SOC_max_sup = DynamicConstraint(name='def_is_SOC_max_sup',
                                                    exp_t='{0}_emax * {0}_is_SOC_max[t] <= {0}_e[t]'.
                                                    format(self.name), t_range='for t in time.I', parent=self)

        # The state of charge always has to be more than SOC_min
        self.set_SOC_min = DynamicConstraint(name='set_SOC_min',
                                             exp_t='{0}_e[t] >= {1} * {0}_emax'.format(self.name, SOC_min),
                                             t_range='for t in time.I', parent=self)

        # The SOC has to be at least one time at SOC_max during 5 days
        # Definition of ts_fact : index factor depending on the time step
        if time.step == 'hour':
            ts_fact = 1
        elif time.step == 'half_hour':
            ts_fact = 2
        elif time.step == 'ten_minutes':
            ts_fact = 6

        # Definition of cycl_index, an index including every cycling time over time.I, depending on Tcyle
        self.cycl_index1 = []  # index of the first hours of each cycling days
        self.cycl_index2 = []  # index including the timesteps of the days at which the storage must cycle
        # self.cycl_index3 = [] # index gathering timesteps of cycl_index1 day by day
        self.op_days_index = []  # operation days index : index including the timesteps of the days at which the storage
        # must not cycle

        for t in time.I:
            if t % Tcycl == 0 and t != 0:
                self.cycl_index1 += [t]
                self.cycl_index2 += range(t, t + 24 * ts_fact)

        self.op_days_index = [t for t in time.I if t not in self.cycl_index2]

        # TODO : Check index_qui_va_bien ;)
        index_qui_va_bien = Tcycl * ts_fact
        self.force_SOC_max = DynamicConstraint(name='force_SOC_max',
                                               exp_t='lpSum({0}_is_SOC_max[k] for k in range(t-{1}+1, t)) >= 1'
                                               .format(self.name, index_qui_va_bien),
                                               t_range='for t in time.I[{0}:]'.format(index_qui_va_bien), parent=self)


class PreviousThermoclineStorage(StorageUnit):
    """
    **Description**

        Class ThermoclineStorage : class defining a thermocline heat storage, inheriting from StorageUnit.

    **Attributes**
        - name
        - description
        - quantities
            * high_SOC : maximum State Of Charge
            * Tcyc : Cycling time period (hours)
    """

    def __init__(self, time, name, emin=0, emax=None, owner=None, e0=None, eF=None, eff_c=1, eff_d=1,
                 pc_min=0, pc_max=None, pd_min=0, pd_max=None, high_SOC=0.8, Tcycl=120):
        StorageUnit.__init__(self, time, name=name, emin=emin, emax=emax, owner=owner, e0=e0, eF=eF, eff_c=eff_c,
                             eff_d=eff_d, energy_type='Heat', pc_min=pc_min, pc_max=pc_max, pd_min=pd_min,
                             pd_max=pd_max)

        # DECISION VARIABLES AND PARAMETERS
        # Creation of quantities needed for the Thermocline model
        self.SOC_h = Quantity(name='SOC_h', opt=True, vlen=time.LEN, vtype=LpBinary,
                              description='indicates if the storage is charged over x % 0:No 1:Yes', parent=self)
        self.SOC_l = Quantity(name='SOC_l', opt=True, vlen=time.LEN, vtype=LpBinary,
                              description='indicates if the storage is charged less than y % 0:No 1:Yes', parent=self)
        # self.SOC_max = Quantity(name='SOC_max', opt=True, vlen=time.LEN, vtype=LpBinary,
        #                       description='indicates if the storage is fully charged 0:No 1:Yes', parent=self)

        # Is charging only if it is working and cannot discharge
        self.is_ch = Quantity(name='is_ch', opt=True, vlen=time.LEN, vtype=LpBinary,
                              description='indicates if the storage is charging 0:No 1:Yes', parent=self)
        #Cycling variables
        self.Tcycl = Quantity(name='Tcycl', opt=False, value = Tcycl, vlen=time.LEN, vtype=LpInteger,
                              description='value of the cycling time period', parent=self)
        # cycl : The energy storage has already reached emax for a cycling process, but is not below or equal to
        # high_SOC
        self.cycl = Quantity(name='cycl', opt=True, vlen=time.LEN, vtype=LpBinary,
                             description='The energy storage has already reached emax for a cycling process, but is not'
                                         ' below or equal to high_SOC 0:No 1:Yes', parent=self)

        # Definition of ts_fact : index factor depending on the time step
        if time.step == 'hour':
            ts_fact = 1
        elif time.step == 'half_hour':
            ts_fact = 2
        elif time.step == 'ten_minutes':
            ts_fact = 6

        # Definition of cycl_index, an index including every cycling time over time.I, depending on Tcyle
        self.cycl_index1 = []  # index of the first hours of each cycling days
        self.cycl_index2 = []  # index including the timesteps of the days at which the storage must cycle
        # self.cycl_index3 = [] #index gathering timesteps of cycl_index1 day by day
        self.op_days_index = []  # operation days index : index including the timesteps of the days at which the storage must
        # not cycle
        for t in time.I:
            if t % Tcycl == 0 and t != 0:
                self.cycl_index1+=(t)
                self.cycl_index2+=range(t, t+24*ts_fact)
                self.op_days_index = [t for t in time.I not in self.cycl_index2]
        # self.day_n = int(len(self.cycl_index1)/(24*ts_fact)-1) # number of cycling days -1 (cycling days indexes)
        # for i in [0,self.day_n]:
        #     lowb_index3=i*24*ts_fact
        #     highb_index3=(i+1)*24*ts_fact
        #     cycl_day=self.cycl_index1[lowb_index3, highb_index3]
        #     self.cycl_index3.append(cycl_day)

        # CONSTRAINTS
        # Thermocline constraints for charge and discharge
        # High state of charge definition
        self.def_SOC_h_inf = DynamicConstraint(name='def_SOC_h_inf',
                                               exp_t='{0}_e[t] - (1-{1}*{0}_SOC_h[t+1] + {1})*{0}_emax <= 0'.
                                               format(self.name, high_SOC), t_range='for t in time.I[:-1]', parent=self)

        self.def_SOC_h_sup = DynamicConstraint(name='def_SOC_h_sup',
                                               exp_t='{0}_e[t] - ({1}*{0}_emax + 1)*{0}_SOC_h[t+1] >= 0'.
                                               format(self.name, high_SOC), t_range='for t in time.I[:-1]', parent=self)

        # Maximum state of charge definition
        self.def_SOC_max_inf = DynamicConstraint(name='def_SOC_max_inf',
                                                 exp_t='{0}_emax * {0}_SOC_max[t] >= ({0}_e[t]-{0}_emax+1)'.
                                                 format(self.name), t_range='for t in time.I[:-1]', parent=self)

        self.def_SOC_max_sup = DynamicConstraint(name='def_SOC_max_sup',
                                                 exp_t='{0}_emax * {0}_SOC_max[t] <= {0}_e[t]'.
                                                 format(self.name), t_range='for t in time.I[:-1]', parent=self)

        # The thermocline has to be evacuated depending on Tcycle, by setting at least one time the SOC = SOC_max
        self.SOC_max_for_thermocline = DynamicConstraint(name='SOC_max_for_thermocline',
                                                         exp_t='lpSum({0}_SOC_max[t]>=1 for t in range(k, k+24)'
                                                         .format(self.name), t_range='for k in self.cycl_index1 ',
                                                         parent=self)

        # Definition of the cycling period : the cycling period is the period that goes from the moment the storage
        # energy reaches emax (that is to say when the thermocline is evacuated), to the moment the storage energy is
        # below or equal to high_SOC * emax (the thermocline is generated)
        # cycl : The energy storage has already reached emax for a cycling process, but is not below or equal to
        # high_SOC
        self.cycl = Quantity(name='cycl', opt=True, vlen=time.LEN, vtype=LpBinary,
                             description='The energy storage has already reached emax for a cycling process, but is not'
                                         ' below or equal to high_SOC 0:No 1:Yes', parent=self)

        self.def_cycl_sup1 = DynamicConstraint(name='def_cycl_sup1',
                                               exp_t='{0}_cycl[t] <={0}_SOC_h[t]'.
                                               format(self.name), t_range='for t in time.I', parent=self)

        self.def_cycl_sup2 = DynamicConstraint(name='def_cycl_sup2',
                                               exp_t='{0}_cycl[t+1] - {0}_cycl[t] <= {0}_SOC_max[t+1]'
                                               .format(self.name), t_range='for t in time.I[:-1]', parent=self)

        self.def_cycl_inf1 = DynamicConstraint(name='def_cycl_inf1',
                                               exp_t='{0}_cycl[t] >= {0}_SOC_max[t]'.format(self.name),
                                               t_range='for t in time.I', parent=self)

        self.def_cycl_inf2 = DynamicConstraint(name='def_cycl_inf2',
                                               exp_t='{0}_cycl[t+1] - {0}_cycl[t] >= {0}_SOC_h[t+1] - 1'
                                               .format(self.name), t_range='for t in time.I[:-1]', parent=self)

        # Energy limits while not in a cycling day :
        self.low_energy = DynamicConstraint(name='low_energy',
                                            exp_t='{0}_e[t] => {1}*{0}_emax'.format(self.name, 1-high_SOC),
                                            t_range='for t in time.I[:-1]', parent=self) #low_SOC = 1-high_SCO
        self.high_energy = DynamicConstraint(name='high_energy',
                                             exp_t='{0}_SOC_h[t] <= {0}_cycl[t]'.format(self.name),
                                             t_range='for t in self.op_days_index', parent=self)

        # If we are in the cycling period, we cannot charge
        self.no_charge_during_cycling = DynamicConstraint(name='no_charge_during_cycling',
                                                          exp_t='{0}_p_in[t] <= (1 - {0}_cycl[t]) * {1}'
                                                          .format(self.name, self.pmax_in),
                                                          t_range='for t in time.I[:-1]', parent=self)


class ForcedCyclingHeatingStorage(StorageUnit):
    def __init__(self, time, name, emin=0, emax=None, owner=None, e0=None, eF=None, eff_c=1, eff_d=1,
                 pc_min=0, pc_max=None, pd_min=0, pd_max=None, high_SOC=0.9):
        StorageUnit.__init__(self, time, name=name, emin=emin, emax=emax, owner=owner, e0=e0, eF=eF, eff_c=eff_c,
                             eff_d=eff_d, energy_type='Heat', pc_min=pc_min, pc_max=pc_max, pd_min=pd_min,
                             pd_max=pd_max)

        # DECISION VARIABLES AND PARAMETERS
        # Creation of quantities needed for the Thermocline model
        self.SOC_h = Quantity(name='SOC_h', opt=True, vlen=time.LEN, vtype=LpBinary,
                              description='indicates if the storage is charged over x % 0:No 1:Yes', parent=self)
        self.SOC_l = Quantity(name='SOC_l', opt=True, vlen=time.LEN, vtype=LpBinary,
                              description='indicates if the storage is charged less than y % 0:No 1:Yes', parent=self)

        # Is charging only if it is working and cannot discharge
        self.is_ch = Quantity(name='is_ch', opt=True, vlen=time.LEN, vtype=LpBinary,
                              description='indicates if the storage is charging 0:No 1:Yes', parent=self)

        # CONSTRAINTS
        # Thermocline constraints for charge and discharge
        # High state of charge definition
        self.def_SOC_h_inf = DynamicConstraint(name='def_SOC_h_inf',
                                               exp_t='{0}_e[t] - (1-{1}*{0}_SOC_h[t+1] + {1})*{0}_emax <= 0'.
                                               format(self.name, high_SOC), t_range='for t in time.I[:-1]', parent=self)

        self.def_SOC_h_sup = DynamicConstraint(name='def_SOC_h_sup',
                                               exp_t='{0}_e[t] - ({1}*{0}_emax + 1)*{0}_SOC_h[t+1] >= 0'.
                                               format(self.name, high_SOC), t_range='for t in time.I[:-1]', parent=self)

        # Low state of charge definition
        self.def_SOC_l_inf = DynamicConstraint(name='def_SOC_l_inf',
                                               exp_t='{0}_e[t] + {1}*{0}_emax*({0}_SOC_l[t+1] - 1) >= 0'
                                               .format(self.name, 1 - high_SOC), t_range='for t in time.I[:-1]',
                                               parent=self)

        self.def_SOC_l_sup = DynamicConstraint(name='def_SOC_l_sup',
                                               exp_t='{0}_e[t] - (1 -{1}*{0}_SOC_l[t+1])*{0}_emax + {0}_SOC_l[t+1] <= 0'
                                               .format(self.name, high_SOC), t_range='for t in time.I[:-1]',
                                               parent=self)

        # Storage state definition : is the storage charging ? discharging ?
        # Binary product linearization : u[t] * uc[t] = is_ch[t]
        self.def_bin_prod_inf = DynamicConstraint(name='def_bin_prod_inf',
                                                  exp_t='{0}_is_ch[t] >= {0}_u[t] + {0}_uc[t] - 1'.format(self.name),
                                                  t_range='for t in time.I', parent=self)
        self.def_bin_prod_sup = DynamicConstraint(name='def_bin_prod_sup',
                                                  exp_t='{0}_is_ch[t] <= 0.5* ({0}_u[t] + {0}_uc[t])'.format(self.name),
                                                  t_range='for t in time.I', parent=self)

        # Define charging phases - Charging phase : Is charging or was charging before and not working now
        self.ch_phase = Quantity(name='ch_phase', opt=True, vlen=time.LEN, vtype=LpBinary,
                                 description='indicates if the storage is in a charging phase 0:No 1:Yes', parent=self)

        self.def_ch_phase_sup1 = DynamicConstraint(name='def_ch_phase_sup1',
                                                   exp_t='{0}_ch_phase[t] <= 1 - {0}_u[t] + {0}_is_ch[t]'.
                                                   format(self.name), t_range='for t in time.I', parent=self)

        self.def_ch_phase_sup2 = DynamicConstraint(name='def_ch_phase_sup2',
                                                   exp_t='{0}_ch_phase[t+1] - {0}_ch_phase[t] <= {0}_u[t+1]'
                                                   .format(self.name), t_range='for t in time.I[:-1]', parent=self)

        self.def_ch_phase_inf1 = DynamicConstraint(name='def_ch_phase_inf1',
                                                   exp_t='{0}_ch_phase[t] >= {0}_is_ch[t]'.format(self.name),
                                                   t_range='for t in time.I', parent=self)

        self.def_ch_phase_inf2 = DynamicConstraint(name='def_ch_phase_inf2',
                                                   exp_t='{0}_ch_phase[t+1] - {0}_ch_phase[t] >= - {0}_u[t+1]'
                                                   .format(self.name), t_range='for t in time.I[:-1]', parent=self)

        # If we were in charging_phase at t-1 AND SOC < high_SOC, we can't discharge
        self.cstDch = DynamicConstraint(name='cstDch',
                                        exp_t='{0}_uc[t+1] >= {0}_ch_phase[t] - {0}_SOC_h[t+1]'
                                        .format(self.name), t_range='for t in time.I[:-1]', parent=self)

        # If we were in discharging_phase at t-1 AND NOT (SOC < low_SOC) , we can't charge
        self.cstCh = DynamicConstraint(name='cstCh', exp_t='{0}_uc[t+1] <= {0}_ch_phase[t] + {0}_SOC_l[t+1]'
                                       .format(self.name), t_range='for t in time.I[:-1]', parent=self)
