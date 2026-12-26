package org.fm1interop.blepeer

import org.junit.Assert.*
import org.junit.Test

class BleMidiCccdTest {
    @Test fun acceptsNotificationEnable() {
        assertEquals(BleMidiCccdMode.NOTIFY, BleMidiCccd.parse(byteArrayOf(0x01, 0x00)))
    }

    @Test fun acceptsNotificationDisable() {
        assertEquals(BleMidiCccdMode.DISABLED, BleMidiCccd.parse(byteArrayOf(0x00, 0x00)))
    }

    @Test fun rejectsIndicationSubscription() {
        assertNull(BleMidiCccd.parse(byteArrayOf(0x02, 0x00)))
    }

    @Test fun rejectsMalformedLength() {
        assertNull(BleMidiCccd.parse(byteArrayOf(0x01)))
        assertNull(BleMidiCccd.parse(byteArrayOf(0x01, 0x00, 0x00)))
    }

    @Test fun rejectsPreparedWritesAndNonzeroOffsets() {
        assertNull(BleMidiCccd.parse(byteArrayOf(0x01, 0x00), preparedWrite = true))
        assertNull(BleMidiCccd.parse(byteArrayOf(0x01, 0x00), offset = 1))
    }
}
