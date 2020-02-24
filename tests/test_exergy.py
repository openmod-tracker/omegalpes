#! usr/bin/env python3
#  -*- coding: utf-8 -*-

""" Unit tests for exergy analysis module

..

    Copyright 2018 G2ELab / MAGE

    Licensed under the Apache License, Version 2.0 (the "License");
    you may not use this file except in compliance with the License.
    You may obtain a copy of the License at

         http://www.apache.org/licenses/LICENSE-2.0

    Unless required by applicable law or agreed to in writing, software
    distributed under the License is distributed on an "AS IS" BASIS,
    WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
    See the License for the specific language governing permissions and
    limitations under the License.
"""

import unittest
from omegalpes.general.time import TimeUnit
from omegalpes.energy.exergy import *


class TestExergyAnalysis(unittest.TestCase):
    """ Test exergy analysis class """

    def test_electrical_exergy_but_no_energy_unit(self):
        """Asserting TypeError whenever electrical exergy analysis is attempted
        on an object that is not an EnergyUnit"""
        with self.assertRaises(TypeError):
            definitely_not_an_energy_unit = TimeUnit(periods=24, dt=1)
            ElectricalExergy(energy_unit=definitely_not_an_energy_unit)

    def test_electrical_exergy_but_already_assessed(self):
        """Asserting AttributeError whenever exergy analysis is attempted on a
        unit on which exergy analysis has already been applied"""
        with self.assertRaises(AttributeError):
            stop_applying_exergy_on_me = ProductionUnit(name='preexisting',
                                                        energy_type='Electrical',
                                                        time=TimeUnit(
                                                            periods=24, dt=1))
            ElectricalExergy(energy_unit=stop_applying_exergy_on_me)
            ElectricalExergy(energy_unit=stop_applying_exergy_on_me)

    def test_electrical_exergy_but_non_electrical_unit(self):
        """Asserting TypeError whenever electrical exergy analysis is
        attempted on a thermal unit"""
        with self.assertRaises(TypeError):
            you_are_not_my_type = ConsumptionUnit(name='wrong energy type',
                                                  energy_type='Thermal',
                                                  time=TimeUnit(periods=24,
                                                                dt=1))
            ElectricalExergy(energy_unit=you_are_not_my_type)

    def test_thermal_exergy_but_not_an_energy_unit(self):
        """Asserting TypeError whenever thermal exergy analysis is attempted on
        an object that is not an EnergyUnit"""
        with self.assertRaises(TypeError):
            definitely_not_an_energy_unit = TimeUnit(periods=24, dt=1)
            ThermalExergy(energy_unit=definitely_not_an_energy_unit)

    def test_thermal_exergy_but_already_assessed(self):
        """Asserting AttributeError whenever exergy analysis is attempted on a
        unit on which exergy analysis has already been applied"""
        with self.assertRaises(AttributeError):
            stop_applying_exergy_on_me = ProductionUnit(name='preexisting',
                                                        energy_type='Thermal',
                                                        time=TimeUnit(
                                                            periods=24, dt=1))
            ThermalExergy(energy_unit=stop_applying_exergy_on_me, temp_heat=99)
            ThermalExergy(energy_unit=stop_applying_exergy_on_me, temp_heat=99)

    # TODO: Test that a non-EnergyUnit is given within a list

    def test_thermal_exergy_but_non_thermal_unit(self):
        """Asserting TypeError whenever thermal exergy analysis is attempted
        on a unit whose energy type is not Thermal"""
        with self.assertRaises(TypeError):
            you_are_not_my_type = StorageUnit(name='you_are_not_my_type',
                                              energy_type='Gas',
                                              time=TimeUnit(periods=24, dt=1))
            ThermalExergy(energy_unit=you_are_not_my_type, temp_heat=99)

    def test_thermal_exergy_but_no_temp(self):
        """Asserting ValueError whenever thermal exergy analysis is attempted
        without providing a temperature"""
        with self.assertRaises(ValueError):
            what_temp_is_it = ConsumptionUnit(name='what_temp_is_it',
                                              energy_type='Thermal',
                                              time=TimeUnit(periods=24, dt=1))
            ThermalExergy(energy_unit=what_temp_is_it, temp_heat=None)

    def test_temp_too_long(self):
        """Asserting IndexError whenever thermal exergy analysis is attempted
        on a unit that has a temperature vector with different length than the
        time vector"""
        with self.assertRaises(IndexError):
            never_ending_summer = ProductionUnit(name='never_ending_summer',
                                                 energy_type='Thermal',
                                                 time=TimeUnit(periods=2,
                                                               dt=1))
            ThermalExergy(energy_unit=never_ending_summer, temp_heat=[1, 2, 3])

    def test_temp_too_short(self):
        """Asserting IndexError whenever thermal exergy analysis is attempted
        on a unit that has a temperature vector with different length than the
        time vector"""
        with self.assertRaises(IndexError):
            winter_is_coming = ProductionUnit(name='winter_is_coming',
                                              energy_type='Thermal',
                                              time=TimeUnit(periods=24,
                                                            dt=1))
            ThermalExergy(energy_unit=winter_is_coming, temp_heat=[1, 2, 3])

    def test_thermal_exergy_but_temp_wrong_format(self):
        """ Asserting TypeError when energy type is Thermal but the temperature is
        not an int, nor a float, nor a list"""
        with self.assertRaises(TypeError):
            hot_or_not = ConsumptionUnit(name='hot_or_not',
                                         energy_type='Thermal',
                                         time=TimeUnit(periods=24, dt=1))
            ThermalExergy(energy_unit=hot_or_not, temp_heat='Wrong')

    def test_exergy_destruction_but_already_assessed(self):
        with self.assertRaises(AttributeError):
            conan = ConsumptionUnit(name='the destroyer',
                                    energy_type='Thermal',
                                    time=TimeUnit(periods=24, dt=24))
            ThermalExergy(energy_unit=conan, temp_ref=20, temp_heat=999)
            ExergyDestruction(energy_unit=conan, exergy_eff=0.01)
            ExergyDestruction(energy_unit=conan, exergy_eff=0.01)

    def test_exergy_destruction_but_exergy_not_assessed(self):
        with self.assertRaises(AttributeError):
            time = TimeUnit(periods=24, dt=24)
            conan = HeatPump(name='the barbarian', time=time)
            ThermalExergy(energy_unit=conan.thermal_consumption_unit,
                          temp_heat=50)
            # ElectricalExergy(energy_unit=conan.elec_consumption_unit)
            "If this line is uncommented, exergy destruction is assessed" \
                "correctly and the unittest does not pass"
            ThermalExergy(energy_unit=conan.thermal_production_unit,
                          temp_heat=85)
            ExergyDestruction(energy_unit=conan, exergy_eff=0.99)

    def test_exergy_destruction_but_efficiency_not_defined(self):
        with self.assertRaises(ValueError):
            time = TimeUnit(periods=24, dt=2)
            how_good_are_you = ProductionUnit(name='i do not know',
                                              energy_type='Electrical',
                                              time=time)
            ElectricalExergy(energy_unit=how_good_are_you)
            ExergyDestruction(energy_unit=how_good_are_you, exergy_eff=None)
            "If any value (greater than zero) is given to exergy_eff, exergy "\
                "destruction is assessed correctly and the test does not pass"

    def test_exergy_destruction_but_efficiency_is_zero(self):
        with self.assertRaises(ValueError):
            time = TimeUnit(periods=24, dt=2)
            you_can_do_better = ProductionUnit(name='way better than that',
                                               energy_type='Electrical',
                                               time=time)
            ElectricalExergy(energy_unit=you_can_do_better)
            ExergyDestruction(energy_unit=you_can_do_better, exergy_eff=0)
            "If a value greater than zero is given to exergy_eff, exergy " \
                "destruction is assessed correctly and the test does not pass"

    def test_exergy_destruction_but_efficiency_vector_too_long(self):
        with self.assertRaises(IndexError):
            time = TimeUnit(periods=1, dt=24)
            you_worked = ProductionUnit(name='for too long today',
                                        energy_type='Electrical',
                                        time=time)
            ElectricalExergy(energy_unit=you_worked)
            ExergyDestruction(energy_unit=you_worked, exergy_eff=[0.25, 0.5])
            "If the exergy efficiency vector contains only one value, exergy" \
                "destruction is assessed correctly and the test does not pass"

    def test_exergy_destruction_but_efficiency_is_wrong_type(self):
        with self.assertRaises(TypeError):
            time = TimeUnit(periods=24, dt=24)
            you_worked = ProductionUnit(name='bizarrely today',
                                        energy_type='Electrical',
                                        time=time)
            ElectricalExergy(energy_unit=you_worked)
            ExergyDestruction(energy_unit=you_worked, exergy_eff='wtf')
            "If exergy efficiency is an int, a float or a list, exergy" \
                "destruction is assessed correctly and the test does not pass"


if __name__ == "__main__":
    unittest.main()
