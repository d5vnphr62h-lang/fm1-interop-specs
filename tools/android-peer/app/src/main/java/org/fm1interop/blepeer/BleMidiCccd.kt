package org.fm1interop.blepeer

internal enum class BleMidiCccdMode { DISABLED, NOTIFY }

/** Accept only the BLE-MIDI notification subscription values used by this peer. */
internal object BleMidiCccd {
    fun parse(value: ByteArray, offset: Int = 0, preparedWrite: Boolean = false): BleMidiCccdMode? {
        if (preparedWrite || offset != 0 || value.size != 2) return null
        return when {
            value[0] == 0x00.toByte() && value[1] == 0x00.toByte() -> BleMidiCccdMode.DISABLED
            value[0] == 0x01.toByte() && value[1] == 0x00.toByte() -> BleMidiCccdMode.NOTIFY
            else -> null
        }
    }
}
