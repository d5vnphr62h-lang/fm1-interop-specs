package org.fm1interop.blepeer

import org.junit.Assert.*
import org.junit.Test

class BleMidiSysExPacketDecoderTest {
    private val decoder = BleMidiSysExPacketDecoder()

    @Test fun decodesSinglePacketAndStripsBothTimestamps() {
        val packet = bytes(0x80, 0x85, 0xF0, 0x7D, 0x03, 0x01, 0x01, 0x00, 0x01, 0x10, 0x85, 0xF7)
        assertArrayEquals(bytes(0xF0, 0x7D, 0x03, 0x01, 0x01, 0x00, 0x01, 0x10, 0xF7),
            decoder.decode(packet, false))
    }

    @Test fun decodesSysExContinuationWithoutInventingTimestamp() {
        val first = bytes(0x80, 0x85, 0xF0, 0x7D, 0x03, 0x01)
        val middle = bytes(0x80, 0x02, 0x03, 0x04, 0x05)
        val last = bytes(0x80, 0x06, 0x85, 0xF7)
        assertArrayEquals(bytes(0xF0, 0x7D, 0x03, 0x01), decoder.decode(first, false))
        assertArrayEquals(bytes(0x02, 0x03, 0x04, 0x05), decoder.decode(middle, true))
        assertArrayEquals(bytes(0x06, 0xF7), decoder.decode(last, true))
    }

    @Test fun stripsTimestampBeforeRealtimeInsideSysExAndPreservesRealtime() {
        val packet = bytes(0x80, 0x85, 0xF0, 0x01, 0x82, 0xF8, 0x02, 0x85, 0xF7)
        assertArrayEquals(bytes(0xF0, 0x01, 0xF8, 0x02, 0xF7), decoder.decode(packet, false))
    }

    @Test fun continuationMayBeginWithTimestampedRealtime() {
        val packet = bytes(0x80, 0x82, 0xF8, 0x03, 0x85, 0xF7)
        assertArrayEquals(bytes(0xF8, 0x03, 0xF7), decoder.decode(packet, true))
    }

    @Test fun continuationMayBeginWithRawData() {
        val packet = bytes(0x80, 0x01, 0x02, 0x03)
        assertArrayEquals(bytes(0x01, 0x02, 0x03), decoder.decode(packet, true))
    }

    @Test fun rejectsReservedHeaderBitAndMissingInitialTimestamp() {
        try {
            decoder.decode(bytes(0xC0, 0x80, 0xF0), false)
            fail("reserved header bit must be clear")
        } catch (_: IllegalArgumentException) {}
        try {
            decoder.decode(bytes(0x80, 0xF0), false)
            fail("initial timestamp is required")
        } catch (_: IllegalArgumentException) {}
    }


    @Test fun decodesMaximumV03FrameAsTwoTwentyByteAttPayloads() {
        val first = bytes(
            0x80, 0x85, 0xF0, 0x7D, 0x03, 0x01, 0x01, 0x00, 0x01, 0x00,
            0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x09, 0x0A
        )
        val second = bytes(0x80, 0x0B, 0x0C, 0x0D, 0x0E, 0x0F, 0x28, 0x85, 0xF7)
        val expected = bytes(
            0xF0, 0x7D, 0x03, 0x01, 0x01, 0x00, 0x01, 0x00, 0x01, 0x02,
            0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x09, 0x0A, 0x0B, 0x0C,
            0x0D, 0x0E, 0x0F, 0x28, 0xF7
        )
        assertEquals(20, first.size)
        assertArrayEquals(expected.copyOfRange(0, 18), decoder.decode(first, false))
        assertArrayEquals(expected.copyOfRange(18, expected.size), decoder.decode(second, true))
    }

    @Test fun highTimestampValuesDoNotEatRealtimeOrFollowingEox() {
        val packet = bytes(0x80, 0x85, 0xF0, 0x01, 0xF8, 0xF8, 0xF9, 0xF7)
        assertArrayEquals(bytes(0xF0, 0x01, 0xF8, 0xF7), decoder.decode(packet, false))
    }

    private fun bytes(vararg values: Int) = values.map { it.toByte() }.toByteArray()
}
