// Web MIDI and Web Bluetooth (BLE-MIDI) links. Both deliver complete SysEx messages.
import { StreamDecoder, bleEncode, bleDecode } from './protocol.js';

const SERVICE = '03b80e5a-ede8-4b33-a751-6ce34ec4c700';
const CHARACTERISTIC = '7772e5db-3868-4112-a1a9-f2669d106bf3';

export async function midiPorts() {
  if (!navigator.requestMIDIAccess) throw new Error('Web MIDI is not available in this browser');
  return navigator.requestMIDIAccess({ sysex: true });
}

export async function midiLink(access, inId, outId, onMessage, onClose) {
  const input = access.inputs.get(inId), output = access.outputs.get(outId);
  if (!input || !output) throw new Error('select an input and an output');
  const decoder = new StreamDecoder();
  input.onmidimessage = e => decoder.push(e.data).forEach(onMessage);
  access.onstatechange = e => { if (e.port.state === 'disconnected' && (e.port.id === inId || e.port.id === outId)) onClose(); };
  await Promise.all([input.open(), output.open()]);
  return { name: `midi: ${input.name} / ${output.name}`, decoder, send: f => output.send(f) };
}

export async function bleLink(packetSize, onMessage, onClose) {
  if (!navigator.bluetooth) throw new Error('Web Bluetooth is not available in this browser');
  const device = await navigator.bluetooth.requestDevice({ filters: [{ services: [SERVICE] }] });
  device.addEventListener('gattserverdisconnected', onClose);
  const server = await device.gatt.connect();
  const ch = await (await server.getPrimaryService(SERVICE)).getCharacteristic(CHARACTERISTIC);
  const decoder = new StreamDecoder();
  ch.addEventListener('characteristicvaluechanged', e => {
    const value = e.target.value;
    let bytes;
    try {
      bytes = bleDecode(new Uint8Array(value.buffer, value.byteOffset, value.byteLength));
    } catch {
      decoder.abort(); // the lost packet may have held part of the open SysEx
      return;
    }
    decoder.push(bytes).forEach(onMessage);
  });
  await ch.startNotifications();
  return {
    name: `ble: ${device.name}`, decoder,
    async send(f) {
      for (const p of bleEncode(f, Math.floor(performance.now()) & 0x1FFF, packetSize)) {
        await ch.writeValueWithoutResponse(new Uint8Array(p));
      }
    },
  };
}
