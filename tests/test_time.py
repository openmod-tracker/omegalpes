#! usr/bin/env python3
#  -*- coding: utf-8 -*-

"""
Unittests for the module time.py, defining the time units class of the models
"""

import pytest
import unittest
from omegalpes.general.time import TimeUnit
import pandas as pd
import numpy as np


class TestTimeUnit(unittest.TestCase):
    def setUp(self):
        self.time = TimeUnit(start='15/10/2017', end=None, periods=120, dt=1)

    def test_time_unit_dt(self):
        self.assertEqual(self.time.DT, 1)

    def test_time_unit_dates(self):
        pd.testing.assert_index_equal(self.time.DATES, pd.date_range(
            start='15/10/2017', end=None, periods=120, freq='1H'))

    def test_time_unit_len(self):
        self.assertEqual(self.time.LEN, 120)

    def test_time_unit_i(self):
        self.assertEqual(self.time.I.all(), np.arange(120).all())


class TestGetDateForIndex(unittest.TestCase):
    def setUp(self):
        self.time = TimeUnit(start='15/10/2017', periods=24)

    def test_get_date_for_index_int(self):
        index_int = 3
        self.assertEqual(self.time.get_date_for_index(index_int),
                         pd.date_range(start='2017-10-15 03:00:00',
                                       end='2017-10-15 04:00:00'))

    def test_get_date_for_index_out_of_range(self):
        index_int_oor = 25
        with self.assertRaises(ValueError):
            self.time.get_date_for_index(index_int_oor)

    def test_get_date_for_index_float(self):
        index_float = 4.
        with self.assertRaises(TypeError):
            self.time.get_date_for_index(index_float)

    def test_get_date_for_index_list(self):
        index_list = [1, 10]
        with self.assertRaises(TypeError):
            self.time.get_date_for_index(index_list)

    def test_get_date_for_index_dict(self):
        index_dict = {1, 10}
        with self.assertRaises(TypeError):
            self.time.get_date_for_index(index_dict)

    def test_get_date_for_index_string(self):
        index_string = 'test_string'
        with self.assertRaises(TypeError):
            self.time.get_date_for_index(index_string)


class TestGetIndexForDate(unittest.TestCase):
    def setUp(self):
        self.time = TimeUnit(start='15/10/2017', end=None, periods=120*6,
                             dt=1/6)
        self.date_tstp_test = pd.Timestamp('2017-10-16 10:30:00')

    def test_get_index_for_date(self):
        self.assertEqual(self.time.get_index_for_date(self.date_tstp_test),
                         207)

    def test_get_index_for_date_error(self):
        with self.assertRaises(ValueError):
            self.time.get_index_for_date(pd.Timestamp('2017-10-16 10:30:05'))


class TestGetIndexForDateRange(unittest.TestCase):
    def setUp(self):
        self.time = TimeUnit(start='15/10/2017', end=None, periods=120, dt=1)
        self.index_list = list(range(34, 44))

    def test_get_index_for_date_range_periods(self):
        self.assertListEqual(self.time.get_index_for_date_range(
            starting_date='2017-10-16 10:00:00', periods=10), self.index_list)

    def test_get_index_for_date_range_end(self):
        self.assertListEqual(self.time.get_index_for_date_range(
            starting_date='2017-10-16 10:00:00', end='2017-10-16 19:00:00'),
            self.index_list)

# No use to test printing


if __name__ == '__main__':
    pytest.main()
