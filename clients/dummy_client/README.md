# Dummy MMM client

This software-only client connects to MMM and generates a sine wave, cosine
wave, ramp, and local timestamp. It is intended for interactive experiments,
including CSV and HDF5 exports; it is not a comprehensive test suite.

## Run

Python 3.8 or newer is required; no third-party packages are needed.
Start MMM, then from the repository root run:

```sh
python3 clients/dummy_client/dummy_client.py
```

For an MMM running on another machine, specify its address and, if needed, port:

```sh
python3 clients/dummy_client/dummy_client.py --host 192.168.1.10 --port 8080
```

The client connects directly; it does not use UDP discovery. Select a sample
rate on the Dummy Client tab in MMM and start a measurement. It sends data at
that rate and answers time synchronization requests. Stop the measurement in
MMM or press Ctrl+C in the terminal. MMM's STOP disconnects the client; run it
again to start a new measurement. Allow at least 10 seconds before stopping
when testing exports, so MMM can collect multiple time synchronization points.

The client uses little-endian 32-bit floats, as used by the existing ESP32
clients and the usual little-endian MMM hosts. Sample rates up to 10,000 Hz
are accepted, but achievable timing depends on the machine and network.

## Protocol terminal test

From the repository root:

```sh
python3 -m unittest discover -s clients/dummy_client -p 'test_*.py' -v
```

The test uses a local simulated MMM server and does not require the GUI.
