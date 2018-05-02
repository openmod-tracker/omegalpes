# -*- coding: utf-8 -*-

"""
    This module includes the elements to manage the time of the model
        - A lot of work has to be realized in this module
"""

import numpy as np
import datetime
import dateutil.parser
import calendar

from ..geographical.zones import France


class TimeUnit:
    """
    **Description**

        Class defining the TimeUnits of modelst.

    **Attributes**
        - TBEG : beginning time
        - TEND : final time
        - step : time step
        - DT
        - year
        - TIME : time vector
        - DATES : dated list of simulation steps
        - DAYS : days in dates
        - LEN : number of simulation steps (length of DATES)
        - I : index of time ([0 : LEN])
        - country

    """
    def __init__(self, TBEG='01/01 00:00', TEND='02/01 23:00', step='hour', year=2017, country=France):

        self.year = year
        self.year_calendar = YearCalendar(year, country)

        beg_date = TBEG[0:5]
        end_date = TEND[0:5]

        print(('You are studying the period from ' + str(beg_date) + ' to ' + str(end_date)))

        if step == 'hour':
            beg_hour = TBEG[6:11]
            end_hour = TEND[6:11]

            if not beg_hour:
                beg_hour = '00:00'
            if not end_hour:
                end_hour = '23:00'

            self.TBEG = datetime.datetime.strptime(str(year) + '/' + beg_date + ' ' + beg_hour, '%Y/%d/%m %H:%M')
            self.TEND = datetime.datetime.strptime(str(year) + '/' + end_date + ' ' + end_hour, '%Y/%d/%m %H:%M')

            nb_days = (self.TEND - self.TBEG).days
            nb_hours = int(nb_days * 24 + (self.TEND - self.TBEG).seconds / 3600)

            self.DATES = [self.TBEG + datetime.timedelta(hours=h) for h in range(nb_hours + 1)]

        elif step == 'half_hour':
            beg_hour = TBEG[6:11]
            end_hour = TEND[6:11]

            if not beg_hour:
                beg_hour = '00:00'
            if not end_hour:
                end_hour = '23:30'

            self.TBEG = datetime.datetime.strptime(str(year) + '/' + beg_date + ' ' + beg_hour, '%Y/%d/%m %H:%M')
            self.TEND = datetime.datetime.strptime(str(year) + '/' + end_date + ' ' + end_hour, '%Y/%d/%m %H:%M')

            nb_days = (self.TEND - self.TBEG).days
            nb_half_hours = int(nb_days * 48 + (self.TEND - self.TBEG).seconds / 1800)

            self.DATES = [self.TBEG + datetime.timedelta(minutes=30 * hh) for hh in range(nb_half_hours + 1)]

        elif step == 'ten_minutes':
            beg_hour = TBEG[6:11]
            end_hour = TEND[6:11]

            if not beg_hour:
                beg_hour = '00:00'
            if not end_hour:
                end_hour = '23:30'

            self.TBEG = datetime.datetime.strptime(str(year) + '/' + beg_date + ' ' + beg_hour, '%Y/%d/%m %H:%M')
            self.TEND = datetime.datetime.strptime(str(year) + '/' + end_date + ' ' + end_hour, '%Y/%d/%m %H:%M')

            nb_days = (self.TEND - self.TBEG).days
            nb_ten_minutes = int(nb_days * 144 + (self.TEND - self.TBEG).seconds / 600)

            self.DATES = [self.TBEG + datetime.timedelta(minutes=10 * hh) for hh in range(nb_ten_minutes + 1)]

        elif step == 'day':
            self.TBEG = datetime.datetime.strptime(str(year) + '/' + beg_date, '%Y/%d/%m')
            self.TEND = datetime.datetime.strptime(str(year) + '/' + end_date, '%Y/%d/%m')

            nb_days = (self.TEND - self.TBEG).days

            self.DATES = [self.TBEG + datetime.timedelta(days=d) for d in range(nb_days + 1)]

        days = []
        for hours in self.DATES:
            day = dateutil.parser.parse(str(hours)).date()
            if day not in days:
                days.append(day)

        self.DAYS = days
        self.step = step
        self.DT = 1
        self.LEN = len(self.DATES)
        self.I = np.arange(self.LEN)

    def select_data_on_period(self, hourly_data_list, time_period=('DD/MM HH', 'DD/MM HH'), average=False):
        if len(hourly_data_list) != 8760:
            raise IndexError("Your list should be hourly data for the entire year.")
        else:
            if self.step == 'hour':
                if time_period == ('DD/MM HH', 'DD/MM HH'):
                    beg_index = self.year_calendar.get_hour_index(date=self.TBEG)
                    end_index = self.year_calendar.get_hour_index(date=self.TEND)
                else:
                    beg_index = self.year_calendar.get_hour_index(time_period[0][0:5], int(time_period[0][6:9]))
                    end_index = self.year_calendar.get_hour_index(time_period[1][0:5], int(time_period[1][6:9]))

                data_on_time_period = [hourly_data_list[t] for t in range(beg_index, end_index + 1)]

            elif self.step == 'day':
                if time_period == ('DD/MM HH', 'DD/MM HH'):
                    beg_index = self.year_calendar.get_day_index(date=self.TBEG)
                    end_index = self.year_calendar.get_day_index(date=self.TEND)
                else:
                    beg_index = self.year_calendar.get_day_index(time_period[0][0:5])
                    end_index = self.year_calendar.get_day_index(time_period[1][0:5])

                daily_data_list = self.hourly_into_daily_data(hourly_data_list, average)
                data_on_time_period = [daily_data_list[t] for t in range(beg_index, end_index + 1)]

        return data_on_time_period


class YearCalendar:
    def __init__(self, year, country=France):

        self.year = year

        # Creating working and non working days
        self._all_days = []
        self._working_days = []
        self._non_working_days = []
        holidays = PublicHolidays(year)

        all_days = []
        cal = calendar.Calendar()
        for month in range(1, 13):
            for week in range(len(cal.monthdatescalendar(year, month))):
                all_days += cal.monthdatescalendar(year, month)[week]
            for day in list(cal.itermonthdays(year, month)):
                if day != 0:
                    weekday = calendar.weekday(year, month, day)
                    if weekday in range(5) and not holidays.is_public_holidays(year, month, day, country):
                        self._working_days.append(datetime.date(year, month, day))
                    if weekday in range(5, 7):
                        self._non_working_days.append(datetime.date(year, month, day))

        # Removing all the days of other years from all_days
        other_year_days = []
        for day in all_days:
            if day.year != year:
                other_year_days.append(day)
        for day in other_year_days:
            all_days.remove(day)

        # Removing the days in several occurrences from all_days to create self._all_days
        for day in all_days:
            if day not in self._all_days:
                self._all_days.append(day)

    def is_working_day(self, day):
        """Testing if the day is working or not and returning the corresponding boolean"""
        is_working_day = False
        if day in self._working_days:
            is_working_day = True

        return is_working_day

    def get_all_days(self, *months):
        """
        Returning all the days of a month at a datetime.date format
           * month should be in [1-12]
        """
        all_days_months = []
        for day in self._all_days:
            if day.month in months:
                all_days_months.append(day)

        return all_days_months

    def get_all_working_days(self, *months):
        """Returning all the working days of a month at a datetime.date format"""
        all_working_days_months = []
        all_days_months = self.get_all_days(*months)

        for day in all_days_months:
            if self.is_working_day(day):
                all_working_days_months.append(day)

        return all_working_days_months

    def get_all_non_working_days(self, *months):
        """Returning all the non working days of a month at a datetime.date format"""
        all_non_working_days_months = []
        all_days_months = self.get_all_days(*months)

        for day in all_days_months:
            if not self.is_working_day(day):
                all_non_working_days_months.append(day)

        return all_non_working_days_months

    def get_day_index(self, day='DD/MM', date=None):
        if date:
            date_of_day = date.date()
        else:
            date_of_day = datetime.datetime.strptime(str(self.year) + '/' + day, '%Y/%d/%m').date()

        day_index = self._all_days.index(date_of_day)

        return day_index

    def get_hour_index(self, day='DD/MM', hour=12, date=None):
        if date:
            day_index = self.get_day_index(date=date)
            hour = date.hour
        else:
            day_index = self.get_day_index(day)

        hour_index = day_index * 24 + hour

        return hour_index


class PublicHolidays:
    """
    Class that defines the public holidays
    """

    def __init__(self, year):
        """ List of public holidays with names and date in datetime.date format """

        easter_date = self.calc_Easter_date(year)  # Calculating the date of Easter sunday for the year

        # New year
        new_year = datetime.date(year, 1, 1)

        # Easter
        easter_monday = easter_date + datetime.timedelta(1)

        # French working holiday
        fr_work = datetime.date(year, 5, 1)

        # 1945 Allied victory
        all_vict_1945 = datetime.date(year, 5, 8)

        # Ascension day
        ascension = easter_date + datetime.timedelta(39)

        # Pentecost
        pentecost = easter_date + datetime.timedelta(50)

        #  French national day
        fr_nat_day = datetime.date(year, 7, 14)

        # Assumption
        assumption = datetime.date(year, 8, 15)

        # All Saints Day
        all_st_day = datetime.date(year, 11, 1)

        # 1918 Armistice
        arm_1918 = datetime.date(year, 11, 11)

        # Christmas
        christmas = datetime.date(year, 12, 25)

        public_holidays = {"New year": new_year, "Easter monday": easter_monday, "French working holiday": fr_work,
                           "1945 Allied victory": all_vict_1945, "Ascension day": ascension, "Pentecost": pentecost,
                           "French national day": fr_nat_day, "Assumption": assumption, "All saints day": all_st_day,
                           "1918 Armistice": arm_1918, "Christmas": christmas}

        self.public_holidays = public_holidays

    def calc_Easter_date(self, year):
        """" Calculating the Easter sunday date for a given year
             Hodges method valid from 1583 to 4099 in the Gregorian calendar."""
        y = year // 100
        b = year % 100
        c = (3 * (y + 25)) // 4
        d = (3 * (y + 25)) % 4
        e = (8 * (y + 11)) // 25
        f = (5 * y + b) % 19
        g = (19 * f + c - e) % 30
        h = (f + 11 * g) // 319
        j = (60 * (5 - d) + b) // 4
        k = (60 * (5 - d) + b) % 4
        m = (2 * j - k - g + h) % 7
        n = (g - h + m + 114) // 31
        p = (g - h + m + 114) % 31

        day = p + 1
        month = n

        return datetime.date(year, month, day)

    def is_public_holidays(self, year, month, day, country):

        is_public_holiday = False
        for public_holiday_name in country.public_holidays:
            if datetime.date(year, month, day) == self.public_holidays[public_holiday_name]:
                is_public_holiday = True

        return is_public_holiday


def hourly_into_daily_data(hourly_data, average=False):
    # type = 'sum' or 'average'
    daily_data_list = []

    for day in range(len(hourly_data) / 24):
        daily_data_list.append(sum(hourly_data[k] for k in range(24 * day, 24 * (day + 1))))

    if average:
        daily_data_list = [k / 24 for k in daily_data_list]

    return daily_data_list
