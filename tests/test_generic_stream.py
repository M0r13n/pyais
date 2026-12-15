import types
import unittest
from typing import List

from pyais import NMEAMessage
from pyais.stream import BinaryIOStream, IterMessages, NMEAAssembler, TagBlockQueue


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


class TestPendingLimits(unittest.TestCase):
    PART_1 = b"!AIVDM,2,1,%d,A,55O0W7`00001L@gCWGA2uItLth@DqtL5@F22220j1h742t0Ht0000000,0*08"
    PART_2 = b"!AIVDM,2,2,%d,A,000000000000000,2*20"

    def test_assembler_bounds_pending_fragments(self):
        assembler = NMEAAssembler()
        for seq_id in range(NMEAAssembler.MAX_PENDING * 3):
            self.assertIsNone(assembler.feed(self.PART_1 % seq_id))

        self.assertEqual(len(assembler.buffer), NMEAAssembler.MAX_PENDING)

        # The oldest incomplete messages were dropped, the newest are kept
        self.assertIsNone(assembler.feed(self.PART_2 % 0))
        last = NMEAAssembler.MAX_PENDING * 3 - 1
        msg = assembler.feed(self.PART_2 % last)
        self.assertIsNotNone(msg)
        self.assertEqual(msg.decode().mmsi, 368060190)

    def test_assembler_restarted_message_is_not_evicted_first(self):
        assembler = NMEAAssembler()
        for seq_id in range(NMEAAssembler.MAX_PENDING):
            assembler.feed(self.PART_1 % seq_id)

        # Restart message 0, which makes it the youngest pending message
        assembler.feed(self.PART_1 % 0)
        # A new message evicts the oldest one (1), not the restarted one (0)
        assembler.feed(self.PART_1 % NMEAAssembler.MAX_PENDING)

        self.assertEqual(len(assembler.buffer), NMEAAssembler.MAX_PENDING)
        self.assertIsNone(assembler.feed(self.PART_2 % 1))
        self.assertIsNotNone(assembler.feed(self.PART_2 % 0))

    def test_interleaved_multipart_messages_still_assemble(self):
        lines = [self.PART_1 % 1, self.PART_1 % 2, self.PART_2 % 2, self.PART_2 % 1]
        msgs = list(IterMessages(lines))
        self.assertEqual([m.seq_id for m in msgs], [2, 1])

    def test_tag_block_queue_bounds_pending_groups(self):
        tbq = TagBlockQueue()
        assembler = NMEAAssembler(tbq)
        line = b"\\g:1-2-%d*00\\!AIVDM,1,1,,A,13HOI:0P0000VOHLCnHQKwvL05Ip,0*23"
        for group_id in range(TagBlockQueue.MAX_PENDING_GROUPS * 3):
            assembler.feed(line % group_id)

        self.assertEqual(len(tbq.groups), TagBlockQueue.MAX_PENDING_GROUPS)
        self.assertNotIn(0, tbq.groups)
        self.assertIn(TagBlockQueue.MAX_PENDING_GROUPS * 3 - 1, tbq.groups)

    def test_tag_block_group_does_not_grow_beyond_its_size(self):
        tbq = TagBlockQueue()
        assembler = NMEAAssembler(tbq)
        line = b"\\g:%s*00\\!AIVDM,1,1,,A,13HOI:0P0000VOHLCnHQKwvL05Ip,0*23"
        assembler.feed(line % b"1-3-7")
        for _ in range(1000):
            # sentence 2 of a group with a different size
            assembler.feed(line % b"2-0-7")

        self.assertEqual(len(tbq.groups[7]['sentences']), 1)
        self.assertTrue(tbq.empty())

        # The group still completes normally
        assembler.feed(line % b"2-3-7")
        assembler.feed(line % b"3-3-7")
        self.assertEqual(len(tbq.get_nowait()), 3)
        self.assertNotIn(7, tbq.groups)

    def test_tag_block_queue_ignores_oversized_groups(self):
        tbq = TagBlockQueue()
        assembler = NMEAAssembler(tbq)
        line = b"\\g:%s*00\\!AIVDM,1,1,,A,13HOI:0P0000VOHLCnHQKwvL05Ip,0*23"
        assembler.feed(line % b"1-999999999-7")
        for _ in range(1000):
            assembler.feed(line % b"2-999999999-7")

        self.assertEqual(tbq.groups, {})

    def test_tag_block_queue_ignores_groups_of_size_zero(self):
        tbq = TagBlockQueue()
        assembler = NMEAAssembler(tbq)
        line = b"\\g:%s*00\\!AIVDM,1,1,,A,13HOI:0P0000VOHLCnHQKwvL05Ip,0*23"
        assembler.feed(line % b"1-0-7")
        for _ in range(1000):
            assembler.feed(line % b"2-0-7")

        self.assertEqual(tbq.groups, {})
