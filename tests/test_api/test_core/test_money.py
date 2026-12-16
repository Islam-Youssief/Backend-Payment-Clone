import unittest

from assertpy import assert_that

import api.core.money as money


class TestToMinorUnits(unittest.TestCase):

    def test_whole_amount(self):
        assert_that(money.to_minor_units(50)).is_equal_to(5000)

    def test_float_amount_has_no_rounding_error(self):
        assert_that(money.to_minor_units(19.99)).is_equal_to(1999)
        assert_that(money.to_minor_units(1.1)).is_equal_to(110)

    def test_half_minor_unit_rounds_up(self):
        assert_that(money.to_minor_units(0.005)).is_equal_to(1)

    def test_returns_an_integer(self):
        assert_that(money.to_minor_units(100.5)).is_instance_of(int)


class TestToMajorUnits(unittest.TestCase):

    def test_converts_minor_units_to_a_major_amount(self):
        assert_that(money.to_major_units(1999)).is_equal_to(19.99)
        assert_that(money.to_major_units(5000)).is_equal_to(50.0)
