import asyncio
import json
import math
import struct
import unittest

import dummy_client as client


class DummyClientTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.connections = asyncio.Queue()
        self.server = await asyncio.start_server(self.accept, "127.0.0.1", 0)
        port = self.server.sockets[0].getsockname()[1]
        self.client_task = asyncio.create_task(client.run_client("127.0.0.1", port))
        self.reader, self.writer = await asyncio.wait_for(self.connections.get(), 2)

    async def accept(self, reader, writer):
        await self.connections.put((reader, writer))

    async def asyncTearDown(self):
        self.writer.close()
        await self.writer.wait_closed()
        self.server.close()
        await self.server.wait_closed()
        if not self.client_task.done():
            self.client_task.cancel()
        await asyncio.gather(self.client_task, return_exceptions=True)

    async def receive(self):
        return await asyncio.wait_for(client.read_packet(self.reader), 2)

    async def test_measurement_and_stop(self):
        packet_type, payload = await self.receive()
        self.assertEqual(packet_type, client.HANDSHAKE)
        config = json.loads(payload)
        self.assertEqual(config["float_number"], "4")
        self.assertEqual(config["channel_names"][-1], "LOCAL_TIME_us")
        self.assertEqual(config["settings"][0]["microcontroller_handle"], "sample_rate_hz")

        # Exercise fragmented frames as well as an empty ping before settings.
        frame = client.HEADER.pack(client.PING, 0)
        self.writer.write(frame[:2])
        await self.writer.drain()
        self.writer.write(frame[2:])
        await client.send_packet(self.writer, client.SETTINGS, b'{"sample_rate_hz":100}')

        rows = []
        while len(rows) < 10:
            packet_type, payload = await self.receive()
            self.assertEqual(packet_type, client.DATA)
            self.assertEqual(len(payload) % client.SAMPLE.size, 0)
            rows.extend(client.SAMPLE.iter_unpack(payload))
        for index, row in enumerate(rows):
            self.assertAlmostEqual(row[0], math.sin(2 * math.pi * index / 100), places=5)
            self.assertAlmostEqual(row[1], math.cos(2 * math.pi * index / 100), places=5)
            if index:
                self.assertAlmostEqual(row[3] - rows[0][3], index * 10000, delta=1)

        stamp = b"opaque host timestamp"
        await client.send_packet(self.writer, client.TIMESTAMP, stamp)
        while True:
            packet_type, payload = await self.receive()
            if packet_type == client.TIMESTAMP:
                break
            self.assertEqual(packet_type, client.DATA)
        self.assertEqual(payload[:-4], stamp)
        self.assertGreater(struct.unpack("<f", payload[-4:])[0], rows[0][3])

        await client.send_packet(self.writer, client.STOP)
        await asyncio.wait_for(self.client_task, 2)

    async def test_invalid_rate_fails(self):
        await self.receive()
        await client.send_packet(self.writer, client.SETTINGS, b'{"sample_rate_hz":0}')
        with self.assertRaisesRegex(ValueError, "Invalid sample rate"):
            await asyncio.wait_for(self.client_task, 2)


if __name__ == "__main__":
    unittest.main()
