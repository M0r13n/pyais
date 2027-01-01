import unittest

from pyais.util import get_country, get_first_three_digits


class MMSICountryCodeTestCase(unittest.TestCase):

    def test_get_three_digits(self):
        self.assertEqual(get_first_three_digits(0), 0)
        self.assertEqual(get_first_three_digits(12), 12)
        self.assertEqual(get_first_three_digits(123), 123)
        self.assertEqual(get_first_three_digits(1234), 123)
        self.assertEqual(get_first_three_digits(12345), 123)
        self.assertEqual(get_first_three_digits(1234678901234456), 123)

    def test_random_ship_1(self):
        self.assertEqual(get_country(477890700), ('HK', 'Hong Kong'))

    def test_random_ship_2(self):
        self.assertEqual(get_country(477895500), ('HK', 'Hong Kong'))

    def test_random_ship_3(self):
        self.assertEqual(get_country(626280000), ('GA', 'Gabon'))

    def test_random_ship_4(self):
        self.assertEqual(get_country(259746000), ('NO', 'Norway'))

    def test_random_ship_5(self):
        self.assertEqual(get_country(228397700), ('FR', 'France'))

    def test_random_ship_6(self):
        self.assertEqual(get_country(273219340), ('RU', 'Russia'))

    def test_random_ship_7(self):
        self.assertEqual(get_country(273329390), ('RU', 'Russia'))

    def test_random_ship_8(self):
        self.assertEqual(get_country(249110000), ('MT', 'Malta'))

    def test_coast_station(self):
        # 00MIDXXXX
        self.assertEqual(get_country(3669145), ('US', 'USA'))

    def test_group_of_ships(self):
        # 0MIDXXXXX
        self.assertEqual(get_country(36699999), ('US', 'USA'))

    def test_sar_aircraft(self):
        # 111MIDXXX
        self.assertEqual(get_country(111232506), ('GB', 'United Kingdom'))

    def test_handheld_vhf(self):
        # 8MIDXXXXX
        self.assertEqual(get_country(823500001), ('GB', 'United Kingdom'))

    def test_auxiliary_craft(self):
        # 98MIDXXXX
        self.assertEqual(get_country(982111234), ('DE', 'Germany'))

    def test_aid_to_navigation(self):
        # 99MIDXXXX
        self.assertEqual(get_country(993672001), ('US', 'USA'))

    def test_devices_without_country(self):
        # AIS-SART (970), MOB (972) and EPIRB-AIS (974) do not contain a MID
        for mmsi in (970211000, 972211000, 974211000, 979211000):
            self.assertEqual(get_country(mmsi), ('NA', 'Unknown'))

    def test_special_mmsi_with_unassigned_mid(self):
        for mmsi in (111000211, 800021100, 980002110, 990002110):
            self.assertEqual(get_country(mmsi), ('NA', 'Unknown'))
