#!/usr/bin/env python3
"""A synthetic TCP measurement client for Multi-Measurement Monitor."""

import argparse
import asyncio
import json
import math
import struct
import sys
import time

PING, STOP, SETTINGS, DATA, TIMESTAMP, HANDSHAKE = range(6)
HEADER = struct.Struct("!BI")
FLOAT = struct.Struct("<f")
SAMPLE = struct.Struct("<ffff")
MAX_PACKET_SIZE = 1024 * 1024
MAX_SAMPLE_RATE = 10000

CONFIG = {
    "gui_handle": "Dummy Client",
    "float_number": "4",
    "channel_names": ["Sine", "Cosine", "Ramp", "LOCAL_TIME_us"],
    "settings": [{
        "gui_handle": "Sample Rate (Hz)",
        "microcontroller_handle": "sample_rate_hz",
        "type": "combo",
        "datatype": "uint32",
        "default": 100,
        "options": [10, 100, 200, 1000],
    }],
}


async def send_packet(writer, packet_type, payload=b""):
    writer.write(HEADER.pack(packet_type, len(payload)) + payload)
    await writer.drain()


async def read_packet(reader):
    header = await reader.readexactly(HEADER.size)
    packet_type, size = HEADER.unpack(header)
    if size > MAX_PACKET_SIZE:
        raise ValueError(f"Packet exceeds {MAX_PACKET_SIZE} bytes: {size}")
    return packet_type, await reader.readexactly(size)


def local_microseconds(origin_ns):
    return (time.monotonic_ns() - origin_ns) / 1000.0


async def generate_samples(writer, sample_rate, origin_ns):
    start = time.monotonic()
    next_sample = 0
    while True:
        now = time.monotonic()
        due = int((now - start) * sample_rate) + 1
        # Bound each packet even if the process has been temporarily delayed.
        end = min(due, next_sample + 1000)
        if end > next_sample:
            samples = bytearray()
            for index in range(next_sample, end):
                sample_time = start + index / sample_rate
                phase = 2 * math.pi * index / sample_rate
                local_time = (sample_time - origin_ns / 1e9) * 1e6
                samples.extend(SAMPLE.pack(
                    math.sin(phase), math.cos(phase), (index / sample_rate) % 10, local_time
                ))
            await send_packet(writer, DATA, samples)
            next_sample = end
        await asyncio.sleep(0.05 if end == due else 0)


async def run_client(host, port):
    reader, writer = await asyncio.open_connection(host, port)
    origin_ns = time.monotonic_ns()
    producer = None
    try:
        await send_packet(writer, HANDSHAKE, json.dumps(CONFIG).encode("utf-8"))
        print(f"Connected to {host}:{port}; waiting for MMM to start a measurement.", flush=True)
        while True:
            packet_type, payload = await read_packet(reader)
            if packet_type == PING:
                continue
            if packet_type == STOP:
                print("Measurement stopped by MMM.", flush=True)
                return
            if packet_type == TIMESTAMP:
                await send_packet(writer, TIMESTAMP, payload + FLOAT.pack(local_microseconds(origin_ns)))
                continue
            if packet_type == SETTINGS:
                if producer is not None:
                    raise ValueError("Received a second settings packet during measurement")
                settings = json.loads(payload)
                sample_rate = settings["sample_rate_hz"]
                if isinstance(sample_rate, bool) or not isinstance(sample_rate, int) or not 1 <= sample_rate <= MAX_SAMPLE_RATE:
                    raise ValueError(f"Invalid sample rate: {sample_rate!r}")
                print(f"Generating data at {sample_rate} samples/s.", flush=True)
                producer = asyncio.create_task(generate_samples(writer, sample_rate, origin_ns))
                # Surface write failures even if the server sends nothing further.
                producer.add_done_callback(lambda task: writer.close() if not task.cancelled() else None)
                continue
            raise ValueError(f"Unexpected packet type: {packet_type}")
    except asyncio.IncompleteReadError:
        if producer is not None and producer.done() and not producer.cancelled():
            producer.result()
        print("MMM disconnected.", flush=True)
    finally:
        if producer is not None:
            producer.cancel()
            try:
                await producer
            except asyncio.CancelledError:
                pass
        writer.close()
        await writer.wait_closed()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1", help="MMM host address (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8080, help="MMM TCP port (default: 8080)")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("port must be between 1 and 65535")
    try:
        asyncio.run(run_client(args.host, args.port))
    except KeyboardInterrupt:
        print("\nStopped.", file=sys.stderr)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Dummy client error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
