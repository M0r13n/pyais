import os
import sys
import unittest

from pyais.constants import SOLASStatus, IceClass
from pyais.messages import (
    MessageType8Dac1Fid29,
    MessageType8Default,
    MessageType8Dac1Fid0,
    MessageType8Dac1Fid11,
    MessageType8Dac1Fid16,
    MessageType8Dac1Fid17,
    MessageType8Dac1Fid19,
    MessageType8Dac1Fid20,
    MessageType8Dac1Fid21NonWmo,
    MessageType8Dac1Fid22,
    MessageType8Dac1Fid24,
    MessageType8Dac1Fid26,
    MessageType8Dac1Fid27,
    MessageType8Dac1Fid31,
    MessageType8Dac200Fid11,
    MessageType8Dac200Fid21,
    MessageType8Dac200Fid22,
    MessageType8Dac200Fid55,
    MessageType8Dac366Fid22,
    MessageType8Dac367Fid33, _USCG_AREA_NOTICE_TYPE_STR,
)
from pyais.util import SixBitNibleEncoder, to_six_bit
from pyais.encode import encode_dict, encode_msg, ais_to_nmea_0183
from pyais import decode

try:
    from tests.utils import _pack, _sixbit, _sub_circle, _sub_rectangle, _sub_sector, _sub_text, _sub_waypoints, _twos
except ImportError:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from tests.utils import _pack, _sixbit, _sub_circle, _sub_rectangle, _sub_sector, _sub_text, _sub_waypoints, _twos


def _pack_targets(targets) -> bytes:
    """Pack (id_type, target_id, lat, lon, course, second, speed) tuples.

    Mirrors IALA IFM 16 Table 44: 120 bits per record, coordinates in
    1/1000 minutes. `target_id` may be an int (MMSI/IMO) or a call sign str.
    """
    bits = ''
    for id_type, target_id, lat, lon, course, second, speed in targets:
        bits += _twos(id_type, 2)
        if isinstance(target_id, str):
            bits += _sixbit(target_id, 7)
        else:
            bits += _twos(target_id, 42)
        bits += '0' * 4  # spare
        bits += _twos(round(lat * 60000), 24)
        bits += _twos(round(lon * 60000), 25)
        bits += _twos(course, 9)
        bits += _twos(second, 6)
        bits += _twos(speed, 8)
    return int(bits, 2).to_bytes(len(bits) // 8, 'big') if bits else b''


def _to_sentences(bits: str):
    """Turn a bit string of any length into AIVDM sentence(s)."""
    padded = bits + '0' * (-len(bits) % 8)
    data = int(padded, 2).to_bytes(len(padded) // 8, 'big')
    payload, fill_bits = SixBitNibleEncoder().encode(data, len(bits))
    sentences = ais_to_nmea_0183(payload, 'AI', 'VDM', 'A', fill_bits)
    return [part.encode() for part in sentences]


def _area_notice_header_type_8(**over) -> str:
    """Pack the fixed 111-bit Area Notice header (IMO289 DAC=1/FID=22)."""
    bits = _twos(8, 6)                                  # Message Type
    bits += _twos(over.get('repeat', 0), 2)             # Repeat Indicator
    bits += _twos(over.get('mmsi', 366999707), 30)      # Source MMSI
    bits += '00'                                        # Spare
    bits += _twos(1, 10)                                # DAC
    bits += _twos(22, 6)                                # FID
    bits += _twos(over.get('linkage', 42), 10)          # Message Linkage ID
    bits += _twos(over.get('notice', 10), 7)            # Notice Description
    bits += _twos(over.get('month', 7), 4)              # Month (UTC)
    bits += _twos(over.get('day', 26), 5)               # Day (UTC)
    bits += _twos(over.get('hour', 14), 5)              # Hour (UTC)
    bits += _twos(over.get('minute', 27), 6)            # Minute (UTC)
    bits += _twos(over.get('duration', 120), 18)        # Duration in minutes
    assert len(bits) == 111
    return bits


# (id_type, target_id, lat, lon, course, second, speed)
_TARGET_A = (0, 211234560, 50.4321, 18.1234, 245, 33, 123)
_TARGET_B = (2, 'DEUTSCH', 54.3233, 10.1394, 90, 12, 8)
_TARGET_C = (1, 9074729, -33.85, -151.2, 359, 59, 254)


class MessageType8Tests(unittest.TestCase):

    def test_dac_1_fid_0_encode(self):
        encoded = encode_msg(MessageType8Dac1Fid0.create(
            mmsi=1010101010,
            text_sequence=1337,
            text="Foo Bar TEXT!!",
        ))
        self.assertEqual(
            encoded[0],
            "!AIVDO,1,1,,A,8?3Cc4P0@5>ASkp0PD`51F58H@,4*21"
        )

    def test_dac_1_fid_0_decode(self):
        decoded = decode(b"!AIVDO,1,1,,A,8?3Cc4P0@5>ASkp0PD`51F58H@,4*21")
        assert isinstance(decoded, MessageType8Dac1Fid0)
        self.assertEqual(decoded.mmsi, 1010101010)
        self.assertEqual(decoded.text, "FOO BAR TEXT!!")

    def test_dac_1_fid_11_encode(self):
        encoded = encode_dict({
            "accuracy": True,
            "airtemp": 102.4,
            "cdepth2": 31,
            "cdepth3": 31,
            "cdir": 360,
            "cdir2": 360,
            "cdir3": 360,
            "cspeed": 25.5,
            "cspeed2": 25.5,
            "cspeed3": 25.5,
            "dac": 1,
            "day": 19,
            "dewpoint": 50.1,
            "fid": 11,
            "hour": 14,
            "humidity": 101,
            "ice": 3,
            "lat": 59.66375,
            "leveltrend": 3,
            "lon": 18.931983,
            "minute": 12,
            "mmsi": 2655619,
            "msg_type": 8,
            "preciptype": 7,
            "pressure": 1310,
            "pressuretend": 3,
            "repeat": 1,
            "salinity": 51.0,
            "seastate": 13,
            "swelldir": 360,
            "swellheight": 25.5,
            "swellperiod": 63,
            "visgreater": True,
            "visibility": 1.1,
            "waterlevel": 30.01,
            "watertemp": 50.1,
            "wavedir": 360,
            "waveheight": 25.5,
            "waveperiod": 63,
            "wdir": 360,
            "wgust": 127,
            "wgustdir": 360,
            "wspeed": 127,
        })
        self.assertEqual(
            encoded[0],
            "!AIVDO,1,1,,A,8@2R5Ph0BkJOd@RbUto6Owu`e6F<eNws2tQwu`wsAwwe7wwvlOwu`nFOwd,2*49"
        )

    def test_dac_1_fid_11_decode(self):
        decoded = decode(b"!AIVDO,1,1,,A,8@2R5Ph0BkJOd@RbUto6Owu`e6F<eNws2tQwu`wsAwwe7wwvlOwu`nFOwd,2*49")
        assert isinstance(decoded, MessageType8Dac1Fid11)
        self.assertEqual(decoded.airtemp, 102.4)
        self.assertEqual(decoded.cdepth2, 31)
        self.assertEqual(decoded.cdepth3, 31)
        self.assertEqual(decoded.cdir, 360)
        self.assertEqual(decoded.cdir2, 360)
        self.assertEqual(decoded.cdir3, 360)
        self.assertEqual(decoded.cspeed, 25.5)
        self.assertEqual(decoded.cspeed2, 25.5)
        self.assertEqual(decoded.cspeed3, 25.5)
        self.assertEqual(decoded.dac, 1)
        self.assertEqual(decoded.day, 19)
        self.assertEqual(decoded.dewpoint, 50.1)
        self.assertEqual(decoded.fid, 11)
        self.assertEqual(decoded.hour, 14)
        self.assertEqual(decoded.humidity, 101)
        self.assertEqual(decoded.ice, 3)
        self.assertEqual(decoded.lat, 59.66375)
        self.assertEqual(decoded.leveltrend, 3)
        self.assertEqual(decoded.lon, 18.931983)
        self.assertEqual(decoded.minute, 12)
        self.assertEqual(decoded.mmsi, 2655619)
        self.assertEqual(decoded.msg_type, 8)
        self.assertEqual(decoded.preciptype, 7)
        self.assertEqual(decoded.pressure, 1310)
        self.assertEqual(decoded.pressuretend, 3)
        self.assertEqual(decoded.repeat, 1)
        self.assertEqual(decoded.salinity, 51.0)
        self.assertEqual(decoded.seastate, 13)
        self.assertEqual(decoded.swelldir, 360)
        self.assertEqual(decoded.swellheight, 25.5)
        self.assertEqual(decoded.swellperiod, 63)
        self.assertEqual(decoded.visibility, 1.1)
        self.assertEqual(decoded.waterlevel, 30.00)
        self.assertEqual(decoded.watertemp, 50.1)
        self.assertEqual(decoded.wavedir, 360)
        self.assertEqual(decoded.waveheight, 25.5)
        self.assertEqual(decoded.waveperiod, 63)
        self.assertEqual(decoded.wdir, 360)
        self.assertEqual(decoded.wgust, 127)
        self.assertEqual(decoded.wgustdir, 360)
        self.assertEqual(decoded.wspeed, 127)

    # ---------------------------------------------------------------
    # DAC=1, FID=16 -- IALA VTS targets (1 to 7 records of 120 bits)
    # ---------------------------------------------------------------

    def test_dac_1_fid_16_single_target(self):
        data = _pack_targets([_TARGET_A])
        encoded = encode_msg(MessageType8Dac1Fid16.create(mmsi=11223344, target_data=data))
        decoded = decode(encoded[0].encode())
        assert isinstance(decoded, MessageType8Dac1Fid16)
        self.assertEqual(decoded.mmsi, 11223344)
        self.assertEqual(decoded.dac, 1)
        self.assertEqual(decoded.fid, 16)
        self.assertEqual(len(decoded.targets), 1)
        self.assertEqual(decoded.targets[0], {
            'id_type': 0, 'target_id': 211234560, 'lat': 50.4321,
            'lon': 18.1234, 'course': 245, 'second': 33, 'speed': 123,
        })

    def test_dac_1_fid_16_seven_targets(self):
        targets = [_TARGET_A, _TARGET_B, _TARGET_C] + [_TARGET_A] * 4
        data = _pack_targets(targets)
        self.assertEqual(len(data), 7 * 15)
        encoded = encode_msg(MessageType8Dac1Fid16.create(mmsi=11223344, target_data=data))
        decoded = decode(*[part.encode() for part in encoded])
        assert isinstance(decoded, MessageType8Dac1Fid16)
        self.assertEqual(len(decoded.targets), 7)
        self.assertEqual(decoded.targets[0]['target_id'], 211234560)
        self.assertEqual(decoded.targets[1]['target_id'], 'DEUTSCH')
        self.assertEqual(decoded.targets[1]['id_type'], 2)
        self.assertEqual(decoded.targets[2]['lat'], -33.85)
        self.assertEqual(decoded.targets[2]['lon'], -151.2)

    def test_dac_1_fid_16_all_target_counts_round_trip(self):
        """1 through 7 targets must all survive an encode/decode round trip."""
        for count in range(1, 8):
            pool = [_TARGET_A, _TARGET_B, _TARGET_C] + [_TARGET_A] * 4
            data = _pack_targets(pool[:count])
            encoded = encode_msg(MessageType8Dac1Fid16.create(mmsi=11223344, target_data=data))
            decoded = decode(*[part.encode() for part in encoded])
            assert isinstance(decoded, MessageType8Dac1Fid16)
            self.assertEqual(len(decoded.targets), count, f"count={count}")

    def test_dac_1_fid_16_caps_at_seven_targets(self):
        """An over-long region must not yield more than seven targets."""
        data = _pack_targets([_TARGET_A] * 9)
        decoded_targets = MessageType8Dac1Fid16.create(
            mmsi=11223344, target_data=data
        ).targets
        self.assertEqual(len(decoded_targets), 7)

    def test_dac_1_fid_16_empty_and_partial_region(self):
        """No data, or a partial record, must not raise."""
        self.assertEqual(MessageType8Dac1Fid16.create(mmsi=1, target_data=b'').targets, [])
        partial = _pack_targets([_TARGET_A])[:10]
        self.assertEqual(MessageType8Dac1Fid16.create(mmsi=1, target_data=partial).targets, [])

    def test_dac_1_fid_16_not_available_sentinels(self):
        """Spec defaults: course 360, second 60, speed 255 survive decoding."""
        data = _pack_targets([(3, 0, 50.0, 18.0, 360, 60, 255)])
        target = MessageType8Dac1Fid16.create(mmsi=1, target_data=data).targets[0]
        self.assertEqual(target['course'], 360)
        self.assertEqual(target['second'], 60)
        self.assertEqual(target['speed'], 255)
        self.assertEqual(target['id_type'], 3)

    def test_dac_1_fid_17_encode(self):
        encoded = encode_msg(MessageType8Dac1Fid17.create(
            mmsi=11223344,
            target_data=b'\x00\xb4\x7f\xff\xfbG\xf8^\xc2\xd0L\x00\x05\x10\x0b\x8b\x01\x82\x12\xf4Z \x06W\xd8\xf5\x85\xec\x16\x88\x01\x95\xf6=a',
        ))
        self.assertEqual(
            encoded[0],
            "!AIVDO,1,1,,A,80:e1<00D@2lOwwsAwQNhe1<00D@2pd1PQ;lFR06EuSmQNhFR06EuSmQ,0*52"
        )

    def test_dac_1_fid_17_decode(self):
        decoded = decode(b"!AIVDO,1,1,,A,80:e1<00D@2lOwwsAwQNhe1<00D@2pd1PQ;lFR06EuSmQNhFR06EuSmQ,0*52")
        assert isinstance(decoded, MessageType8Dac1Fid17)
        self.assertEqual(len(decoded.targets), 2)
        self.assertEqual(decoded.targets[0], {'id': '@-G??>4', 'lat': -8.33383, 'lon': -104.20907, 'course': 20, 'speed': 11})
        self.assertEqual(decoded.targets[1], {'id': 'K@XHR=E', 'lat': 34.97958, 'lon': -85.28622, 'speed': 136, 'course': 432})

    # ---------------------------------------------------------------
    # DAC=1, FID=19 -- Marine Traffic Signal (IMO289), fixed 360 bits
    # ---------------------------------------------------------------

    def test_dac_1_fid_19_encode(self):
        encoded = encode_dict({
            "msg_type": 8,
            "repeat": 0,
            "mmsi": 2655619,
            "dac": 1,
            "fid": 19,
            "linkage": 337,
            "station": "KIEL HOLTENAU",
            "lon": 9.9576,
            "lat": 54.3661,
            "status": 1,
            "signal": 3,
            "hour": 14,
            "minute": 27,
            "nextsignal": 4,
        })
        self.assertEqual(len(encoded), 1)
        self.assertEqual(
            encoded[0],
            "!AIVDO,1,1,,A,802R5Ph0DmA;95<P8?<D5>1E000000018s`6><78o=T00000000000000000,0*65"
        )

    def test_dac_1_fid_19_decode(self):
        decoded = decode(b"!AIVDM,1,1,,A,802R5Ph0DmA;95<P8?<D5>1E000000018s`6><78o=T00000000000000000,0*67")
        assert isinstance(decoded, MessageType8Dac1Fid19)
        self.assertEqual(decoded.msg_type, 8)
        self.assertEqual(decoded.repeat, 0)
        self.assertEqual(decoded.mmsi, 2655619)
        self.assertEqual(decoded.dac, 1)
        self.assertEqual(decoded.fid, 19)
        self.assertEqual(decoded.linkage, 337)
        self.assertEqual(decoded.station, "KIEL HOLTENAU")
        self.assertEqual(decoded.lon, 9.9576)
        self.assertEqual(decoded.lat, 54.3661)
        self.assertEqual(decoded.status, 1)
        self.assertEqual(decoded.signal, 3)
        self.assertEqual(decoded.hour, 14)
        self.assertEqual(decoded.minute, 27)
        self.assertEqual(decoded.nextsignal, 4)

    def test_dac_1_fid_19_bit_layout_matches_spec(self):
        """Hand-pack the 360 bits per the IALA table and decode them.

        This is deliberately not a round trip: it pins the field offsets and
        widths against the specification independently of pyais' encoder.
        """
        bits = ''
        bits += _twos(8, 6)                                    # Message ID
        bits += _twos(0, 2)                                    # Repeat Indicator
        bits += _twos(2655619, 30)                             # Source ID
        bits += _twos(0, 2)                                    # Spare
        bits += _twos(1, 10)                                   # DAC
        bits += _twos(19, 6)                                   # FI
        bits += _twos(337, 10)                                 # Message Linkage ID
        station = "KIEL HOLTENAU".ljust(20, '@')
        bits += ''.join(to_six_bit(c) for c in station)        # Name of Signal Station
        bits += _twos(round(9.9576 * 60000), 25)               # Longitude
        bits += _twos(round(54.3661 * 60000), 24)              # Latitude
        bits += _twos(1, 2)                                    # Status of Signal
        bits += _twos(3, 5)                                    # Signal in Service
        bits += _twos(14, 5)                                   # UTC Hour
        bits += _twos(27, 6)                                   # UTC Minute
        bits += _twos(4, 5)                                    # Expected Next Signal
        bits += _twos(0, 102)                                  # Spare
        self.assertEqual(len(bits), 360)

        data = int(bits, 2).to_bytes(len(bits) // 8, 'big')
        payload, fill_bits = SixBitNibleEncoder().encode(data, len(bits))
        sentences = ais_to_nmea_0183(payload, 'AI', 'VDM', 'A', fill_bits)
        decoded = decode(*[part.encode() for part in sentences])

        assert isinstance(decoded, MessageType8Dac1Fid19)
        self.assertEqual(decoded.linkage, 337)
        self.assertEqual(decoded.station, "KIEL HOLTENAU")
        self.assertEqual(decoded.lon, 9.9576)
        self.assertEqual(decoded.lat, 54.3661)
        self.assertEqual(decoded.status, 1)
        self.assertEqual(decoded.signal, 3)
        self.assertEqual(decoded.hour, 14)
        self.assertEqual(decoded.minute, 27)
        self.assertEqual(decoded.nextsignal, 4)

    def test_dac_1_fid_19_southern_western_hemisphere(self):
        """Negative coordinates use 2's complement across 25/24 bit fields."""
        encoded = encode_dict({
            "msg_type": 8, "mmsi": 2655619, "dac": 1, "fid": 19,
            "lon": -70.6483, "lat": -33.4569, "status": 2, "signal": 13,
        })
        decoded = decode(*[part.encode() for part in encoded])
        assert isinstance(decoded, MessageType8Dac1Fid19)
        self.assertEqual(decoded.lon, -70.6483)
        self.assertEqual(decoded.lat, -33.4569)
        self.assertEqual(decoded.status, 2)
        self.assertEqual(decoded.signal, 13)

    def test_dac_1_fid_19_not_available_defaults(self):
        """Spec defaults: linkage 0, hour 24, minute 60, status/signal 0."""
        encoded = encode_dict({"msg_type": 8, "mmsi": 2655619, "dac": 1, "fid": 19})
        decoded = decode(*[part.encode() for part in encoded])
        assert isinstance(decoded, MessageType8Dac1Fid19)
        self.assertEqual(decoded.linkage, 0)
        self.assertEqual(decoded.hour, 24)
        self.assertEqual(decoded.minute, 60)
        self.assertEqual(decoded.status, 0)
        self.assertEqual(decoded.signal, 0)
        self.assertEqual(decoded.nextsignal, 0)
        self.assertEqual(decoded.station, "")

    def test_dac_1_fid_19_station_name_truncated_to_20_chars(self):
        """The station name field holds at most 20 six-bit characters."""
        encoded = encode_dict({
            "msg_type": 8, "mmsi": 2655619, "dac": 1, "fid": 19,
            "station": "A" * 30,
        })
        decoded = decode(*[part.encode() for part in encoded])
        assert isinstance(decoded, MessageType8Dac1Fid19)
        self.assertEqual(decoded.station, "A" * 20)

    # ---------------------------------------------------------------
    # DAC=1, FID=20 -- Berthing data (IMO289), fixed 328 bits
    # ---------------------------------------------------------------

    def test_dac_1_fid_20_encode(self):
        encoded = encode_dict({
            "msg_type": 8,
            "repeat": 0,
            "mmsi": 2655619,
            "dac": 1,
            "fid": 20,
            "linkage": 42,
            "berth_length": 300,
            "berth_depth": 12.5,
            "position": 1,
            "month": 7,
            "day": 26,
            "hour": 14,
            "minute": 27,
            "availability": True,
            "agent": 1,
            "fuel": 2,
            "water": 1,
            "tugs": 1,
            "hazardouswaste": 3,
            "berth_name": "KIEL OSTUFERHAFEN",
            "berth_lon": 10.1394,
            "berth_lat": 54.3233,
        })
        self.assertEqual(len(encoded), 1)
        self.assertEqual(
            encoded[0],
            "!AIVDO,1,1,,A,802R5Ph0E0bUSrGlqfh20008H01I8aT1rJR`hbA08hah0009B6hig0H,2*09"
        )

    def test_dac_1_fid_20_decode(self):
        decoded = decode(b"!AIVDM,1,1,,A,802R5Ph0E0bUSrGlqfh20008H01I8aT1rJR`hbA08hah0009B6hig0H,2*0B")
        assert isinstance(decoded, MessageType8Dac1Fid20)
        self.assertEqual(decoded.msg_type, 8)
        self.assertEqual(decoded.repeat, 0)
        self.assertEqual(decoded.mmsi, 2655619)
        self.assertEqual(decoded.dac, 1)
        self.assertEqual(decoded.fid, 20)
        self.assertEqual(decoded.linkage, 42)
        self.assertEqual(decoded.berth_length, 300)
        self.assertEqual(decoded.berth_depth, 12.5)
        self.assertEqual(decoded.position, 1)
        self.assertEqual(decoded.month, 7)
        self.assertEqual(decoded.day, 26)
        self.assertEqual(decoded.hour, 14)
        self.assertEqual(decoded.minute, 27)
        self.assertTrue(decoded.availability)
        self.assertEqual(decoded.agent, 1)
        self.assertEqual(decoded.fuel, 2)
        self.assertEqual(decoded.water, 1)
        self.assertEqual(decoded.tugs, 1)
        self.assertEqual(decoded.hazardouswaste, 3)
        self.assertEqual(decoded.berth_name, "KIEL OSTUFERHAFEN")
        self.assertEqual(decoded.berth_lon, 10.1394)
        self.assertEqual(decoded.berth_lat, 54.3233)

    def test_dac_1_fid_20_bit_layout_matches_spec(self):
        """Hand-pack the 328 bits per the IMO289 table and decode them.

        The application block is identical to the addressed Message 6 variant
        (bits 88-359 there); here it sits behind the 56 bit Message 8 header.
        This is deliberately not a round trip: it pins the field offsets and
        widths against the specification independently of pyais' encoder.
        """
        bits = ''
        bits += _twos(8, 6)                                    # Message ID
        bits += _twos(0, 2)                                    # Repeat Indicator
        bits += _twos(2655619, 30)                             # Source ID
        bits += _twos(0, 2)                                    # Spare
        bits += _twos(1, 10)                                   # DAC
        bits += _twos(20, 6)                                   # FI
        bits += _twos(42, 10)                                  # Message Linkage ID
        bits += _twos(300, 9)                                  # Berth length
        bits += _twos(125, 8)                                  # Berth water depth (0.1m)
        bits += _twos(1, 3)                                    # Mooring position
        bits += _twos(7, 4)                                    # UTC Month
        bits += _twos(26, 5)                                   # UTC Day
        bits += _twos(14, 5)                                   # UTC Hour
        bits += _twos(27, 6)                                   # UTC Minute
        bits += _twos(1, 1)                                    # Services availability
        services = [
            1,  # agent
            2,  # fuel
            0,  # chandler
            0,  # stevedore
            0,  # electrical
            1,  # water
            0,  # customs
            0,  # cartage
            0,  # crane
            0,  # lift
            0,  # medical
            0,  # navrepair
            0,  # provisions
            0,  # shiprepair
            0,  # surveyor
            0,  # steam
            1,  # tugs
            0,  # solidwaste
            0,  # liquidwaste
            3,  # hazardouswaste
            0,  # ballast
            0,  # additional
            0,  # regional1
            0,  # regional2
            0,  # future1
            0,  # future2
        ]
        self.assertEqual(len(services), 26)
        for service in services:
            bits += _twos(service, 2)
        name = "KIEL OSTUFERHAFEN".ljust(20, '@')
        bits += ''.join(to_six_bit(c) for c in name)           # Name of berth
        bits += _twos(round(10.1394 * 60000), 25)              # Longitude
        bits += _twos(round(54.3233 * 60000), 24)              # Latitude
        self.assertEqual(len(bits), 328)

        data = int(bits, 2).to_bytes(len(bits) // 8, 'big')
        payload, fill_bits = SixBitNibleEncoder().encode(data, len(bits))
        sentences = ais_to_nmea_0183(payload, 'AI', 'VDM', 'A', fill_bits)
        decoded = decode(*[part.encode() for part in sentences])

        assert isinstance(decoded, MessageType8Dac1Fid20)
        self.assertEqual(decoded.linkage, 42)
        self.assertEqual(decoded.berth_length, 300)
        self.assertEqual(decoded.berth_depth, 12.5)
        self.assertEqual(decoded.position, 1)
        self.assertEqual(decoded.month, 7)
        self.assertEqual(decoded.day, 26)
        self.assertEqual(decoded.hour, 14)
        self.assertEqual(decoded.minute, 27)
        self.assertTrue(decoded.availability)
        self.assertEqual(decoded.agent, 1)
        self.assertEqual(decoded.fuel, 2)
        self.assertEqual(decoded.water, 1)
        self.assertEqual(decoded.tugs, 1)
        self.assertEqual(decoded.hazardouswaste, 3)
        self.assertEqual(decoded.berth_name, "KIEL OSTUFERHAFEN")
        self.assertEqual(decoded.berth_lon, 10.1394)
        self.assertEqual(decoded.berth_lat, 54.3233)

    def test_dac_1_fid_20_southern_western_hemisphere(self):
        """Negative coordinates use 2's complement across 25/24 bit fields."""
        encoded = encode_dict({
            "msg_type": 8, "mmsi": 2655619, "dac": 1, "fid": 20,
            "berth_lon": -70.6483, "berth_lat": -33.4569, "position": 5,
        })
        decoded = decode(*[part.encode() for part in encoded])
        assert isinstance(decoded, MessageType8Dac1Fid20)
        self.assertEqual(decoded.berth_lon, -70.6483)
        self.assertEqual(decoded.berth_lat, -33.4569)
        self.assertEqual(decoded.position, 5)

    def test_dac_1_fid_20_not_available_defaults(self):
        """Spec defaults: hour 24, minute 60, everything else zero/empty."""
        encoded = encode_dict({"msg_type": 8, "mmsi": 2655619, "dac": 1, "fid": 20})
        decoded = decode(*[part.encode() for part in encoded])
        assert isinstance(decoded, MessageType8Dac1Fid20)
        self.assertEqual(decoded.linkage, 0)
        self.assertEqual(decoded.berth_length, 0)
        self.assertEqual(decoded.berth_depth, 0)
        self.assertEqual(decoded.position, 0)
        self.assertEqual(decoded.month, 0)
        self.assertEqual(decoded.day, 0)
        self.assertEqual(decoded.hour, 24)
        self.assertEqual(decoded.minute, 60)
        self.assertFalse(decoded.availability)
        self.assertEqual(decoded.berth_name, "")
        self.assertEqual(decoded.berth_lon, 0)
        self.assertEqual(decoded.berth_lat, 0)

    def test_dac_1_fid_20_all_service_fields_round_trip(self):
        """All 26 two-bit service fields are addressable and independent."""
        names = [
            'agent', 'fuel', 'chandler', 'stevedore', 'electrical', 'water',
            'customs', 'cartage', 'crane', 'lift', 'medical', 'navrepair',
            'provisions', 'shiprepair', 'surveyor', 'steam', 'tugs',
            'solidwaste', 'liquidwaste', 'hazardouswaste', 'ballast',
            'additional', 'regional1', 'regional2', 'future1', 'future2',
        ]
        # cycle through the four service status codes: 0, 1, 2, 3, 0, ...
        values = {name: i % 4 for i, name in enumerate(names)}
        message = {"msg_type": 8, "mmsi": 2655619, "dac": 1, "fid": 20, "availability": True}
        message.update(values)

        encoded = encode_dict(message)
        decoded = decode(*[part.encode() for part in encoded])
        assert isinstance(decoded, MessageType8Dac1Fid20)
        self.assertTrue(decoded.availability)
        for name, value in values.items():
            self.assertEqual(getattr(decoded, name), value, name)

    def test_dac_1_fid_20_berth_name_truncated_to_20_chars(self):
        """The berth name field holds at most 20 six-bit characters."""
        encoded = encode_dict({
            "msg_type": 8, "mmsi": 2655619, "dac": 1, "fid": 20,
            "berth_name": "B" * 30,
        })
        decoded = decode(*[part.encode() for part in encoded])
        assert isinstance(decoded, MessageType8Dac1Fid20)
        self.assertEqual(decoded.berth_name, "B" * 20)

    def test_dac_1_fid_20_extremes(self):
        """Sentinel/maximum values for the length and depth fields."""
        encoded = encode_dict({
            "msg_type": 8, "mmsi": 2655619, "dac": 1, "fid": 20,
            "berth_length": 511, "berth_depth": 25.5,
        })
        decoded = decode(*[part.encode() for part in encoded])
        assert isinstance(decoded, MessageType8Dac1Fid20)
        self.assertEqual(decoded.berth_length, 511)
        self.assertEqual(decoded.berth_depth, 25.5)

    # ---------------------------------------------------------------
    # DAC=1, FID=21 -- Weather observation report from ship (IMO289)
    # ---------------------------------------------------------------

    def test_dac_1_fid_21_encode(self):
        encoded = encode_dict({
            "msg_type": 8,
            "repeat": 0,
            "mmsi": 2655619,
            "dac": 1,
            "fid": 21,
            "location": "KIEL LIGHTSHIP",
            "lon": 10.1394,
            "lat": 54.3233,
            "day": 26,
            "hour": 14,
            "minute": 27,
            "weather": 2,
            "vislimit": True,
            "visibility": 8.4,
            "humidity": 78,
            "wspeed": 22,
            "wdir": 270,
            "pressure": 1013,
            "pressuretend": 5,
            "airtemp": 18.3,
            "watertemp": 16.7,
            "waveperiod": 7,
            "waveheight": 1.4,
            "wavedir": 280,
            "swellheight": 0.8,
            "swelldir": 300,
            "swellperiod": 9,
        })
        self.assertEqual(len(encoded), 1)
        self.assertEqual(
            encoded[0],
            "!AIVDO,1,1,,A,802R5Ph0EAI8aT1Q8q2RI1:00000009B6hig0KCVjm9iJ7=IAKU>>7AP8UQ8,0*6C"
        )

    def test_dac_1_fid_21_decode(self):
        decoded = decode(b"!AIVDO,1,1,,A,802R5Ph0EAI8aT1Q8q2RI1:00000009B6hig0KCVjm9iJ7=IAKU>>7AP8UQ8,0*6C")
        assert isinstance(decoded, MessageType8Dac1Fid21NonWmo)
        self.assertEqual(decoded.msg_type, 8)
        self.assertEqual(decoded.mmsi, 2655619)
        self.assertEqual(decoded.dac, 1)
        self.assertEqual(decoded.fid, 21)
        self.assertFalse(decoded.wmo)
        self.assertEqual(decoded.location, "KIEL LIGHTSHIP")
        self.assertEqual(decoded.lon, 10.1394)
        self.assertEqual(decoded.lat, 54.3233)
        self.assertEqual(decoded.day, 26)
        self.assertEqual(decoded.hour, 14)
        self.assertEqual(decoded.minute, 27)
        self.assertEqual(decoded.weather, 2)
        self.assertTrue(decoded.vislimit)
        self.assertEqual(decoded.visibility, 8.4)
        self.assertEqual(decoded.humidity, 78)
        self.assertEqual(decoded.wspeed, 22)
        self.assertEqual(decoded.wdir, 270)
        self.assertEqual(decoded.pressure, 1013)
        self.assertEqual(decoded.pressuretend, 5)
        self.assertEqual(decoded.airtemp, 18.3)
        self.assertEqual(decoded.watertemp, 16.7)
        self.assertEqual(decoded.waveperiod, 7)
        self.assertEqual(decoded.waveheight, 1.4)
        self.assertEqual(decoded.wavedir, 280)
        self.assertEqual(decoded.swellheight, 0.8)
        self.assertEqual(decoded.swelldir, 300)
        self.assertEqual(decoded.swellperiod, 9)

    def test_dac_1_fid_21_bit_layout_matches_spec(self):
        """Hand-pack the 360 bits per the IMO289 non-WMO table and decode them.

        This is deliberately not a round trip: it pins the field offsets and
        widths against the specification independently of pyais' encoder.
        """
        bits = ''
        bits += _twos(8, 6)                                    # Message ID
        bits += _twos(0, 2)                                    # Repeat Indicator
        bits += _twos(2655619, 30)                             # Source ID
        bits += _twos(0, 2)                                    # Spare
        bits += _twos(1, 10)                                   # DAC
        bits += _twos(21, 6)                                   # FI
        bits += _twos(0, 1)                                    # Variant (WMO bit)
        location = "KIEL LIGHTSHIP".ljust(20, '@')
        bits += ''.join(to_six_bit(c) for c in location)       # Location
        bits += _twos(round(10.1394 * 60000), 25)              # Longitude
        bits += _twos(round(54.3233 * 60000), 24)              # Latitude
        bits += _twos(26, 5)                                   # UTC Day
        bits += _twos(14, 5)                                   # UTC Hour
        bits += _twos(27, 6)                                   # UTC Minute
        bits += _twos(2, 4)                                    # Present Weather
        bits += _twos(1, 1)                                    # Visibility Limit
        bits += _twos(84, 7)                                   # Horiz. Visibility (0.1nm)
        bits += _twos(78, 7)                                   # Relative Humidity
        bits += _twos(22, 7)                                   # Average Wind Speed
        bits += _twos(270, 9)                                  # Wind Direction
        bits += _twos(1013 - 799, 9)                           # Air Pressure
        bits += _twos(5, 4)                                    # Pressure Tendency
        bits += _twos(183, 11)                                 # Air Temperature (0.1C)
        bits += _twos(round((16.7) / 0.1), 10)                 # Water Temperature
        bits += _twos(7, 6)                                    # Wave period
        bits += _twos(14, 8)                                   # Wave height (0.1m)
        bits += _twos(280, 9)                                  # Wave direction
        bits += _twos(8, 8)                                    # Swell height (0.1m)
        bits += _twos(300, 9)                                  # Swell direction
        bits += _twos(9, 6)                                    # Swell period
        bits += _twos(0, 3)                                    # Spare
        self.assertEqual(len(bits), 360)

        data = int(bits, 2).to_bytes(len(bits) // 8, 'big')
        payload, fill_bits = SixBitNibleEncoder().encode(data, len(bits))
        sentences = ais_to_nmea_0183(payload, 'AI', 'VDM', 'A', fill_bits)
        decoded = decode(*[part.encode() for part in sentences])

        assert isinstance(decoded, MessageType8Dac1Fid21NonWmo)
        self.assertEqual(decoded.location, "KIEL LIGHTSHIP")
        self.assertEqual(decoded.lon, 10.1394)
        self.assertEqual(decoded.lat, 54.3233)
        self.assertEqual(decoded.weather, 2)
        self.assertTrue(decoded.vislimit)
        self.assertEqual(decoded.visibility, 8.4)
        self.assertEqual(decoded.humidity, 78)
        self.assertEqual(decoded.wspeed, 22)
        self.assertEqual(decoded.wdir, 270)
        self.assertEqual(decoded.pressure, 1013)
        self.assertEqual(decoded.pressuretend, 5)
        self.assertEqual(decoded.airtemp, 18.3)
        self.assertEqual(decoded.watertemp, 16.7)
        self.assertEqual(decoded.waveheight, 1.4)
        self.assertEqual(decoded.swellheight, 0.8)
        self.assertEqual(decoded.swellperiod, 9)

    def test_dac_1_fid_21_wmo_variant_falls_back_to_default(self):
        """Bit 56 set selects the WMO BUFR layout, which is not decoded.

        Rather than mis-reading it against the non-WMO field offsets, the
        payload must come back as MessageType8Default with raw `data`.
        """
        bits = ''
        bits += _twos(8, 6)
        bits += _twos(0, 2)
        bits += _twos(2655619, 30)
        bits += _twos(0, 2)
        bits += _twos(1, 10)
        bits += _twos(21, 6)
        bits += _twos(1, 1)                                    # Variant (WMO bit) set
        bits += _twos(0, 303)                                  # WMO body, not decoded
        self.assertEqual(len(bits), 360)

        data = int(bits, 2).to_bytes(len(bits) // 8, 'big')
        payload, fill_bits = SixBitNibleEncoder().encode(data, len(bits))
        sentences = ais_to_nmea_0183(payload, 'AI', 'VDM', 'A', fill_bits)
        decoded = decode(*[part.encode() for part in sentences])

        self.assertNotIsInstance(decoded, MessageType8Dac1Fid21NonWmo)
        assert isinstance(decoded, MessageType8Default)
        self.assertEqual(decoded.dac, 1)
        self.assertEqual(decoded.fid, 21)
        self.assertTrue(decoded.data)

    def test_dac_1_fid_21_negative_temperatures(self):
        """Test with negative temperatures"""
        encoded = encode_dict({
            "msg_type": 8, "mmsi": 2655619, "dac": 1, "fid": 21,
            "airtemp": -12.4, "watertemp": -3.5,
            "lon": -70.6483, "lat": -33.4569,
        })
        decoded = decode(*[part.encode() for part in encoded])
        assert isinstance(decoded, MessageType8Dac1Fid21NonWmo)
        self.assertEqual(decoded.airtemp, -12.4)
        self.assertEqual(decoded.watertemp, -3.5)
        self.assertEqual(decoded.lon, -70.6483)
        self.assertEqual(decoded.lat, -33.4569)

    def test_dac_1_fid_21_pressure_range_round_trips(self):
        """The documented 800-1200 hPa range fits the 9 bit field."""
        for hpa in (800, 900, 1013, 1200):
            encoded = encode_dict({
                "msg_type": 8, "mmsi": 2655619, "dac": 1, "fid": 21,
                "pressure": hpa,
            })
            decoded = decode(*[part.encode() for part in encoded])
            assert isinstance(decoded, MessageType8Dac1Fid21NonWmo)
            self.assertEqual(decoded.pressure, hpa)

    def test_dac_1_fid_21_not_available_defaults(self):
        """Spec defaults: hour 24, minute 60, weather 8, humidity/wspeed 127."""
        encoded = encode_dict({"msg_type": 8, "mmsi": 2655619, "dac": 1, "fid": 21})
        decoded = decode(*[part.encode() for part in encoded])
        assert isinstance(decoded, MessageType8Dac1Fid21NonWmo)
        self.assertFalse(decoded.wmo)
        self.assertEqual(decoded.location, "")
        self.assertEqual(decoded.day, 0)
        self.assertEqual(decoded.hour, 24)
        self.assertEqual(decoded.minute, 60)
        self.assertEqual(decoded.weather, 8)
        self.assertFalse(decoded.vislimit)
        self.assertEqual(decoded.humidity, 127)
        self.assertEqual(decoded.wspeed, 127)
        self.assertEqual(decoded.wdir, 360)
        self.assertEqual(decoded.pressuretend, 15)
        self.assertEqual(decoded.waveperiod, 63)
        self.assertEqual(decoded.wavedir, 360)
        self.assertEqual(decoded.swelldir, 360)
        self.assertEqual(decoded.swellperiod, 63)

    def test_dac_1_fid_21_location_truncated_to_20_chars(self):
        """The location field holds at most 20 six-bit characters."""
        encoded = encode_dict({
            "msg_type": 8, "mmsi": 2655619, "dac": 1, "fid": 21,
            "location": "C" * 30,
        })
        decoded = decode(*[part.encode() for part in encoded])
        assert isinstance(decoded, MessageType8Dac1Fid21NonWmo)
        self.assertEqual(decoded.location, "C" * 20)

    def test_dac_1_fid_31_encode(self):
        encoded = encode_dict({
            "accuracy": True,
            "airtemp": -102.4,
            "cdepth2": 31,
            "cdepth3": 31,
            "cdir": 360,
            "cdir2": 360,
            "cdir3": 360,
            "cspeed": 25.5,
            "cspeed2": 25.5,
            "cspeed3": 25.5,
            "dac": 1,
            "day": 19,
            "dewpoint": 50.1,
            "fid": 31,
            "hour": 14,
            "humidity": 101,
            "ice": 3,
            "lat": 59.66375,
            "leveltrend": 3,
            "lon": 18.931983,
            "minute": 12,
            "mmsi": 2655619,
            "msg_type": 8,
            "preciptype": 7,
            "pressure": 1310,
            "pressuretend": 3,
            "repeat": 1,
            "salinity": 51.0,
            "seastate": 13,
            "swelldir": 360,
            "swellheight": 25.5,
            "swellperiod": 63,
            "visgreater": True,
            "visibility": 1.1,
            "waterlevel": 30.01,
            "watertemp": 50.1,
            "wavedir": 360,
            "waveheight": 25.5,
            "waveperiod": 63,
            "wdir": 360,
            "wgust": 127,
            "wgustdir": 360,
            "wspeed": 127,
        })

        self.assertEqual(
            encoded[0],
            "!AIVDO,1,1,,A,8@2R5Ph0GhRbUqe?n>KS?wvlFR06EuOwiOl?wnSwe7wvlOwwsAwwnSGmwvh,4*10"
        )

    def test_dac_1_fid_31_decode(self):
        decoded = decode(b"!AIVDM,1,1,0,A,8@2R5Ph0GhRbUqe?n>KS?wvlFR06EuOwiOl?wnSwe7wvlOwwsAwwnSGmwvwt,0*4E")
        assert isinstance(decoded, MessageType8Dac1Fid31)
        self.assertEqual(decoded.accuracy, True)
        self.assertEqual(decoded.airtemp, -102.4)
        self.assertEqual(decoded.cdepth2, 31)
        self.assertEqual(decoded.cdepth3, 31)
        self.assertEqual(decoded.cdir, 360)
        self.assertEqual(decoded.cdir2, 360)
        self.assertEqual(decoded.cdir3, 360)
        self.assertEqual(decoded.cspeed, 25.5)
        self.assertEqual(decoded.cspeed2, 25.5)
        self.assertEqual(decoded.cspeed3, 25.5)
        self.assertEqual(decoded.dac, 1)
        self.assertEqual(decoded.day, 19)
        self.assertEqual(decoded.dewpoint, 50.1)
        self.assertEqual(decoded.fid, 31)
        self.assertEqual(decoded.hour, 14)
        self.assertEqual(decoded.humidity, 101)
        self.assertEqual(decoded.ice, 3)
        self.assertEqual(decoded.lat, 59.66375)
        self.assertEqual(decoded.leveltrend, 3)
        self.assertEqual(decoded.lon, 18.931983)
        self.assertEqual(decoded.minute, 12)
        self.assertEqual(decoded.mmsi, 2655619)
        self.assertEqual(decoded.msg_type, 8)
        self.assertEqual(decoded.preciptype, 7)
        self.assertEqual(decoded.pressure, 1310)
        self.assertEqual(decoded.pressuretend, 3)
        self.assertEqual(decoded.repeat, 1)
        self.assertEqual(decoded.salinity, 51.0)
        self.assertEqual(decoded.seastate, 13)
        self.assertEqual(decoded.swelldir, 360)
        self.assertEqual(decoded.swellheight, 25.5)
        self.assertEqual(decoded.swellperiod, 63)
        self.assertEqual(decoded.visgreater, True)
        self.assertEqual(decoded.visibility, 1.1)
        self.assertEqual(decoded.waterlevel, 30.01)
        self.assertEqual(decoded.watertemp, 50.1)
        self.assertEqual(decoded.wavedir, 360)
        self.assertEqual(decoded.waveheight, 25.5)
        self.assertEqual(decoded.waveperiod, 63)
        self.assertEqual(decoded.wdir, 360)
        self.assertEqual(decoded.wgust, 127)
        self.assertEqual(decoded.wgustdir, 360)
        self.assertEqual(decoded.wspeed, 127)


class MessageType8Dac1Fid22Tests(unittest.TestCase):
    """IMO289 Area Notice (broadcast). DAC=1, FID=22."""

    def test_real_world_right_whale_notice(self):
        """A real NOAA right whale area notice: one circle sub-area.

        Notice 0 is "Caution Area: Marine mammals habitat" and the radius is
        926 at scale factor 1, i.e. 9260 m, which is exactly 5 nautical miles.
        """
        decoded = decode(b"!AIVDM,1,1,,B,803Ovrh0EP:024`@02PN04da=3V<>N0000,4*39")

        assert isinstance(decoded, MessageType8Dac1Fid22)
        self.assertEqual(decoded.msg_type, 8)
        self.assertEqual(decoded.repeat, 0)
        self.assertEqual(decoded.mmsi, 3669739)
        self.assertEqual(decoded.dac, 1)
        self.assertEqual(decoded.fid, 22)
        self.assertEqual(decoded.linkage, 10)
        self.assertEqual(decoded.notice, 0)
        self.assertEqual(decoded.month, 1)
        self.assertEqual(decoded.day, 1)
        self.assertEqual(decoded.hour, 5)
        self.assertEqual(decoded.minute, 2)
        self.assertEqual(decoded.duration, 20)

        self.assertEqual(len(decoded.sub_areas), 1)
        self.assertEqual(decoded.sub_areas[0], {
            'shape': 0,
            'shape_str': 'circle',
            'scale': 1,
            'lon': -69.86498,
            'lat': 42.08295,
            'precision': 4,
            'radius': 9260,
        })

    def test_bit_layout_matches_spec(self):
        """Hand-pack the header plus one sub-area of every shape."""
        bits = _area_notice_header_type_8()
        bits += _sub_circle(-70.8, 42.3, radius=250, scale=1)
        bits += _sub_rectangle(-70.9, 42.2, east=200, north=150, orientation=45)
        bits += _sub_sector(-70.7, 42.4, radius=1000, left=30, right=120)
        bits += _sub_waypoints(3, [(90, 500), (180, 300), (720, 0), (720, 0)])
        bits += _sub_waypoints(4, [(0, 100), (180, 100), (360, 100), (540, 100)])
        bits += _sub_text("DIVERS DOWN")
        # 111-bit header + 6 sub-areas of 87 bits
        self.assertEqual(len(bits), 111 + 6 * 87)

        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac1Fid22)
        self.assertEqual(decoded.mmsi, 366999707)
        self.assertEqual(decoded.linkage, 42)
        self.assertEqual(decoded.notice, 10)  # Caution Area: Divers down
        self.assertEqual(decoded.month, 7)
        self.assertEqual(decoded.day, 26)
        self.assertEqual(decoded.hour, 14)
        self.assertEqual(decoded.minute, 27)
        self.assertEqual(decoded.duration, 120)

        areas = decoded.sub_areas
        self.assertEqual(len(areas), 6)

        # Circle: radius is scaled by 10^scale, so 250 at scale 1 is 2500 m.
        self.assertEqual(areas[0], {
            'shape': 0, 'scale': 1, 'lon': -70.8, 'lat': 42.3,
            'precision': 4, 'radius': 2500, 'shape_str': 'circle'
        })
        self.assertEqual(areas[1], {
            'shape': 1, 'scale': 0, 'lon': -70.9, 'lat': 42.2,
            'precision': 4, 'east': 200, 'north': 150, 'orientation': 45,
            'shape_str': 'rectangle'
        })
        self.assertEqual(areas[2], {
            'shape': 2, 'scale': 0, 'lon': -70.7, 'lat': 42.4,
            'precision': 4, 'radius': 1000, 'left': 30, 'right': 120,
            'shape_str': 'sector'
        })
        # Bearings are half-degree steps, so 90 raw is 45 degrees.
        self.assertEqual(areas[3], {
            'shape': 3, 'scale': 0, 'points': [
                {'bearing': 45.0, 'distance': 500},
                {'bearing': 90.0, 'distance': 300},
                {'bearing': 360.0, 'distance': 0},   # 720 = N/A
                {'bearing': 360.0, 'distance': 0},
            ],
            'shape_str': 'polyline'
        })
        self.assertEqual(areas[4], {
            'shape': 4, 'scale': 0, 'points': [
                {'bearing': 0.0, 'distance': 100},
                {'bearing': 90.0, 'distance': 100},
                {'bearing': 180.0, 'distance': 100},
                {'bearing': 270.0, 'distance': 100},
            ], 'shape_str': 'polygon'
        })
        self.assertEqual(areas[5], {'shape': 5, 'text': 'DIVERS DOWN', 'shape_str': 'text'})

    def test_scale_factor_applies_to_linear_dimensions(self):
        """Each scale step multiplies radius/east/north/distance by ten."""
        for scale, radius in ((0, 4095), (1, 40950), (2, 409500), (3, 4095000)):
            bits = _area_notice_header_type_8() + _sub_circle(0.0, 0.0, 4095, scale=scale)
            decoded = decode(*_to_sentences(bits))
            assert isinstance(decoded, MessageType8Dac1Fid22)
            self.assertEqual(decoded.sub_areas[0]['radius'], radius)

        bits = _area_notice_header_type_8() + _sub_rectangle(0.0, 0.0, 255, 255, 0, scale=2)
        decoded = decode(*_to_sentences(bits))
        assert isinstance(decoded, MessageType8Dac1Fid22)
        self.assertEqual(decoded.sub_areas[0]['east'], 25500)
        self.assertEqual(decoded.sub_areas[0]['north'], 25500)

        bits = _area_notice_header_type_8() + _sub_waypoints(3, [(0, 1023)] * 4, scale=3)
        decoded = decode(*_to_sentences(bits))
        assert isinstance(decoded, MessageType8Dac1Fid22)
        self.assertEqual(decoded.sub_areas[0]['points'][0]['distance'], 1023000)

    def test_single_and_maximum_sub_area_counts(self):
        """1 sub-area is the minimum (198 bits) and 10 the maximum (981 bits)."""
        bits = _area_notice_header_type_8() + _sub_text("ONE")
        self.assertEqual(len(bits), 198)
        decoded = decode(*_to_sentences(bits))
        assert isinstance(decoded, MessageType8Dac1Fid22)
        self.assertEqual(len(decoded.sub_areas), 1)
        self.assertEqual(decoded.sub_areas[0]['text'], 'ONE')

        bits = _area_notice_header_type_8()
        for i in range(10):
            bits += _sub_circle(1.0 * i, 2.0 * i, radius=i)
        self.assertEqual(len(bits), 981)
        decoded = decode(*_to_sentences(bits))
        assert isinstance(decoded, MessageType8Dac1Fid22)
        self.assertEqual(len(decoded.sub_areas), 10)
        self.assertEqual(decoded.sub_areas[9]['lon'], 9.0)
        self.assertEqual(decoded.sub_areas[9]['lat'], 18.0)
        self.assertEqual(decoded.sub_areas[9]['radius'], 9)

    def test_defaults_and_na_sentinels(self):
        """The N/A defaults from the spec table survive a round trip."""
        bits = _area_notice_header_type_8(
            notice=127,      # Undefined (default)
            month=0,         # N/A
            day=0,           # N/A
            hour=24,         # N/A
            minute=60,       # N/A
            duration=262143  # N/A
        )
        bits += _sub_text("")
        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac1Fid22)
        self.assertEqual(decoded.notice, 127)
        self.assertEqual(decoded.month, 0)
        self.assertEqual(decoded.day, 0)
        self.assertEqual(decoded.hour, 24)
        self.assertEqual(decoded.minute, 60)
        self.assertEqual(decoded.duration, 262143)
        self.assertEqual(decoded.sub_areas[0], {'shape': 5, 'shape_str': 'text', 'text': ''})

    def test_notice_126_cancels_the_area_by_linkage_id(self):
        """Notice 126 plus duration 0 is the documented cancellation form."""
        bits = _area_notice_header_type_8(notice=126, linkage=1023, duration=0)
        bits += _sub_circle(-70.8, 42.3, radius=0)
        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac1Fid22)
        self.assertEqual(decoded.notice, 126)
        self.assertEqual(decoded.linkage, 1023)
        self.assertEqual(decoded.duration, 0)
        # radius 0 means the shape is a point rather than a circle
        self.assertEqual(decoded.sub_areas[0]['radius'], 0)

    def test_reserved_shapes_are_kept_raw(self):
        """Shapes 6-7 are reserved, so the payload is not guessed at."""
        for shape in (6, 7):
            bits = _area_notice_header_type_8() + _twos(shape, 3) + _twos(12345, 84)
            decoded = decode(*_to_sentences(bits))
            assert isinstance(decoded, MessageType8Dac1Fid22)
            self.assertEqual(decoded.sub_areas[0], {'shape': shape, 'shape_str': 'reserved', 'data': 12345})

    def test_negative_and_extreme_coordinates(self):
        """Positions are signed 1/1000-minute values."""
        bits = _area_notice_header_type_8()
        bits += _sub_circle(-179.99998, -89.99998, radius=1)
        bits += _sub_circle(179.99998, 89.99998, radius=1)
        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac1Fid22)
        self.assertEqual(decoded.sub_areas[0]['lon'], -179.99998)
        self.assertEqual(decoded.sub_areas[0]['lat'], -89.99998)
        self.assertEqual(decoded.sub_areas[1]['lon'], 179.99998)
        self.assertEqual(decoded.sub_areas[1]['lat'], 89.99998)

    def test_encode_decode_round_trip(self):
        """Build a message with create()/encode_msg() and read it back."""
        area_bits = _sub_circle(11.5, 55.25, radius=300)
        area_bits += _sub_text("SURVEY OPS")
        area_data = _pack(area_bits)

        encoded = encode_msg(MessageType8Dac1Fid22.create(
            mmsi='219000001',
            linkage=7,
            notice=13,  # Caution Area: Survey operations
            month=3,
            day=9,
            hour=6,
            minute=45,
            duration=600,
            area_data=area_data,
        ))
        decoded = decode(*encoded)

        assert isinstance(decoded, MessageType8Dac1Fid22)
        self.assertEqual(decoded.mmsi, 219000001)
        self.assertEqual(decoded.dac, 1)
        self.assertEqual(decoded.fid, 22)
        self.assertEqual(decoded.linkage, 7)
        self.assertEqual(decoded.notice, 13)
        self.assertEqual(decoded.duration, 600)
        self.assertEqual(len(decoded.sub_areas), 2)
        self.assertEqual(decoded.sub_areas[0]['lon'], 11.5)
        self.assertEqual(decoded.sub_areas[0]['lat'], 55.25)
        self.assertEqual(decoded.sub_areas[0]['radius'], 300)
        self.assertEqual(decoded.sub_areas[1]['text'], 'SURVEY OPS')

    def test_encode_dict_round_trip(self):
        """The (dac, fid) pair routes through encode_dict as well."""
        area_data = _pack(_sub_text("HIGH WIND"))
        encoded = encode_dict({
            'msg_type': 8,
            'mmsi': '219000001',
            'dac': 1,
            'fid': 22,
            'notice': 26,  # Environmental Caution Area: High wind
            'area_data': area_data,
        })
        decoded = decode(*encoded)

        assert isinstance(decoded, MessageType8Dac1Fid22)
        self.assertEqual(decoded.notice, 26)
        self.assertEqual(decoded.sub_areas[0]['text'], 'HIGH WIND')

    def test_empty_area_region_yields_no_sub_areas(self):
        """A header-only message decodes without raising."""
        decoded = MessageType8Dac1Fid22.create(mmsi='219000001')
        self.assertEqual(decoded.sub_areas, [])


def _fid24_message(**over) -> str:
    """Pack the fixed 360-bit IMO289 Extended Ship Static and Voyage
    Related Data message (DAC=1, FID=24) field-by-field per the spec."""
    states = [
        'ais_state', 'ata_state', 'bnwas_state', 'ecdisb_state', 'chart_state',
        'sounder_state', 'epaid_state', 'steer_state', 'gnss_state', 'gyro_state',
        'lrit_state', 'magcomp_state', 'navtex_state', 'arpa_state', 'sband_state',
        'xband_state', 'hfradio_state', 'inmarsat_state', 'mfradio_state',
        'vhfradio_state', 'grndlog_state', 'waterlog_state', 'thd_state',
        'tcs_state', 'vdr_state',
    ]
    bits = _twos(8, 6)                                      # Message Type
    bits += _twos(over.get('repeat', 0), 2)                 # Repeat Indicator
    bits += _twos(over.get('mmsi', 219000001), 30)          # Source MMSI
    bits += '00'                                            # Spare
    bits += _twos(1, 10)                                    # DAC
    bits += _twos(24, 6)                                    # FID
    bits += _twos(over.get('linkage', 7), 10)               # Message Linkage ID
    bits += _twos(over.get('airdraught', 2550), 13)         # Air Draught (0.01m units)
    bits += _sixbit(over.get('lastport', 'USNYC'), 5)
    bits += _sixbit(over.get('nextport', 'NLRTM'), 5)
    bits += _sixbit(over.get('secondport', 'DEHAM'), 5)
    for name in states:
        bits += _twos(over.get(name, 0), 2)
    bits += '00'                                            # Reserved
    bits += _twos(over.get('iceclass', 15), 4)
    bits += _twos(over.get('horsepower', 262143), 18)
    bits += _twos(over.get('vhfchan', 0), 12)
    bits += _sixbit(over.get('lshiptype', ''), 7)
    bits += _twos(over.get('tonnage', 262143), 18)
    bits += _twos(over.get('lading', 0), 2)
    bits += _twos(over.get('heavyoil', 0), 2)
    bits += _twos(over.get('lightoil', 0), 2)
    bits += _twos(over.get('dieseloil', 0), 2)
    bits += _twos(over.get('totaloil', 16382), 14)
    bits += _twos(over.get('persons', 0), 13)
    bits += '0' * 10                                        # Spare
    return bits


class MessageType8Dac1Fid24Tests(unittest.TestCase):
    """IMO289 Extended Ship Static and Voyage Related Data. DAC=1, FID=24."""

    def test_bit_layout_matches_spec(self):
        """Hand-pack every field with a distinct value and decode it back."""
        bits = _fid24_message(
            mmsi=366999707,
            linkage=99,
            airdraught=1234,
            lastport='NLRTM',
            nextport='USNYC',
            secondport='DEHAM',
            ais_state=1, ata_state=2, bnwas_state=3, ecdisb_state=0,
            chart_state=1, sounder_state=2, epaid_state=3, steer_state=0,
            gnss_state=1, gyro_state=2, lrit_state=3, magcomp_state=0,
            navtex_state=1, arpa_state=2, sband_state=3, xband_state=0,
            hfradio_state=1, inmarsat_state=2, mfradio_state=3, vhfradio_state=0,
            grndlog_state=1, waterlog_state=2, thd_state=3, tcs_state=0,
            vdr_state=1,
            iceclass=7,
            horsepower=54321,
            vhfchan=16,
            lshiptype='TANKERS',
            tonnage=123456 % 262142,
            lading=1,
            heavyoil=2,
            lightoil=1,
            dieseloil=2,
            totaloil=8000,
            persons=42,
        )
        self.assertEqual(len(bits), 360)

        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac1Fid24)
        self.assertEqual(decoded.msg_type, 8)
        self.assertEqual(decoded.mmsi, 366999707)
        self.assertEqual(decoded.dac, 1)
        self.assertEqual(decoded.fid, 24)
        self.assertEqual(decoded.linkage, 99)
        self.assertEqual(decoded.airdraught, 12.34)
        self.assertEqual(decoded.lastport, 'NLRTM')
        self.assertEqual(decoded.nextport, 'USNYC')
        self.assertEqual(decoded.secondport, 'DEHAM')

        self.assertEqual(decoded.ais_state, SOLASStatus.Operational)
        self.assertEqual(decoded.ata_state, SOLASStatus.NotOperational)
        self.assertEqual(decoded.bnwas_state, SOLASStatus.NoData)
        self.assertEqual(decoded.ecdisb_state, SOLASStatus.NotAvailable)
        self.assertEqual(decoded.chart_state, SOLASStatus.Operational)
        self.assertEqual(decoded.sounder_state, SOLASStatus.NotOperational)
        self.assertEqual(decoded.epaid_state, SOLASStatus.NoData)
        self.assertEqual(decoded.steer_state, SOLASStatus.NotAvailable)
        self.assertEqual(decoded.gnss_state, SOLASStatus.Operational)
        self.assertEqual(decoded.gyro_state, SOLASStatus.NotOperational)
        self.assertEqual(decoded.lrit_state, SOLASStatus.NoData)
        self.assertEqual(decoded.magcomp_state, SOLASStatus.NotAvailable)
        self.assertEqual(decoded.navtex_state, SOLASStatus.Operational)
        self.assertEqual(decoded.arpa_state, SOLASStatus.NotOperational)
        self.assertEqual(decoded.sband_state, SOLASStatus.NoData)
        self.assertEqual(decoded.xband_state, SOLASStatus.NotAvailable)
        self.assertEqual(decoded.hfradio_state, SOLASStatus.Operational)
        self.assertEqual(decoded.inmarsat_state, SOLASStatus.NotOperational)
        self.assertEqual(decoded.mfradio_state, SOLASStatus.NoData)
        self.assertEqual(decoded.vhfradio_state, SOLASStatus.NotAvailable)
        self.assertEqual(decoded.grndlog_state, SOLASStatus.Operational)
        self.assertEqual(decoded.waterlog_state, SOLASStatus.NotOperational)
        self.assertEqual(decoded.thd_state, SOLASStatus.NoData)
        self.assertEqual(decoded.tcs_state, SOLASStatus.NotAvailable)
        self.assertEqual(decoded.vdr_state, SOLASStatus.Operational)

        self.assertEqual(decoded.iceclass, IceClass.IacsPC7_FsicrIa_RsArc4)
        self.assertEqual(decoded.horsepower, 54321)
        self.assertEqual(decoded.vhfchan, 16)
        self.assertEqual(decoded.lshiptype, 'TANKERS')
        self.assertEqual(decoded.tonnage, 123456 % 262142)
        self.assertEqual(decoded.lading, 1)
        self.assertEqual(decoded.heavyoil, 2)
        self.assertEqual(decoded.lightoil, 1)
        self.assertEqual(decoded.dieseloil, 2)
        self.assertEqual(decoded.totaloil, 8000)
        self.assertEqual(decoded.persons, 42)

    def test_defaults_and_na_sentinels(self):
        """The N/A defaults from the spec table survive a round trip."""
        bits = _fid24_message(
            airdraught=0,       # N/A
            lastport='',
            nextport='',
            secondport='',
            iceclass=15,        # N/A (default)
            horsepower=262143,  # N/A (default)
            vhfchan=0,          # N/A (default)
            lshiptype='',
            tonnage=262143,     # N/A (default)
            lading=0,
            heavyoil=0,
            lightoil=0,
            dieseloil=0,
            totaloil=16382,     # N/A (default)
            persons=0,          # N/A (default)
        )
        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac1Fid24)
        self.assertEqual(decoded.airdraught, 0)
        self.assertEqual(decoded.lastport, '')
        self.assertEqual(decoded.nextport, '')
        self.assertEqual(decoded.secondport, '')
        self.assertEqual(decoded.iceclass, IceClass.NotAvailable)
        self.assertEqual(decoded.horsepower, 262143)
        self.assertEqual(decoded.vhfchan, 0)
        self.assertEqual(decoded.lshiptype, '')
        self.assertEqual(decoded.tonnage, 262143)
        self.assertEqual(decoded.totaloil, 16382)
        self.assertEqual(decoded.persons, 0)

        for name in (
            'ais_state', 'ata_state', 'bnwas_state', 'ecdisb_state', 'chart_state',
            'sounder_state', 'epaid_state', 'steer_state', 'gnss_state', 'gyro_state',
            'lrit_state', 'magcomp_state', 'navtex_state', 'arpa_state', 'sband_state',
            'xband_state', 'hfradio_state', 'inmarsat_state', 'mfradio_state',
            'vhfradio_state', 'grndlog_state', 'waterlog_state', 'thd_state',
            'tcs_state', 'vdr_state',
        ):
            self.assertEqual(getattr(decoded, name), SOLASStatus.NotAvailable)

    def test_ice_class_reserved_codes_fall_back_to_not_available(self):
        """Codes 11-14 are reserved for future use; treat them as N/A."""
        for code in (11, 12, 13, 14):
            bits = _fid24_message(iceclass=code)
            decoded = decode(*_to_sentences(bits))
            assert isinstance(decoded, MessageType8Dac1Fid24)
            self.assertEqual(decoded.iceclass, IceClass.NotAvailable)

    def test_airdraught_special_value(self):
        """8191 raw (81.91m) is the documented '>= 81.91 m' sentinel."""
        bits = _fid24_message(airdraught=8191)
        decoded = decode(*_to_sentences(bits))
        assert isinstance(decoded, MessageType8Dac1Fid24)
        self.assertEqual(decoded.airdraught, 81.91)

    def test_encode_decode_round_trip(self):
        """Build a message with create()/encode_msg() and read it back."""
        encoded = encode_msg(MessageType8Dac1Fid24.create(
            mmsi='219000001',
            linkage=3,
            airdraught=25.5,
            lastport='USNYC',
            nextport='NLRTM',
            secondport='DEHAM',
            gnss_state=SOLASStatus.Operational,
            bnwas_state=SOLASStatus.NotOperational,
            thd_state=SOLASStatus.NoData,
            iceclass=IceClass.IacsPC6_FsicrIaSuper_RsArc5,
            horsepower=12000,
            vhfchan=16,
            lshiptype='TANKER',
            tonnage=50000,
            lading=1,
            heavyoil=2,
            lightoil=1,
            dieseloil=1,
            totaloil=500,
            persons=20,
        ))
        decoded = decode(*encoded)

        assert isinstance(decoded, MessageType8Dac1Fid24)
        self.assertEqual(decoded.mmsi, 219000001)
        self.assertEqual(decoded.dac, 1)
        self.assertEqual(decoded.fid, 24)
        self.assertEqual(decoded.linkage, 3)
        self.assertEqual(decoded.airdraught, 25.5)
        self.assertEqual(decoded.lastport, 'USNYC')
        self.assertEqual(decoded.nextport, 'NLRTM')
        self.assertEqual(decoded.secondport, 'DEHAM')
        self.assertEqual(decoded.gnss_state, SOLASStatus.Operational)
        self.assertEqual(decoded.bnwas_state, SOLASStatus.NotOperational)
        self.assertEqual(decoded.thd_state, SOLASStatus.NoData)
        self.assertEqual(decoded.iceclass, IceClass.IacsPC6_FsicrIaSuper_RsArc5)
        self.assertEqual(decoded.horsepower, 12000)
        self.assertEqual(decoded.vhfchan, 16)
        self.assertEqual(decoded.lshiptype, 'TANKER')
        self.assertEqual(decoded.tonnage, 50000)
        self.assertEqual(decoded.lading, 1)
        self.assertEqual(decoded.heavyoil, 2)
        self.assertEqual(decoded.lightoil, 1)
        self.assertEqual(decoded.dieseloil, 1)
        self.assertEqual(decoded.totaloil, 500)
        self.assertEqual(decoded.persons, 20)

    def test_encode_dict_round_trip(self):
        """The (dac, fid) pair routes through encode_dict as well."""
        encoded = encode_dict({
            'msg_type': 8,
            'mmsi': '219000001',
            'dac': 1,
            'fid': 24,
            'linkage': 11,
            'iceclass': 6,
            'persons': 5,
        })
        decoded = decode(*encoded)

        assert isinstance(decoded, MessageType8Dac1Fid24)
        self.assertEqual(decoded.linkage, 11)
        self.assertEqual(decoded.iceclass, IceClass.IacsPC6_FsicrIaSuper_RsArc5)
        self.assertEqual(decoded.persons, 5)

    def test_dispatch_is_registered_not_default(self):
        """DAC=1/FID=24 must route to the structured class, not the fallback."""
        decoded = MessageType8Dac1Fid24.create(mmsi='219000001')
        self.assertNotIsInstance(decoded, MessageType8Default)


def _env_header(**over) -> str:
    """Pack the fixed 56-bit Environmental header (IMO289 DAC=1/FID=26)."""
    bits = _twos(8, 6)                                  # Message Type
    bits += _twos(over.get('repeat', 0), 2)             # Repeat Indicator
    bits += _twos(over.get('mmsi', 366999707), 30)      # Source MMSI
    bits += '00'                                        # Spare
    bits += _twos(1, 10)                                # DAC
    bits += _twos(26, 6)                                # FID
    return bits


def _env_record_header(sensor: int, **over) -> str:
    """Pack the common 27-bit record header shared by every sensor type."""
    bits = _twos(sensor, 4)
    bits += _twos(over.get('day', 0), 5)
    bits += _twos(over.get('hour', 24), 5)
    bits += _twos(over.get('minute', 60), 6)
    bits += _twos(over.get('site', 0), 7)
    return bits


def _env_site_location(lon=0.0, lat=0.0, alt=0, owner=0, timeout=0, **over) -> str:
    bits = _env_record_header(0, **over)
    bits += _twos(round(lon * 600000), 28)
    bits += _twos(round(lat * 600000), 27)
    bits += _twos(alt, 11)
    bits += _twos(owner, 4)
    bits += _twos(timeout, 3)
    bits += '0' * 12
    return bits


def _env_station_id(name='', **over) -> str:
    bits = _env_record_header(1, **over)
    bits += _sixbit(name, 14)
    bits += '0'
    return bits


def _env_wind(wspeed=0, wgust=0, wdir=0, wgustdir=0, sensortype=0,
              fwspeed=0, fwgust=0, fwdir=0, fday=0, fhour=24, fminute=60,
              duration=255, **over) -> str:
    bits = _env_record_header(2, **over)
    bits += _twos(wspeed, 7) + _twos(wgust, 7) + _twos(wdir, 9) + _twos(wgustdir, 9)
    bits += _twos(sensortype, 3)
    bits += _twos(fwspeed, 7) + _twos(fwgust, 7) + _twos(fwdir, 9)
    bits += _twos(fday, 5) + _twos(fhour, 5) + _twos(fminute, 6) + _twos(duration, 8)
    bits += '0' * 3
    return bits


def _env_water_level(absolute=False, level=0, leveltrend=3, datum=14, sensortype=0,
                     fabsolute=False, flevel=0, fday=0, fhour=24, fminute=60,
                     duration=255, **over) -> str:
    bits = _env_record_header(3, **over)
    bits += _twos(int(absolute), 1)
    bits += _twos(round(level * 100), 16)
    bits += _twos(leveltrend, 2) + _twos(datum, 5) + _twos(sensortype, 3)
    bits += _twos(int(fabsolute), 1)
    bits += _twos(round(flevel * 100), 16)
    bits += _twos(fday, 5) + _twos(fhour, 5) + _twos(fminute, 6) + _twos(duration, 8)
    bits += '0' * 17
    return bits


def _env_airgap(airdraught=0, airgap=0, gaptrend=3, fairgap=0,
                fday=0, fhour=24, fminute=60, **over) -> str:
    bits = _env_record_header(10, **over)
    bits += _twos(round(airdraught * 100), 13)
    bits += _twos(round(airgap * 100), 13)
    bits += _twos(gaptrend, 2)
    bits += _twos(round(fairgap * 100), 13)
    bits += _twos(fday, 5) + _twos(fhour, 5) + _twos(fminute, 6)
    bits += '0' * 28
    return bits


def _env_weather(temperature=0.0, sensortype=0, preciptype=3, visibility=0.0,
                 dewpoint=-20.0, dewtype=0, pressure=403, pressuretend=3,
                 pressuretype=0, salinity=0.0, **over) -> str:
    bits = _env_record_header(9, **over)
    bits += _twos(round(temperature * 10), 11) + _twos(sensortype, 3)
    bits += _twos(preciptype, 2)
    bits += _twos(round(visibility * 10), 8)
    bits += _twos(round((dewpoint) * 10), 10) + _twos(dewtype, 3)
    bits += _twos(pressure, 9) + _twos(pressuretend, 2) + _twos(pressuretype, 3)
    bits += _twos(round(salinity * 10), 9)
    bits += '0' * 25
    return bits


class MessageType8Dac1Fid26Tests(unittest.TestCase):
    """IMO289 Environmental. DAC=1, FID=26."""

    def test_site_location_and_wind_reports(self):
        """Two records of different sensor types decode independently."""
        bits = _env_header(mmsi=366999707)
        bits += _env_site_location(lon=-70.5, lat=42.3, alt=150, owner=4,
                                   timeout=2, day=15, hour=12, minute=30, site=5)
        bits += _env_wind(wspeed=12, wgust=18, wdir=270, wgustdir=280,
                          sensortype=1, fwspeed=10, fwgust=15, fwdir=275,
                          fday=16, fhour=14, fminute=0, duration=60,
                          day=16, hour=13, minute=45, site=9)
        self.assertEqual(len(bits), 56 + 2 * 112)

        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac1Fid26)
        self.assertEqual(decoded.mmsi, 366999707)
        self.assertEqual(decoded.dac, 1)
        self.assertEqual(decoded.fid, 26)

        reports = decoded.reports
        self.assertEqual(len(reports), 2)

        site = reports[0]
        self.assertEqual(site['sensor'], 0)
        self.assertEqual(site['sensor_str'], 'site_location')
        self.assertEqual(site['day'], 15)
        self.assertEqual(site['hour'], 12)
        self.assertEqual(site['minute'], 30)
        self.assertEqual(site['site'], 5)
        self.assertEqual(site['lon'], -70.5)
        self.assertEqual(site['lat'], 42.3)
        self.assertEqual(site['alt'], 15.0)
        self.assertEqual(site['owner'], 4)
        self.assertEqual(site['timeout'], 2)

        wind = reports[1]
        self.assertEqual(wind['sensor'], 2)
        self.assertEqual(wind['sensor_str'], 'wind')
        self.assertEqual(wind['wspeed'], 12)
        self.assertEqual(wind['wgust'], 18)
        self.assertEqual(wind['wdir'], 270)
        self.assertEqual(wind['wgustdir'], 280)
        self.assertEqual(wind['sensortype'], 1)
        self.assertEqual(wind['fwspeed'], 10)
        self.assertEqual(wind['fwgust'], 15)
        self.assertEqual(wind['fwdir'], 275)
        self.assertEqual(wind['fday'], 16)
        self.assertEqual(wind['fhour'], 14)
        self.assertEqual(wind['fminute'], 0)
        self.assertEqual(wind['duration'], 60)

    def test_station_id_report(self):
        """Station ID is 14 six-bit characters filling the whole payload."""
        bits = _env_header() + _env_station_id(name='BUOY42', day=1, hour=0, minute=0, site=1)
        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac1Fid26)
        report = decoded.reports[0]
        self.assertEqual(report['sensor'], 1)
        self.assertEqual(report['sensor_str'], 'station_id')
        self.assertEqual(report['name'], 'BUOY42')

    def test_water_level_report(self):
        """Signed level in 0.01m steps, plus a forecast level/time."""
        bits = _env_header() + _env_water_level(
            absolute=True, level=1.23, leveltrend=1, datum=6, sensortype=2,
            fabsolute=False, flevel=-4.56, fday=2, fhour=3, fminute=4, duration=30,
        )
        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac1Fid26)
        report = decoded.reports[0]
        self.assertEqual(report['sensor'], 3)
        self.assertEqual(report['sensor_str'], 'water_level')
        self.assertTrue(report['absolute'])
        self.assertEqual(report['level'], 1.23)
        self.assertEqual(report['leveltrend'], 1)
        self.assertEqual(report['datum'], 6)
        self.assertEqual(report['sensortype'], 2)
        self.assertFalse(report['fabsolute'])
        self.assertEqual(report['flevel'], -4.56)
        self.assertEqual(report['fday'], 2)
        self.assertEqual(report['fhour'], 3)
        self.assertEqual(report['fminute'], 4)
        self.assertEqual(report['duration'], 30)

    def test_airgap_report(self):
        """Air draught/air gap in 0.01m steps, with a forecast time."""
        bits = _env_header() + _env_airgap(
            airdraught=25.50, airgap=30.10, gaptrend=1, fairgap=29.90,
            fday=5, fhour=6, fminute=7,
        )
        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac1Fid26)
        report = decoded.reports[0]
        self.assertEqual(report['sensor'], 10)
        self.assertEqual(report['sensor_str'], 'airgap')
        self.assertEqual(report['airdraught'], 25.50)
        self.assertEqual(report['airgap'], 30.10)
        self.assertEqual(report['gaptrend'], 1)
        self.assertEqual(report['fairgap'], 29.90)
        self.assertEqual(report['fday'], 5)
        self.assertEqual(report['fhour'], 6)
        self.assertEqual(report['fminute'], 7)

    def test_reserved_and_unknown_sensor_types_kept_raw(self):
        """Type 11 (reserved) and other out-of-range codes are kept raw."""
        for sensor in (11, 12, 15):
            bits = _env_header() + _env_record_header(sensor) + _twos(999, 85)
            decoded = decode(*_to_sentences(bits))
            assert isinstance(decoded, MessageType8Dac1Fid26)
            report = decoded.reports[0]
            self.assertEqual(report['sensor'], sensor)
            self.assertEqual(report['sensor_str'], 'reserved')
            self.assertEqual(report['data'], 999)

    def test_single_and_maximum_report_counts(self):
        """1 report is the minimum (168 bits) and 5 the maximum (560 bits)."""
        bits = _env_header() + _env_station_id(name='A')
        self.assertEqual(len(bits), 168)
        decoded = decode(*_to_sentences(bits))
        assert isinstance(decoded, MessageType8Dac1Fid26)
        self.assertEqual(len(decoded.reports), 1)

        bits = _env_header()
        for i in range(5):
            bits += _env_site_location(lon=1.0 * i, lat=2.0 * i, site=i)
        self.assertEqual(len(bits), 56 + 5 * 112)
        decoded = decode(*_to_sentences(bits))
        assert isinstance(decoded, MessageType8Dac1Fid26)
        self.assertEqual(len(decoded.reports), 5)
        self.assertEqual(decoded.reports[4]['lon'], 4.0)
        self.assertEqual(decoded.reports[4]['lat'], 8.0)
        self.assertEqual(decoded.reports[4]['site'], 4)

    def test_empty_reports_region_yields_no_reports(self):
        """A header-only message decodes without raising."""
        decoded = MessageType8Dac1Fid26.create(mmsi='219000001')
        self.assertEqual(decoded.reports, [])

    def test_encode_decode_round_trip(self):
        """Build a message with create()/encode_msg() and read it back."""
        # Sensor records are packed the same way sub-areas are: raw bits to bytes.
        bits = _env_wind(wspeed=8, wgust=11, wdir=90, wgustdir=95, day=3, hour=4, minute=5, site=2)
        padded = bits + '0' * (-len(bits) % 8)
        reports_data = int(padded, 2).to_bytes(len(padded) // 8, 'big')

        encoded = encode_msg(MessageType8Dac1Fid26.create(
            mmsi='219000001',
            reports_data=reports_data,
        ))
        decoded = decode(*encoded)

        assert isinstance(decoded, MessageType8Dac1Fid26)
        self.assertEqual(decoded.mmsi, 219000001)
        self.assertEqual(decoded.dac, 1)
        self.assertEqual(decoded.fid, 26)
        report = decoded.reports[0]
        self.assertEqual(report['sensor_str'], 'wind')
        self.assertEqual(report['wspeed'], 8)
        self.assertEqual(report['wgust'], 11)
        self.assertEqual(report['wdir'], 90)
        self.assertEqual(report['wgustdir'], 95)

    def test_dispatch_is_registered_not_default(self):
        """DAC=1/FID=26 must route to the structured class, not the fallback."""
        decoded = MessageType8Dac1Fid26.create(mmsi='219000001')
        self.assertNotIsInstance(decoded, MessageType8Default)

    def test_weather(self):
        bits = _env_weather(temperature=-5.4, sensortype=1, preciptype=1, visibility=12.5,
                            dewpoint=-7.5, dewtype=2, pressure=214, pressuretend=2,
                            pressuretype=1, salinity=30.2
                            )
        padded = bits + '0' * (-len(bits) % 8)
        reports_data = int(padded, 2).to_bytes(len(padded) // 8, 'big')

        encoded = encode_msg(MessageType8Dac1Fid26.create(
            mmsi='219000001',
            reports_data=reports_data,
        ))
        decoded = decode(*encoded)

        assert isinstance(decoded, MessageType8Dac1Fid26)
        report = decoded.reports[0]
        self.assertEqual(report['sensor'], 9)
        self.assertEqual(report['sensor_str'], 'weather')
        self.assertEqual(report['temperature'], -5.4)
        self.assertEqual(report['sensortype'], 1)
        self.assertEqual(report['preciptype'], 1)
        self.assertEqual(report['visibility'], 12.5)
        self.assertEqual(report['dewpoint'], -7.5)
        self.assertEqual(report['dewtype'], 2)
        # Raw code: 214 is 1013 hPa on the spec's 800 hPa offset scale.
        self.assertEqual(report['pressure'], 214)
        self.assertEqual(report['pressure_hpa'], 1013)
        self.assertEqual(report['pressuretend'], 2)
        self.assertEqual(report['pressuretype'], 1)
        self.assertEqual(report['salinity'], 30.2)

    def test_pressure_out_of_bounds(self):
        pressure_sentinels = [
            (0, None),
            (1, 800),
            (401, 1200),
            (402, None),
            (403, None),
            (511, None),
        ]
        for pressure, pressure_hpa in pressure_sentinels:
            bits = _env_weather(
                temperature=-5.4, sensortype=1, preciptype=1, visibility=12.5,
                dewpoint=-7.5, dewtype=2, pressure=pressure, pressuretend=2,
                pressuretype=1, salinity=30.2
            )
            padded = bits + '0' * (-len(bits) % 8)
            reports_data = int(padded, 2).to_bytes(len(padded) // 8, 'big')

            encoded = encode_msg(MessageType8Dac1Fid26.create(
                mmsi='219000001',
                reports_data=reports_data,
            ))
            decoded = decode(*encoded)
            self.assertEqual(decoded.reports[0]['pressure'], pressure)
            self.assertEqual(decoded.reports[0]['pressure_hpa'], pressure_hpa)


def _route_header(**over) -> str:
    """Pack the fixed 117-bit Route Information header (IMO289 DAC=1/FID=27)."""
    bits = _twos(8, 6)                                  # Message Type
    bits += _twos(over.get('repeat', 0), 2)             # Repeat Indicator
    bits += _twos(over.get('mmsi', 366999707), 30)      # Source MMSI
    bits += '00'                                        # Spare
    bits += _twos(1, 10)                                # DAC
    bits += _twos(27, 6)                                # FID
    bits += _twos(over.get('linkage', 5), 10)           # Message Linkage ID
    bits += _twos(over.get('sender', 0), 3)             # Sender Class
    bits += _twos(over.get('rtype', 2), 5)              # Route Type
    bits += _twos(over.get('month', 6), 4)              # Start month (UTC)
    bits += _twos(over.get('day', 15), 5)               # Start day (UTC)
    bits += _twos(over.get('hour', 10), 5)              # Start hour (UTC)
    bits += _twos(over.get('minute', 30), 6)            # Start minute (UTC)
    bits += _twos(over.get('duration', 120), 18)        # Duration
    bits += _twos(over.get('waycount', 0), 5)           # Waypoint count
    return bits


def _route_waypoint(lon: float, lat: float) -> str:
    """Pack a single 55-bit (lon, lat) waypoint."""
    return _twos(round(lon * 600000), 28) + _twos(round(lat * 600000), 27)


class MessageType8Dac1Fid27Tests(unittest.TestCase):
    """IMO289 Route Information (broadcast). DAC=1, FID=27."""

    def test_bit_layout_matches_spec(self):
        """Hand-pack the header plus three waypoints and decode them back."""
        bits = _route_header(
            linkage=99, sender=1, rtype=4, month=11, day=22, hour=8,
            minute=45, duration=600, waycount=3,
        )
        bits += _route_waypoint(-70.5, 42.3)
        bits += _route_waypoint(-70.6, 42.4)
        bits += _route_waypoint(-70.7, 42.5)
        # 117-bit header + 3 waypoints of 55 bits
        self.assertEqual(len(bits), 117 + 3 * 55)

        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac1Fid27)
        self.assertEqual(decoded.msg_type, 8)
        self.assertEqual(decoded.mmsi, 366999707)
        self.assertEqual(decoded.dac, 1)
        self.assertEqual(decoded.fid, 27)
        self.assertEqual(decoded.linkage, 99)
        self.assertEqual(decoded.sender, 1)
        self.assertEqual(decoded.rtype, 4)
        self.assertEqual(decoded.month, 11)
        self.assertEqual(decoded.day, 22)
        self.assertEqual(decoded.hour, 8)
        self.assertEqual(decoded.minute, 45)
        self.assertEqual(decoded.duration, 600)
        self.assertEqual(decoded.waycount, 3)

        waypoints = decoded.waypoints
        self.assertEqual(len(waypoints), 3)
        self.assertEqual(waypoints[0], {'lon': -70.5, 'lat': 42.3})
        self.assertEqual(waypoints[1], {'lon': -70.6, 'lat': 42.4})
        self.assertEqual(waypoints[2], {'lon': -70.7, 'lat': 42.5})

    def test_defaults_and_na_sentinels(self):
        """The N/A defaults from the spec table survive a round trip."""
        bits = _route_header(
            sender=0,
            rtype=0,       # Undefined (default)
            month=0,       # N/A
            day=0,         # N/A
            hour=24,       # N/A
            minute=60,     # N/A
            duration=262143,  # N/A (default)
            waycount=0,
        )
        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac1Fid27)
        self.assertEqual(decoded.sender, 0)
        self.assertEqual(decoded.rtype, 0)
        self.assertEqual(decoded.month, 0)
        self.assertEqual(decoded.day, 0)
        self.assertEqual(decoded.hour, 24)
        self.assertEqual(decoded.minute, 60)
        self.assertEqual(decoded.duration, 262143)
        self.assertEqual(decoded.waycount, 0)
        self.assertEqual(decoded.waypoints, [])

    def test_cancel_route_via_duration_zero(self):
        """Duration 0 is the documented 'cancel route' form."""
        bits = _route_header(linkage=7, duration=0, waycount=0)
        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac1Fid27)
        self.assertEqual(decoded.linkage, 7)
        self.assertEqual(decoded.duration, 0)

    def test_single_and_maximum_waypoint_counts(self):
        """1 waypoint is the minimum (172 bits) and 16 the maximum (997 bits)."""
        bits = _route_header(waycount=1) + _route_waypoint(0.0, 0.0)
        self.assertEqual(len(bits), 172)
        decoded = decode(*_to_sentences(bits))
        assert isinstance(decoded, MessageType8Dac1Fid27)
        self.assertEqual(len(decoded.waypoints), 1)

        bits = _route_header(waycount=16)
        for i in range(16):
            bits += _route_waypoint(1.0 * i, 2.0 * i)
        self.assertEqual(len(bits), 997)
        decoded = decode(*_to_sentences(bits))
        assert isinstance(decoded, MessageType8Dac1Fid27)
        self.assertEqual(len(decoded.waypoints), 16)
        self.assertEqual(decoded.waypoints[15], {'lon': 15.0, 'lat': 30.0})

    def test_waycount_clamped_to_available_data(self):
        """A waycount that overstates the data doesn't fabricate waypoints."""
        bits = _route_header(waycount=5) + _route_waypoint(1.0, 2.0)
        decoded = decode(*_to_sentences(bits))
        assert isinstance(decoded, MessageType8Dac1Fid27)
        self.assertEqual(decoded.waycount, 5)
        self.assertEqual(len(decoded.waypoints), 1)

    def test_negative_and_extreme_coordinates(self):
        """Positions are signed 1/10000-minute values."""
        bits = _route_header(waycount=2)
        bits += _route_waypoint(-179.99998, -89.99998)
        bits += _route_waypoint(179.99998, 89.99998)
        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac1Fid27)
        self.assertEqual(decoded.waypoints[0], {'lon': -179.99998, 'lat': -89.99998})
        self.assertEqual(decoded.waypoints[1], {'lon': 179.99998, 'lat': 89.99998})

    def test_encode_decode_round_trip(self):
        """Build a message with create()/encode_msg() and read it back."""
        wp_bits = _route_waypoint(11.5, 55.25) + _route_waypoint(11.6, 55.30)
        padded = wp_bits + '0' * (-len(wp_bits) % 8)
        waypoints_data = int(padded, 2).to_bytes(len(padded) // 8, 'big')

        encoded = encode_msg(MessageType8Dac1Fid27.create(
            mmsi='219000001',
            linkage=3,
            sender=1,
            rtype=2,
            month=5,
            day=17,
            hour=9,
            minute=0,
            duration=90,
            waycount=2,
            waypoints_data=waypoints_data,
        ))
        decoded = decode(*encoded)

        assert isinstance(decoded, MessageType8Dac1Fid27)
        self.assertEqual(decoded.mmsi, 219000001)
        self.assertEqual(decoded.dac, 1)
        self.assertEqual(decoded.fid, 27)
        self.assertEqual(decoded.linkage, 3)
        self.assertEqual(decoded.sender, 1)
        self.assertEqual(decoded.rtype, 2)
        self.assertEqual(decoded.duration, 90)
        self.assertEqual(decoded.waycount, 2)
        self.assertEqual(len(decoded.waypoints), 2)
        self.assertEqual(decoded.waypoints[0], {'lon': 11.5, 'lat': 55.25})
        self.assertEqual(decoded.waypoints[1], {'lon': 11.6, 'lat': 55.3})

    def test_encode_dict_round_trip(self):
        """The (dac, fid) pair routes through encode_dict as well."""
        wp_bits = _route_waypoint(-70.5, 42.3)
        padded = wp_bits + '0' * (-len(wp_bits) % 8)
        waypoints_data = int(padded, 2).to_bytes(len(padded) // 8, 'big')

        encoded = encode_dict({
            'msg_type': 8,
            'mmsi': '219000001',
            'dac': 1,
            'fid': 27,
            'rtype': 4,  # Recommended route through ice
            'waycount': 1,
            'waypoints_data': waypoints_data,
        })
        decoded = decode(*encoded)

        assert isinstance(decoded, MessageType8Dac1Fid27)
        self.assertEqual(decoded.rtype, 4)
        self.assertEqual(decoded.waypoints, [{'lon': -70.5, 'lat': 42.3}])

    def test_empty_waypoints_region_yields_no_waypoints(self):
        """A header-only message decodes without raising."""
        decoded = MessageType8Dac1Fid27.create(mmsi='219000001')
        self.assertEqual(decoded.waypoints, [])

    def test_dispatch_is_registered_not_default(self):
        """DAC=1/FID=27 must route to the structured class, not the fallback."""
        decoded = MessageType8Dac1Fid27.create(mmsi='219000001')
        self.assertNotIsInstance(decoded, MessageType8Default)

    def test_encoded_length_is_exact_for_every_waypoint_count(self):
        # byte padding is at most 7 bits, so up to 9 stray bits can never add a 55-bit record
        for n in range(1, 17):
            with self.subTest(waypoints=n):
                data = _pack(n * _route_waypoint(-179.99998, -89.99998))
                msg = MessageType8Dac1Fid27.create(mmsi='219000001', waycount=n, waypoints_data=data)
                self.assertEqual(msg.to_bytes()[1], 117 + 55 * n)


class MessageType8Dac1Fid29Tests(unittest.TestCase):
    def test_text_description_decode(self):
        bits = _twos(8, 6)                                      # Message Type
        bits += _twos(0, 2)                                     # Repeat Indicator
        bits += _twos(123456789, 30)                            # Source MMSI
        bits += '00'                                            # Spare
        bits += _twos(1, 10)                                    # DAC
        bits += _twos(29, 6)                                    # FID
        bits += _twos(333, 10)                                 # Message Linkage ID
        description = "Lorem ipsum dolor sit amet consectetur adipiscing elit".upper()
        bits += _sixbit(description, len(description))

        decoded = decode(*_to_sentences(bits))

        self.assertEqual(decoded.mmsi, 123456789)
        self.assertEqual(decoded.dac, 1)
        self.assertEqual(decoded.fid, 29)
        self.assertEqual(decoded.linkage, 333)
        self.assertEqual(decoded.description, description)

    def test_text_description_encode(self):
        msg = MessageType8Dac1Fid29.create(
            mmsi=123456789,
            dac=1,
            fid=29,
            linkage=333,
            description="Hello, world!!",
        )

        encoded = encode_msg(msg)

        self.assertEqual(encoded, ['!AIVDO,1,1,,A,81mg=5@0GE=85<<?dPG?B<4QQ,0*54'])

        decoded = decode(*encoded)

        self.assertEqual(decoded.mmsi, 123456789)
        self.assertEqual(decoded.dac, 1)
        self.assertEqual(decoded.fid, 29)
        self.assertEqual(decoded.linkage, 333)
        self.assertEqual(decoded.description, "Hello, world!!".upper())

    def test_dispatch_is_registered_not_default(self):
        """DAC=1/FID=29 must route to the structured class, not the fallback."""
        decoded = MessageType8Dac1Fid29.create(mmsi='219000001')
        self.assertNotIsInstance(decoded, MessageType8Default)


# ---------------------------------------------------------------------------
# DAC=367, FID=33 -- US Environmental Message (release version 3)
# ---------------------------------------------------------------------------


def _us_env_header(**over) -> str:
    """Pack the fixed 56-bit US Environmental header (DAC=367/FID=33)."""
    bits = _twos(8, 6)                                  # Message ID
    bits += _twos(over.get('repeat', 0), 2)             # Repeat Indicator
    bits += _twos(over.get('mmsi', 366999707), 30)      # Source MMSI
    bits += '00'                                        # Spare
    bits += _twos(367, 10)                              # DAC
    bits += _twos(33, 6)                                # FI
    assert len(bits) == 56
    return bits


def _us_env_record_header(sensor: int, **over) -> str:
    """Pack the common 27-bit record header shared by every sensor type."""
    bits = _twos(sensor, 4)
    bits += _twos(over.get('day', 0), 5)
    bits += _twos(over.get('hour', 24), 5)
    bits += _twos(over.get('minute', 60), 6)
    bits += _twos(over.get('site', 0), 7)
    assert len(bits) == 27
    return bits


def _us_env_record(sensor: int, payload: str, **over) -> str:
    assert len(payload) == 85, len(payload)
    return _us_env_record_header(sensor, **over) + payload


def _us_site_location(version=3, lon=0.0, lat=0.0, precision=4, alt=0.0,
                      owner=0, timeout=0, **over) -> str:
    """Table 5: Sensor Site Location."""
    bits = _twos(version, 6)
    bits += _twos(round(lon * 600000), 28)
    bits += _twos(round(lat * 600000), 27)
    bits += _twos(precision, 3)
    bits += _twos(round(alt * 10), 12)
    bits += _twos(owner, 4)
    bits += _twos(timeout, 3)
    bits += '00'                                        # Spare
    return _us_env_record(0, bits, **over)


def _us_station_id(name='', **over) -> str:
    """Table 6: Station ID."""
    return _us_env_record(1, _sixbit(name, 14) + '0', **over)


def _us_wind(wspeed=122, wgust=122, wdir=360, wgustdir=360, sensortype=0,
             fwspeed=122, fwgust=122, fwdir=360, fday=0, fhour=24,
             fminute=60, duration=0, **over) -> str:
    """Table 8: Wind Report (10 minute averaging window)."""
    bits = _twos(wspeed, 7) + _twos(wgust, 7)
    bits += _twos(wdir, 9) + _twos(wgustdir, 9)
    bits += _twos(sensortype, 3)
    bits += _twos(fwspeed, 7) + _twos(fwgust, 7) + _twos(fwdir, 9)
    bits += _twos(fday, 5) + _twos(fhour, 5) + _twos(fminute, 6)
    bits += _twos(duration, 8)
    bits += '000'                                       # Spare
    return _us_env_record(2, bits, **over)


def _us_wind_v2(wspeed=122, wgust=122, wdir=360, averaging_time=0,
                sensortype=0, fwspeed=122, fwgust=122, fwdir=360,
                fhour=24, fminute=60, duration=0, **over) -> str:
    """Table 18: Wind Report v2 (configurable averaging window)."""
    bits = _twos(wspeed, 7) + _twos(wgust, 7) + _twos(wdir, 9)
    bits += _twos(averaging_time, 6)
    bits += _twos(sensortype, 3)
    bits += _twos(fwspeed, 7) + _twos(fwgust, 7) + _twos(fwdir, 9)
    bits += _twos(fhour, 5) + _twos(fminute, 6)
    bits += _twos(duration, 8)
    bits += '0' * 11                                    # Spare
    return _us_env_record(11, bits, **over)


def _us_water_level(absolute=False, level=0.0, leveltrend=3, datum=14,
                    sensortype=0, fabsolute=False, flevel=0.0, fday=0,
                    fhour=24, fminute=60, duration=0, **over) -> str:
    """Table 9: Tide/River Stage."""
    bits = _twos(int(absolute), 1)
    bits += _twos(round(level * 100), 16)
    bits += _twos(leveltrend, 2) + _twos(datum, 5) + _twos(sensortype, 3)
    bits += _twos(int(fabsolute), 1)
    bits += _twos(round(flevel * 100), 16)
    bits += _twos(fday, 5) + _twos(fhour, 5) + _twos(fminute, 6)
    bits += _twos(duration, 8)
    bits += '0' * 17                                    # Spare
    return _us_env_record(3, bits, **over)


def _us_current_2d(currents, sensortype=0, **over) -> str:
    """Table 10: 2D Vertical Current Profile; three (speed, dir, level)."""
    bits = ''
    for speed, direction, level in currents:
        bits += _twos(round(speed * 10), 8) + _twos(direction, 9) + _twos(level, 9)
    bits += _twos(sensortype, 3)
    bits += '0000'                                      # Spare
    return _us_env_record(4, bits, **over)


def _us_current_3d(currents, sensortype=0, **over) -> str:
    """Table 11: 3D Vertical Current Profile; two (north, east, up, level)."""
    bits = ''
    for north, east, up, level in currents:
        bits += _twos(round(north * 10), 9)
        bits += _twos(round(east * 10), 9)
        bits += _twos(round(up * 10), 9)
        bits += _twos(level, 9)
    bits += _twos(sensortype, 3)
    bits += '0' * 10                                    # Spare
    return _us_env_record(5, bits, **over)


def _us_current_horizontal(bearing, readings, sensortype=0, **over) -> str:
    """Table 12: Horizontal Current Profile; two readings on one bearing."""
    bits = _twos(bearing, 9)
    for distance, speed, direction, level in readings:
        bits += _twos(distance, 9)
        bits += _twos(round(speed * 10), 8)
        bits += _twos(direction, 9)
        bits += _twos(level, 9)
    bits += _twos(sensortype, 3)
    bits += '000'                                       # Spare
    return _us_env_record(6, bits, **over)


def _us_sea_state(swheight=0.0, swperiod=61, swelldir=360, seastate=13,
                  swelltype=0, watertemp=-10.0, watertempdepth=0.0,
                  depthtype=0, waveheight=0.0, waveperiod=61, wavedir=360,
                  wavetype=0, salinity=0.0, **over) -> str:
    """Table 13: Sea State."""
    bits = _twos(round(swheight * 10), 8) + _twos(swperiod, 6) + _twos(swelldir, 9)
    bits += _twos(seastate, 4) + _twos(swelltype, 3)
    bits += _twos(round((watertemp + 10.0) * 10), 10)
    bits += _twos(round(watertempdepth * 10), 7) + _twos(depthtype, 3)
    bits += _twos(round(waveheight * 10), 8) + _twos(waveperiod, 6) + _twos(wavedir, 9)
    bits += _twos(wavetype, 3)
    bits += _twos(round(salinity * 10), 9)
    return _us_env_record(7, bits, **over)


def _us_salinity(watertemp=-10.0, conductivity=0.0, pressure=0.0,
                 salinity=0.0, salinitytype=0, sensortype=0, **over) -> str:
    """Table 15: Salinity."""
    bits = _twos(round((watertemp + 10.0) * 10), 10)
    bits += _twos(round(conductivity * 100), 10)
    bits += _twos(round(pressure * 10), 16)
    bits += _twos(round(salinity * 10), 9)
    bits += _twos(salinitytype, 2) + _twos(sensortype, 3)
    bits += '0' * 35                                    # Spare
    return _us_env_record(8, bits, **over)


def _us_weather(temperature=0.0, sensortype=0, preciptype=3, visibility=0.0,
                dewpoint=-20.0, dewtype=0, pressure=403, pressuretend=3,
                pressuretype=0, salinity=0.0, **over) -> str:
    """Table 16: Weather."""
    bits = _twos(round(temperature * 10), 11) + _twos(sensortype, 3)
    bits += _twos(preciptype, 2)
    bits += _twos(round(visibility * 10), 8)
    bits += _twos(round((dewpoint + 20.0) * 10), 10) + _twos(dewtype, 3)
    bits += _twos(pressure, 9) + _twos(pressuretend, 2) + _twos(pressuretype, 3)
    bits += _twos(round(salinity * 10), 9)
    bits += '0' * 25                                    # Spare
    return _us_env_record(9, bits, **over)


def _us_airgap(airdraught=0.0, airgap=0.0, gaptrend=3, fairgap=0.0, fday=0,
               fhour=24, fminute=60, sensortype=0, **over) -> str:
    """Table 17: Air Gap / Air Draught."""
    bits = _twos(round(airdraught * 100), 13)
    bits += _twos(round(airgap * 100), 13)
    bits += _twos(gaptrend, 2)
    bits += _twos(round(fairgap * 100), 13)
    bits += _twos(fday, 5) + _twos(fhour, 5) + _twos(fminute, 6)
    bits += _twos(sensortype, 3)
    bits += '0' * 25                                    # Spare
    return _us_env_record(10, bits, **over)


def _pack_us_env_reports(bits: str) -> bytes:
    """Left-align a run of 112-bit sensor records into whole bytes."""
    padded = bits + '0' * (-len(bits) % 8)
    return int(padded, 2).to_bytes(len(padded) // 8, 'big')


class MessageType8Dac367Fid33Tests(unittest.TestCase):
    """US Environmental Message. DAC=367, FID=33."""

    def test_dispatch_and_header(self):
        """The (DAC, FID) pair routes to the structured class."""
        bits = _us_env_header(mmsi=3669739) + _us_station_id(name='BUOY42')
        self.assertEqual(len(bits), 168)

        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac367Fid33)
        self.assertNotIsInstance(decoded, MessageType8Default)
        self.assertEqual(decoded.msg_type, 8)
        self.assertEqual(decoded.repeat, 0)
        self.assertEqual(decoded.mmsi, 3669739)
        self.assertEqual(decoded.dac, 367)
        self.assertEqual(decoded.fid, 33)

        report = decoded.reports[0]
        self.assertEqual(report['sensor'], 1)
        self.assertEqual(report['sensor_str'], 'station_id')
        self.assertEqual(report['name'], 'BUOY42')

    def test_site_location_report(self):
        """Table 5: version and precision fields, signed lat/lon/altitude."""
        bits = _us_env_header() + _us_site_location(
            version=3, lon=-70.5, lat=42.3, precision=4, alt=-12.5,
            owner=1, timeout=3, day=15, hour=12, minute=30, site=5,
        )

        # !AIVDM,1,1,,A,85MwpViKp@Nip:7cm6l1PlBPWhHd,0*27
        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac367Fid33)
        self.assertEqual(decoded.mmsi, 366999707)

        report = decoded.reports[0]
        self.assertEqual(report['sensor'], 0)
        self.assertEqual(report['sensor_str'], 'site_location')
        self.assertEqual(report['day'], 15)
        self.assertEqual(report['hour'], 12)
        self.assertEqual(report['minute'], 30)
        self.assertEqual(report['site'], 5)
        self.assertEqual(report['version'], 3)
        self.assertEqual(report['lon'], -70.5)
        self.assertEqual(report['lat'], 42.3)
        self.assertEqual(report['precision'], 4)
        self.assertEqual(report['alt'], -12.5)
        self.assertEqual(report['owner'], 1)
        self.assertEqual(report['timeout'], 3)

    def test_site_location_altitude_extremes(self):
        """Altitude is signed with a +-200 m range in 0.1 m steps."""
        for alt in (-200.0, -0.1, 0.0, 200.0):
            bits = _us_env_header() + _us_site_location(alt=alt)
            decoded = decode(*_to_sentences(bits))
            assert isinstance(decoded, MessageType8Dac367Fid33)
            self.assertEqual(decoded.reports[0]['alt'], alt)

    def test_wind_report(self):
        """Table 8: 10 minute averages plus a forecast and its valid time."""
        bits = _us_env_header() + _us_wind(
            wspeed=12, wgust=18, wdir=270, wgustdir=280, sensortype=2,
            fwspeed=10, fwgust=15, fwdir=275, fday=16, fhour=14, fminute=0,
            duration=60, day=16, hour=13, minute=45, site=9,
        )
        # !AIVDM,1,1,,A,85MwpViKpBPnlB<9@r<8D?RL707P,0*01
        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac367Fid33)
        report = decoded.reports[0]
        self.assertEqual(report['sensor'], 2)
        self.assertEqual(report['sensor_str'], 'wind')
        self.assertEqual(report['site'], 9)
        self.assertEqual(report['wspeed'], 12)
        self.assertEqual(report['wgust'], 18)
        self.assertEqual(report['wdir'], 270)
        self.assertEqual(report['wgustdir'], 280)
        self.assertEqual(report['sensortype'], 2)
        self.assertEqual(report['fwspeed'], 10)
        self.assertEqual(report['fwgust'], 15)
        self.assertEqual(report['fwdir'], 275)
        self.assertEqual(report['fday'], 16)
        self.assertEqual(report['fhour'], 14)
        self.assertEqual(report['fminute'], 0)
        self.assertEqual(report['duration'], 60)

    def test_wind_v2_report(self):
        """Table 18: averaging time replaces the gust direction."""
        bits = _us_env_header() + _us_wind_v2(
            wspeed=33, wgust=41, wdir=95, averaging_time=2, sensortype=5,
            fwspeed=30, fwgust=38, fwdir=100, fhour=7, fminute=15,
            duration=255,
        )
        # !AIVDM,1,1,,A,85MwpViKpK1Sh0QDUt:WTiT>OwP0,0*42
        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac367Fid33)
        report = decoded.reports[0]
        self.assertEqual(report['sensor'], 11)
        self.assertEqual(report['sensor_str'], 'wind_v2')
        self.assertEqual(report['wspeed'], 33)
        self.assertEqual(report['wgust'], 41)
        self.assertEqual(report['wdir'], 95)
        self.assertEqual(report['averaging_time'], 2)
        self.assertEqual(report['sensortype'], 5)
        self.assertEqual(report['fwspeed'], 30)
        self.assertEqual(report['fwgust'], 38)
        self.assertEqual(report['fwdir'], 100)
        self.assertEqual(report['fhour'], 7)
        self.assertEqual(report['fminute'], 15)
        self.assertEqual(report['duration'], 255)
        self.assertNotIn('wgustdir', report)
        self.assertNotIn('fday', report)

    def test_water_level_report(self):
        """Table 9: signed centimetre levels plus a forecast level."""
        bits = _us_env_header() + _us_water_level(
            absolute=True, level=1.23, leveltrend=1, datum=6, sensortype=2,
            fabsolute=False, flevel=-4.56, fday=2, fhour=3, fminute=4,
            duration=30,
        )

        # !AIVDM,1,1,,A,85MwpViKpC1Sh107e<WtL268?000,0*1F
        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac367Fid33)
        report = decoded.reports[0]
        self.assertEqual(report['sensor'], 3)
        self.assertEqual(report['sensor_str'], 'water_level')
        self.assertTrue(report['absolute'])
        self.assertEqual(report['level'], 1.23)
        self.assertEqual(report['leveltrend'], 1)
        self.assertEqual(report['datum'], 6)
        self.assertEqual(report['sensortype'], 2)
        self.assertFalse(report['fabsolute'])
        self.assertEqual(report['flevel'], -4.56)
        self.assertEqual(report['fday'], 2)
        self.assertEqual(report['fhour'], 3)
        self.assertEqual(report['fminute'], 4)
        self.assertEqual(report['duration'], 30)

    def test_current_2d_report(self):
        """Table 10: three independent (speed, direction, level) triples."""
        bits = _us_env_header() + _us_current_2d(
            [(1.2, 90, 5), (2.4, 180, 10), (24.5, 359, 360)], sensortype=1,
        )

        # !AIVDM,1,1,,A,85MwpViKpD1Sh065`2S2l1GcIs@@,0*68
        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac367Fid33)
        report = decoded.reports[0]
        self.assertEqual(report['sensor'], 4)
        self.assertEqual(report['sensor_str'], 'current_2d')
        self.assertEqual(report['cspeed1'], 1.2)
        self.assertEqual(report['cdir1'], 90)
        self.assertEqual(report['cdepth1'], 5)
        self.assertEqual(report['cspeed2'], 2.4)
        self.assertEqual(report['cdir2'], 180)
        self.assertEqual(report['cdepth2'], 10)
        self.assertEqual(report['cspeed3'], 24.5)
        self.assertEqual(report['cdir3'], 359)
        self.assertEqual(report['cdepth3'], 360)
        self.assertEqual(report['sensortype'], 1)

    def test_current_3d_report_signed_components(self):
        """Table 11: north/east/up components are signed 9 bit values."""
        bits = _us_env_header() + _us_current_3d(
            [(-25.0, 25.0, -0.3, 12), (1.5, -2.5, 0.0, 361)], sensortype=4,
        )
        # !AIVDM,1,1,,A,85MwpViKpE1Sh11Wmw@H3w>0;C00,0*5D
        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac367Fid33)
        report = decoded.reports[0]
        self.assertEqual(report['sensor'], 5)
        self.assertEqual(report['sensor_str'], 'current_3d')
        self.assertEqual(report['cnorth1'], -25.0)
        self.assertEqual(report['ceast1'], 25.0)
        self.assertEqual(report['cup1'], -0.3)
        self.assertEqual(report['cdepth1'], 12)
        self.assertEqual(report['cnorth2'], 1.5)
        self.assertEqual(report['ceast2'], -2.5)
        self.assertEqual(report['cup2'], 0.0)
        self.assertEqual(report['cdepth2'], 361)
        self.assertEqual(report['sensortype'], 4)

    def test_horizontal_current_report(self):
        """Table 12: one shared bearing, two readings along it."""
        bits = _us_env_header() + _us_current_horizontal(
            45, [(100, 1.5, 90, 5), (200, 2.0, 95, 10)], sensortype=2,
        )
        # !AIVDM,1,1,,A,85MwpViKpF1Sh0;C87U`2dPD;p:@,0*28
        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac367Fid33)
        report = decoded.reports[0]
        self.assertEqual(report['sensor'], 6)
        self.assertEqual(report['sensor_str'], 'current_horizontal')
        self.assertEqual(report['bearing'], 45)
        self.assertEqual(report['distance1'], 100)
        self.assertEqual(report['speed1'], 1.5)
        self.assertEqual(report['direction1'], 90)
        self.assertEqual(report['depth1'], 5)
        self.assertEqual(report['distance2'], 200)
        self.assertEqual(report['speed2'], 2.0)
        self.assertEqual(report['direction2'], 95)
        self.assertEqual(report['depth2'], 10)
        self.assertEqual(report['sensortype'], 2)

    def test_sea_state_report(self):
        """Table 13: water temperature is an unsigned code offset by -10 C."""
        bits = _us_env_header() + _us_sea_state(
            swheight=1.5, swperiod=8, swelldir=200, seastate=4, swelltype=1,
            watertemp=17.5, watertempdepth=1.2, depthtype=2, waveheight=2.1,
            waveperiod=6, wavedir=210, wavetype=3, salinity=35.1,
        )
        # !AIVDM,1,1,,A,85MwpViKpG1Sh07T<Q2RHi2`kBMO,0*2E
        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac367Fid33)
        report = decoded.reports[0]
        self.assertEqual(report['sensor'], 7)
        self.assertEqual(report['sensor_str'], 'sea_state')
        self.assertEqual(report['swheight'], 1.5)
        self.assertEqual(report['swperiod'], 8)
        self.assertEqual(report['swelldir'], 200)
        self.assertEqual(report['seastate'], 4)
        self.assertEqual(report['swelltype'], 1)
        self.assertEqual(report['watertemp'], 17.5)
        self.assertEqual(report['watertempdepth'], 1.2)
        self.assertEqual(report['depthtype'], 2)
        self.assertEqual(report['waveheight'], 2.1)
        self.assertEqual(report['waveperiod'], 6)
        self.assertEqual(report['wavedir'], 210)
        self.assertEqual(report['wavetype'], 3)
        self.assertEqual(report['salinity'], 35.1)

    def test_sea_state_negative_water_temperature(self):
        """The -10.0 C floor of the offset temperature scale decodes."""
        bits = _us_env_header() + _us_sea_state(watertemp=-10.0)
        decoded = decode(*_to_sentences(bits))
        assert isinstance(decoded, MessageType8Dac367Fid33)
        self.assertEqual(decoded.reports[0]['watertemp'], -10.0)

    def test_salinity_report(self):
        """Table 15: 0.01 S/m conductivity and 0.1 decibar pressure."""
        bits = _us_env_header() + _us_salinity(
            watertemp=12.3, conductivity=4.25, pressure=1234.5, salinity=35.0,
            salinitytype=1, sensortype=2,
        )
        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac367Fid33)
        report = decoded.reports[0]
        self.assertEqual(report['sensor'], 8)
        self.assertEqual(report['sensor_str'], 'salinity')
        self.assertEqual(report['watertemp'], 12.3)
        self.assertEqual(report['conductivity'], 4.25)
        self.assertEqual(report['pressure'], 1234.5)
        self.assertEqual(report['salinity'], 35.0)
        self.assertEqual(report['salinitytype'], 1)
        self.assertEqual(report['sensortype'], 2)

    def test_weather_report(self):
        """Table 16: signed air temperature, dew point offset by -20 C."""
        bits = _us_env_header() + _us_weather(
            temperature=-5.4, sensortype=1, preciptype=1, visibility=12.5,
            dewpoint=-7.5, dewtype=2, pressure=214, pressuretend=2,
            pressuretype=1, salinity=30.2,
        )
        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac367Fid33)
        report = decoded.reports[0]
        self.assertEqual(report['sensor'], 9)
        self.assertEqual(report['sensor_str'], 'weather')
        self.assertEqual(report['temperature'], -5.4)
        self.assertEqual(report['sensortype'], 1)
        self.assertEqual(report['preciptype'], 1)
        self.assertEqual(report['visibility'], 12.5)
        self.assertEqual(report['dewpoint'], -7.5)
        self.assertEqual(report['dewtype'], 2)
        # Raw code: 214 is 1013 hPa on the spec's 800 hPa offset scale.
        self.assertEqual(report['pressure'], 214)
        self.assertEqual(report['pressure_hpa'], 1013)
        self.assertEqual(report['pressuretend'], 2)
        self.assertEqual(report['pressuretype'], 1)
        self.assertEqual(report['salinity'], 30.2)

    def test_pressure_out_of_bounds(self):
        pressure_sentinels = [
            (0, None),
            (1, 800),
            (401, 1200),
            (402, None),
            (403, None),
            (511, None),
        ]
        for pressure, pressure_hpa in pressure_sentinels:
            bits = _us_env_header() + _us_weather(
                temperature=-5.4, sensortype=1, preciptype=1, visibility=12.5,
                dewpoint=-7.5, dewtype=2, pressure=pressure, pressuretend=2,
                pressuretype=1, salinity=30.2,
            )
            decoded = decode(*_to_sentences(bits))
            self.assertEqual(decoded.reports[0]['pressure'], pressure)
            self.assertEqual(decoded.reports[0]['pressure_hpa'], pressure_hpa)

    def test_airgap_report(self):
        """Table 17: centimetre steps plus a sensor data description."""
        bits = _us_env_header() + _us_airgap(
            airdraught=25.50, airgap=30.10, gaptrend=1, fairgap=29.90,
            fday=5, fhour=6, fminute=7, sensortype=4,
        )
        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac367Fid33)
        report = decoded.reports[0]
        self.assertEqual(report['sensor'], 10)
        self.assertEqual(report['sensor_str'], 'airgap')
        self.assertEqual(report['airdraught'], 25.50)
        self.assertEqual(report['airgap'], 30.10)
        self.assertEqual(report['gaptrend'], 1)
        self.assertEqual(report['fairgap'], 29.90)
        self.assertEqual(report['fday'], 5)
        self.assertEqual(report['fhour'], 6)
        self.assertEqual(report['fminute'], 7)
        self.assertEqual(report['sensortype'], 4)

    def test_reserved_sensor_types_kept_raw(self):
        """Types 12-15 are reserved, so the payload is not guessed at."""
        for sensor in (12, 13, 14, 15):
            # !AIVDM,1,1,,A,85MwpViKpL1Sh0000000000000?W,0*7B
            # !AIVDM,1,1,,A,85MwpViKpM1Sh0000000000000?W,0*7A
            # !AIVDM,1,1,,A,85MwpViKpN1Sh0000000000000?W,0*79
            # !AIVDM,1,1,,A,85MwpViKpO1Sh0000000000000?W,0*78
            bits = _us_env_header() + _us_env_record(sensor, _twos(999, 85))
            decoded = decode(*_to_sentences(bits))
            assert isinstance(decoded, MessageType8Dac367Fid33)
            report = decoded.reports[0]
            self.assertEqual(report['sensor'], sensor)
            self.assertEqual(report['sensor_str'], 'reserved')
            self.assertEqual(report['data'], 999)

    def test_single_and_maximum_report_counts(self):
        """1 report is the minimum (168 bits) and 8 the maximum (952 bits)."""
        bits = _us_env_header() + _us_station_id(name='A')
        self.assertEqual(len(bits), 168)
        decoded = decode(*_to_sentences(bits))
        assert isinstance(decoded, MessageType8Dac367Fid33)
        self.assertEqual(len(decoded.reports), 1)

        bits = _us_env_header()
        for i in range(8):
            bits += _us_site_location(lon=1.0 * i, lat=2.0 * i, site=i)
        self.assertEqual(len(bits), 952)
        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac367Fid33)
        self.assertEqual(len(decoded.reports), 8)
        self.assertEqual(decoded.reports[7]['lon'], 7.0)
        self.assertEqual(decoded.reports[7]['lat'], 14.0)
        self.assertEqual(decoded.reports[7]['site'], 7)

    def test_mixed_report_types_decode_independently(self):
        """Records of different types in one message keep their own layouts."""
        bits = _us_env_header(mmsi=366999707)
        bits += _us_site_location(lon=-122.4, lat=37.8, day=1, hour=2,
                                  minute=3, site=1)
        bits += _us_station_id(name='SF PIER', site=1)
        bits += _us_wind(wspeed=7, wdir=180, site=1)
        bits += _us_airgap(airgap=45.0, site=2)

        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac367Fid33)
        reports = decoded.reports
        self.assertEqual(len(reports), 4)
        self.assertEqual([r['sensor_str'] for r in reports],
                         ['site_location', 'station_id', 'wind', 'airgap'])
        self.assertEqual(reports[0]['lat'], 37.8)
        self.assertEqual(reports[1]['name'], 'SF PIER')
        self.assertEqual(reports[2]['wdir'], 180)
        self.assertEqual(reports[3]['airgap'], 45.0)

    def test_not_available_defaults(self):
        """The N/A sentinels from the spec tables are passed through."""
        bits = _us_env_header() + _us_wind()

        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac367Fid33)
        report = decoded.reports[0]
        self.assertEqual(report['day'], 0)
        self.assertEqual(report['hour'], 24)
        self.assertEqual(report['minute'], 60)
        self.assertEqual(report['wspeed'], 122)
        self.assertEqual(report['wgust'], 122)
        self.assertEqual(report['wdir'], 360)
        self.assertEqual(report['wgustdir'], 360)
        self.assertEqual(report['duration'], 0)

    def test_empty_reports_region_yields_no_reports(self):
        """A header-only message decodes without raising."""
        decoded = MessageType8Dac367Fid33.create(mmsi='219000001')
        self.assertEqual(decoded.reports, [])

    def test_partial_record_is_ignored(self):
        """A truncated trailing record must not be half-decoded."""
        data = _pack_us_env_reports(_us_station_id(name='X'))[:10]
        decoded = MessageType8Dac367Fid33.create(mmsi=1, reports_data=data)
        self.assertEqual(decoded.reports, [])

    def test_encode_decode_round_trip(self):
        """Build a message with create()/encode_msg() and read it back."""
        records = _us_wind(wspeed=8, wgust=11, wdir=90, wgustdir=95,
                           day=3, hour=4, minute=5, site=2)
        records += _us_water_level(level=2.5, leveltrend=0, datum=0, site=2)
        reports_data = _pack_us_env_reports(records)

        encoded = encode_msg(MessageType8Dac367Fid33.create(
            mmsi='219000001', reports_data=reports_data,
        ))
        decoded = decode(*[part.encode() for part in encoded])

        assert isinstance(decoded, MessageType8Dac367Fid33)
        self.assertEqual(decoded.mmsi, 219000001)
        self.assertEqual(decoded.dac, 367)
        self.assertEqual(decoded.fid, 33)
        reports = decoded.reports
        self.assertEqual(len(reports), 2)
        self.assertEqual(reports[0]['wspeed'], 8)
        self.assertEqual(reports[0]['wgust'], 11)
        self.assertEqual(reports[0]['wdir'], 90)
        self.assertEqual(reports[0]['site'], 2)
        self.assertEqual(reports[1]['level'], 2.5)
        self.assertEqual(reports[1]['datum'], 0)

    def test_encode_dict_round_trip(self):
        """The (dac, fid) pair routes through encode_dict as well."""
        reports_data = _pack_us_env_reports(_us_station_id(name='NOAA 1'))
        encoded = encode_dict({
            'msg_type': 8,
            'mmsi': '219000001',
            'dac': 367,
            'fid': 33,
            'reports_data': reports_data,
        })
        decoded = decode(*[part.encode() for part in encoded])

        assert isinstance(decoded, MessageType8Dac367Fid33)
        self.assertEqual(decoded.dac, 367)
        self.assertEqual(decoded.fid, 33)
        self.assertEqual(decoded.reports[0]['name'], 'NOAA 1')

# ---------------------------------------------------------------------------
# River Information Systems (Inland AIS, DAC=200) and USCG Area Notice
# ---------------------------------------------------------------------------


def _ris_header_type_8(fid: int) -> str:
    """Pack the fixed 56-bit binary broadcast header for DAC=200."""
    bits = _twos(8, 6) + _twos(0, 2) + _twos(366999910, 30)
    bits += '00' + _twos(200, 10) + _twos(fid, 6)
    assert len(bits) == 56
    return bits


def _ris_location(country='AT', location='LHB', section='01010',
                  terminal='N1', hectometre='12345') -> str:
    """Pack the 120-bit RIS location block plus the 32-bit reserved region."""
    bits = '0' * 32  # reserved
    bits += _sixbit(country, 2)           # UN country code
    bits += _sixbit(location, 3)          # UN location code
    bits += _sixbit(section, 5)           # fairway section number
    bits += _sixbit(terminal, 5)          # terminal code
    bits += _sixbit(hectometre, 5)        # fairway hectometre
    assert len(bits) == 152
    return bits


def _pack_convoy_barges(barges) -> bytes:
    """Pack (eni, load_condition) tuples into 29-bit barge records."""
    bits = ''
    for eni, load_condition in barges:
        bits += _twos(eni, 27) + _twos(load_condition, 2)
    return _pack(bits)


def _convoy_bits(barges, version=0, formation=0) -> str:
    """Pack a full convoy message (DAC=200, FID=11).

    56-bit binary broadcast header, 3-bit version indicator, 9-bit
    formation code and one 29-bit record per barge.
    """
    bits = _ris_header_type_8(11)
    bits += _twos(version, 3) + _twos(formation, 9)
    for eni, load_condition in barges:
        bits += _twos(eni, 27) + _twos(load_condition, 2)
    return bits


def _uscg_area_notice_header(**over) -> str:
    """Pack the fixed 111-bit USCG Area Notice header (DAC=366/FID=22)."""
    bits = _twos(8, 6)                                  # Message Type
    bits += _twos(over.get('repeat', 0), 2)             # Repeat Indicator
    bits += _twos(over.get('mmsi', 366999707), 30)      # Source MMSI
    bits += '00'                                        # Spare
    bits += _twos(366, 10)                              # DAC
    bits += _twos(22, 6)                                # FID
    bits += _twos(over.get('linkage', 42), 10)          # Message Linkage ID
    bits += _twos(over.get('notice_type', 10), 7)      # Notice Description
    bits += _twos(over.get('month', 7), 4)              # Month (UTC)
    bits += _twos(over.get('day', 26), 5)               # Day (UTC)
    bits += _twos(over.get('hour', 14), 5)              # Hour (UTC)
    bits += _twos(over.get('minute', 27), 6)            # Minute (UTC)
    bits += _twos(over.get('duration', 120), 18)        # Duration in minutes
    assert len(bits) == 111
    return bits


def _uscg_sub_circle(lon, lat, radius, scale=0, precision=4) -> str:
    bits = _twos(0, 3) + _twos(scale, 2)
    bits += _twos(round(lon * 600000), 28) + _twos(round(lat * 600000), 27)
    bits += _twos(precision, 3) + _twos(radius, 12) + '0' * 15
    assert len(bits) == 90
    return bits


def _uscg_sub_rectangle(lon, lat, east, north, orientation, scale=0) -> str:
    bits = _twos(1, 3) + _twos(scale, 2)
    bits += _twos(round(lon * 600000), 28) + _twos(round(lat * 600000), 27)
    bits += _twos(east, 8) + _twos(north, 8) + _twos(orientation, 9) + '0' * 5
    assert len(bits) == 90
    return bits


def _uscg_sub_sector(lon, lat, radius, left, right, scale=0) -> str:
    bits = _twos(2, 3) + _twos(scale, 2)
    bits += _twos(round(lon * 600000), 28) + _twos(round(lat * 600000), 27)
    bits += _twos(radius, 12) + _twos(left, 9) + _twos(right, 9)
    assert len(bits) == 90
    return bits


def _uscg_sub_waypoints(shape, points, scale=0) -> str:
    """Polyline (shape 3) or polygon (shape 4): four (bearing, distance) pairs.

    Bearings are given in degrees and encoded in half-degree steps
    (0-719 raw, 720 = not available); distances in metres.
    """
    bits = _twos(shape, 3) + _twos(scale, 2)
    for bearing, distance in points:
        bits += _twos(round(bearing * 2), 10) + _twos(distance, 11)
    bits += '0'
    assert len(bits) == 90
    return bits


def _uscg_sub_text(text) -> str:
    bits = _twos(5, 3) + _sixbit(text, 14) + '0' * 3
    assert len(bits) == 90
    return bits


class MessageType8Dac200Fid11Tests(unittest.TestCase):
    """Convoy message (Inland AIS). DAC=200, FID=11."""

    def test_bit_layout_matches_spec(self):
        """68-bit header followed by barge records of 29 bits each."""
        bits = _ris_header_type_8(11)
        bits += _twos(0, 3)                        # version indicator
        bits += _twos(263, 9)                      # formation code
        bits += _twos(11111111, 27) + _twos(1, 2)  # barge 1: loaded
        bits += _twos(23456789, 27) + _twos(2, 2)  # barge 2: unloaded
        self.assertEqual(len(bits), 126)

        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac200Fid11)
        self.assertEqual(decoded.mmsi, 366999910)
        self.assertEqual(decoded.dac, 200)
        self.assertEqual(decoded.fid, 11)
        self.assertEqual(decoded.version_indicator, 0)
        self.assertEqual(decoded.formation_code, 263)
        self.assertEqual(decoded.barges, [
            {'eni': 11111111, 'load_condition': 1, 'load_condition_str': 'loaded'},
            {'eni': 23456789, 'load_condition': 2, 'load_condition_str': 'unloaded'},
        ])

    def test_all_four_load_conditions(self):
        """0-3 decode with their description from the registration."""
        expected = ('unknown', 'loaded', 'unloaded', 'loaded with dangerous cargo')
        for condition, expected_str in enumerate(expected):
            decoded = decode(*_to_sentences(_convoy_bits([(99012345, condition)])))
            self.assertEqual(decoded.barges[0]['load_condition'], condition)
            self.assertEqual(decoded.barges[0]['load_condition_str'], expected_str)

    def test_single_and_maximum_barge_counts(self):
        """1 through 10 barges must all survive an encode/decode round trip."""
        pool = [(11111111 + i, i % 4) for i in range(10)]
        for count in range(1, 11):
            encoded = encode_msg(MessageType8Dac200Fid11.create(
                mmsi='366999910', formation_code=16,
                barge_data=_pack_convoy_barges(pool[:count]),
            ))
            decoded = decode(*[part.encode() for part in encoded])
            assert isinstance(decoded, MessageType8Dac200Fid11)
            self.assertEqual(len(decoded.barges), count, f'count={count}')
            self.assertEqual(decoded.barges[count - 1]['eni'], 11111111 + count - 1)

    def test_caps_at_ten_barges(self):
        """An over-long region must not yield more than ten barges."""
        barges = [(11111111 + i, i % 4) for i in range(12)]
        decoded = MessageType8Dac200Fid11.create(
            mmsi='366999910', barge_data=_pack_convoy_barges(barges),
        )
        self.assertEqual(len(decoded.barges), 10)

    def test_empty_region_yields_no_barges(self):
        self.assertEqual(MessageType8Dac200Fid11.create(mmsi=1, barge_data=b'').barges, [])

    def test_partial_record_is_ignored(self):
        """Fewer than 29 bits of region do not form a barge record."""
        decoded = MessageType8Dac200Fid11.create(mmsi=1, barge_data=_pack('1' * 24))
        self.assertEqual(decoded.barges, [])

    def test_not_available_eni_is_kept(self):
        """An ENI of 0 means the barge entry is not used, but is kept as-is."""
        decoded = decode(*_to_sentences(_convoy_bits([(0, 0), (99012345, 1)])))
        self.assertEqual(decoded.barges[0], {
            'eni': 0, 'load_condition': 0, 'load_condition_str': 'unknown',
        })
        self.assertEqual(decoded.barges[1]['eni'], 99012345)

    def test_encode_dict_round_trip(self):
        """The (dac, fid) pair routes through encode_dict as well."""
        encoded = encode_dict({
            'msg_type': 8,
            'mmsi': '366999910',
            'dac': 200,
            'fid': 11,
            'version_indicator': 0,
            'formation_code': 263,
            'barge_data': _pack_convoy_barges([(11111111, 1), (23456789, 3)]),
        })
        decoded = decode(*[part.encode() for part in encoded])

        assert isinstance(decoded, MessageType8Dac200Fid11)
        self.assertEqual(decoded.formation_code, 263)
        self.assertEqual(decoded.barges, [
            {'eni': 11111111, 'load_condition': 1, 'load_condition_str': 'loaded'},
            {'eni': 23456789, 'load_condition': 3, 'load_condition_str': 'loaded with dangerous cargo'},
        ])

    def test_asdict_encode_dict_round_trip(self):
        """decode(...).asdict() re-encodes to the same barge records."""
        decoded = decode(*_to_sentences(_convoy_bits(
            [(11111111, 1), (23456789, 3)], formation=7,
        )))
        re_encoded = encode_dict(decoded.asdict())
        re_decoded = decode(*[part.encode() for part in re_encoded])

        assert isinstance(re_decoded, MessageType8Dac200Fid11)
        self.assertEqual(re_decoded.formation_code, 7)
        self.assertEqual(re_decoded.barges, decoded.barges)

    def test_field_length_bit_length(self):
        """56-bit header + 12 bits version/formation + 10 * 29 bits of barges."""
        tot = sum(f.metadata['width'] for f in MessageType8Dac200Fid11.fields())
        self.assertEqual(tot, 358)


class MessageType8Dac200Fid21Tests(unittest.TestCase):
    """ETA at Lock/Bridge/Terminal Report (Inland AIS). DAC=200, FID=21."""

    def test_bit_layout_matches_spec(self):
        """248 bits total: header + 32 reserved + location + ETA + tail."""
        bits = _ris_header_type_8(21)
        bits += _ris_location()
        bits += _twos(11, 4) + _twos(26, 5) + _twos(13, 5) + _twos(37, 6)  # ETA
        bits += _twos(2, 3)          # tugboats
        bits += _twos(999, 12)       # air draught in 1/100 m
        bits += '0' * 5             # spare
        self.assertEqual(len(bits), 248)

        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac200Fid21)
        self.assertEqual(decoded.mmsi, 366999910)
        self.assertEqual(decoded.dac, 200)
        self.assertEqual(decoded.fid, 21)
        self.assertEqual(decoded.country, 'AT')
        self.assertEqual(decoded.location, 'LHB')
        self.assertEqual(decoded.section, '01010')
        self.assertEqual(decoded.terminal, 'N1')
        self.assertEqual(decoded.hectometre, '12345')
        self.assertEqual(decoded.eta_month, 11)
        self.assertEqual(decoded.eta_day, 26)
        self.assertEqual(decoded.eta_hour, 13)
        self.assertEqual(decoded.eta_minute, 37)
        self.assertEqual(decoded.tugboats, 2)
        self.assertEqual(decoded.air_draught, 9.99)

    def test_not_available_defaults(self):
        bits = _ris_header_type_8(21) + _ris_location()
        bits += _twos(0, 4) + _twos(0, 5) + _twos(24, 5) + _twos(60, 6)
        bits += _twos(7, 3) + _twos(0, 12) + '0' * 5

        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac200Fid21)
        self.assertEqual(decoded.eta_month, 0)
        self.assertEqual(decoded.eta_day, 0)
        self.assertEqual(decoded.eta_hour, 24)
        self.assertEqual(decoded.eta_minute, 60)
        self.assertEqual(decoded.tugboats, 7)
        self.assertEqual(decoded.air_draught, 0)

    def test_encode_dict_round_trip(self):
        encoded = encode_dict({
            'msg_type': 8,
            'mmsi': '366999910',
            'dac': 200,
            'fid': 21,
            'country': 'AT',
            'location': 'LHB',
            'section': '01010',
            'terminal': 'N1',
            'hectometre': '12345',
            'eta_month': 11,
            'eta_day': 26,
            'eta_hour': 13,
            'eta_minute': 37,
            'tugboats': 2,
            'air_draught': 9.99,
        })
        decoded = decode(*[part.encode() for part in encoded])

        assert isinstance(decoded, MessageType8Dac200Fid21)
        self.assertEqual(decoded.country, 'AT')
        self.assertEqual(decoded.location, 'LHB')
        self.assertEqual(decoded.eta_day, 26)
        self.assertEqual(decoded.air_draught, 9.99)

    def test_field_length_bit_length(self):
        tot = sum(f.metadata['width'] for f in MessageType8Dac200Fid21.fields())
        self.assertEqual(tot, 248)


class MessageType8Dac200Fid22Tests(unittest.TestCase):
    """RTA at Lock/Bridge/Terminal Report (Inland AIS). DAC=200, FID=22."""

    def test_bit_layout_matches_spec(self):
        """232 bits total: header + 32 reserved + location + RTA + tail."""
        bits = _ris_header_type_8(22)
        bits += _ris_location()
        bits += _twos(12, 4) + _twos(1, 5) + _twos(6, 5) + _twos(15, 6)  # RTA
        bits += _twos(1, 2)  # lock status: limited operation
        bits += '0' * 2  # spare
        self.assertEqual(len(bits), 232)

        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac200Fid22)
        self.assertEqual(decoded.mmsi, 366999910)
        self.assertEqual(decoded.dac, 200)
        self.assertEqual(decoded.fid, 22)
        self.assertEqual(decoded.country, 'AT')
        self.assertEqual(decoded.location, 'LHB')
        self.assertEqual(decoded.section, '01010')
        self.assertEqual(decoded.terminal, 'N1')
        self.assertEqual(decoded.hectometre, '12345')
        self.assertEqual(decoded.rta_month, 12)
        self.assertEqual(decoded.rta_day, 1)
        self.assertEqual(decoded.rta_hour, 6)
        self.assertEqual(decoded.rta_minute, 15)
        self.assertEqual(decoded.lock_status, 1)

    def test_encode_dict_round_trip(self):
        encoded = encode_dict({
            'msg_type': 8,
            'mmsi': '366999910',
            'dac': 200,
            'fid': 22,
            'country': 'AT',
            'location': 'LHB',
            'section': '01010',
            'terminal': 'N1',
            'hectometre': '12345',
            'rta_month': 12,
            'rta_day': 1,
            'rta_hour': 6,
            'rta_minute': 15,
            'lock_status': 1,
        })
        decoded = decode(*[part.encode() for part in encoded])

        assert isinstance(decoded, MessageType8Dac200Fid22)
        self.assertEqual(decoded.lock_status, 1)
        self.assertEqual(decoded.rta_minute, 15)

    def test_field_length_bit_length(self):
        tot = sum(f.metadata['width'] for f in MessageType8Dac200Fid22.fields())
        self.assertEqual(tot, 232)


class MessageType8Dac200Fid55Tests(unittest.TestCase):
    """Personnel Count Report (Inland AIS). DAC=200, FID=55."""

    def _payload(self, pad_bits: int) -> str:
        bits = _ris_header_type_8(55)
        bits += _twos(5, 8) + _twos(3200, 13) + _twos(3, 8)  # crew, passengers, personnel
        bits += '0' * pad_bits
        return bits

    def test_all_three_documented_lengths(self):
        """The spec allows 88, 136 and 168 bit payloads."""
        for total in (88, 136, 168):
            bits = self._payload(total - 85)
            self.assertEqual(len(bits), total)

            decoded = decode(*_to_sentences(bits))

            assert isinstance(decoded, MessageType8Dac200Fid55)
            self.assertEqual(decoded.crew, 5)
            self.assertEqual(decoded.passengers, 3200)
            self.assertEqual(decoded.personnel, 3)

    def test_encode_dict_round_trip(self):
        encoded = encode_dict({
            'msg_type': 8,
            'mmsi': '366999910',
            'dac': 200,
            'fid': 55,
            'crew': 5,
            'passengers': 3200,
            'personnel': 3,
        })
        decoded = decode(*[part.encode() for part in encoded])

        assert isinstance(decoded, MessageType8Dac200Fid55)
        self.assertEqual(decoded.crew, 5)
        self.assertEqual(decoded.passengers, 3200)
        self.assertEqual(decoded.personnel, 3)

    def test_field_length_bit_length(self):
        tot = sum(f.metadata['width'] for f in MessageType8Dac200Fid55.fields())
        self.assertEqual(tot, 168)


class MessageType8Dac366Fid22Tests(unittest.TestCase):
    """USCG Area Notice (broadcast). DAC=366, FID=22."""

    def test_bit_layout_matches_spec(self):
        """Hand-pack the header plus one sub-area of every shape (90 bits each)."""
        bits = _uscg_area_notice_header()
        bits += _uscg_sub_circle(-70.8, 42.3, radius=250, scale=1)
        bits += _uscg_sub_rectangle(-70.9, 42.2, east=200, north=150, orientation=45)
        bits += _uscg_sub_sector(-70.7, 42.4, radius=1000, left=30, right=120)
        bits += _uscg_sub_waypoints(3, [(45, 500), (90, 300), (360, 0), (360, 0)])
        bits += _uscg_sub_waypoints(4, [(0, 100), (90, 100), (180, 100), (270, 100)])
        bits += _uscg_sub_text("DIVERS DOWN")
        # 111-bit header + 6 sub-areas of 90 bits
        self.assertEqual(len(bits), 111 + 6 * 90)

        decoded = decode(*_to_sentences(bits))

        assert isinstance(decoded, MessageType8Dac366Fid22)
        self.assertEqual(decoded.mmsi, 366999707)
        self.assertEqual(decoded.dac, 366)
        self.assertEqual(decoded.fid, 22)
        self.assertEqual(decoded.linkage, 42)
        self.assertEqual(decoded.notice_type, 10)  # Caution Area: Divers down
        self.assertEqual(decoded.month, 7)
        self.assertEqual(decoded.day, 26)
        self.assertEqual(decoded.hour, 14)
        self.assertEqual(decoded.minute, 27)
        self.assertEqual(decoded.duration, 120)
        self.assertEqual(decoded.notice_description, 'Caution Area: Divers down')

        areas = decoded.sub_areas
        self.assertEqual(len(areas), 6)

        # Circle: radius is scaled by 10^scale, so 250 at scale 1 is 2500 m.
        self.assertEqual(areas[0], {
            'shape': 0, 'scale': 1, 'lon': -70.8, 'lat': 42.3,
            'precision': 4, 'radius': 2500, 'shape_str': 'circle'
        })
        self.assertEqual(areas[1], {
            'shape': 1, 'scale': 0, 'lon': -70.9, 'lat': 42.2,
            'east': 200, 'north': 150, 'orientation': 45,
            'shape_str': 'rectangle'
        })
        self.assertEqual(areas[2], {
            'shape': 2, 'scale': 0, 'lon': -70.7, 'lat': 42.4,
            'radius': 1000, 'left': 30, 'right': 120, 'shape_str': 'sector'
        })
        # Bearings are in half-degree steps, like the IMO289 variant;
        # 720 raw (= 360.0 degrees) means "not available".
        self.assertEqual(areas[3], {
            'shape': 3, 'scale': 0, 'points': [
                {'bearing': 45.0, 'distance': 500},
                {'bearing': 90.0, 'distance': 300},
                {'bearing': 360.0, 'distance': 0},   # 720 = N/A
                {'bearing': 360.0, 'distance': 0},
            ],
            'shape_str': 'polyline'
        })
        self.assertEqual(areas[4], {
            'shape': 4, 'scale': 0, 'points': [
                {'bearing': 0, 'distance': 100},
                {'bearing': 90, 'distance': 100},
                {'bearing': 180, 'distance': 100},
                {'bearing': 270, 'distance': 100},
            ],
            'shape_str': 'polygon'
        })
        self.assertEqual(areas[5], {'shape': 5, 'text': 'DIVERS DOWN', 'shape_str': 'text'})

    def test_single_and_maximum_sub_area_counts(self):
        """1 sub-area is the minimum (201 bits) and 10 the maximum (1011 bits)."""
        bits = _uscg_area_notice_header() + _uscg_sub_text("ONE")
        decoded = decode(*_to_sentences(bits))
        assert isinstance(decoded, MessageType8Dac366Fid22)
        self.assertEqual(len(decoded.sub_areas), 1)

        bits = _uscg_area_notice_header() + _uscg_sub_circle(0.0, 0.0, 1) * 10
        decoded = decode(*_to_sentences(bits))
        assert isinstance(decoded, MessageType8Dac366Fid22)
        self.assertEqual(len(decoded.sub_areas), 10)

    def test_empty_region_yields_no_sub_areas(self):
        decoded = MessageType8Dac366Fid22.create(mmsi=366999707)
        self.assertEqual(decoded.sub_areas, [])

    def test_reserved_shapes_are_kept_raw(self):
        bits = _uscg_area_notice_header() + (_twos(6, 3) + '0' * 87)
        decoded = decode(*_to_sentences(bits))
        assert isinstance(decoded, MessageType8Dac366Fid22)
        self.assertEqual(decoded.sub_areas[0]['shape'], 6)
        self.assertEqual(decoded.sub_areas[0]['shape_str'], 'reserved')
        self.assertEqual(decoded.sub_areas[0]['data'], 0)

    def test_notice_description_unknown_code(self):
        decoded = MessageType8Dac366Fid22.create(mmsi=366999707, notice_type=22)
        self.assertIsNone(decoded.notice_description)

    def test_encode_dict_round_trip(self):
        encoded = encode_dict({
            'msg_type': 8,
            'mmsi': '366999707',
            'dac': 366,
            'fid': 22,
            'linkage': 42,
            'notice_type': 10,
            'month': 7,
            'day': 26,
            'hour': 14,
            'minute': 27,
            'duration': 120,
            'area_data': _pack(_uscg_sub_circle(-70.8, 42.3, 250, scale=1) + _uscg_sub_text("DIVERS DOWN")),
        })
        decoded = decode(*[part.encode() for part in encoded])

        assert isinstance(decoded, MessageType8Dac366Fid22)
        self.assertEqual(decoded.notice_type, 10)
        self.assertEqual(len(decoded.sub_areas), 2)
        self.assertEqual(decoded.sub_areas[0]['radius'], 2500)
        self.assertEqual(decoded.sub_areas[1]['text'], 'DIVERS DOWN')

    def test_notice_description_matches_official_table(self):
        """Entries verified against the official USCG notice type table."""
        self.assertEqual(_USCG_AREA_NOTICE_TYPE_STR[0], 'Caution Area: Marine mammal habitat')
        self.assertEqual(_USCG_AREA_NOTICE_TYPE_STR[4], 'Caution Area: Protected Habitat - reduce speed')
        self.assertEqual(_USCG_AREA_NOTICE_TYPE_STR[19], 'Caution Area: Harbor closed')
        self.assertEqual(_USCG_AREA_NOTICE_TYPE_STR[37], 'Restricted Area: Firing - danger area')
        self.assertEqual(
            _USCG_AREA_NOTICE_TYPE_STR[31],
            'Environmental Caution Area: Oil or other hazardous substance in area')
        self.assertEqual(_USCG_AREA_NOTICE_TYPE_STR[56], 'Security Alert - Implement USA MARSEC Level 1')
        self.assertEqual(_USCG_AREA_NOTICE_TYPE_STR[113], 'Report from ship: Intended route')
        self.assertEqual(
            _USCG_AREA_NOTICE_TYPE_STR[114],
            'Report from ship: Miscellaneous information - define in Associated text field')
        self.assertEqual(_USCG_AREA_NOTICE_TYPE_STR[127], 'Undefined (default)')


if __name__ == "__main__":
    unittest.main()
