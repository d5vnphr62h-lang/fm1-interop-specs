package org.fm1interop.blepeer

/**
 * BLE-MIDI 1.0 packet decoder for the SysEx-only Phase A peer.
 *
 * It strips packet headers/timestamps, preserves MIDI real-time bytes for the
 * common stream layer, and recognizes SysEx continuation packets (header then
 * data, with no timestamp). This class deliberately does not decode channel
 * voice/running-status MIDI.
 */
internal class BleMidiSysExPacketDecoder {
    fun decode(packet: ByteArray, sysexInProgress: Boolean): ByteArray {
        require(packet.size >= 2) { "BLE-MIDI packet is too short" }
        val header = packet[0].toInt() and 0xFF
        require((header and 0xC0) == 0x80) { "Invalid BLE-MIDI header/reserved bit" }

        var index = 1
        var inSysEx = sysexInProgress
        if (!sysexInProgress) {
            require(index + 1 < packet.size &&
                isHighBit(packet[index]) &&
                (packet[index + 1].toInt() and 0xFF) == 0xF0) {
                "Initial BLE-MIDI SysEx packet must contain timestamp followed by F0"
            }
            index++
        }

        val out = ArrayList<Byte>(packet.size)
        while (index < packet.size) {
            val value = packet[index].toInt() and 0xFF
            if (inSysEx && index + 1 < packet.size &&
                isHighBit(packet[index]) && isTimestampFollower(packet[index + 1])) {
                // Consume timestamp + its status as a pair. Advancing over
                // both is important when timestampLow itself is >= 0x78:
                // otherwise the following real-time status could be mistaken
                // for a timestamp before the next SysEx status.
                val follower = packet[index + 1]
                val followerValue = follower.toInt() and 0xFF
                out.add(follower)
                if (followerValue == 0xF7) inSysEx = false
                index += 2
                continue
            }
            out.add(packet[index])
            if (value == 0xF0) inSysEx = true
            else if (value == 0xF7) inSysEx = false
            else if (value in 0x80..0xF6) inSysEx = false
            index++
        }
        return out.toByteArray()
    }

    private fun isHighBit(value: Byte): Boolean = (value.toInt() and 0x80) != 0
    private fun isTimestampFollower(value: Byte): Boolean {
        val v = value.toInt() and 0xFF
        return v == 0xF7 || v in 0xF8..0xFF
    }
}
