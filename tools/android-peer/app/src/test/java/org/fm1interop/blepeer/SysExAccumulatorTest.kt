package org.fm1interop.blepeer

import org.junit.Assert.assertEquals
import org.junit.Test

class SysExAccumulatorTest {
    private fun packet(vararg v: Int) = ByteArray(v.size) { v[it].toByte() }

    @Test fun joinsContinuationPackets() {
        val a = SysExAccumulator()
        assertEquals(0, a.accept(packet(0x80, 0x80, 0xF0, 1)).size)
        assertEquals(1, a.accept(packet(0x80, 2, 0x80, 0xF7)).size)
        assertEquals(0, a.transportErrorCount)
    }

    @Test fun badPacketAbortsOpenSysExAndIsCounted() {
        val a = SysExAccumulator()
        a.accept(packet(0x80, 0x80, 0xF0, 1))
        a.accept(packet(0x40, 0x80)) // reserved header bit
        assertEquals(1, a.transportErrorCount)
        assertEquals(0, a.bufferedBytes)
        assertEquals(0, a.accept(packet(0x80, 2, 0x80, 0xF7)).size)
    }
}
