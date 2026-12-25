package org.fm1interop.blepeer

/**
 * Encodes one short SysEx message as a single BLE-MIDI characteristic value.
 *
 * The v0.3 ACK/NACK frames are short enough for the conservative 20-byte
 * characteristic payload. BLE-MIDI requires a timestamp before both F0 and F7.
 */
internal object BleMidiSysExPacketEncoder {
    fun encode(sysexMessage: ByteArray, elapsedMs: Long): ByteArray {
        require(sysexMessage.size >= 2) { "SysEx message is too short" }
        require((sysexMessage.first().toInt() and 0xFF) == 0xF0 &&
            (sysexMessage.last().toInt() and 0xFF) == 0xF7) {
            "Expected one complete SysEx message"
        }
        require(sysexMessage.size <= 17) {
            "SysEx message exceeds the conservative single-packet BLE-MIDI payload limit"
        }

        val ms = (elapsedMs and 0x1FFFL).toInt()
        val header = (0x80 or ((ms shr 7) and 0x3F)).toByte()
        val timestamp = (0x80 or (ms and 0x7F)).toByte()
        return byteArrayOf(header, timestamp) +
            sysexMessage.copyOfRange(0, sysexMessage.size - 1) +
            byteArrayOf(timestamp, 0xF7.toByte())
    }
}
