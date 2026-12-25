import types
import unittest
from typing import List

from pyais import NMEAMessage
from pyais.stream import BinaryIOStream, IterMessages


class MockFile:

    def __init__(self, buffer: List[bytes]):
        self.buffer: List[bytes] = buffer

    def close(self) -> None:
        pass

    def readline(self) -> bytes:
        """
        Read a single line of a file. Empty string if file is empty.
        """
        if not len(self.buffer):
            return b""
        return self.buffer.pop(0)

    def __iter__(self) -> List[bytes]:
        line = self.readline()
        while line:
            yield line
            line = self.readline()


class TestGenericStream(unittest.TestCase):

    def test_empty_stream(self):
        """
        If the stream does not contain any data, nothing should happen.
        """
        mock_file = MockFile([b""])
        for _ in BinaryIOStream(mock_file):
            # This should never happen
            self.assertFalse(True)

    def test_garbage_stream(self):
        """
        If the file contains invalid data, nothing should happen, until the first valid message comes by.
        """
        valid: bytes = b"!AIVDM,1,1,,B,B43JRq00LhTWc5VejDI>wwWUoP06,0*29"
        mock_file = MockFile([b"Foo", b"Bar", b"1337", valid])
        for msg in BinaryIOStream(mock_file):
            self.assertEqual(msg.raw, valid)

    def test_invalid_msg(self):
        mock_file = MockFile([
            b"AIVDM,1,1,,B,B43JRq00LhTWc5VejDI>wwWUoP06,0*29",
            b"$AIVDM,1,1,,B,B43JRq00LhTWc5VejDI>wwWUoP06,0*29",
            b"!GPSD,1,1,,B,B43JRq00LhTWc5dsfsdfdssdsccccccccccccccdfdsdsfdsfsdfVejDI>wwWUoP06,0*29",
        ])
        for msg in BinaryIOStream(mock_file):
            self.assertIsNotNone(msg.decode())


class TestIterMessages(unittest.TestCase):

    def test_init_from_bytes_transforms_bytes_to_list(self):
        iterable = IterMessages(b"AIVDM,1,1,,B,B43JRq00LhTWc5VejDI>wwWUoP06,0*29")
        self.assertEqual(iterable.messages, [b"AIVDM,1,1,,B,B43JRq00LhTWc5VejDI>wwWUoP06,0*29"])

    def test_init_from_bytes_with_multiple_messages(self):
        iterable = IterMessages([b"A", b"B", b"C"])
        self.assertEqual(iterable.messages, [b"A", b"B", b"C"])

    def test_init_from_str(self):
        iterable = IterMessages.from_strings("AIVDM,1,1,,B,B43JRq00LhTWc5VejDI>wwWUoP06,0*29")
        self.assertEqual(iterable.messages, [b"AIVDM,1,1,,B,B43JRq00LhTWc5VejDI>wwWUoP06,0*29"])

        iterable = IterMessages.from_strings(["A", "B", "C"])
        self.assertEqual(iterable.messages, [b"A", b"B", b"C"])

    def test_init_from_str_throws_error_if_invalid(self):
        with self.assertRaises(UnicodeEncodeError):
            IterMessages.from_strings("öäü", encoding="ascii")

    def test_init_from_ignores_error_if_enabled(self):
        IterMessages.from_strings("öäü", ignore_encoding_errors=True, encoding="ascii")

    def test_iter_is_generator(self):
        iterable = IterMessages.from_strings(["A", "B", "C"])
        self.assertIsInstance(iter(iterable), types.GeneratorType)

    def test_iter_messages_handles_single_message(self):
        for msg in IterMessages(b"AIVDM,1,1,,B,B43JRq00LhTWc5VejDI>wwWUoP06,0*29"):
            self.assertIsInstance(msg, NMEAMessage)
            self.assertIsNotNone(msg.decode())

    def test_iter_messages_does_assemble_multiline_messages(self):
        messages = [
            b'!AIVDM,2,1,1,A,538CQ>02A;h?D9QC800pu8@T>0P4l9E8L0000017Ah:;;5r50Ahm5;C0,0*07',
            b'!AIVDM,2,2,1,A,F@V@00000000000,2*35',
            b'!AIVDM,2,1,9,A,538CQ>02A;h?D9QC800pu8@T>0P4l9E8L0000017Ah:;;5r50Ahm5;C0,0*0F',
            b'!AIVDM,2,2,9,A,F@V@00000000000,2*3D',
        ]

        decoded = [msg.decode().asdict() for msg in IterMessages(messages)]

        self.assertEqual(2, len(decoded))
        self.assertTrue(all(d["mmsi"] == 210035000 for d in decoded))
        self.assertTrue(all(d["shipname"] == "NORDIC HAMBURG" for d in decoded))


class TestInterleavedTagBlockGroups(unittest.TestCase):
    """Two stations send a type 5 message with the same sequence id and channel."""

    A1 = b"\\g:1-2-101,s:st1,c:1700000000*4E\\!AIVDM,2,1,3,A,539E<ih0000000000004i0P4000000000000000000000000004Sm51DQ0CH,0*78"
    A2 = b"\\g:2-2-101,s:st1,c:1700000000*4D\\!AIVDM,2,2,3,A,3@@DmS0Bm1@,2*30"
    B1 = b"\\g:1-2-102,s:st2,c:1700000000*4E\\!AIVDM,2,1,3,A,54`kOkP000000000000985Ht000000000000000000000000004jCQhD3lQH,0*46"
    B2 = b"\\g:2-2-102,s:st2,c:1700000000*4D\\!AIVDM,2,2,3,A,1@Dm1DS`0CP,2*2A"

    ALPHA = (211111111, "ALPHA", "ROTTERDAM MAASVLAKTE")
    BRAVO = (311222222, "BRAVO", "SINGAPORE EASTERN AN")

    def decode(self, lines):
        msgs = list(IterMessages(lines))
        self.assertTrue(all(m.is_valid for m in msgs))
        return [(d.mmsi, d.shipname, d.destination) for d in (m.decode() for m in msgs)]

    def test_groups_are_not_mixed(self):
        self.assertEqual(self.decode([self.A1, self.B1, self.A2, self.B2]), [self.ALPHA, self.BRAVO])
        self.assertEqual(self.decode([self.A1, self.B1, self.B2, self.A2]), [self.BRAVO, self.ALPHA])

    def test_fragment_of_unknown_group_is_dropped(self):
        self.assertEqual(self.decode([self.A1, self.B2]), [])

    def test_untagged_fragment_does_not_join_abandoned_group(self):
        untagged = self.A2.split(b"\\")[-1]
        self.assertEqual(self.decode([self.A1, self.B1, self.B2, untagged]), [self.BRAVO])

    def test_pending_messages_are_limited(self):
        from pyais.stream import NMEAAssembler
        assembler = NMEAAssembler()
        assembler.MAX_PENDING = 1
        for line in (self.A1, self.B1):
            self.assertIsNone(assembler.feed(line))
        self.assertEqual(len(assembler.buffer), 1)
        self.assertIsNone(assembler.feed(self.A2))
        self.assertIsNotNone(assembler.feed(self.B2))

    def test_only_first_fragment_tagged_is_dropped(self):
        """Untagged fragments can't be assigned to a group, so they are not joined."""
        a2, b2 = (line.split(b"\\")[-1] for line in (self.A2, self.B2))
        self.assertEqual(self.decode([self.A1, a2]), [])
        self.assertEqual(self.decode([self.A1, self.B1, a2, b2]), [])
        self.assertEqual(self.decode([self.A1, self.B1, b2, a2]), [])

    def test_malformed_group_is_treated_as_no_group(self):
        a1, a2 = (line.split(b"\\")[-1] for line in (self.A1, self.A2))
        for tag in (b"g:", b"g:1-2", b"g:1-2-", b"g:a-b-c", b"g:1-2-3-4"):
            with self.subTest(tag=tag):
                prefix = b"\\" + tag + b"*00\\"
                self.assertEqual(self.decode([prefix + a1, prefix + a2]), [self.ALPHA])


if __name__ == "__main__":
    unittest.main()
