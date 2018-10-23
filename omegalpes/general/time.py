#! usr/bin/env python3
#  -*- coding: utf-8 -*-

import numpy as np
import pandas as pd


class TimeUnit:
    """
    **Description**

        Class defining the time units.

    **Attributes**
        - DATES : dated list of simulation steps
        - DT : delta t  between values in hours (int or float)
        - LEN : number of simulation steps (length of DATES)
        - I : index of time ([0 : LEN])

    """

    def __init__(self, start='01/01/2018', end=None, periods=None, dt=1):
        start = pd.to_datetime(start, dayfirst=True)
        if end is not None:
            end = pd.to_datetime(end, dayfirst=True)

        self.DATES = pd.date_range(start=start, end=end, periods=periods,
                                   freq=str(dt) + 'H')
        self.DT = dt
        self.LEN = len(self.DATES)
        self.I = np.arange(self.LEN)

        self.print_studied_period()

    @property
    def get_days(self):
        all_days = []  # Initialize the list of days

        for date in self.DATES:
            day = date.date()  # Get dates without the hour

            if day not in all_days:
                all_days.append(day)  # Gather all days in a list

        return all_days

    def get_date_for_index(self, index):
        if not isinstance(index, (int, float)):
            raise TypeError("You should enter an single index in order "
                            "to get the associated date.")

        return self.DATES[index]

    def get_index_for_date(self, date='YYYY-MM-DD HH:MM:SS'):
        date_tstp = pd.Timestamp(date)

        return list(self.DATES).index(date_tstp)

    def get_index_for_date_range(self, starting_date='YYYY-MM-DD HH:MM:SS',
                                 end=None, periods=None):
        index_list = []

        for date in pd.date_range(start=starting_date, end=end, periods=periods,
                                  freq=str(self.DT) + 'H'):
            index_list.append(self.get_index_for_date(date))

        return index_list

    def print_studied_period(self):
        start_date = self.get_date_for_index(0)
        end_date = self.get_date_for_index(-1)
        print(('You are studying the period from {0} to {1}'.format(start_date,
                                                                    end_date)))
