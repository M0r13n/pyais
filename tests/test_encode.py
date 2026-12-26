import json
import unittest

from pyais import encode_dict, encode_msg
from pyais.constants import InlandLoadedType, NavigationStatus
from pyais.decode import decode
from pyais.encode import data_to_payload, get_ais_type
from pyais.exceptions import UnknownPartNoException
from pyais.messages import MessageType1, MessageType26BroadcastUnstructured, MessageType26AddressedUnstructured, \
    MessageType26BroadcastStructured, MessageType26AddressedStructured, MessageType25BroadcastUnstructured, \
    MessageType25AddressedUnstructured, MessageType25BroadcastStructured, MessageType25AddressedStructured, \
    MessageType24PartB, MessageType24PartA, MessageType22Broadcast, MessageType22Addressed, MessageType27, \
    MessageType23, MessageType21, MessageType20, MessageType19, MessageType18, MessageType17, MessageType16DestinationA, \
    MessageType15, MessageType28, MessageType4, MessageType5, MessageType6Default, MessageType7, MessageType8Dac200Fid23, MessageType8Dac200Fid24, MessageType8Dac200Fid40, MessageType8Default, MessageType2, MessageType3, \
    MSG_CLASS, MessageType16DestinationAB
from pyais.util import json_to_data, to_six_bit, int_to_bytes


def test_widths():
    tot_width = sum(field.metadata['width'] for field in MessageType1.fields())
    assert tot_width == 168

    tot_width = sum(field.metadata['width'] for field in MessageType4.fields())
    assert tot_width == 168

    tot_width = sum(field.metadata['width'] for field in MessageType5.fields())
    assert tot_width == 424

    tot_width = sum(field.metadata['width'] for field in MessageType6Default.fields())
    assert tot_width == 1008

    tot_width = sum(field.metadata['width'] for field in MessageType7.fields())
    assert tot_width == 168

    tot_width = sum(field.metadata['width'] for field in MessageType8Default.fields())
    assert tot_width == 1008

    tot_width = sum(field.metadata['width'] for field in MessageType15.fields())
    assert tot_width == 160

    tot_width = sum(field.metadata['width'] for field in MessageType15.fields())
    assert tot_width == 160

    tot_width = sum(field.metadata['width'] for field in MessageType16DestinationA.fields())
    assert tot_width == 96

    tot_width = sum(field.metadata['width'] for field in MessageType16DestinationAB.fields())
    assert tot_width == 144

    tot_width = sum(field.metadata['width'] for field in MessageType17.fields())
    assert tot_width == 816

    tot_width = sum(field.metadata['width'] for field in MessageType18.fields())
    assert tot_width == 168

    tot_width = sum(field.metadata['width'] for field in MessageType19.fields())
    assert tot_width == 312

    tot_width = sum(field.metadata['width'] for field in MessageType20.fields())
    assert tot_width == 160

    tot_width = sum(field.metadata['width'] for field in MessageType21.fields())
    assert tot_width == 360

    tot_width = sum(field.metadata['width'] for field in MessageType23.fields())
    assert tot_width == 160

    tot_width = sum(field.metadata['width'] for field in MessageType27.fields())
    assert tot_width == 96


def test_variable_message_length_width():
    # 22
    tot_width = sum(field.metadata['width'] for field in MessageType22Addressed.fields())
    assert tot_width == 168

    tot_width = sum(field.metadata['width'] for field in MessageType22Broadcast.fields())
    assert tot_width == 168

    # 24
    tot_width = sum(field.metadata['width'] for field in MessageType24PartA.fields())
    assert tot_width == 168

    tot_width = sum(field.metadata['width'] for field in MessageType24PartB.fields())
    assert tot_width == 168

    # 25
    tot_width = sum(field.metadata['width'] for field in MessageType25AddressedStructured.fields())
    assert tot_width == 168

    tot_width = sum(field.metadata['width'] for field in MessageType25BroadcastStructured.fields())
    assert tot_width == 168

    tot_width = sum(field.metadata['width'] for field in MessageType25AddressedUnstructured.fields())
    assert tot_width == 168

    tot_width = sum(field.metadata['width'] for field in MessageType25BroadcastUnstructured.fields())
    assert tot_width == 168

    # 26
    classes = [MessageType26AddressedStructured, MessageType26BroadcastStructured,
               MessageType26AddressedUnstructured, MessageType26BroadcastUnstructured]

    for cls in classes:
        tot_width = sum(field.metadata['width'] for field in cls.fields())
        assert tot_width == 1064


def test_encode_msg_table():
    """
    Make sure that each message number as the correct Message class associated
    """
    for k, v in list(MSG_CLASS.items())[1:]:
        if k < 10:
            assert str(k) == v.__name__[-1:]
        else:
            assert str(k) == v.__name__[-2:]


def test_invalid_talker_id():
    with unittest.TestCase().assertRaises(ValueError) as err:
        encode_dict({'mmsi': 123456, 'msg_type': 1}, talker_id="AIDDD")

    assert str(err.exception) == "Talker must have exactly 2 characters (e.g. AI)"


def test_encode_payload_invalid_talker_id():
    with unittest.TestCase().assertRaises(ValueError) as err:
        encode_msg(MessageType1.create(mmsi=1234), talker_id="AIDDD")

    assert str(err.exception) == "Talker must have exactly 2 characters (e.g. AI)"


def test_invalid_radio_channel():
    with unittest.TestCase().assertRaises(ValueError) as err:
        encode_dict({'mmsi': 123456}, radio_channel="C")

    assert str(err.exception) == "radio_channel must be any of ['A', 'B']"

    with unittest.TestCase().assertRaises(ValueError) as err:
        encode_dict({'mmsi': 123456}, radio_channel=None)

    assert str(err.exception) == "radio_channel must be any of ['A', 'B']"


def test_encode_payload_error_radio():
    with unittest.TestCase().assertRaises(ValueError) as err:
        encode_msg({'mmsi': 123456}, radio_channel="C")

    assert str(err.exception) == "radio_channel must be any of ['A', 'B']"

    with unittest.TestCase().assertRaises(ValueError) as err:
        encode_msg({'mmsi': 123456}, radio_channel=None)

    assert str(err.exception) == "radio_channel must be any of ['A', 'B']"


def test_data_to_payload():
    assert data_to_payload(0, {'mmsi': 123}).__class__ == MessageType1
    assert data_to_payload(1, {'mmsi': 123}).__class__ == MessageType1
    assert data_to_payload(2, {'mmsi': 123}).__class__ == MessageType2
    assert data_to_payload(3, {'mmsi': 123}).__class__ == MessageType3
    assert data_to_payload(4, {'mmsi': 123}).__class__ == MessageType4
    assert data_to_payload(5, {'mmsi': 123}).__class__ == MessageType5
    assert data_to_payload(6, {'mmsi': 123, 'dest_mmsi': 1234}).__class__ == MessageType6Default
    assert data_to_payload(7, {'mmsi': 123}).__class__ == MessageType7
    assert data_to_payload(8, {'mmsi': 123}).__class__ == MessageType8Default

    with unittest.TestCase().assertRaises(ValueError):
        data_to_payload(29, {'mmsi': 123})


def test_get_ais_type():
    ais_type = get_ais_type({'type': 1})
    assert ais_type == 1

    ais_type = get_ais_type({'type': '1'})
    assert ais_type == 1

    ais_type = get_ais_type({'msg_type': 1})
    assert ais_type == 1

    ais_type = get_ais_type({'msg_type': '1'})
    assert ais_type == 1

    # `msg_type` wins over a payload field that is also called `type`
    ais_type = get_ais_type({'msg_type': 8, 'type': 6})
    assert ais_type == 8

    with unittest.TestCase().assertRaises(ValueError) as err:
        get_ais_type({})
    assert str(err.exception) == "Missing or invalid AIS type. Must be a number."

    with unittest.TestCase().assertRaises(ValueError) as err:
        get_ais_type({'typee': 1})
    assert str(err.exception) == "Missing or invalid AIS type. Must be a number."


def test_encode_dict_payload_field_named_type():
    # MessageType8Dac200Fid23 has a payload field called `type`, which must not be taken as the AIS message type
    msg = MessageType8Dac200Fid23.create(
        mmsi=211000000, start_year=26, start_month=12, start_day=18, type=6, min=-10, max=20, intensity=1, wind=8
    )
    data = msg.asdict()
    back = decode(*encode_dict(data))
    assert isinstance(back, MessageType8Dac200Fid23)
    assert back.asdict() == data


def test_decode_encode():
    """Create each message with default values and test that it can be decoded again"""
    mmsi = 123
    for typ in MSG_CLASS.keys():
        encoded = encode_dict({'mmsi': mmsi, 'dest_mmsi': 656634123, 'type': typ})
        decoded = decode(*encoded).asdict()

        assert decoded['mmsi'] == 123
        if 'dest_mmsi' in decoded:
            assert decoded['dest_mmsi'] == 656634123


def test_encode_type_27():
    data = {
        'accuracy': 0,
        'course': 167,
        'gnss': 0,
        'lat': 4.84,
        'lon': 137.02333333333334,
        'mmsi': '206914217',
        'raim': 0,
        'repeat': 0,
        'speed': 57,
        'status': 2,
        'type': 27
    }

    encoded = encode_dict(data)
    assert encoded[0] == "!AIVDO,1,1,,A,K35E2b@U19PFdLbL,0*71"


def test_encode_type_26():
    data = {
        'addressed': 0,
        'data': b"\xff\xff\xff\xff\xff\xff\xff\xff\xff\xc0",
        'mmsi': '016777280',
        'radio': 647746,
        'repeat': 0,
        'structured': 0,
        'type': 26
    }

    encoded = encode_dict(data)
    assert encoded[0] == "!AIVDO,1,1,,A,J0@00@3wwwwwwwwwwww0WR@P,4*4C"


def test_encode_type_25_b():
    data = {
        'addressed': 1,
        'data': b"\xff\xff\xff\xff\xff\xff\xff\xff\xff\xc0",
        'dest_mmsi': '134218384',
        'mmsi': '440006460',
        'repeat': 0,
        'structured': 1,
        'app_id': 45,
        'type': 25
    }
    encoded = encode_dict(data)
    assert encoded[0] == '!AIVDO,1,1,,A,I6SWo?<P00a00;Owwwwwwwwwwwt0,2*47'


def test_encode_type_25_a():
    data = {
        'addressed': 1,
        'data': b"\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xc0",
        'dest_mmsi': '134218384',
        'mmsi': '440006460',
        'repeat': 0,
        'structured': 0,
        'type': 25
    }

    encoded = encode_dict(data)
    assert encoded[0] == "!AIVDO,1,1,,A,I6SWo?8P00a3wwwwwwwwwwwwwwt0,2*73"


def test_encode_type_24_partno_invalid():
    # Should not raise an error
    encode_dict({'mmsi': 123, 'partno': 1, 'type': 24})

    with unittest.TestCase().assertRaises(UnknownPartNoException):
        encode_dict({'mmsi': 123, 'partno': 2, 'type': 24})

    with unittest.TestCase().assertRaises(UnknownPartNoException):
        encode_dict({'mmsi': 123, 'partno': 3, 'type': 24})


def test_encode_type_24_a():
    data = {
        'type': 24,
        'mmsi': '338091445',
        'partno': 0,
        'shipname': "HMS FooBar",
    }

    encoded = encode_dict(data)
    assert encoded[0] == "!AIVDO,1,1,,A,H52KMe@Pm>0Htt85800000000000,0*36"


def test_encode_type_24_b():
    data = {
        'callsign': '',
        'mmsi': '338091445',
        'model': 12,
        'mothership_mmsi': '000000000',
        'partno': 1,
        'repeat': 0,
        'serial': 199729,
        'ship_type': 37,  # PleasureCraft
        'to_bow': 0,
        'to_port': 0,
        'to_starboard': 0,
        'to_stern': 0,
        'type': 24,
        'vendorid': 'FEC'
    }

    encoded = encode_dict(data)
    assert encoded[0] == "!AIVDO,1,1,,A,H52KMeDU653hhhi0000000000000,0*18"


def test_encode_type_23():
    data = {
        'interval': 9,
        'mmsi': '002268120',
        'ne_lat': 3064.2000000000003,
        'ne_lon': 157.8,
        'quiet': 0,
        'repeat': 0,
        'shiptype': 0,
        'station_type': 6,
        'sw_lat': 3040.8,
        'sw_lon': 109.60000000000001,
        'txrx': 0,
        'type': 23
    }

    encoded = encode_dict(data)
    assert encoded[0] == "!AIVDO,1,1,,A,G02:Kn01R`sn@291nj600000900,2*13"


def test_encode_type_22_b():
    data = {
        'addressed': 1,
        'band_a': 0,
        'band_b': 0,
        'channel_a': 3584,
        'channel_b': 8,
        'dest1': '028144881',
        'dest2': '268435519',
        'mmsi': '017419965',
        'power': 1,
        'repeat': 0,
        'txrx': 1,
        'type': 22,
        'zonesize': 4
    }

    encoded = encode_dict(data)
    assert encoded[0] == "!AIVDO,1,1,,A,F0@W>gCP00PH=JrN84000?hB0000,0*75"


def test_encode_type_22_a():
    data = {
        'addressed': 0,
        'band_a': 0,
        'band_b': 0,
        'channel_a': 2087,
        'channel_b': 2088,
        'mmsi': '003160107',
        'ne_lat': 3300.0,
        'ne_lon': -7710.0,
        'power': 0,
        'repeat': 0,
        'sw_lat': 3210.0,
        'sw_lon': -8020.0,
        'txrx': 0,
        'type': 22,
        'zonesize': 2
    }

    encoded = encode_dict(data)
    assert encoded[0] == "!AIVDO,1,1,,A,F030p:j2N2P5aJR0r;6f3rj10000,0*10"


def test_encode_type_21():
    data = {
        'accuracy': 1,
        'aid_type': 1,  # Reference point
        'assigned': 0,
        'epfd': 1,  # GPS
        'lat': 48.65457,
        'lon': -123.429155,
        'mmsi': '316021442',
        'name': 'DFO2',
        'name_extension': '',
        'off_position': 1,
        'raim': 1,
        'reserved_1': 0,
        'repeat': 0,
        'second': 18,
        'to_bow': 0,
        'to_port': 0,
        'to_starboard': 0,
        'to_stern': 0,
        'type': 21,
        'virtual_aid': 0
    }

    encoded = encode_dict(data)
    # Validated using: http://ais.tbsalling.dk/
    assert encoded[0] == "!AIVDO,1,1,,A,E4eHJhPR37q0000000000000000KUOSc=rq4h00000a@2000000000000000,4*39"

    data['reserved_1'] = 255
    encoded = encode_dict(data)
    # Validated using: http://ais.tbsalling.dk/
    assert encoded[0] == "!AIVDO,1,1,,A,E4eHJhPR37q0000000000000000KUOSc=rq4h00000aOv000000000000000,4*72"


def test_encode_type_20():
    data = {
        'increment1': 750,
        'increment2': 0,
        'increment3': 0,
        'increment4': 0,
        'mmsi': '002243302',
        'number1': 5,
        'number2': 0,
        'number3': 0,
        'number4': 0,
        'offset1': 200,
        'offset2': 0,
        'offset3': 0,
        'offset4': 0,
        'repeat': 0,
        'timeout1': 7,
        'timeout2': 0,
        'timeout3': 0,
        'timeout4': 0,
        'type': 20
    }

    encoded = encode_dict(data)
    assert encoded[0] == "!AIVDO,1,1,,A,D028rqP<QNfp000000000000000,2*0E"


def test_encode_type_19():
    data = {
        'accuracy': 0,
        'assigned': 0,
        'course': 335.90000000000003,
        'dte': 0,
        'epfd': 1,  # GPS
        'heading': 511,
        'lat': 29.543695,
        'lon': -88.81039166666666,
        'mmsi': '367059850',
        'raim': 0,
        'reserved_2': 4,
        'repeat': 0,
        'second': 46,
        'shipname': 'CAPT.J.RIMES',
        'ship_type': 70,  # CARGO
        'speed': 5.5,
        'to_bow': 5,
        'to_port': 4,
        'to_starboard': 4,
        'to_stern': 21,
        'type': 19
    }

    encoded = encode_dict(data)
    assert encoded[0] == "!AIVDO,1,1,,A,C5N3SRP0=nJGEBT>NhWAwwo862PaLELTBJ:V00000000S0D:R220,0*25"

    data['ship_type'] = 255
    encoded = encode_dict(data)
    assert encoded[0] == "!AIVDO,1,1,,A,C5N3SRP0=nJGEBT>NhWAwwo862PaLELTBJ:V0000000000D:R220,0*46"


def test_encode_type_18_with_speed_and_course():
    data = {
        'accuracy': 0,
        'assigned': 0,
        'band': 1,
        'course': 10.1,
        'cs': 1,
        'display': 0,
        'dsc': 1,
        'heading': 511,
        'lat': 37.785035,
        'lon': -122.26732,
        'mmsi': '367430530',
        'msg22': 1,
        'radio': 917510,
        'raim': 0,
        'regional': 0,
        'repeat': 0,
        'second': 55,
        'speed': 67.85,
        'type': 18
    }

    encoded = encode_dict(data)
    assert encoded[0] == "!AIVDO,1,1,,A,B5NJ;PP2aUl4ot5Isbl6GwsUkP06,0*35"


def test_encode_type_18():
    data = {
        'accuracy': 0,
        'assigned': 0,
        'band': 1,
        'course': 0.0,
        'cs': 1,
        'display': 0,
        'dsc': 1,
        'heading': 511,
        'lat': 37.785035,
        'lon': -122.26732,
        'mmsi': '367430530',
        'msg22': 1,
        'radio': 917510,
        'raim': 0,
        'regional': 0,
        'repeat': 0,
        'second': 55,
        'speed': 0.0,
        'type': 18
    }

    encoded = encode_dict(data)
    assert encoded[0] == "!AIVDO,1,1,,A,B5NJ;PP005l4ot5Isbl03wsUkP06,0*74"

    data['heading'] = 123
    encoded = encode_dict(data)
    assert encoded[0] == "!AIVDO,1,1,,A,B5NJ;PP005l4ot5Isbl00usUkP06,0*75"


def test_encode_type_17_b():
    data = {
        'data': b'\x03\xac\xbcF=\xff\xc4',
        'lat': 2058.2,
        'lon': 8029.2,
        'mmsi': '004310602',
        'repeat': 0,
        'type': 17
    }

    encoded = encode_dict(data)
    assert encoded[0] == "!AIVDO,1,1,,A,A0476BQ>J@`<h0>dg4Huwt@,2*36"


def test_encode_type_17_a():
    data = {
        'data': b'\x03\xac\xbcF=\xff\xc4',
        'lat': 3599.2,
        'lon': 1747.8,
        'mmsi': '002734450',
        'repeat': 0,
        'type': 17
    }

    encoded = encode_dict(data)
    assert encoded[0] == "!AIVDO,1,1,,A,A02VqLPA4I6C00>dg4Huwt@,2*60"


def test_encode_type_16():
    data = {
        'increment1': 0,
        'increment2': 0,
        'mmsi': '002053501',
        'mmsi1': '224251000',
        'mmsi2': '123456',
        'offset1': 200,
        'offset2': 0,
        'repeat': 0,
        'type': 16
    }
    encoded = encode_dict(data)
    assert encoded[0] == "!AIVDO,1,1,,A,@01uEO@mMk7P<P0007R@0000,0*0F"


def test_encode_type_16_short():
    data = {
        'increment1': 0,
        'mmsi': '002053501',
        'mmsi1': '224251000',
        'offset1': 200,
        'repeat': 0,
        'type': 16
    }
    encoded = encode_dict(data)
    assert encoded[0] == "!AIVDO,1,1,,A,@01uEO@mMk7P<P00,0*1A"


def test_encode_type_15_a():
    data = {
        'mmsi': '003669720',
        'mmsi1': '367014320',
        'mmsi2': '000000000',
        'offset1_1': 516,
        'offset1_2': 617,
        'offset2_1': 0,
        'repeat': 3,
        'type': 15,
        'type1_1': 3,
        'type1_2': 5,
        'type2_1': 0
    }
    encoded = encode_dict(data)
    assert encoded[0] == "!AIVDO,1,1,,A,?h3Ovn1GP<K0<P@59a000000000,2*05"


def test_encode_type_15():
    data = {
        'mmsi': '368578000',
        'mmsi1': '000005158',
        'mmsi2': '000000000',
        'offset1_1': 0,
        'offset1_2': 0,
        'offset2_1': 0,
        'repeat': 0,
        'type': 15,
        'type1_1': 5,
        'type1_2': 0,
        'type2_1': 0
    }
    encoded = encode_dict(data)
    assert encoded[0] == "!AIVDO,1,1,,A,?5OP=l00052HD00000000000000,2*59"


def test_encode_type_14():
    data = {'mmsi': '351809000', 'repeat': 0, 'text': 'RCVD YR TEST MSG', 'type': 14}
    actual = encode_dict(data)
    expected = ['!AIVDO,1,1,,A,>5?Per18=HB1U:1@E=B0m<L,2*53']

    assert expected == actual


def test_encode_type_13():
    data = {
        'mmsi': '211378120',
        'mmsi1': '211217560',
        'mmsi2': '000000000',
        'mmsi3': '000000000',
        'mmsi4': '000000000',
        'mmsiseq1': 2,
        'mmsiseq2': 0,
        'mmsiseq3': 0,
        'mmsiseq4': 0,
        'repeat': 0,
        'type': 13
    }
    encoded = encode_dict(data)
    assert encoded[0] == "!AIVDO,1,1,,A,739UOj0jFs9R0000000000000000,0*6D"


def test_encode_type_12_with_some_text():
    data = {
        'dest_mmsi': '271002111',
        'mmsi': '271002099',
        'repeat': 0,
        'retransmit': 1,
        'seqno': 0,
        'text': 'MSG FROM 271002099',
        'type': 12
    }
    actual = encode_dict(data)
    expected = ['!AIVDO,1,1,,A,<42Lati0W:Ov=C7P6B?=Pjoihhjhqq,0*1B', ]

    assert expected == actual


def test_encode_type_12_with_no_text():
    data = {
        'dest_mmsi': '271002111',
        'mmsi': '271002099',
        'repeat': 0,
        'retransmit': 1,
        'seqno': 0,
        'text': None,
        'type': 12
    }
    actual = encode_dict(data)
    expected = ['!AIVDO,1,1,,A,<42Lati0W:Ov,0*4A', ]

    assert expected == actual


def test_encode_type_12_with_empty_text():
    data = {
        'dest_mmsi': '271002111',
        'mmsi': '271002099',
        'repeat': 0,
        'retransmit': 1,
        'seqno': 0,
        'text': '',
        'type': 12
    }
    actual = encode_dict(data)
    expected = ['!AIVDO,1,1,,A,<42Lati0W:Ov,0*4A', ]

    assert expected == actual


def test_encode_type_12_with_max_length_text():
    data = {
        'dest_mmsi': '271002111',
        'mmsi': '271002099',
        'repeat': 0,
        'retransmit': 1,
        'seqno': 0,
        'text': 156 * 'Q',
        'type': 12
    }
    actual = encode_dict(data)
    expected = [
        '!AIVDO,3,1,0,A,<42Lati0W:OvAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA,0*78',
        '!AIVDO,3,2,0,A,AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA,0*15',
        '!AIVDO,3,3,0,A,AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA,0*14'
    ]

    assert expected == actual


def test_encode_type_12_with_longer_than_max_length_length_text():
    data = {
        'dest_mmsi': '271002111',
        'mmsi': '271002099',
        'repeat': 0,
        'retransmit': 1,
        'seqno': 0,
        'text': 160 * 'Q',
        'type': 12
    }
    actual = encode_dict(data)
    expected = [
        '!AIVDO,3,1,0,A,<42Lati0W:OvAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA,0*78',
        '!AIVDO,3,2,0,A,AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA,0*15',
        '!AIVDO,3,3,0,A,AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA,0*14'
    ]

    assert expected == actual


def test_encode_type_11():
    data = {
        'accuracy': 1,
        'day': 22,
        'epfd': 1,
        'hour': 2,
        'lat': 28.409117,
        'lon': -94.40768,
        'minute': 22,
        'mmsi': '304137000',
        'month': 5,
        'radio': 0,
        'raim': 0,
        'repeat': 0,
        'second': 40,
        'type': 11,
        'year': 2009
    }
    encoded = encode_dict(data)
    assert encoded[0] == "!AIVDO,1,1,,A,44R33:1uUK2F`q?mP0@@GoQ00000,0*08"


def test_encode_type_10():
    data = {'dest_mmsi': '366972000', 'mmsi': '440882000', 'repeat': 0, 'type': 10}
    encoded = encode_dict(data)
    assert encoded[0] == "!AIVDO,1,1,,A,:6TMCD1GOS60,0*5A"


def test_encode_type_9():
    data = {
        'accuracy': 0,
        'alt': 303,
        'assigned': 0,
        'course': 154.5,
        'dte': 1,
        'lat': 58.144,
        'lon': -6.2788434,
        'mmsi': '111232511',
        'radio': 33392,
        'raim': 0,
        'repeat': 0,
        'second': 15,
        'speed': 42,
        'type': 9
    }
    encoded = encode_dict(data)
    assert encoded[0] == "!AIVDO,1,1,,A,91b55wi;hbOS@OdQAC062Ch2089h,0*31"


def test_encode_type_8():
    data = {
        'dac': 366,
        'data': b'\x03\xac\xbcF=\xff\xc4',
        'fid': 56,
        'mmsi': '366999712',
        'repeat': 0,
        'type': 8
    }
    encoded = encode_dict(data, radio_channel="B", talker_id="AI", sentence_type="VDM")
    assert encoded[0] == "!AIVDM,1,1,,B,85Mwp`1Kf0>dg4Huwt@,2*5B"


def test_encode_type_8_inland():
    data = {
        'msg_type': 8,
        'repeat': 0,
        'mmsi': 366053209,
        'spare_1': b'\x00',
        'dac': 200,
        'fid': 10,
        'vin': 'T4]V\\6IG',
        'length': 180.6,
        'beam': 42.0,
        'shiptype': 10444,
        'hazard': 4,
        'draught': 9.47,
        'loaded': InlandLoadedType.NotAvailable,
        'spare': b'm',
        'speed_q': False,
        'course_q': True,
        'heading_q': True,
    }
    encoded = encode_dict(data, radio_channel="A", talker_id="AI", sentence_type="VDO")
    assert encoded[0] == "!AIVDO,1,1,,A,85M67F@j2U=7EW=RAkQkBDITMV=e,0*51"


def tes_encode_type_8_multi():
    data = {
        'dac': 0,
        "data": b"\x02\x934D\x81nI;\xbd\xcd\xe5\xb7E\xed\xf1]\xc0[y\xfa#-\xcd<\x01\x05\x91\xef\x85\x92\xfbF\xed\x19t\x11\xd6\xe7\xdf\xec\x1fp\x97\x99\x83M\x8aK\xb8\x005'\x1f\xc7\x14\xeaTr\xe3o\xb8\xda\xb9\x17-FJxb\xeb5\x1aM",
        "fid": 0,
        "mmsi": 888888888,
        "type": 8
    }
    encoded = encode_dict(data)
    assert encoded == ['!AIVDO,2,1,0,A,8=?eN>0000:C=4B1KTTsgLoUelGetEo0FoWr8jo=?045TNv5Tge6sAUl4MKWo,0*5F', '!AIVDO,2,2,0,A,vhOL9NIPln:BsP0=BLOiiCbE7;SKsSJfALeATapHfdm6Tl,2*79']


def test_encode_type_8_dac_200_fid_23():
    msg = MessageType8Dac200Fid23.create(
        mmsi=123456,
        start_year=26,
        start_month=5,
        start_day=14,
        end_year=26,
        end_month=5,
        end_day=17,
        start_hour=14,
        start_minute=30,
        end_hour=23,
        end_minute=49,
        start_lon=12.34,
        start_lat=34.56,
        end_lon=11.22,
        end_lat=22.33,
        type=3,
        min=-123,
        max=+123,
        intensity=2,
        wind=2,
    )
    encoded = encode_msg(msg)[0]

    assert encoded == "!AIVDO,1,1,,A,8007R@0j5iaG3BiLuO473qp2N=003=LL0k6wh?2Wf80,2*4D"


def test_encode_type_8_dac_200_fid_24():
    msg = MessageType8Dac200Fid24.create(
        mmsi=123456,
        gauge_id_1=12,
        gauge_id_2=123,
        gauge_id_3=1234,
        gauge_id_4=2047,
        water_level_1=0,
        water_level_2=10,
        water_level_3=-10,
        water_level_4=2500,
    )
    encoded = encode_msg(msg)[0]

    assert encoded == "!AIVDO,1,1,,A,8007R@0j60006000Nh0bJGwewtW4,0*68"


def test_encode_type_8_dac_200_fid_40():
    msg = MessageType8Dac200Fid40.create(
        mmsi=123456,
        lon=33.44,
        lat=-56.89,
        form=3,
        facing=5,
        status_raw=123456700,
    )
    encoded = encode_msg(msg)[0]

    assert encoded == "!AIVDO,1,1,,A,8007R@0j:1<RL0gfD21PD3cNIN00,0*31"


def test_encode_type_7():
    data = {
        'mmsi': '002655651',
        'mmsi1': '265538450',
        'mmsi2': '000000000',
        'mmsiseq1': 0,
        'mmsiseq2': 0,
        'repeat': 0,
        'type': 7
    }
    encoded_part_1 = encode_dict(data, radio_channel="B", talker_id="AI", sentence_type="VDM")[0]
    assert encoded_part_1 == "!AIVDM,1,1,,B,702R5`hwCjq80000000000000000,0*68"


def test_encode_type_6_bytes():
    data = {
        'dac': 669,
        'data': b'\x03\xac\xbcF=\xff\xc4',
        'dest_mmsi': '313240222',
        'fid': 11,
        'mmsi': '150834090',
        'repeat': 1,
        'retransmit': 0,
        'seqno': 3,
        'type': 6
    }
    encoded = encode_dict(data, radio_channel="B", talker_id="AI", sentence_type="VDM")
    assert encoded[0] == "!AIVDM,1,1,,B,6B?n;be:cbapald3c;i6?Ow4,0*78"


def test_encode_type_6():
    data = {
        'dac': 669,
        'data': b"\xeb\x11\x8f\x7f\xf2",
        'dest_mmsi': 313240222,
        'fid': 11,
        'mmsi': 150834090,
        'repeat': 1,
        'retransmit': 0,
        'seqno': 3,
        'type': 6
    }
    encoded = encode_dict(data, radio_channel="B", talker_id="AI", sentence_type="VDM")

    decoded = decode(*encoded).asdict()

    assert decoded['dac'] == data['dac']
    assert decoded['data'] == data['data']
    assert decoded['dest_mmsi'] == data['dest_mmsi']
    assert decoded['fid'] == data['fid']
    assert decoded['mmsi'] == data['mmsi']


def test_encode_type_4():
    data = {
        'accuracy': 1,
        'day': 14,
        'epfd': 7,
        'hour': 19,
        'lat': 36.88376,
        'lon': -76.3523,
        'minute': 57,
        'mmsi': '003669702',
        'month': 5,
        'radio': 67039,
        'raim': 0,
        'repeat': 0,
        'second': 39,
        'type': 4,
        'year': 2007
    }
    encoded_part_1 = encode_dict(data, radio_channel="B", talker_id="AI", sentence_type="VDM")[0]

    assert encoded_part_1 == "!AIVDM,1,1,,B,403OviQuMGCqWrRO:HE6fD700@GO,0*3A"


def test_encode_type_5_issue_59():
    """https://github.com/M0r13n/pyais/issues/59"""
    data = {
        'ais_version': 0,
        'callsign': '3FOF8',
        'day': 15,
        'destination': 'NEW YORK',
        'draught': 12.8,
        'dte': 0,
        'epfd': 1,
        'hour': 14,
        'imo': 9134270,
        'minute': 0,
        'mmsi': '351759000',
        'month': 5,
        'repeat': 0,
        'shipname': 'EVER DIADEM',
        'shiptype': 70,
        'to_bow': 225,
        'to_port': 1,
        'to_starboard': 31,
        'to_stern': 70,
        'type': 5
    }

    actual = encode_dict(data, radio_channel="B", talker_id="AI", sentence_type="VDM")
    expected = [
        '!AIVDM,2,1,0,B,55?MbV02;H;s<HtKP00EHE:0@T4@Dl0000000000L961O5Gf0P3QEp6ClRh0,0*75',
        '!AIVDM,2,2,0,B,00000000000,2*27'
    ]
    assert actual == expected


def test_encode_type_5():
    """
    Verified using http://ais.tbsalling.dk/.
    """
    data = {
        'ais_version': 0,
        'callsign': '3FOF8',
        'day': 15,
        'destination': 'NEW YORK',
        'draught': 12.2,
        'dte': 0,
        'epfd': 1,
        'hour': 14,
        'imo': 9134270,
        'minute': 0,
        'mmsi': '351759000',
        'month': 5,
        'repeat': 0,
        'shipname': 'EVER DIADEM',
        'shiptype': 70,
        'to_bow': 225,
        'to_port': 1,
        'to_starboard': 31,
        'to_stern': 70,
        'type': 5
    }

    actual = encode_dict(data, radio_channel="B", talker_id="AI", sentence_type="VDM")
    expected = [
        '!AIVDM,2,1,0,B,55?MbV02;H;s<HtKP00EHE:0@T4@Dl0000000000L961O5Gf0NSQEp6ClRh0,0*0B',
        '!AIVDM,2,2,0,B,00000000000,2*27'
    ]

    assert actual == expected


def test_encode_type_5_default():
    """
    Verified using http://ais.tbsalling.dk/.
    """
    data = {'mmsi': 123456789, 'type': 5}
    actual = encode_dict(data, radio_channel="B", talker_id="AI", sentence_type="VDM")
    expected = [
        '!AIVDM,2,1,0,B,51mg=5@00000000000000000000000000000000000000000000000000000,0*60',
        '!AIVDM,2,2,0,B,00000000000,2*27'
    ]

    assert actual == expected


def test_encode_msg_type2():
    data = {
        'accuracy': 1,
        'course': 0.0,
        'heading': 511,
        'lat': 53.542675,
        'lon': 9.979428333333333,
        'mmsi': '211512520',
        'raim': 1,
        'repeat': 2,
        'second': 34,
        'speed': 0.3,
        'turn': 0,
        'type': 2
    }
    encoded = encode_dict(data)[0]
    assert encoded == "!AIVDO,1,1,,A,1S9edj?003PecbBN`ja@0?w5R000,0*24"

    data = {
        'accuracy': 1,
        'course': 0.0,
        'heading': 511,
        'lat': 53.542675,
        'lon': 9.97942833333333,
        'mmsi': 211512520,
        'raim': 1,
        'repeat': 2,
        'second': 34,
        'speed': 0.3,
        'turn': 0,
        'type': 2,
        'status': NavigationStatus.UnderWayUsingEngine,
    }
    encoded = encode_dict(data)[0]
    assert encoded == "!AIVDO,1,1,,A,1S9edj0003PecbBN`ja@0?w5R000,0*2B"


def test_encode_msg_type_3():
    data = {
        'accuracy': 0,
        'course': 254.20000000000002,
        'heading': 217,
        'lat': 37.81065,
        'lon': -122.3343,
        'mmsi': '367581220',
        'radio': 86346,
        'raim': 0,
        'repeat': 0,
        'second': 40,
        'speed': 0.1,
        'status': 5,
        'turn': 0,
        'type': 3
    }

    encoded = encode_dict(data)[0]
    assert encoded == "!AIVDO,1,1,,A,15NSH95001G?wopE`beasVkAPE5:,0*0E"


def test_encode_type_1_default():
    """
    Verified using http://ais.tbsalling.dk/.
    """
    data = {'mmsi': 123456789, 'type': 1}
    encoded = encode_dict(data)[0]
    assert encoded == "!AIVDO,1,1,,A,11mg=5OP0000000000000001P000,0*58"


def test_encode_type_1():
    """
    Verified using http://ais.tbsalling.dk/.
    """
    data = {
        'accuracy': 0,
        'course': 219.3,
        'heading': 1,
        'lat': 37.80211833333333,
        'lon': -122.34161833333333,
        'maneuver': 0,
        'mmsi': '366053209',
        'radio': 2281,
        'raim': 0,
        'repeat': 0,
        'second': 59,
        'speed': 7.8,
        'status': 3,
        'turn': 0,
        'type': 1
    }

    encoded = encode_dict(data, radio_channel="B", talker_id="AI", sentence_type="VDM")[0]
    assert encoded == "!AIVDM,1,1,,B,15M67FC01>G?ufbE`FepT@3n00Sa,0*53"

    encoded = encode_dict(data, radio_channel="B")[0]
    assert encoded == "!AIVDO,1,1,,B,15M67FC01>G?ufbE`FepT@3n00Sa,0*51"


def test_mmsi_too_long():
    msg = MessageType1.create(mmsi=1 << 35)
    encoded = encode_msg(msg)
    decoded = decode(encoded[0])

    assert encoded[0] == "!AIVDO,1,1,,A,100000?P0000000000000001P000,0*2B"
    assert decoded.mmsi == 0


def test_lon_too_large():
    msg = MessageType1.create(mmsi="123", lon=1 << 30)
    encoded = encode_msg(msg)
    decoded = decode(encoded[0])

    assert encoded[0] == "!AIVDO,1,1,,A,10000NwP0000000000000001P000,0*1D"
    assert decoded.lon == 0


def test_ship_name_too_lon():
    msg = MessageType5.create(mmsi="123", shipname="Titanic Titanic Titanic")
    actual = encode_msg(msg)

    expected = [
        '!AIVDO,2,1,0,A,50000Nh000000000001@U@4pT>1@U@4pT>1@U@4000000000000000000000,0*54',
        '!AIVDO,2,2,0,A,00000000000,2*26'
    ]

    assert actual == expected


def test_int_to_bytes():
    i = int_to_bytes(b'\xff\xff')
    assert i == 65535

    i = int_to_bytes(65535)
    assert i == 65535

    i = int_to_bytes(b'\x00\x00')
    assert i == 0


def test_to_six_bit():
    c = to_six_bit('a')
    assert c == '000001'

    c = to_six_bit('A')
    assert c == '000001'

    c = to_six_bit('9')
    assert c == '111001'

    with unittest.TestCase().assertRaises(ValueError):
        to_six_bit('ä')


def test_encode_does_not_exceed_nmea_sentence_length_limit():
    data = {
        'type': 5, 'repeat': 0, 'mmsi': '259725000', 'ais_version': 1,
        'imo': 9103128, 'callsign': 'LAXP4', 'shipname': 'STAR HANSA',
        'shiptype': 70, 'to_bow': 177, 'to_stern': 22, 'to_port': 17,
        'to_starboard': 14, 'epfd': 1, 'month': 5, 'day': 20, 'hour': 6,
        'minute': 0, 'draught': 7.4, 'destination': 'US BAL', 'dte': 0
    }

    encoded = encode_dict(data)
    encoded = [e + '\r\n' for e in encoded]

    assert len(encoded) == 2
    assert len(encoded[0]) == 82
    assert len(encoded[1]) == 33


def test_encode_type_28():
    msg = MessageType28.create(
        mmsi=123456789,
        second=1,
        lon=10.123712,
        lat=54.349133,
        restricted=0,
        station_type=1,
        aid_type=7,
        iala_mrn=12345,
        dimension=1,
        dimensions_a=42,
        dimensions_b=1337,
        dimension_additional_data=1,
        charted_status=1,
        station_status=1,
        status_bits=0,
        auth=1,
    )

    encoded = encode_msg(msg)

    assert len(encoded) == 1
    assert encoded[0] == "!AIVDO,1,1,,A,L1mg=5@@G:uk?S:I0@ph>A5E>L@1,0*43"


def test_round_trip_encoding():
    examples = {
        0: ["!AIVDM,1,1,,B,0S9edj0P03PecbBN`ja@0?w42cFC,0*7C"],
        1: ["!AIVDM,1,1,,B,15M67FC000G?ufbE`FepT@3n00Sa,0*5C"],
        2: ["!AIVDM,1,1,,A,23aFfl0P00PCR?0MEB@h0?w020S7,0*68"],
        3: ["!AIVDM,1,1,,A,35NSH95001G?wopE`beasVk@0E5:,0*6F"],
        4: ["!AIVDM,1,1,,A,403OviQuMGCqWrRO9>E6fE700@GO,0*4D"],
        5: [
            '!AIVDM,2,1,0,B,55?MbV02;H;s<HtKP00EHE:0@T4@Dl0000000000L961O5Gf0NSQEp6ClRh0,0*0B',
            '!AIVDM,2,2,0,B,00000000000,2*27'
        ],
        6: ["!AIVDM,1,1,,B,6B?n;be:cbapalgc;i6?Ow4,2*4A"],
        7: ["!AIVDM,1,1,,A,702R5`hwCjq8,0*6B"],
        8: ["!AIVDM,1,1,,A,85Mwp`1Kf3aCnsNvBWLi=wQuNhA5t43N`5nCuI=p<IBfVqnMgPGs,0*47"],
        9: ["!AIVDM,1,1,,B,91b55wi;hbOS@OdQAC062Ch2089h,0*30"],
        10: ["!AIVDM,1,1,,B,:5MlU41GMK6@,0*6C"],
        11: ["!AIVDM,1,1,,B,;4R33:1uUK2F`q?mOt@@GoQ00000,0*5D"],
        12: ["!AIVDM,1,1,,A,<5?SIj1;GbD07??4,0*38"],
        13: ["!AIVDM,1,1,,A,=39UOj0jFs9R,0*65"],
        14: ["!AIVDM,1,1,,A,>5?Per18=HB1U:1@E=B0m<L,2*51"],
        15: ["!AIVDM,1,1,,A,?5OP=l00052HD00,2*5B"],
        16: ["!AIVDM,1,1,,A,@01uEO@mMk7P<P00,0*18"],
        17: ["!AIVDM,1,1,,A,A0476BQ>J8`<h2JpH:4P0?j@2mTEw8`=DP1DEnqvj00,2*4B"],
        18: ["!AIVDM,1,1,,A,B5NJ;PP005l4ot5Isbl03wsUkP06,0*76"],
        19: ["!AIVDM,1,1,,B,C5N3SRgPEnJGEBT>NhWAwwo862PaLELTBJ:V00000000S0D:R220,0*0B"],
        20: ["!AIVDM,1,1,,A,D028rqP<QNfp000000000000000,2*0C"],
        21: ["!AIVDM,1,1,,B,E>lt;KLab21@1bb@I0000000000D8k2tnmvs000003v0@,2*52"],
        22: ["!AIVDM,1,1,,B,F030p:j2N2P5aJR0r;6f3rj10000,0*11"],
        23: ["!AIVDM,1,1,,B,G02:Kn01R`sn@291nj600000900,2*12"],
        24: ["!AIVDM,1,1,,A,H52KMeDU653hhhi0000000000000,0*1A"],
        25: ["!AIVDM,1,1,,A,I6SWo?8P00a3PKpEKEVj0?vNP<65,0*73"],
        26: ["!AIVDM,1,1,,A,JB3R0GO7p>vQL8tjw0b5hqpd0706kh9d3lR2vbl04000,2*70"],
        27: ["!AIVDM,1,1,,B,KC5E2b@U19PFdLbM,0*01"],
        28: ["!AIVDO,1,1,,A,L1mg=5@@G:uk?S:I0@ph>A5E>L@1,0*43"],
    }

    for example in examples.values():
        decoded = decode(*example)
        json_dump = json.loads(decoded.to_json(ignore_spare=False))
        json_dump = json_to_data(json_dump)
        encoded = encode_dict(
            json_dump,
            talker_id=example[0][1:3],
            sentence_type=example[0][3:6],
            radio_channel='A' if 'A' in example[0][12:15] else 'B'
        )
        assert example == encoded


def test_json_to_data_with_empty_byte_fields():
    json_dict = {
        'msg_type': 8,
        'mmsi': 366999712,
        'spare_1': '',
        'dac': 366,
        'fid': 56,
        'data': ''
    }
    nmea_ais = encode_dict(json_to_data(json_dict))[0]
    assert nmea_ais == "!AIVDO,1,1,,A,85Mwp`1Kf0,4*2B"


def test_encode_dict_of_truncated_dispatching_message_types():
    # A decoded dict of a truncated message carries None for the fields that
    # were not present in the payload. Message types whose create() dispatches
    # on such a field (6/8: dac, fid; 24: partno) must treat None like a
    # missing key instead of raising TypeError. See issue #228.
    truncated = {
        6: "!AIVDM,1,1,,A,6B?1,0*5C",
        8: "!AIVDM,1,1,,A,8B?1,0*52",
        24: "!AIVDM,1,1,,A,HB?1,0*22",
    }
    for msg_type, sentence in truncated.items():
        data = decode(sentence).asdict()
        assert data['msg_type'] == msg_type
        encoded = encode_dict(data, talker_id="AI", sentence_type="VDM")
        assert len(encoded) == 1
        again = decode(*encoded)
        assert again.msg_type == msg_type
        assert again.mmsi == data['mmsi']


def test_encode_dict_type_6_8_24_with_explicit_none_dispatch_fields():
    for msg_type in (6, 8):
        data = {'msg_type': msg_type, 'mmsi': 123456789, 'dac': None, 'fid': None}
        encoded = encode_dict(data)
        assert decode(*encoded).msg_type == msg_type

    data = {'msg_type': 24, 'mmsi': 123456789, 'partno': None}
    assert decode(*encode_dict(data)).partno == 0
