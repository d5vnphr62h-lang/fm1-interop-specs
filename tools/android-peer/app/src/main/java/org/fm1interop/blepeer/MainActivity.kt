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
import android.content.ClipData
import android.content.ClipboardManager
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
import android.widget.Toast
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
    private val centralSession = SingleCentralSession()
    private var midiCharacteristic: BluetoothGattCharacteristic? = null
    private var advertising = false
    private var notificationsEnabled = false
    private val logLines = ArrayDeque<String>()
    private val receiver = V03ReceiverCore(nowMs = { android.os.SystemClock.elapsedRealtime() }) { bytes ->
        log("COMMIT size=${bytes.size} sha256=${sha256(bytes).take(16)}")
        true
    }
    private val sysex = ArrayList<Byte>()
    private val bleMidiDecoder = BleMidiSysExPacketDecoder()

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
        val copyDiagnostics = Button(this).apply {
            text = "Copy diagnostics"
            setOnClickListener {
                val clipboard = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
                clipboard.setPrimaryClip(ClipData.newPlainText("FM1 BLE-MIDI peer diagnostics", diagnosticSnapshot()))
                Toast.makeText(this@MainActivity, "Diagnostics copied", Toast.LENGTH_SHORT).show()
            }
        }
        root.addView(copyDiagnostics)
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
            BluetoothGattCharacteristic.PROPERTY_READ or
                BluetoothGattCharacteristic.PROPERTY_WRITE or
                BluetoothGattCharacteristic.PROPERTY_WRITE_NO_RESPONSE or
                BluetoothGattCharacteristic.PROPERTY_NOTIFY,
            BluetoothGattCharacteristic.PERMISSION_READ or BluetoothGattCharacteristic.PERMISSION_WRITE
        )
        midiCharacteristic!!.addDescriptor(
            BluetoothGattDescriptor(cccdUuid, BluetoothGattDescriptor.PERMISSION_READ or BluetoothGattDescriptor.PERMISSION_WRITE)
        )
        service.addCharacteristic(midiCharacteristic)
        gatt = manager.openGattServer(this, serverCallback)
        if (gatt?.addService(service) != true) {
            status.text = "Could not register BLE-MIDI GATT service"
            try { gatt?.close() } catch (_: Exception) {}
            gatt = null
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
        override fun onCharacteristicReadRequest(
            device: android.bluetooth.BluetoothDevice,
            requestId: Int,
            offset: Int,
            characteristic: BluetoothGattCharacteristic
        ) {
            if (characteristic.uuid != midiUuid || offset != 0 || !centralSession.isActive(device.address)) {
                gatt?.sendResponse(device, requestId, BluetoothGatt.GATT_REQUEST_NOT_SUPPORTED, offset, null)
                return
            }
            // BLE-MIDI 1.0 requires an empty response to the initial
            // MIDI I/O characteristic read after connection.
            gatt?.sendResponse(device, requestId, BluetoothGatt.GATT_SUCCESS, 0, byteArrayOf())
            log("CHARACTERISTIC_READ empty response")
        }

        override fun onServiceAdded(statusCode: Int, service: BluetoothGattService) {
            if (service.uuid != serviceUuid) return
            if (statusCode == BluetoothGatt.GATT_SUCCESS) {
                runOnUiThread { beginAdvertising() }
            } else {
                runOnUiThread {
                    status.text = "GATT service registration failed: $statusCode"
                    log("SERVICE_ADD_FAIL code=$statusCode")
                    try { gatt?.close() } catch (_: Exception) {}
                    gatt = null
                }
            }
        }

        override fun onConnectionStateChange(device: android.bluetooth.BluetoothDevice, statusCode: Int, newState: Int) {
            runOnUiThread {
                if (newState == BluetoothProfile.STATE_CONNECTED) {
                    if (!centralSession.connect(device.address)) {
                        log("CENTRAL_REJECTED second central")
                        gatt?.cancelConnection(device)
                        return@runOnUiThread
                    }
                    activeDevice = device
                    receiver.resetConnection()
                    sysex.clear()
                    notificationsEnabled = false
                    log("CENTRAL_CONNECTED")
                    status.text = "Connected: ${device.address}"
                } else if (newState == BluetoothProfile.STATE_DISCONNECTED) {
                    if (centralSession.disconnect(device.address)) {
                        activeDevice = null
                        receiver.resetConnection()
                        sysex.clear()
                        notificationsEnabled = false
                        log("CENTRAL_DISCONNECTED")
                        status.text = if (advertising) "Advertising: FM1-BLE-PEER" else "Stopped"
                    } else {
                        log("NON_OWNER_CENTRAL_DISCONNECTED")
                    }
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
            if (characteristic.uuid != midiUuid || preparedWrite || offset != 0 || !centralSession.isActive(device.address)) {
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
            if (descriptor.uuid == cccdUuid &&
                centralSession.isActive(device.address) &&
                !preparedWrite && offset == 0 &&
                (value.contentEquals(byteArrayOf(0x00, 0x00)) ||
                 value.contentEquals(byteArrayOf(0x01, 0x00)))) {
                notificationsEnabled = value[0].toInt() == 1
                @Suppress("DEPRECATION")
                descriptor.value = value.copyOf()
                if (responseNeeded) gatt?.sendResponse(device, requestId, BluetoothGatt.GATT_SUCCESS, 0, null)
                log("NOTIFICATIONS ${if (notificationsEnabled) "enabled" else "disabled"}")
            } else if (responseNeeded) {
                gatt?.sendResponse(device, requestId, BluetoothGatt.GATT_REQUEST_NOT_SUPPORTED, offset, null)
            }
        }
    }

    private fun handleBlePacket(packet: ByteArray) {
        val decoded = try {
            bleMidiDecoder.decode(packet, sysex.isNotEmpty())
        } catch (e: IllegalArgumentException) {
            log("DROP BLE-MIDI packet: ${e.message}")
            return
        }

        for (b in decoded) {
            val value = b.toInt() and 0xFF
            // MIDI System Real-Time bytes are out-of-band: they may occur
            // inside SysEx but must never become part of the SysEx payload.
            if (value >= 0xF8) {
                log("REALTIME 0x${value.toString(16)}")
                continue
            }
            if (value == 0xF0) {
                if (sysex.isNotEmpty()) log("SYSEX_ABORT_RESTART")
                sysex.clear()
                sysex.add(b)
            } else if (sysex.isNotEmpty()) {
                if (value >= 0x80 && value != 0xF7) {
                    // Any non-realtime status other than F7 aborts SysEx.
                    log("SYSEX_ABORT status=0x${value.toString(16)}")
                    sysex.clear()
                } else {
                    // A v0.3 frame is at most 25 bytes including F0/F7.
                    // Bound the transport accumulator before appending untrusted input.
                    if (sysex.size >= 25) {
                        log("SYSEX_DROP frame exceeds 25-byte v0.3 limit")
                        sysex.clear()
                        continue
                    }
                    sysex.add(b)
                    if (value == 0xF7) {
                        val result = receiver.accept(sysex.toByteArray())
                        if (result != null) notifyCentral(encodeBleMidi(result))
                        sysex.clear()
                    }
                }
            } else if (value >= 0x80) {
                log("DROP MIDI status outside SysEx: 0x${value.toString(16)}")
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

    private fun encodeBleMidi(sysexMessage: ByteArray): ByteArray =
        BleMidiSysExPacketEncoder.encode(sysexMessage, android.os.SystemClock.elapsedRealtime())

    private fun stopPeer() {
        try {
            if (hasBluetoothPermissions()) advertiser?.stopAdvertising(advertiseCallback)
        } catch (_: Exception) {}
        try { gatt?.close() } catch (_: Exception) {}
        gatt = null
        activeDevice = null
        centralSession.clear()
        receiver.resetConnection()
        sysex.clear()
        advertising = false
        notificationsEnabled = false
        status.text = "Stopped"
        toggle.text = "Start BLE-MIDI peripheral"
        log("Stopped")
    }

    private fun diagnosticSnapshot(): String = buildString {
        appendLine("FM1 BLE-MIDI peer diagnostics")
        appendLine("timestamp_ms=${System.currentTimeMillis()}")
        appendLine("connected=${activeDevice != null}")
        appendLine("notifications_enabled=$notificationsEnabled")
        appendLine("sysex_buffer_bytes=${sysex.size}")
        appendLine("receiver_framing_errors=${receiver.framingErrorCount}")
        appendLine("receiver_checksum_errors=${receiver.checksumErrorCount}")
        appendLine("receiver_protocol_errors=${receiver.protocolErrorCount}")
        appendLine("receiver_sequence_errors=${receiver.sequenceErrorCount}")
        appendLine("receiver_duplicate_conflicts=${receiver.duplicateConflictCount}")
        appendLine("--- recent log (oldest first) ---")
        logLines.toList().asReversed().forEach { appendLine(it) }
    }

    private fun log(message: String) {
        val line = "${System.currentTimeMillis()} $message"
        runOnUiThread {
            logLines.addLast(line)
            while (logLines.size > 80) logLines.removeFirst()
            logView.text = logLines.joinToString("\n")
        }
    }

    private fun sha256(bytes: ByteArray): String =
        MessageDigest.getInstance("SHA-256").digest(bytes).joinToString("") { "%02x".format(it) }

    override fun onDestroy() {
        stopPeer()
        super.onDestroy()
    }
}
