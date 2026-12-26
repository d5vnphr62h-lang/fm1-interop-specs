package org.fm1interop.blepeer

/** Interprets the two notifyCharacteristicChanged() return types. */
internal object NotifyResult {
    // API 33+: a BluetoothStatusCodes value, 0 is SUCCESS.
    fun accepted(status: Int): Boolean = status == 0
    // Older API: a plain Boolean.
    fun accepted(queued: Boolean): Boolean = queued
}
