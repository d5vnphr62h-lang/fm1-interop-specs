package org.fm1interop.blepeer

import org.junit.Assert.*
import org.junit.Test

class BleMidiSysExPacketEncoderTest {
    @Test fun addsTimestampBeforeInitialF0AndFinalF7() {
        val sysex = bytes(0xF0, 0x7D, 0x03, 0x02, 0x05, 0x00, 0x01, 0x2F, 0xF7)
        val packet = BleMidiSysExPacketEncoder.encode(sysex, 8_000L)
        assertArrayEquals(
            bytes(0xBE, 0xC0, 0xF0, 0x7D, 0x03, 0x02, 0x05, 0x00, 0x01, 0x2F, 0xC0, 0xF7),
            packet
        )
        assertTrue("ACK/NACK notification must fit the conservative 20-byte payload", packet.size <= 20)
    }

    @Test fun supportsMaximumNackFrameWithinSinglePacket() {
        val sysex = bytes(0xF0, 0x7D, 0x03, 0x03, 0x05, 0x00, 0x01, 0x01, 0x2F, 0xF7)
        val packet = BleMidiSysExPacketEncoder.encode(sysex, 12_345L)
        assertEquals(12, packet.size)
        assertEquals(0xF7, packet.last().toInt() and 0xFF)
        assertTrue((packet[packet.size - 2].toInt() and 0x80) != 0)
    }

    @Test fun rejectsIncompleteOrOversizedSysEx() {
        assertThrows(IllegalArgumentException::class.java) {
            BleMidiSysExPacketEncoder.encode(bytes(0xF0, 0x01), 0L)
        }
        assertThrows(IllegalArgumentException::class.java) {
            BleMidiSysExPacketEncoder.encode(ByteArray(18) { 0x01 }.also {
                it[0] = 0xF0.toByte()
                it[it.lastIndex] = 0xF7.toByte()
            }, 0L)
        }
    }

    private fun bytes(vararg values: Int) = values.map { it.toByte() }.toByteArray()
}
