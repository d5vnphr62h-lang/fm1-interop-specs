package org.fm1interop.blepeer

import android.Manifest
import android.app.Activity
import android.bluetooth.BluetoothAdapter
import android.bluetooth.BluetoothManager
import android.bluetooth.BluetoothServerSocket
import android.bluetooth.le.AdvertiseCallback
import android.bluetooth.le.AdvertiseSettings
import android.bluetooth.le.AdvertisingSet
import android.bluetooth.le.AdvertisingSetCallback
import android.bluetooth.le.AdvertisingSetParameters
import android.bluetooth.le.BluetoothLeAdvertiser
import android.bluetooth.BluetoothGatt
import android.bluetooth.BluetoothGattCharacteristic
import android.bluetooth.BluetoothGattDescriptor
import android.bluetooth.BluetoothGattServer
import android.bluetooth.BluetoothGattServerCallback
import android.bluetooth.BluetoothGattService
import android.bluetooth.BluetoothProfile
import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.os.ParcelUuid
import android.view.Gravity
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import java.security.MessageDigest
import java.util.ArrayDeque
import java.util.UUID

/**
 * Phone-only Phase A peer. Test tooling only; it is not an FM-1 implementation.
 * Implements the BLE-MIDI GATT peripheral role and the v0.3 DATA/ACK/NACK subset
 * needed to exercise the Bluefy central path.
 */
class MainActivity : Activity() {
    private val serviceUuid = UUID.fromString("03b80e5a-ede8-4b33-a751-6ce34ec4c700")
    private val midiUuid = UUID.fromString("7772e5db-3868-4112-a1a9-f2669d106bf3")
    private val cccdUuid = UUID.fromString("00002902-0000-1000-8000-00805f9b34fb")
    private lateinit var status: TextView
    private lateinit var logView: TextView
    private lateinit var toggle: Button
    private var gatt: BluetoothGattServer? = null
    private var advertiser: BluetoothLeAdvertiser? = null
    private var activeDevice: android.bluetooth.BluetoothDevice? = null
    private var midiCharacteristic: BluetoothGattCharacteristic? = null
    private var advertising = false
    private var notificationsEnabled = false
    private val logLines = ArrayDeque<String>()
    private val receiver = V03Receiver { bytes ->
        log("COMMIT size=${bytes.size} sha256=${sha256(bytes).take(16)}")
    }
    private val sysex = ArrayList<Byte>()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(24, 24, 24, 24)
        }
        status = TextView(this).apply { textSize = 17f; text = "Stopped" }
        toggle = Button(this).apply {
            text = "Start BLE-MIDI peripheral"
            setOnClickListener { if (advertising) stopPeer() else startPeer() }
        }
        val note = TextView(this).apply {
            text = "Phase A test peer only. Connect from iPhone Bluefy. No FM-1 / firmware."
            textSize = 14f
        }
        logView = TextView(this).apply { textSize = 12f }
        val scroll = ScrollView(this).apply { addView(logView) }
        root.addView(status)
        root.addView(toggle)
        root.addView(note)
        root.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))
        setContentView(root)
        ensurePermissions()
    }

    private fun ensurePermissions() {
        if (Build.VERSION.SDK_INT >= 31) {
            val missing = arrayOf(Manifest.permission.BLUETOOTH_ADVERTISE, Manifest.permission.BLUETOOTH_CONNECT)
                .filter { checkSelfPermission(it) != PackageManager.PERMISSION_GRANTED }
            if (missing.isNotEmpty()) requestPermissions(missing.toTypedArray(), 40)
        }
    }

    private fun hasBluetoothPermissions(): Boolean =
        Build.VERSION.SDK_INT < 31 ||
            (checkSelfPermission(Manifest.permission.BLUETOOTH_ADVERTISE) == PackageManager.PERMISSION_GRANTED &&
             checkSelfPermission(Manifest.permission.BLUETOOTH_CONNECT) == PackageManager.PERMISSION_GRANTED)

    private fun startPeer() {
        if (!hasBluetoothPermissions()) {
            status.text = "Bluetooth permissions required"
            ensurePermissions()
            return
        }
        val manager = getSystemService(Context.BLUETOOTH_SERVICE) as BluetoothManager
        val adapter = manager.adapter
        if (adapter == null || !adapter.isEnabled) {
            status.text = "Bluetooth is unavailable or switched off"
            return
        }
        advertiser = adapter.bluetoothLeAdvertiser
        if (advertiser == null) {
            status.text = "BLE advertising is not supported on this device"
            return
        }
        val service = BluetoothGattService(serviceUuid, BluetoothGattService.SERVICE_TYPE_PRIMARY)
        midiCharacteristic = BluetoothGattCharacteristic(
            midiUuid,
            BluetoothGattCharacteristic.PROPERTY_WRITE or
                BluetoothGattCharacteristic.PROPERTY_WRITE_NO_RESPONSE or
                BluetoothGattCharacteristic.PROPERTY_NOTIFY,
            BluetoothGattCharacteristic.PERMISSION_WRITE
        )
        midiCharacteristic!!.addDescriptor(
            BluetoothGattDescriptor(cccdUuid, BluetoothGattDescriptor.PERMISSION_READ or BluetoothGattDescriptor.PERMISSION_WRITE)
        )
        service.addCharacteristic(midiCharacteristic)
        gatt = manager.openGattServer(this, serverCallback)
        if (gatt?.addService(service) != true) {
            status.text = "Could not register BLE-MIDI GATT service"
            return
        }
        status.text = "Registering BLE-MIDI GATT service…"
        log("Registering service $serviceUuid")
    }

    private fun beginAdvertising() {
        val settings = AdvertiseSettings.Builder()
            .setAdvertiseMode(AdvertiseSettings.ADVERTISE_MODE_LOW_LATENCY)
            .setTxPowerLevel(AdvertiseSettings.ADVERTISE_TX_POWER_MEDIUM)
            .setConnectable(true)
            .setTimeout(0)
            .build()
        val data = android.bluetooth.le.AdvertiseData.Builder()
            .setIncludeDeviceName(false)
            .addServiceUuid(ParcelUuid(serviceUuid))
            .build()
        advertiser?.startAdvertising(settings, data, advertiseCallback)
        status.text = "Starting BLE-MIDI peripheral…"
    }

    private val advertiseCallback = object : AdvertiseCallback() {
        override fun onStartSuccess(settingsInEffect: AdvertiseSettings) {
            advertising = true
            runOnUiThread {
                status.text = "Advertising: FM1-BLE-PEER"
                toggle.text = "Stop peripheral"
                log("Advertising started")
            }
        }
        override fun onStartFailure(errorCode: Int) {
            runOnUiThread {
                status.text = "Advertising failed: $errorCode"
                log("ADVERTISE_FAIL code=$errorCode")
                gatt?.close(); gatt = null
            }
        }
    }

    private val serverCallback = object : BluetoothGattServerCallback() {
        override fun onServiceAdded(statusCode: Int, service: BluetoothGattService) {
            if (service.uuid != serviceUuid) return
            if (statusCode == BluetoothGatt.GATT_SUCCESS) {
                runOnUiThread { beginAdvertising() }
            } else {
                runOnUiThread {
                    status.text = "GATT service registration failed: $statusCode"
                    log("SERVICE_ADD_FAIL code=$statusCode")
                }
            }
        }

        override fun onConnectionStateChange(device: android.bluetooth.BluetoothDevice, statusCode: Int, newState: Int) {
            runOnUiThread {
                if (newState == BluetoothProfile.STATE_CONNECTED) {
                    activeDevice = device
                    receiver.resetConnection()
                    sysex.clear()
                    notificationsEnabled = false
                    log("CENTRAL_CONNECTED")
                    status.text = "Connected: ${device.address}"
                } else if (newState == BluetoothProfile.STATE_DISCONNECTED) {
                    activeDevice = null
                    receiver.resetConnection()
                    sysex.clear()
                    log("CENTRAL_DISCONNECTED")
                    status.text = if (advertising) "Advertising: FM1-BLE-PEER" else "Stopped"
                }
            }
        }

        override fun onCharacteristicWriteRequest(
            device: android.bluetooth.BluetoothDevice,
            requestId: Int,
            characteristic: BluetoothGattCharacteristic,
            preparedWrite: Boolean,
            responseNeeded: Boolean,
            offset: Int,
            value: ByteArray
        ) {
            if (characteristic.uuid != midiUuid || preparedWrite || offset != 0) {
                if (responseNeeded) gatt?.sendResponse(device, requestId, BluetoothGatt.GATT_REQUEST_NOT_SUPPORTED, offset, null)
                return
            }
            if (responseNeeded) gatt?.sendResponse(device, requestId, BluetoothGatt.GATT_SUCCESS, 0, null)
            runOnUiThread { handleBlePacket(value) }
        }

        override fun onDescriptorWriteRequest(
            device: android.bluetooth.BluetoothDevice,
            requestId: Int,
            descriptor: BluetoothGattDescriptor,
            preparedWrite: Boolean,
            responseNeeded: Boolean,
            offset: Int,
            value: ByteArray
        ) {
            if (descriptor.uuid == cccdUuid && value.size >= 2) {
                notificationsEnabled = value[0].toInt() == 1
                @Suppress("DEPRECATION")
                descriptor.value = value
                if (responseNeeded) gatt?.sendResponse(device, requestId, BluetoothGatt.GATT_SUCCESS, 0, null)
                log("NOTIFICATIONS ${if (notificationsEnabled) "enabled" else "disabled"}")
            } else if (responseNeeded) {
                gatt?.sendResponse(device, requestId, BluetoothGatt.GATT_REQUEST_NOT_SUPPORTED, offset, null)
            }
        }
    }

    private fun handleBlePacket(packet: ByteArray) {
        if (packet.isEmpty() || ((packet[0].toInt() and 0xC0) != 0x80)) {
            log("DROP invalid BLE-MIDI packet")
            return
        }
        val bytes = ArrayList<Byte>()
        var i = 1
        // BLE-MIDI timestamp immediately follows the packet header. The existing
        // browser test encoder may omit a fresh timestamp on continuation packets;
        // accept both forms so this peer can expose that behavior in the test log.
        if (i < packet.size && packet[i].toInt() and 0x80 != 0) i++
        while (i < packet.size) {
            val b = packet[i]
            // A timestamp may precede the terminating F7 in a SysEx packet.
            if (i + 1 < packet.size && (b.toInt() and 0x80) != 0 && (packet[i + 1].toInt() and 0xFF) == 0xF7) {
                i++
                continue
            }
            bytes.add(b)
            i++
        }
        for (b in bytes) {
            val v = b.toInt() and 0xFF
            if (v == 0xF0) {
                sysex.clear()
                sysex.add(b)
            } else if (sysex.isNotEmpty()) {
                sysex.add(b)
                if (v == 0xF7) {
                    val result = receiver.accept(sysex.toByteArray())
                    if (result != null) notifyCentral(encodeBleMidi(result))
                    sysex.clear()
                }
            } else if (v >= 0xF8) {
                log("REALTIME 0x${v.toString(16)}")
            }
        }
    }

    private fun notifyCentral(packet: ByteArray) {
        if (!notificationsEnabled) {
            log("ACK/NACK not sent: central has not enabled notifications")
            return
        }
        val server = gatt ?: return
        val device = activeDevice ?: return
        val characteristic = midiCharacteristic ?: return
        if (Build.VERSION.SDK_INT >= 33) {
            server.notifyCharacteristicChanged(device, characteristic, false, packet)
        } else {
            @Suppress("DEPRECATION")
            characteristic.value = packet
            @Suppress("DEPRECATION")
            server.notifyCharacteristicChanged(device, characteristic, false)
        }
        log("NOTIFY bytes=${packet.size}")
    }

    private fun encodeBleMidi(sysexMessage: ByteArray): ByteArray {
        val ms = (android.os.SystemClock.elapsedRealtime() and 0x1FFF).toInt()
        val header = (0x80 or ((ms shr 7) and 0x3F)).toByte()
        val timestamp = (0x80 or (ms and 0x7F)).toByte()
        return byteArrayOf(header, timestamp) + sysexMessage
    }

    private fun stopPeer() {
        if (!hasBluetoothPermissions()) return
        try { advertiser?.stopAdvertising(advertiseCallback) } catch (_: Exception) {}
        gatt?.close()
        gatt = null
        activeDevice = null
        advertising = false
        notificationsEnabled = false
        status.text = "Stopped"
        toggle.text = "Start BLE-MIDI peripheral"
        log("Stopped")
    }

    private fun log(message: String) {
        val line = "${System.currentTimeMillis()} $message"
        logLines.addFirst(line)
        while (logLines.size > 80) logLines.removeLast()
        runOnUiThread { logView.text = logLines.joinToString("\n") }
    }

    private fun sha256(bytes: ByteArray): String =
        MessageDigest.getInstance("SHA-256").digest(bytes).joinToString("") { "%02x".format(it) }

    override fun onDestroy() {
        stopPeer()
        super.onDestroy()
    }
}

/** Minimal v0.3 receiver for DATA frames, stop-and-wait, and 8-entry/30 s dedup cache. */
private class V03Receiver(private val commit: (ByteArray) -> Unit) {
    private data class CacheEntry(val id: Int, val data: ByteArray, val at: Long)
    private var activeId = -1
    private var total = 0
    private val parts = ArrayList<ByteArray>()
    private val cache = ArrayDeque<CacheEntry>()
    private var rejectedId = -1

    fun resetConnection() {
        activeId = -1; total = 0; parts.clear(); cache.clear(); rejectedId = -1
    }

    fun accept(frame: ByteArray): ByteArray? {
        fun nack(id: Int, reason: Int): ByteArray {
            rejectedId = id
            return makeFrame(3, id, 0, 1, byteArrayOf(reason.toByte()))
        }
        if (frame.size < 9 || frame.size > 25 || (frame[0].toInt() and 0xFF) != 0xF0 ||
            (frame[1].toInt() and 0xFF) != 0x7D || (frame.last().toInt() and 0xFF) != 0xF7) {
            logDrop("bad envelope"); return null
        }
        val body = frame.sliceArray(2 until frame.size - 2).map { it.toInt() and 0xFF }
        if (body.size < 5 || body[0] != 3 || body.any { it > 0x7F }) {
            logDrop("bad version/7-bit"); return null
        }
        var check = 0x2A
        body.forEach { check = check xor it }
        if ((check and 0x7F) != (frame[frame.size - 2].toInt() and 0x7F)) {
            logDrop("checksum"); return null
        }
        val type = body[1]; val id = body[2]; val seq = body[3]; val count = body[4]
        val payload = body.drop(5).map { it.toByte() }.toByteArray()
        if (type != 1) return null
        if (count !in 1..127 || seq >= count) {
            if (activeId == id) { activeId = -1; parts.clear() }
            rejectedId = id
            return nack(id, 1)
        }
        if (seq == 0 && rejectedId == id) rejectedId = -1
        if (seq > 0 && rejectedId == id) return null
        if (activeId != -1 && activeId != id) return if (seq == 0) nack(id, 3) else null
        if (activeId == -1) {
            if (seq != 0) return nack(id, 2)
            if (count * 16 > 2032) return nack(id, 6)
            activeId = id; total = count; parts.clear()
        }
        if (count != total) return null
        if (seq < parts.size) {
            if (!parts[seq].contentEquals(payload)) return null
            return null
        }
        if (seq > parts.size) {
            activeId = -1; parts.clear(); rejectedId = id
            return nack(id, 2)
        }
        parts.add(payload)
        if (parts.size < total) return null
        val assembled = parts.fold(ByteArray(0)) { acc, part -> acc + part }
        activeId = -1; total = 0; parts.clear()
        val now = android.os.SystemClock.elapsedRealtime()
        while (cache.isNotEmpty() && now - cache.first().at >= 30_000) cache.removeFirst()
        val hit = cache.firstOrNull { it.id == id }
        if (hit != null) {
            return if (hit.data.contentEquals(assembled)) makeFrame(2, id, 0, 1, byteArrayOf())
            else nack(id, 4)
        }
        commit(assembled)
        cache.addLast(CacheEntry(id, assembled, now))
        while (cache.size > 8) cache.removeFirst()
        return makeFrame(2, id, 0, 1, byteArrayOf())
    }

    private fun makeFrame(type: Int, id: Int, seq: Int, total: Int, payload: ByteArray): ByteArray {
        val body = byteArrayOf(3, type.toByte(), id.toByte(), seq.toByte(), total.toByte()) + payload
        var check = 0x2A
        body.forEach { check = check xor (it.toInt() and 0xFF) }
        return byteArrayOf(0xF0.toByte(), 0x7D) + body + byteArrayOf((check and 0x7F).toByte(), 0xF7.toByte())
    }

    private fun logDrop(why: String) { /* parser drops are intentionally silent on wire */ }
}
