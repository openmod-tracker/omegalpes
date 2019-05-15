#! usr/bin/env python3
#  -*- coding: utf-8 -*-

# __licence__ ==

"""
Unit tests for actor module

..

    Copyright 2018 G2Elab / MAGE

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
from omegalpes.actor.actor import Actor


class TestActor(unittest.TestCase):
    """ Test of the actor class"""

    def test_init(self):
        """ Test the name and the description """
        act0 = Actor(name='ACT0')

        self.assertEqual(act0.name, 'ACT0')
        self.assertEqual(act0.description, 'Actor OptObject')
