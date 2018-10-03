#! usr/bin/env python3
#  coding=utf-8 #

"""
** This module defines the storage units**

 The storage_units module defines various kinds of storage units with
 associated attributes and methods, from simple to specific ones. It includes :
    - StorageUnit : simple storage unit inheriting from EnergyUnit, with storage
 specific attributes. It includes the objective "minimize capacity".
    -
"""

from pulp import LpBinary
from .energy_units import EnergyUnit
from ...general.optimisation.elements import DynamicConstraint, \
    ExternalConstraint, ExtDynConstraint
from ...general.optimisation.elements import Objective
from ...general.optimisation.elements import Quantity


class StorageUnit(EnergyUnit):
    """
    **Description**
        Simple Storage unit

    **Attributes**
        * pc_min : minimal charging power [kW]
        * pc_max : maximal charging power [kW]
        * pd_min : minimal discharging power [kW]
        * pd_max : maximal discharging power [kW]
        * capacity : maximal energy that can be stored [kWh]
        * e_0 : initial level of energy [kWh]
        * e_f : final level of energy [kWh]
        * soc_min : minimal state of charge [pu]
        * soc_max : maximal state of charge [pu]
        * eff_c : charging efficiency
        * eff_d : discharging efficiency
        * self_disch : part of the SOC (between 0 and 1) that is
        self-discharging
        * cycling : binary describing whether the storage is cycling during
        the entire time period (e_0=e_f) or not.
        * cycles : number of hours between cycling (e[t] = e[t+cycles/dt]

    """

    def __init__(self, time, name='StU1', pc_min=1e-5, pc_max=1e+5,
                 pd_min=1e-5, pd_max=1e+5, capacity=None, e_0=None,
                 e_f=None, soc_min=0, soc_max=None, eff_c=1, eff_d=1,
                 self_disch=0, cycling=True, cycles=None, energy_type=None,
                 owner=None):

        EnergyUnit.__init__(self, time, name, flow_direction='in', p=None,
                            p_min=-pd_max, e_min=-1e+5,
                            p_max=pc_max, energy_type=energy_type, owner=owner)

        # --- State of charge of the storage system ---
        if soc_max is None:
            soc_max = 1
        else:
            if soc_min is not None:
                if soc_min > soc_max:
                    raise ValueError(
                        'You cannot have soc_min > soc_max / capacity !')
                else:
                    soc_min = 0

        self.capacity = Quantity(name='capacity', unit='kWh', value=capacity,
                                 lb=0, vlen=1, parent=self)

        self.e = Quantity(name='e', opt=True,
                          description='energy at t in the storage',
                          unit='kWh', vlen=time.LEN,
                          lb=0, ub=capacity, parent=self)

        if isinstance(soc_min, (int, float)):
            self.set_soc_min = DynamicConstraint(
                exp_t='{0}_e[t] >= {1} * {0}_capacity'.format(self.name,
                                                              soc_min),
                name='set_soc_min', parent=self)

        elif isinstance(soc_min, list):
            self.set_soc_min = DynamicConstraint(
                exp_t='{0}_e[t] >= {1}[t] * {0}_capacity'.format(self.name,
                                                                 soc_min),
                name='set_soc_min', parent=self)

        if isinstance(soc_max, (int, float)):
            self.set_soc_max = DynamicConstraint(
                exp_t='{0}_e[t] <= {1} * {0}_capacity'.format(self.name,
                                                              soc_max),
                name='set_soc_max', parent=self)

        elif isinstance(soc_min, list):
            self.set_soc_max = DynamicConstraint(
                exp_t='{0}_e[t] <= {1}[t] * {0}_capacity'.format(self.name,
                                                                 soc_max),
                name='set_soc_max', parent=self)

        # --- Charging and discharging powers ---
        self.pc = Quantity(name='pc', opt=True, unit='kW', vlen=time.LEN, lb=0,
                           ub=pc_max,
                           parent=self)
        self.pd = Quantity(name='pd', opt=True, unit='kW', vlen=time.LEN, lb=0,
                           ub=pd_max,
                           parent=self)

        self.uc = Quantity(name="uc", vtype=LpBinary, vlen=time.LEN, opt=True,
                           description='binary variable 0:No charging & '
                                       '1:charging',
                           parent=self)

        # CONSTRAINTS
        # Relation power/energy
        if 0 <= self_disch <= 1:
            self.calc_e = DynamicConstraint(name='calc_e',
                                            t_range=' for t in time.I[:-1]',
                                            exp_t='{0}_e[t+1] - {0}_e[t] + '
                                                  '{1} * {0}_capacity + '
                                                  '({0}_pd[t]*1/{2} '
                                                  '- {0}_pc[t]*{3}) * time.DT '
                                                  '== 0'
                                            .format(self.name, self_disch,
                                                    eff_d,
                                                    eff_c),
                                            parent=self)
        else:
            raise ValueError('self_disch is the part of the SOC that is '
                             'automatically discharging, it should have a '
                             'value between 0 and 1 and is set to {0}'
                             .format(self_disch))

        # Power flow equals charging power minus discharging power
        self.calc_p = DynamicConstraint(
            exp_t='{0}_p[t] == {0}_pc[t] - {0}_pd[t]'.format(self.name),
            t_range='for t in time.I', name='calc_p')

        # For storage, as the power can be both positive and negative,
        # an other constraint is needed to make u[t] match with on/off
        self.on_off_stock = DynamicConstraint(
            exp_t='{0}_pc[t] + {0}_pd[t] - {0}_u[t] * {eps} >= 0'
                .format(self.name, eps=0.001), t_range='for t in time.I',
            name='on_off_stock', parent=self)

        # Limits to avoid charging and discharging at the same time
        self.def_limCh_M = DynamicConstraint(
            exp_t='{0}_pc[t] - {0}_uc[t] * {1} <= 0'
                .format(self.name, pc_max), t_range='for t in time.I',
            name='def_limCh_M', parent=self)

        self.def_limDch_M = DynamicConstraint(
            exp_t='{0}_pd[t] - (1 - {0}_uc[t]) * {1} <= 0'
                .format(self.name, pd_max), t_range='for t in time.I',
            name='def_limDch_M', parent=self)

        self.def_limCh_m = DynamicConstraint(
            exp_t='{0}_pc[t] - {0}_uc[t] * {1} >= 0'
                .format(self.name, pc_min), t_range='for t in time.I',
            name='def_limCh_m', parent=self)

        self.def_limDch_m = DynamicConstraint(
            exp_t='{0}_pd[t] + ({0}_uc[t] - {0}_u[t]) * {1} >= 0'
                .format(self.name, pd_min), t_range='for t in time.I',
            name='def_limDch_m', parent=self)

        # --- External constraints for initial and final states of charge ---
        # Set the state of charge for t=0
        if e_0 is not None:
            self.eCst0 = ExternalConstraint(name='eCst0',
                                            exp='{0}_e[0] == {1}'
                                            .format(self.name, e_0),
                                            parent=self)

        # Set the state of charge for t=t_end
        if e_f is not None:
            self.eCstF = ExternalConstraint(name='eCstF',
                                            exp='{0}_e[time.I[-1]] == {1}'
                                            .format(self.name, e_f),
                                            parent=self)

        # Impose cycling on the time period
        if cycling:
            self.cycling = ExternalConstraint(name='cycling',
                                              exp='{0}_e[0] == {0}_e['
                                                  'time.I[-1]]'
                                              .format(self.name), parent=self)

        # TODO : Change names 'cycling' and 'cycles' to be clearer ! Ex : if
        # you want to cycle every 24h but you are studying a 84h time-period,
        #  you want to cycle but cycling must be set to False

        if cycles is not None:
            delta_t = cycles / time.DT
            self.set_cycles = ExtDynConstraint(
                name='set_cycles',
                exp_t='{0}_e[t] == {0}_e[t+{1}]'.format(self.name, delta_t),
                t_range='for t in time.I[:-{}'.format(delta_t), parent=self)

    # OBJECTIVES
    def minimize_capacity(self, coef=1):

        """

        :param coef: Weight coefficient for the objective
        """
        self.def_capacity = DynamicConstraint(exp_t='{0}_e[t] <= {0}_capacity'
                                              .format(self.name),
                                              t_range='for t in time.I',
                                              name='def_capacity', parent=self)

        self.min_capacity = Objective(name='min_capacity',
                                      exp='{0}_capacity'.format(self.name),
                                      coef=coef,
                                      parent=self)


class ThermoclineStorage(StorageUnit):
    """
    **Description**

        Class ThermoclineStorage : class defining a thermocline heat storage,
        inheriting from StorageUnit.

    **Attributes**
        - name
        - description
        - quantities
            * high_SOC : maximum State Of Charge
            * Tcycl : Cycling time period (hours)
    """

    def __init__(self, time, name='Thermocline', pc_min=1e-5, pc_max=1e+5,
                 pd_min=1e-5, pd_max=1e+5,
                 capacity=None, e_0=None, e_f=None, soc_min=None,
                 soc_max=None, eff_c=1, eff_d=1, self_disch=0, Tcycl=120,
                 cycling=True, owner=None):
        StorageUnit.__init__(self, time, name=name, pc_min=pc_min,
                             pc_max=pc_max, pd_min=pd_min, pd_max=pd_max,
                             capacity=capacity, e_0=e_0, e_f=e_f,
                             soc_min=soc_min, soc_max=soc_max, eff_c=eff_c,
                             eff_d=eff_d, self_disch=self_disch,
                             cycling=cycling, energy_type='Heat', owner=owner)

        # DECISION VARIABLES AND PARAMETERS
        # Creation of quantities needed for the Thermocline model
        self.is_SOC_max = Quantity(name='is_SOC_max', opt=True, vlen=time.LEN,
                                   vtype=LpBinary,
                                   description='indicates if the storage is '
                                               'fully charged 0:No 1:Yes',
                                   parent=self)

        # CONSTRAINTS
        # Thermocline constraints for charge and discharge
        # Set when we are at the maximal state of charge (SOC_max) or not
        epsilon = 0.1

        self.def_is_SOC_max_inf = DynamicConstraint(name='def_is_SOC_max_inf',
                                                    exp_t='{0}_capacity * {'
                                                          '0}_is_SOC_max[t] '
                                                          '>= ({0}_e[t] - {'
                                                          '0}_capacity'
                                                          ' + {1})'.format(
                                                        self.name, epsilon),
                                                    t_range='for t in time.I',
                                                    parent=self)

        self.def_is_SOC_max_sup = DynamicConstraint(name='def_is_SOC_max_sup',
                                                    exp_t='{0}_capacity * {'
                                                          '0}_is_SOC_max[t] '
                                                          '<= {0}_e[t]'.
                                                    format(self.name),
                                                    t_range='for t in time.I',
                                                    parent=self)

        # The SOC has to be at least one time at SOC_max during 5 days
        self.force_SOC_max = DynamicConstraint(name='force_SOC_max',
                                               exp_t='lpSum({0}_is_SOC_max[k] '
                                                     'for k in range(t-{1}+1,'
                                                     ' t)) >= 1'.format(
                                                   self.name, round(Tcycl /
                                                                    time.DT)),
                                               t_range='for t in time.I[{0}:]'
                                               .format(round(Tcycl / time.DT)),
                                               parent=self)
