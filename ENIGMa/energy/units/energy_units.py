# -*- coding: utf-8 -*-

''' Description to complete
'''

import numpy as np

from ...general.optim_elements import Quantity, Constraint, Objective, DynamicConstraint
from ...general.units import Unit


class EnergyUnit(Unit):
    def __init__(self, time, name, energy_type='', pmin_in=0, pmax_in=None, pmin_out=0, pmax_out=None,
                 p_in=None, p_out=None, owner=None, Peq_in=None, Peq_out=None):
        Unit.__init__(self, name=name, description='Energy unit')

        self.energy_type = energy_type  # Type of energy : electricity, heat, gas
        self.owner = owner  # Owner of the energy unit

        self.selling_contract_nb = 0  # Number of contracts for energy selling
        self.buying_contract_nb = 0  # Number of contracts for energy buying

        self.time = time  # Time unit

        # Minimal and maximal values
        self.pmin_in = pmin_in
        if pmax_in is not None:
            if isinstance(pmax_in, float) or isinstance(pmax_in, int) :
                self.pmax_in = pmax_in
            elif isinstance(pmax_in, list): #Taking into account a variable pmax_in
                self.pmax_in = max(pmax_in)
                self.pmax_in_var = Quantity(name='pmax_in_var', value=pmax_in, opt=False, description='variable maximum input power', unit='kW',
                             lb=0, vlen=time.LEN, parent=self)
                self.max_p_in = DynamicConstraint(name='max_p_in', exp_t='{0}_p_in[t] <= {0}_pmax_in_var[t]'
                                           .format(self.name), t_range='for t in time.I', parent=self)
            else :
                raise TypeError("pmax_in should be an integer, a float or a list, but is {0}".format(type(pmax_in)))
        else:
            self.pmax_in = 1e+100
        self.pmin_out = pmin_out
        if pmax_out is not None:
            if isinstance(pmax_out, float) or isinstance(pmax_out, int) :
                self.pmax_out = pmax_out
            elif isinstance(pmax_out, list): #Taking into account a variable pmax_in
                self.pmax_out = max(pmax_out)
                self.pmax_out_var = Quantity(name='pmax_out_var', value=pmax_out, opt=False, description='variable maximum output power', unit='kW',
                             lb=0, vlen=time.LEN, parent=self)
                self.max_p_out = DynamicConstraint(name='max_p_out', exp_t='{0}_p_out[t] <= {0}_pmax_out_var[t]'
                                           .format(self.name), t_range='for t in time.I', parent=self)
            else :
                raise TypeError("pmax_in should be an integer, a float or a list, but is {0}".format(type(pmax_out)))
        else:
            self.pmax_out = 1e+100

        if time.step == 'day':
            self.convert_to_daily_approach(Peq_in, Peq_out)

        self._add_energy_production_and_consumption(p_in, p_out)

        if owner:
            owner.add_energy_unit(self)

    def _add_energy_production_and_consumption(self, p_in, p_out):
        if self.pmax_in == 0 and p_in:
            raise ValueError("When pmax_in is set to 0, it means there is no energy consumption, so that you cannot"
                             " impose a value for p_in.")
        elif self.pmax_in != 0:
            self._add_energy_consumption(p_in)

        if self.pmax_out == 0 and p_out:
            raise ValueError("When pmax_out is set to 0, it means there is no energy production, so that you cannot "
                             "impose a value for p_out.")
        elif self.pmax_out != 0:
            self._add_energy_production(p_out)

    def _add_energy_consumption(self, p_in):
        if p_in:
            if not len(p_in) == self.time.LEN:
                raise ValueError('value\'s size should be vlen')

            else:
                self.p_in = Quantity(name='p_in', description='instantaneous demand of the energy unit',
                                     value=p_in, unit='kW', parent=self)

            if isinstance(p_in, float) or isinstance(p_in, int):
                self.p_in.opt = False
                if p_in < 0:
                    raise ValueError("P_in should be positive.")

            elif isinstance(p_in, list):
                self.p_in.opt = [False for i in range(self.time.LEN)]

                for p in p_in:
                    if p < 0:
                        raise ValueError("P_in should be positive.")

            elif isinstance(p_in, np.ndarray):
                self.p_in.opt = np.zeros(p_in.shape, dtype=bool)

                if p_in == np.zeros():
                    raise ValueError("P_in should be positive.")

            elif isinstance(p_in, dict):
                self.p_in.opt = dict([(i, False) for i in list(p_in.keys())])

                if p_in == dict([(i, 0) for i in list(p_in.keys())]):
                    raise ValueError("P_in should be positive.")
        else:
            self.p_in = Quantity(name='p_in', description='instantaneous demand of the energy unit',
                                 lb=0, ub=self.pmax_in, vlen=self.time.LEN, unit='kW', parent=self)

        self.e_in = Quantity(name='e_in', description='total energy consumed by the energy unit', opt=True,
                             lb=0, vlen=1, unit='kWh', parent=self)
        self.calc_e_in = Constraint(name='calc_e_in',
                                    exp='{0}_e_in == lpSum({0}_p_in[t] for t in time.I)'.format(self.name))

    def _add_energy_production(self, p_out):
        if p_out:
            if not len(p_out) == self.time.LEN:
                raise ValueError('value\'s size should be vlen')
            else:
                self.p_out = Quantity(name='p_out', description='instantaneous production of the energy unit',
                                      value=p_out, unit='kW', parent=self)

            if isinstance(p_out, float) or isinstance(p_out, int):
                self.p_out.opt = False
                if p_out < 0:
                    raise ValueError("P_out should be positive.")

            elif isinstance(p_out, list):
                self.p_out.opt = [False for i in range(self.time.LEN)]

                for p in p_out:
                    if p < 0:
                        raise ValueError("P_out should be positive.")

            elif isinstance(p_out, np.ndarray):
                self.p_out.opt = np.zeros(p_out.shape, dtype=bool)

                if p_out == np.zeros():
                    raise ValueError("P_out should be positive.")

            elif isinstance(p_out, dict):
                self.p_out.opt = dict([(i, False) for i in list(p_out.keys())])

                if p_out == dict([(i, 0) for i in list(p_out.keys())]):
                    raise ValueError("P_out should be positive.")

        else:
            self.p_out = Quantity(name='p_out', description='instantaneous production of the energy unit',
                                  lb=0, ub=self.pmax_out, vlen=self.time.LEN, unit='kW', parent=self)

        self.e_out = Quantity(name='e_out', description='total energy produced by the energy unit', opt=True,
                              lb=0, vlen=1, unit='kWh', parent=self)
        self.calc_e_out = Constraint(name='calc_e_out',
                                     exp='{0}_e_out == lpSum({0}_p_out[t] for t in time.I)'.format(self.name))

    # Some typical constraints that can be added to the energy unit
    def set_energy_limits_on_time_period(self, e_min=None, e_max=None, time_period=None, sens='in'):
            if not time_period:
                time_period = 'time.I'
            else:
                time_period = time_period.I

            if sens == 'in':
                if e_min and e_min != e_max:
                    self.min_e_in = Constraint(name='min_e_in', exp='lpSum({0}_p_in[t] for t in {1}) <= {2}'
                                               .format(self.name, time_period, e_min))
                elif e_min and e_min == e_max:
                    self.set_e_in = Constraint(name='set_e_in', exp='lpSum({0}_p_in[t] for t in {1}) == {2}'
                                               .format(self.name, time_period, e_min))
                if e_max and e_max != e_min:
                    self.max_e_in = Constraint(name='max_e_in', exp='lpSum({0}_p_in[t] for t in {1}) >= {2}'
                                               .format(self.name, time_period, e_max))

            elif sens == 'out':
                if e_min and e_min != e_max:
                    self.min_e_out = Constraint(name='min_e_out', exp='lpSum({0}_p_out[t] for t in {1}) <= {2}'
                                                .format(self.name, time_period, e_min))
                elif e_min and e_min == e_max:
                    self.set_e_out = Constraint(name='set_e_out', exp='lpSum({0}_p_out[t] for t in {1}) == {2}'
                                                .format(self.name, time_period, e_min))
                if e_max and e_max != e_min:
                    self.max_e_out = Constraint(name='max_e_out', exp='lpSum({0}_p_out[t] for t in {1}) >= {2}'
                                                .format(self.name, time_period, e_max))















    def set_p_in(self, p_in=None):
        if p_in:
            if not len(p_in) == self.time.LEN:
                raise ValueError('value\'s size should be vlen : {0} but is {1}'.format(self.time.LEN, len(p_in)))

            else:
                self.p_in.value = p_in

                if isinstance(p_in, float) or isinstance(p_in, int):
                    self.p_in.opt = False
                    if p_in < 0:
                        raise ValueError("P_in should be positive.")

                elif isinstance(p_in, list):
                    self.p_in.opt = [False for i in range(self.time.LEN)]

                    for p in p_in:
                        if p < 0:
                            raise ValueError("P_in should be positive.")

                elif isinstance(p_in, np.ndarray):
                    self.p_in.opt = np.zeros(p_in.shape, dtype=bool)

                    if p_in == np.zeros():
                        raise ValueError("P_in should be positive.")

                elif isinstance(p_in, dict):
                    self.p_in.opt = dict([(i, False) for i in list(p_in.keys())])

                    if p_in == dict([(i, 0) for i in list(p_in.keys())]):
                        raise ValueError("P_in should be positive.")

    def set_p_out(self, p_out=None):
        if p_out:
            if not len(p_out) == self.time.LEN:
                raise ValueError('value\'s size should be vlen')

            else:
                self.p_out.value = p_out

                if isinstance(p_out, float) or isinstance(p_out, int):
                    self.p_out.opt = False
                    if p_out < 0:
                        raise ValueError("P_out should be positive.")

                elif isinstance(p_out, list):
                    self.p_out.opt = [False for i in range(self.time.LEN)]

                    for p in p_out:
                        if p < 0:
                            raise ValueError("P_out should be positive.")

                elif isinstance(p_out, np.ndarray):
                    self.p_out.opt = np.zeros(p_out.shape, dtype=bool)

                    if p_out == np.zeros():
                        raise ValueError("P_out should be positive.")

                elif isinstance(p_out, dict):
                    self.p_out.opt = dict([(i, False) for i in list(p_out.keys())])

                    if p_out == dict([(i, 0) for i in list(p_out.keys())]):
                        raise ValueError("P_out should be positive.")

    def add_energy_contract(self, energy_price, exchange_type='selling', other_player=None):
        # ------------

        if self.time.step == 'hour':
            if exchange_type == 'selling':
                good = '{0}_p_out'.format(self.name)
                financial_exp = self._test(good, energy_price)

                self.add_income(financial_exp)

            elif exchange_type == 'buying':
                if self.unit_type == 'Production':
                    good = '{0}_p_out'.format(self.name)
                    financial_exp = self._test(good, energy_price)
                else:
                    good = '{0}_p_in'.format(self.name)
                    financial_exp = self._test(good, energy_price)
                self.add_expense(financial_exp)

            else:
                raise TypeError('The exchange_type should be : "selling" or "buying"')

        elif self.time.step == 'day':

            self.add_operating_hours(energy_price, exchange_type)

        # Add the incomes/expenses to the other player
        # TODO :
        if other_player is not None:
            if exchange_type == 'selling':
                other_player.add_expense(financial_exp)

            elif exchange_type == 'buying':
                other_player.add_income(financial_exp)

    def add_operating_hours(self, energy_price, exchange_type):
        p = 0
        period_prices = sorted(energy_price.periodic_prices.items())

        variable_part = energy_price.periodic_prices
        fix_price = energy_price.fix_price
        if isinstance(fix_price, int) or isinstance(fix_price, float):
            financial_exp = '{0}'.format(fix_price)
        else:
            financial_exp = '0'

        if exchange_type == 'buying':
            self.add_expense(financial_exp)
        elif exchange_type == 'selling':
            self.add_income(financial_exp)

        for per_pr in period_prices:
            p += 1
            price = per_pr[0]

            hours_at_price = energy_price.hours_nb_for_prices[price]

            no_op_h_at_price_index = []
            for t in self.time.I:
                if t not in per_pr[1]:
                    no_op_h_at_price_index.append(t)

            # Add the decision variable about operating hours at price
            name = 'op_hours_for_price_{0}'.format(p)
            op_hours = Quantity(name=name, description='Number of operating hours for price {0} each day'.format(p),
                                lb=0, ub=hours_at_price, vlen=self.time.LEN, parent=self)
            setattr(self, name, op_hours)

            exp = '{0}_op_hours_for_price_{1}[t] == 0 for t in {2}'.format(self.name, p, no_op_h_at_price_index)
            self.addListOfConstraints(exp=exp, name='max_op_hours_{0}'.format(p))

            # Add the operating hours at price to get the energy unit operating hours on day
            if p == 1:
                self._op_hours_sum_exp = ' {0}_op_hours_for_price_1[t] '.format(self.name)
            else:
                self._op_hours_sum_exp += '+ {0}_op_hours_for_price_'.format(self.name) + str(p) + '[t] '

            self.calc_op_hours_for_prices = Constraint(name='calc_op_hours_for_prices', exp='{0}_daily_op_hours[t] == '
                                                       .format(self.name) + self._op_hours_sum_exp + 'for t in time.I')

            if exchange_type == 'selling':
                good = '{0} * {1}_op_hours_for_price_'.format(self.Peq_out, self.name) + str(p)
                financial_exp = self._test(good, energy_price)

                self.add_income(financial_exp)

            elif exchange_type == 'buying':
                good = '{0} * {1}_op_hours_for_price_'.format(self.Peq_in, self.name) + str(p)

                time_index = variable_part[price]
                financial_exp = ' + {1} * lpSum({2}[t] for t in {3})'.format(fix_price, price, good, time_index)

                print (financial_exp)

                self.add_expense(financial_exp)
                print((self.calc_expense.exp))

            else:
                raise TypeError('The exchange_type should be : "selling" or "buying"')

        # TODO : Here, only the consumption case is studied (p_out)
        if self.unit_type == 'Production':
            if self.Peq_out is None:
                raise TypeError("For a daily study, you should enter a value for Peq.")
            else:
                self.calc_daily_op_hours = Constraint(name='calc_daily_op_hours',
                                                      exp='{0}_daily_op_hours[t] == {0}_p_out[t] / {1} for t in time.I'.
                                                      format(self.name, self.Peq_out))
        elif self.unit_type == 'Conversion' or 'Consumption':
            if self.Peq_in is None:
                pass
                # raise TypeError("For a daily study, you should enter a value for Peq.")
            else:
                self.calc_daily_op_hours = Constraint(name='calc_daily_op_hours',
                                                      exp='{0}_daily_op_hours[t] == {0}_p_in[t] / {1} for t in time.I'.
                                                      format(self.name, self.Peq_in))

    def add_income(self, financial_exp):
        if self.selling_contract_nb == 0:
            self.income = Quantity(name='income', lb=0, ub=None, vlen=1, parent=self)
            self.total_income_exp = '{0}_income == {1} + '.format(self.name, self.fix_part) + financial_exp
        else:
            self.total_income_exp += ' + ' + financial_exp

        self.selling_contract_nb += 1

        self.calc_income = Constraint(name='calc_income', exp=self.total_income_exp + ' for t in time.I')

    def add_expense(self, financial_exp):
        if self.buying_contract_nb == 0:
            self.expense = Quantity(name='expense', lb=0, ub=None, vlen=1, parent=self)
            self.total_expense_exp = '{0}_expense == '.format(self.name) + financial_exp
        else:
            self.total_expense_exp += ' + ' + financial_exp

        self.buying_contract_nb += 1

        self.calc_expense = Constraint(name='calc_expense', exp=self.total_expense_exp)

    def set_energy_on_time_period(self, e_value=None, sens='in'):
        if sens == 'in':
            self.set_e_in = Constraint(name='set_e_in', exp='{0}_e_in == {1}'.format(self.name, e_value))
        elif sens == 'out':
            self.set_e_out = Constraint(name='set_e_out', exp='{0}_e_out == {1}'.format(self.name, e_value))

    def set_energy_limits_on_time_period(self, e_min=None, e_max=None, time_period=None, sens='in'):
        if not time_period:
            time_period = 'time.I'
        else:
            time_period = time_period.I

        if sens == 'in':
            if e_min and e_min != e_max:
                self.min_e_in = Constraint(name='min_e_in', exp='lpSum({0}_p_in[t] for t in {1}) <= {2}'
                                           .format(self.name, time_period, e_min))
            elif e_min and e_min == e_max:
                self.set_e_in = Constraint(name='set_e_in', exp='lpSum({0}_p_in[t] for t in {1}) == {2}'
                                           .format(self.name, time_period, e_min))
            if e_max and e_max != e_min:
                self.max_e_in = Constraint(name='max_e_in', exp='lpSum({0}_p_in[t] for t in {1}) >= {2}'
                                           .format(self.name, time_period, e_max))

        elif sens == 'out':
            if e_min and e_min != e_max:
                self.min_e_out = Constraint(name='min_e_out', exp='lpSum({0}_p_out[t] for t in {1}) <= {2}'
                                            .format(self.name, time_period, e_min))
            elif e_min and e_min == e_max:
                self.set_e_out = Constraint(name='set_e_out', exp='lpSum({0}_p_out[t] for t in {1}) == {2}'
                                            .format(self.name, time_period, e_min))
            if e_max and e_max != e_min:
                self.max_e_out = Constraint(name='max_e_out', exp='lpSum({0}_p_out[t] for t in {1}) >= {2}'
                                            .format(self.name, time_period, e_max))

    def _test(self, good, energy_price):
        fix_price = energy_price.fix_price
        variable_part = energy_price.periodic_prices

        financial_exp = '{0}'.format(fix_price)

        if variable_part is not None:
            for price in list(variable_part.keys()):
                time_index = variable_part[price]
                financial_exp += ' + {1} * lpSum({2}[t] for t in {3})'.format(fix_price, price, good, time_index)

        return financial_exp

    def convert_to_daily_approach(self, Peq_in, Peq_out):
        # When the time step is more than the hour, limits become energetic
        self.pmin_in *= 24
        self.pmax_in *= 24
        self.pmin_out *= 24
        self.pmax_out *= 24

        if self.pmax_in != 0:
            if not Peq_in:
                raise ValueError('If you want to have a daily approach, you have to enter a value for Peq_in.')
        if self.pmax_out != 0:
            if not Peq_out:
                raise ValueError('If you want to have a daily approach, you have to enter a value for Peq_out.')

        self.daily_op_hours = Quantity(name='daily_op_hours', opt=True, lb=0, ub=24, vlen=self.time.LEN, parent=self)

    # OBJECTIVES #
    def minimize_balance(self):
        if self.selling_contract_nb == 0:
            self.maximize_expenses()
        elif self.buying_contract_nb == 0:
            self.minimize_incomes()
        else:
            self.max_balance = Objective(name='max_balance', exp='- {0}_expense + {0}_income'.format(self.name),
                                         parent=self)

    def maximize_balance(self):
        if self.selling_contract_nb == 0:
            self.minimize_expenses()
        elif self.buying_contract_nb == 0:
            self.maximize_incomes()
        else:
            self.max_balance = Objective(name='max_balance', exp='{0}_expense - {0}_income'.format(self.name),
                                         parent=self)

    def minimize_expenses(self):
        self.min_expenses = Objective(name='min_expenses', exp='{0}_expense'.format(self.name), parent=self)

    def minimize_incomes(self):
        self.min_incomes = Objective(name='min_incomess',
                                     exp='lpSum({0}_income[t] for t in time.I)'.format(self.name), parent=self)

    def maximize_expenses(self):
        self.max_expenses = Objective(name='max_expenses', exp='{0}_expense'.format(self.name), parent=self)

    def maximize_incomes(self):
        self.max_incomes = Objective(name='max_incomes', exp='{0}_income'.format(self.name), parent=self)