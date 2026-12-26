package org.fm1interop.blepeer

import org.junit.Assert.*
import org.junit.Test

class V03ControlFrameValidationTest {
    @Test fun malformedAckAndNackFieldsAreCountedAndNeverAnswered() {
        val receiver = V03ReceiverCore(nowMs = { 0L }, commit = { true })
        val malformed = listOf(
            frame(type = 2, id = 1, seq = 0, total = 0),                 // ACK total=0
            frame(type = 2, id = 1, seq = 1, total = 1),                 // ACK seq >= total
            frame(type = 2, id = 1, seq = 0, total = 1, payload = byteArrayOf(1)),
            frame(type = 3, id = 1, seq = 0, total = 1),                 // NACK missing reason
            frame(type = 3, id = 1, seq = 0, total = 1, payload = byteArrayOf(1, 2)),
            frame(type = 3, id = 1, seq = 0, total = 0, payload = byteArrayOf(1))
        )

        malformed.forEachIndexed { index, bytes ->
            assertNull("malformed control frame $index must not be answered", receiver.accept(bytes))
            assertEquals("malformed control frame $index increments protocol errors", index + 1, receiver.protocolErrorCount)
        }
    }

    @Test fun validAckAndReservedReasonNackAreIgnoredWithoutProtocolError() {
        val receiver = V03ReceiverCore(nowMs = { 0L }, commit = { true })

        assertNull(receiver.accept(frame(type = 2, id = 7, seq = 0, total = 1)))
        assertNull(receiver.accept(frame(type = 3, id = 8, seq = 0, total = 1, payload = byteArrayOf(0x7F))))
        assertEquals(0, receiver.protocolErrorCount)
    }

    private fun frame(type: Int, id: Int, seq: Int, total: Int, payload: ByteArray = byteArrayOf()): ByteArray {
        val body = byteArrayOf(3, type.toByte(), id.toByte(), seq.toByte(), total.toByte()) + payload
        var check = 0x2A
        body.forEach { check = check xor (it.toInt() and 0xFF) }
        return byteArrayOf(0xF0.toByte(), 0x7D) + body +
            byteArrayOf((check and 0x7F).toByte(), 0xF7.toByte())
    }
}
